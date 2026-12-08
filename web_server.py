from __future__ import annotations

import json
import mimetypes
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from academy_tools import ProgressStore
from catalog import CertificationCatalog, PROVIDERS
from updates import update_checker
from sources import refresh_sources, source_manifest

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"


class CertificationServer(ThreadingHTTPServer):
    def __init__(self, address: tuple[str, int]) -> None:
        super().__init__(address, CertificationHandler)
        self.catalog = CertificationCatalog()
        self.progress = ProgressStore(ROOT)
        self.updates = update_checker(ROOT)


class CertificationHandler(BaseHTTPRequestHandler):
    server: CertificationServer

    def log_message(self, format: str, *args: Any) -> None:
        print(f"{self.client_address[0]} - {format % args}")

    def _json(self, status: int, value: Any) -> None:
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/catalog":
            self._json(
                200,
                {
                    "providers": PROVIDERS,
                    "topics": [topic.to_dict() for topic in self.server.catalog.all_topics],
                },
            )
            return
        if path == "/api/progress":
            self._json(200, self.server.progress.status())
            return
        if path == "/api/sources":
            self._json(200, source_manifest())
            return
        if path == "/api/latest-updates":
            self._json(200, self.server.updates.snapshot())
            return
        if path in {"/", "/index.html"}:
            self._file(STATIC / "index.html")
            return
        if path.startswith("/static/"):
            candidate = (STATIC / path.removeprefix("/static/")).resolve()
            try:
                candidate.relative_to(STATIC.resolve())
            except ValueError:
                self.send_error(403)
                return
            self._file(candidate)
            return
        self.send_error(404)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", "0"))
        if length > 100_000:
            self._json(413, {"error": "Request too large"})
            return
        body = json.loads(self.rfile.read(length) or b"{}")
        provider = str(body.get("provider", ""))
        topic_id = str(body.get("topicId", ""))
        if path in {"/api/studied", "/api/quiz"}:
            try:
                topic = self.server.catalog.get(provider, topic_id)
            except KeyError:
                self._json(404, {"error": "Unknown topic"})
                return
            if path == "/api/studied":
                self._json(200, self.server.progress.mark_topic(provider, topic_id))
                return
            selected = body.get("selected")
            if not isinstance(selected, int):
                self._json(400, {"error": "selected must be an integer"})
                return
            quiz = topic.to_dict()["quiz"]
            correct = selected == quiz["correctIndex"]
            self.server.progress.record_quiz(provider, topic_id, selected, correct)
            self._json(
                200,
                {"correct": correct, "rationale": quiz["rationale"]},
            )
            return
        if path == "/api/refresh-sources":
            self._json(200, refresh_sources())
            return
        if path == "/api/latest-updates/refresh":
            self._json(200, self.server.updates.check())
            return
        if path == "/api/quit":
            self._json(200, {"ok": True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        self.send_error(404)

    def _file(self, path: Path) -> None:
        if not path.is_file():
            self.send_error(404)
            return
        content = path.read_bytes()
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header(
            "Content-Type",
            content_type + ("; charset=utf-8" if content_type.startswith("text/") else ""),
        )
        self.send_header("Content-Length", str(len(content)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(content)
