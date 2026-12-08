from __future__ import annotations

import hashlib
import json
import ssl
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable, Mapping

MAX_SOURCES = 8
MAX_BYTES = 128_000


def checked_at() -> str:
    return datetime.now(UTC).isoformat()


class UpdateChecker:
    """Bounded official-source checker; it reports reachability, never inferred releases."""

    def __init__(
        self,
        sources: Iterable[Mapping[str, str]],
        cache_path: Path,
        *,
        user_agent: str,
        timeout: int = 8,
    ) -> None:
        self.sources = tuple(dict(source) for source in sources)
        if not 1 <= len(self.sources) <= MAX_SOURCES:
            raise ValueError(f"sources must contain 1-{MAX_SOURCES} entries")
        ids: set[str] = set()
        for source in self.sources:
            required = {"id", "title", "url", "why", "learnNext", "bundledAt"}
            if not required.issubset(source) or not source["url"].startswith("https://"):
                raise ValueError("each source needs official HTTPS metadata")
            if source["id"] in ids:
                raise ValueError(f"duplicate source id: {source['id']}")
            ids.add(source["id"])
        self.cache_path = cache_path
        self.user_agent = user_agent
        self.timeout = min(max(timeout, 3), 15)

    def _cache(self) -> dict[str, dict[str, Any]]:
        try:
            value = json.loads(self.cache_path.read_text(encoding="utf-8"))
            sources = value.get("sources", [])
            if isinstance(sources, list):
                return {
                    item["id"]: item
                    for item in sources
                    if isinstance(item, dict) and isinstance(item.get("id"), str)
                }
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            pass
        return {}

    def snapshot(self) -> list[dict[str, Any]]:
        cached = self._cache()
        results = []
        for source in self.sources:
            previous = cached.get(source["id"])
            item = {**(previous or {}), **source}
            item.update(
                {
                    "status": "fallback",
                    "online": False,
                    "fallback": bool(previous),
                    "fallbackSource": "local cache" if previous else "bundled metadata",
                    "whatChanged": (
                        previous.get("whatChanged", "No online check is available yet; exact changes are not inferred.")
                        if previous
                        else "No online check is available yet; exact changes are not inferred."
                    ),
                    "limitation": "Open the official URL to verify exact release numbers and feature details.",
                }
            )
            results.append(item)
        return results

    def check(self) -> list[dict[str, Any]]:
        previous = self._cache()
        timestamp = checked_at()
        results: list[dict[str, Any]] = []
        for source in self.sources:
            item = dict(source)
            request = urllib.request.Request(
                source["url"],
                headers={"User-Agent": self.user_agent, "Accept": "text/html,application/xhtml+xml"},
                method="GET",
            )
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    body = response.read(MAX_BYTES)
                    fingerprint = hashlib.sha256(body).hexdigest()[:20]
                    old = previous.get(source["id"], {})
                    old_fingerprint = old.get("fingerprint")
                    change = (
                        "baseline"
                        if not old_fingerprint
                        else "changed" if old_fingerprint != fingerprint else "unchanged"
                    )
                    item.update(
                        {
                            "status": "online",
                            "online": True,
                            "fallback": False,
                            "checkedAt": timestamp,
                            "httpStatus": getattr(response, "status", 200),
                            "fingerprint": fingerprint,
                            "checkedBytes": len(body),
                            "change": change,
                            "whatChanged": {
                                "baseline": "Official source is reachable; no prior fingerprint exists. Exact releases/features are not inferred.",
                                "changed": "Official page content fingerprint changed since the last successful check; review the official page for the exact diff.",
                                "unchanged": "No official page content fingerprint change detected since the last successful check.",
                            }[change],
                            "error": "",
                            "limitation": "Fingerprint checks do not extract or verify release versions or features.",
                        }
                    )
            except (OSError, TimeoutError, urllib.error.URLError, ssl.SSLError) as exc:
                old = previous.get(source["id"])
                if old:
                    item.update({**old, **item})
                    fallback_source = "local cache"
                else:
                    fallback_source = "bundled metadata"
                item.update(
                    {
                        "status": "fallback",
                        "online": False,
                        "fallback": True,
                        "fallbackSource": fallback_source,
                        "checkedAt": timestamp,
                        "whatChanged": "Source could not be checked; cached/local metadata is shown and no latest release or feature is claimed.",
                        "error": f"{type(exc).__name__}: {exc}",
                        "limitation": "Open the official URL when connectivity/TLS is restored for authoritative details.",
                    }
                )
            results.append(item)
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.cache_path.with_suffix(".tmp")
        temporary.write_text(
            json.dumps({"checkedAt": timestamp, "sources": results}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        temporary.replace(self.cache_path)
        return results


def print_updates(title: str, updates: Iterable[Mapping[str, Any]]) -> None:
    print(f"\n=== {title} ===")
    for update in updates:
        label = "ONLINE" if update.get("online") else "FALLBACK"
        print(f"\n[{label}] {update['title']}")
        print(f"URL: {update['url']}")
        print(f"Checked at: {update.get('checkedAt') or 'not checked yet'}")
        print(f"What changed: {update.get('whatChanged')}")
        print(f"Why it matters: {update.get('why')}")
        print(f"Learn next: {update.get('learnNext')}")
        if update.get("error"):
            print(f"Fallback detail: {update['error']}")
        print(f"Limitation: {update.get('limitation')}")
    print("\nOnly official URLs are checked. Release numbers and feature summaries are never invented.")