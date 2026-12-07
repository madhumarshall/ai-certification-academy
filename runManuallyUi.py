#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from web_server import CertificationServer


def browser_controller(name: str) -> webbrowser.BaseBrowser | None:
    if name == "default":
        try:
            return webbrowser.get()
        except webbrowser.Error:
            return None
    names = {
        "chrome": ("google-chrome", "chrome", "chromium", "chromium-browser"),
        "firefox": ("firefox", "firefox-esr"),
        "edge": ("microsoft-edge", "msedge"),
    }[name]
    for candidate in names:
        try:
            return webbrowser.get(candidate)
        except webbrowser.Error:
            continue
    if os.name == "nt":
        candidates = {
            "chrome": (
                r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
                r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
                r"%LocalAppData%\Google\Chrome\Application\chrome.exe",
            ),
            "firefox": (
                r"%ProgramFiles%\Mozilla Firefox\firefox.exe",
                r"%ProgramFiles(x86)%\Mozilla Firefox\firefox.exe",
                r"%LocalAppData%\Mozilla Firefox\firefox.exe",
            ),
            "edge": (
                r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
                r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
            ),
        }[name]
        for candidate in candidates:
            path = os.path.expandvars(candidate)
            if Path(path).is_file():
                return webbrowser.BackgroundBrowser(f'"{path}" %s')
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="AI certification academy browser UI")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument(
        "--browser",
        choices=("default", "chrome", "firefox", "edge"),
        default="default",
    )
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    server = CertificationServer((args.host, args.port))
    host, port = server.server_address
    url = f"http://{host}:{port}/"
    print(f"AI Certification Academy: {url}")
    print("Use Quit in the page or Ctrl+C in this terminal.")
    try:
        if not args.no_browser:
            browser = browser_controller(args.browser)
            if browser:
                browser.open(url, new=1, autoraise=True)
            else:
                print(f"{args.browser.title()} browser not found; open {url} manually.")
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping academy…")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
