#!/usr/bin/env python3
"""Command-line GitHub Copilot, ChatGPT/OpenAI and Claude certification academy."""
from __future__ import annotations

import argparse
import os
import sys
import shutil
import textwrap
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from academy_tools import ProgressStore, copy_text
from catalog import CertificationCatalog, PROVIDERS, Topic
from sources import refresh_sources, source_manifest
from latest_updates import print_updates
from updates import update_checker

BACK = "__back__"
NEXT = "__next__"
PREVIOUS = "__previous__"
QUIT = "__quit__"
COLORS = {
    "reset": "\033[0m",
    "bold": "\033[1m",
    "cyan": "\033[96m",
    "green": "\033[92m",
    "yellow": "\033[93m",
    "red": "\033[91m",
    "magenta": "\033[95m",
}
USE_COLOR = sys.stdout.isatty() and os.environ.get("TERM") != "dumb" and "NO_COLOR" not in os.environ


def paint(text: str, *styles: str) -> str:
    if not USE_COLOR:
        return text
    return "".join(COLORS[style] for style in styles) + text + COLORS["reset"]


def heading(title: str) -> None:
    rule = "=" * min(100, max(58, len(title) + 12))
    print("\n" + paint(rule, "cyan"))
    print(paint(title, "cyan", "bold"))
    print(paint(rule, "cyan"))


def paragraph(text: str, *, indent: int = 4) -> None:
    width = max(58, min(shutil.get_terminal_size((100, 30)).columns - indent, 110))
    for line in text.splitlines() or [""]:
        if not line:
            print()
            continue
        print(textwrap.fill(line, width=width, initial_indent=" " * indent, subsequent_indent=" " * indent))


def lesson_section(label: str, text: str, color: str = "cyan") -> None:
    print()
    print(paint(label, color, "bold"))
    paragraph(text)


def menu(title: str, items: list[tuple[str, Any]], *, back: bool = True) -> Any:
    heading(title)
    for index, (label, value) in enumerate(items, 1):
        print(f"{paint(str(index), 'green', 'bold')}. {label}")
    if back:
        print(f"{paint('B', 'yellow', 'bold')}. Back")
    print(f"{paint('Q', 'red', 'bold')}. Quit")
    while True:
        try:
            selected = input(paint("Select: ", "bold")).strip()
        except (EOFError, KeyboardInterrupt):
            return QUIT
        if selected.lower() in {"q", "quit", "0"}:
            return QUIT
        if back and selected.lower() in {"b", "back"}:
            return BACK
        if selected.isdigit() and 1 <= int(selected) <= len(items):
            return items[int(selected) - 1][1]
        print(paint("Choose a listed number, B or Q.", "yellow"))


