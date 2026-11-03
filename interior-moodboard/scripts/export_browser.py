"""PDF and PNG exports of board.html, made by a locally installed
Chromium-based browser (Chrome, Edge, Brave or Chromium) running headless.

The browser runs with a throwaway profile, never the user's own, and only
loads what the page itself asks for (the web fonts).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

# A3 landscape at 96 px per inch; the PNG is rendered at twice this.
SHEET_PX = (1588, 1123)

APP_PATHS = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]
HOME_APP_PATHS = [
    "Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "Applications/Chromium.app/Contents/MacOS/Chromium",
]
COMMANDS = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
            "microsoft-edge", "msedge", "brave-browser", "chrome"]


def find_browser() -> str | None:
    override = os.environ.get("MOODBOARD_BROWSER")
    if override and Path(override).exists():
        return override
    for path in APP_PATHS + [str(Path.home() / p) for p in HOME_APP_PATHS]:
        if Path(path).exists():
            return path
    for name in COMMANDS:
        found = shutil.which(name)
        if found:
            return found
    return None


def export(html: Path, out: Path, fmt: str) -> str | None:
    """Write a PDF or PNG of the board. Returns why it failed, or None on success."""
    browser = find_browser()
    if not browser:
        return "no Chrome, Edge, Brave or Chromium was found on this computer"
    out = out.resolve()
    out.unlink(missing_ok=True)
    args = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
            "--no-first-run", "--no-default-browser-check", "--virtual-time-budget=15000"]
    if fmt == "pdf":
        args += ["--no-pdf-header-footer", "--print-to-pdf-no-header", f"--print-to-pdf={out}"]
        url = html.resolve().as_uri()
    else:
        args += [f"--window-size={SHEET_PX[0]},{SHEET_PX[1]}", "--force-device-scale-factor=2",
                 f"--screenshot={out}"]
        url = html.resolve().as_uri() + "?export"  # true size, no desk around the sheet
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        try:
            subprocess.run(args + [f"--user-data-dir={profile}", url],
                           capture_output=True, timeout=180, check=False)
        except (OSError, subprocess.TimeoutExpired) as error:
            return f"the browser failed: {error}"
    if not out.is_file() or out.stat().st_size == 0:
        return "the browser ran but wrote no file"
    return None
