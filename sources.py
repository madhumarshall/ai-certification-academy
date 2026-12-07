from __future__ import annotations

import hashlib
import urllib.error
import urllib.request
from typing import Any

from catalog import LAST_REVIEWED, PROVIDERS

EXTRA_SOURCES = (
    ("copilot-docs", "copilot", "GitHub Copilot documentation", "https://docs.github.com/en/copilot"),
    ("copilot-cert", "copilot", "GitHub Copilot certification study guide", PROVIDERS["copilot"]["source"]),
    ("openai-docs", "chatgpt", "OpenAI API documentation", "https://platform.openai.com/docs/"),
    ("openai-academy", "chatgpt", "OpenAI Academy", "https://academy.openai.com/"),
    ("codex-docs", "chatgpt", "OpenAI Codex CLI", "https://developers.openai.com/codex/cli/"),
    ("claude-cert", "claude", "Claude Certified Architect — Foundations", PROVIDERS["claude"]["source"]),
    ("claude-docs", "claude", "Anthropic Claude documentation", "https://docs.anthropic.com/en/docs/overview"),
    ("claude-code", "claude", "Claude Code documentation", "https://docs.anthropic.com/en/docs/claude-code/overview"),
)


def source_manifest() -> list[dict[str, Any]]:
    return [
        {
            "id": identifier,
            "provider": provider,
            "title": title,
            "url": url,
            "lastReviewed": LAST_REVIEWED,
            "status": "reviewed-baseline",
        }
        for identifier, provider, title, url in EXTRA_SOURCES
    ]


def refresh_sources(timeout: int = 15) -> list[dict[str, Any]]:
    results = []
    for source in source_manifest():
        request = urllib.request.Request(
            source["url"],
            headers={"User-Agent": "ai-certification-academy/1.0"},
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=min(max(timeout, 3), 30)) as response:
                body = response.read(200_000)
                results.append(
                    {
                        **source,
                        "httpStatus": response.status,
                        "reachable": response.status < 400,
                        "fingerprint": hashlib.sha256(body).hexdigest()[:16],
                        "checkedBytes": len(body),
                        "error": "",
                    }
                )
        except (OSError, TimeoutError, urllib.error.URLError) as exc:
            results.append(
                {
                    **source,
                    "httpStatus": None,
                    "reachable": False,
                    "fingerprint": None,
                    "checkedBytes": 0,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
    return results