class CertificationApp:
    def __init__(self) -> None:
        self.catalog = CertificationCatalog()
        self.progress = ProgressStore(ROOT)
        self.updates = update_checker(ROOT)

    def explain(self, topic: Topic) -> None:
        provider = PROVIDERS[topic.provider]
        heading(topic.title)
        paragraph(f"{provider['title']}  |  {topic.group}  |  {topic.level}", indent=0)
        lesson_section("01  CONCEPT", topic.concept)
        lesson_section("02  HOW EXPERTS USE IT", topic.usage, "green")
        lesson_section("03  PRACTICE SCENARIO", topic.scenario, "yellow")
        lesson_section("04  EXAM / READINESS TIP", topic.exam_tip, "magenta")
        lesson_section("05  OFFICIAL SOURCE", topic.source)

    def example(self, topic: Topic) -> None:
        self.explain(topic)
        print()
        print(paint("06  PROMPT / CODE / WORKFLOW EXAMPLE", "cyan", "bold"))
        for index, line in enumerate(topic.example.splitlines(), 1):
            print(f"    {index:>3} | {line}")

    def quiz(self, topic: Topic) -> None:
        data = topic.to_dict()["quiz"]
        choice = menu(
            f"Practice: {topic.title}",
            [(answer, index) for index, answer in enumerate(data["answers"])],
        )
        if choice in {BACK, QUIT}:
            return
        correct = choice == data["correctIndex"]
        self.progress.record_quiz(topic.provider, topic.id, int(choice), correct)
        print(paint("\nCORRECT" if correct else "\nREVIEW", "green" if correct else "yellow", "bold"))
        print(data["rationale"])

    def topic_screen(self, topic: Topic) -> str:
        self.example(topic)
        while True:
            action = menu(
                f"Lesson actions: {topic.title}",
                [
                    ("Copy example", "copy"),
                    ("Practice one question", "quiz"),
                    ("Mark studied", "studied"),
                    ("Previous topic", PREVIOUS),
                    ("Next topic", NEXT),
                ],
            )
            if action in {BACK, QUIT, PREVIOUS, NEXT}:
                return action
            if action == "copy":
                print(copy_text(topic.example)["message"])
            elif action == "quiz":
                self.quiz(topic)
            elif action == "studied":
                self.progress.mark_topic(topic.provider, topic.id)
                print(paint("Progress recorded.", "green"))

    def group_screen(self, provider: str, group: str) -> str:
        topics = self.catalog.topics(provider, group)
        index = 0
        while True:
            action = self.topic_screen(topics[index])
            if action == QUIT:
                return QUIT
            if action == BACK:
                return BACK
            if action == NEXT:
                if index + 1 < len(topics):
                    index += 1
                else:
                    print(paint("Reached the final topic in this group.", "green"))
                    return BACK
            if action == PREVIOUS:
                if index > 0:
                    index -= 1
                else:
                    print(paint("This is the first topic in this group.", "yellow"))

    def provider_screen(self, provider: str) -> str:
        metadata = PROVIDERS[provider]
        while True:
            groups = self.catalog.groups(provider)
            selected = menu(
                metadata["title"],
                [(f"{group} ({len(self.catalog.topics(provider, group))})", group) for group in groups],
            )
            if selected in {BACK, QUIT}:
                return selected
            result = self.group_screen(provider, selected)
            if result == QUIT:
                return QUIT

    def search(self) -> str:
        try:
            query = input(paint("Search all certification topics: ", "bold")).strip()
        except (EOFError, KeyboardInterrupt):
            return QUIT
        matches = self.catalog.search(query)
        if not matches:
            print(paint("No matching topic.", "yellow"))
            return BACK
        topic = menu(
            f"Search: {query}",
            [
                (f"{PROVIDERS[item.provider]['title']} — {item.group} — {item.title}", item)
                for item in matches[:120]
            ],
        )
        return self.topic_screen(topic) if isinstance(topic, Topic) else topic

    def latest_sources(self, refresh: bool = False) -> None:
        heading("Latest certification and documentation topics")
        values = refresh_sources() if refresh else source_manifest()
        for source in values:
            status = source.get("httpStatus") or source.get("status")
            print(f"- {source['title']}: {status}")
            print(f"  {source['url']}")
            if source.get("error"):
                print(f"  Fallback: {source['error']}")
        print(
            "\nAlways verify the current official exam guide, dates, prices and model features "
            "before booking or deployment. Cached reviewed content remains useful when refresh fails."
        )

    def latest_updates(self, refresh: bool = True) -> None:
        print_updates("Latest Updates - official certification and product sources", self.updates.check() if refresh else self.updates.snapshot())

    def start(self) -> int:
        while True:
            selected = menu(
                "AI Certification and Capability Academy",
                [
                    (f"{meta['title']} — {meta['kind']}", provider)
                    for provider, meta in PROVIDERS.items()
                ]
                + [
                    ("Search all tracks", "search"),
                    ("Latest Updates - check current official sources", "latest"),
                    ("Latest topics and official source status", "sources"),
                ],
                back=False,
            )
            if selected == QUIT:
                return 0
            if selected == "search":
                if self.search() == QUIT:
                    return 0
            elif selected == "latest":
                self.latest_updates(refresh=True)
            elif selected == "sources":
                self.latest_sources(refresh=False)
            elif self.provider_screen(selected) == QUIT:
                return 0


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description="AI certification and capability academy")
    result.add_argument("--provider", choices=tuple(PROVIDERS))
    result.add_argument("--topic")
    result.add_argument("--list", action="store_true")
    result.add_argument("--show", action="store_true")
    result.add_argument("--copy", action="store_true")
    result.add_argument("--quiz", action="store_true")
    result.add_argument("--sources", action="store_true")
    result.add_argument("--refresh-sources", action="store_true")
    result.add_argument("--progress", action="store_true")
    result.add_argument("--latest", action="store_true", help="check bounded official documentation/release URLs")
    result.add_argument("--latest-cache", action="store_true", help="show cached/bundled update metadata without network access")
    return result


def main() -> int:
    args = parser().parse_args()
    app = CertificationApp()
    if args.latest or args.latest_cache:
        app.latest_updates(refresh=args.latest)
        return 0
    if args.sources or args.refresh_sources:
        app.latest_sources(refresh=args.refresh_sources)
        return 0
    if args.progress:
        print(app.progress.status())
        return 0
    if args.list:
        if not args.provider:
            print("--list requires --provider", file=sys.stderr)
            return 2
        for group in app.catalog.groups(args.provider):
            print(f"\n{group}")
            for topic in app.catalog.topics(args.provider, group):
                print(f"  {topic.id}: {topic.title} [{topic.level}]")
        return 0
    if args.topic:
        if not args.provider:
            print("--topic requires --provider", file=sys.stderr)
            return 2
        topic = app.catalog.get(args.provider, args.topic)
        if args.show:
            app.example(topic)
        elif args.copy:
            print(copy_text(topic.example)["message"])
        elif args.quiz:
            app.quiz(topic)
        else:
            app.explain(topic)
        return 0
    return app.start()


if __name__ == "__main__":
    raise SystemExit(main())
