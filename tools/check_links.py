#!/usr/bin/env python3
"""Check every external link in index.html and the CV QR target. Usage: python tools/check_links.py"""
import re, sys
from pathlib import Path
import httpx

ROOT = Path(__file__).resolve().parents[1]
html = (ROOT / "index.html").read_text(encoding="utf-8")
urls = sorted({u for u in re.findall(r'(?:href|src)="(https?://[^"]+)"', html) if u.count("/") > 2} | {"https://omarelnabawi.github.io/portfolio_AI/assets/omar-cv.pdf"})
bad = 0
for u in urls:
    try:
        r = httpx.get(u, follow_redirects=True, timeout=20, headers={"User-Agent": "Mozilla/5.0 link-check"})
        ok = r.status_code < 400 or (r.status_code in (403, 999) and "linkedin" in u)  # LinkedIn blocks bots
        print(("ok  " if ok else "BAD ") + str(r.status_code), u)
        bad += not ok
    except Exception as e:  # noqa: BLE001
        print("ERR", u, type(e).__name__); bad += 1
sys.exit(1 if bad else 0)
