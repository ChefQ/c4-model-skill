#!/usr/bin/env python3
"""Rasterise a .drawio.svg to PNG at its true size so the diagram can be LOOKED AT
(by Claude via the Read tool, or by a human) before it is shown to anyone.

Uses headless Google Chrome / Edge if installed (exact size); falls back to macOS
`qlmanage` (fast, but scales to fit a square, so wide diagrams look cropped).

Usage:
  python3 c4_preview.py DIAGRAM.drawio.svg [-o OUT.png] [--scale 1.5]
Prints the PNG path. Default output: <scratch or cwd>/<name>.png
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BROWSERS = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
]


def svg_size(svg: Path) -> tuple[int, int]:
    head = svg.read_text(encoding="utf-8")[:600]
    w = re.search(r'\bwidth="([\d.]+)', head)
    h = re.search(r'\bheight="([\d.]+)', head)
    return (int(float(w.group(1))) if w else 1400, int(float(h.group(1))) if h else 1000)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("svg", type=Path)
    ap.add_argument("-o", "--out", type=Path)
    ap.add_argument("--scale", type=float, default=1.0)
    a = ap.parse_args()
    svg = a.svg.resolve()
    out = (a.out or Path(tempfile.gettempdir()) / (svg.name + ".png")).resolve()
    w, h = svg_size(svg)
    browser = next((b for b in BROWSERS if b and Path(b).exists()), None)
    if browser:
        with tempfile.TemporaryDirectory() as profile:
            cmd = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                   f"--user-data-dir={profile}", f"--force-device-scale-factor={a.scale}",
                   f"--window-size={w},{h}", f"--screenshot={out}", svg.as_uri()]
            subprocess.run(cmd, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    if not out.exists() and shutil.which("qlmanage"):
        subprocess.run(["qlmanage", "-t", "-s", str(max(w, h)), "-o", str(out.parent), str(svg)],
                       check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ql = out.parent / (svg.name + ".png")
        if ql.exists() and ql != out:
            ql.rename(out)
    if not out.exists():
        print("[error] no renderer found (need Chrome/Edge/Chromium or macOS qlmanage)", file=sys.stderr)
        return 1
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
