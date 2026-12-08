from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from academy_tools import ProgressStore
from catalog import CertificationCatalog, PROVIDERS
from latest_updates import UpdateChecker
from updates import SOURCES
from sources import source_manifest
from web_server import CertificationServer


class CertificationAcademyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalog = CertificationCatalog()

    def test_provider_tracks_are_truthful_and_complete(self) -> None:
        self.assertEqual({"copilot", "chatgpt", "claude"}, set(PROVIDERS))
        self.assertIn("certification", PROVIDERS["copilot"]["kind"].lower())
        self.assertIn("not a verified", PROVIDERS["chatgpt"]["summary"].lower())
        self.assertIn("certification", PROVIDERS["claude"]["kind"].lower())
        for provider in PROVIDERS:
            self.assertGreaterEqual(len(self.catalog.topics(provider)), 20)
            self.assertGreaterEqual(len(self.catalog.groups(provider)), 5)
        self.assertGreaterEqual(len(self.catalog.all_topics), 70)

    def test_every_topic_has_learning_exam_and_quiz_content(self) -> None:
        quiz_shapes = set()
        for topic in self.catalog.all_topics:
            with self.subTest(topic=topic.id):
                data = topic.to_dict()
                self.assertTrue(topic.concept)
                self.assertTrue(topic.usage)
                self.assertTrue(topic.scenario)
                self.assertTrue(topic.example)
                self.assertTrue(topic.exam_tip)
                self.assertTrue(topic.source.startswith("https://"))
                self.assertEqual(4, len(data["quiz"]["answers"]))
                self.assertIn(
                    data["quiz"]["correctIndex"], range(len(data["quiz"]["answers"]))
                )
                self.assertEqual(topic.usage, data["quiz"]["answers"][data["quiz"]["correctIndex"]])
                quiz_shapes.add(tuple(data["quiz"]["answers"]))
        self.assertGreater(len(quiz_shapes), 40)

    def test_progress_persists_studied_topics_and_quizzes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            store = ProgressStore(root)
            store.mark_topic("copilot", "example")
            store.record_quiz("copilot", "example", 2, True)
            reloaded = ProgressStore(root).status()
            self.assertIn("copilot:example", reloaded["topics"])
            self.assertEqual(1, reloaded["quiz"]["copilot:example"]["correct"])

    def test_cli_lists_and_shows_topics(self) -> None:
        listed = subprocess.run(
            [sys.executable, str(ROOT / "runManually.py"), "--list", "--provider", "copilot"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(0, listed.returncode, listed.stderr)
        self.assertIn("Responsible AI", listed.stdout)
        shown = subprocess.run(
            [
                sys.executable,
                str(ROOT / "runManually.py"),
                "--provider",
                "chatgpt",
                "--topic",
                "chatgpt-chatgpt-openai-api-and-codex-boundaries",
                "--show",
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(0, shown.returncode, shown.stderr)
        self.assertIn("not a claimed OpenAI certification", shown.stdout)
        self.assertIn("01  CONCEPT", shown.stdout)
        self.assertIn("02  HOW EXPERTS USE IT", shown.stdout)
        self.assertIn("06  PROMPT / CODE / WORKFLOW EXAMPLE", shown.stdout)

    def test_cli_topic_view_opens_full_lesson_instead_of_repeating_action_menu(self) -> None:
        source = (ROOT / "runManually.py").read_text(encoding="utf-8")
        topic_screen = source[source.index("def topic_screen"):source.index("def group_screen")]
        self.assertIn("self.example(topic)", topic_screen)
        self.assertNotIn('"explain"', topic_screen)
        self.assertNotIn('"example"', topic_screen)

    def test_browser_catalog_progress_quiz_and_sources(self) -> None:
        server = CertificationServer(("127.0.0.1", 0))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        host, port = server.server_address
        base = f"http://{host}:{port}"
        try:
            with urllib.request.urlopen(base + "/", timeout=5) as response:
                self.assertIn("AI Certification Academy", response.read().decode())
            with urllib.request.urlopen(base + "/api/catalog", timeout=5) as response:
                payload = json.loads(response.read())
                self.assertEqual(
                    len(self.catalog.all_topics),
                    len(payload["topics"]),
                )
            topic = self.catalog.topics("copilot")[0]
            quiz = topic.to_dict()["quiz"]
            request = urllib.request.Request(
                base + "/api/quiz",
                data=json.dumps(
                    {
                        "provider": topic.provider,
                        "topicId": topic.id,
                        "selected": quiz["correctIndex"],
                    }
                ).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=5) as response:
                result = json.loads(response.read())
                self.assertTrue(result["correct"])
            with urllib.request.urlopen(base + "/api/sources", timeout=5) as response:
                self.assertEqual(len(source_manifest()), len(json.loads(response.read())))
            with urllib.request.urlopen(base + "/api/latest-updates", timeout=5) as response:
                updates = json.loads(response.read())
                self.assertEqual(len(SOURCES), len(updates))
                self.assertTrue(all(item["status"] == "fallback" for item in updates))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_cached_sources_and_no_network_startup(self) -> None:
        sources = source_manifest()
        self.assertGreaterEqual(len(sources), 8)
        self.assertTrue(all(item["url"].startswith("https://") for item in sources))
        self.assertTrue(all(item["lastReviewed"] for item in sources))

    def test_browser_hides_stale_lesson_for_empty_filter(self) -> None:
        script = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
        page = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn('byId("lesson-content").hidden = true', script)
        self.assertIn('byId("empty-state").hidden = false', script)
        self.assertIn('id="empty-state"', page)
        self.assertIn('id="clear-filters"', page)


    def test_latest_updates_are_bounded_official_and_fall_back(self) -> None:
        self.assertGreaterEqual(len(SOURCES), 4)
        self.assertLessEqual(len(SOURCES), 8)
        self.assertTrue(all(item["url"].startswith("https://") for item in SOURCES))
        self.assertTrue(all(item["why"] and item["learnNext"] for item in SOURCES))
        with tempfile.TemporaryDirectory() as directory:
            checker = UpdateChecker([SOURCES[0]], Path(directory) / "updates.json", user_agent="academy-test")
            with patch("latest_updates.urllib.request.urlopen", side_effect=urllib.error.URLError("TLS unavailable")):
                result = checker.check()[0]
            self.assertEqual("fallback", result["status"])
            self.assertTrue(result["fallback"])
            self.assertTrue(result["checkedAt"])
            self.assertIn("not", result["whatChanged"].lower())
            self.assertTrue((Path(directory) / "updates.json").is_file())
            self.assertEqual("local cache", checker.snapshot()[0]["fallbackSource"])

    def test_launcher_help_and_cached_latest_updates(self) -> None:
        help_result = subprocess.run(
            [sys.executable, str(ROOT / "runManually.py"), "--help"],
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(0, help_result.returncode, help_result.stderr)
        self.assertIn("--latest", help_result.stdout)
        cached = subprocess.run(
            [sys.executable, str(ROOT / "runManually.py"), "--latest-cache"],
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertEqual(0, cached.returncode, cached.stderr)
        self.assertIn("FALLBACK", cached.stdout)
        self.assertIn("What changed:", cached.stdout)
        self.assertIn("Learn next:", cached.stdout)


if __name__ == "__main__":
    unittest.main()
