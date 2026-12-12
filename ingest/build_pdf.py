#!/usr/bin/env python3
"""Build the Experience & Projects PDF from profile/ (cv.yml, repos.yml, projects/*.md, facts/*.json).

Usage:
    python ingest/build_pdf.py                 # writes assets/omar-experience.pdf
    python ingest/build_pdf.py --html-only     # writes build/experience.html only (no browser needed)

Needs: pyyaml, jinja2, markdown, playwright (+ a chromium build; set CHROMIUM_PATH to use your own).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
from pathlib import Path

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent.parent
PROFILE = ROOT / "profile"
TEMPLATES = ROOT / "ingest" / "templates"
BUILD = ROOT / "ingest" / "build"
OUT_PDF = ROOT / "assets" / "omar-experience.pdf"


def load_project(path: Path, facts_dir: Path) -> dict:
    text = path.read_text()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    meta, body = yaml.safe_load(m.group(1)), m.group(2)
    html = markdown.markdown(body.replace("\n## ", "\n#### ").replace("## ", "#### ", 1), extensions=["sane_lists"])
    facts_file = facts_dir / f"{meta['slug']}.json"
    facts = None
    if meta.get("repo") and facts_file.exists():
        facts = json.loads(facts_file.read_text())
        facts["last_push"] = str(facts.get("last_push") or meta.get("last_push") or "")
    return {**meta, "html": html, "facts": facts}


def build_html() -> Path:
    cv = yaml.safe_load((PROFILE / "cv.yml").read_text())
    repos = yaml.safe_load((PROFILE / "repos.yml").read_text())["repos"]
    facts_dir = PROFILE / "facts"

    projects = [load_project(PROFILE / "projects" / f"{r['slug']}.md", facts_dir) for r in repos if r["tier"] in ("feature", "concept")]

    appendix = []
    for r in repos:
        if r["tier"] != "appendix":
            continue
        f = json.loads((facts_dir / f"{r['slug']}.json").read_text()) if (facts_dir / f"{r['slug']}.json").exists() else {}
        tech = ", ".join(l["name"] for l in f.get("languages", [])[:2]) or "-"
        appendix.append({**r, "tech": tech})

    BUILD.mkdir(exist_ok=True)
    for name in ("experience.css",):
        shutil.copy(TEMPLATES / name, BUILD / name)
    if (BUILD / "fonts").exists():
        shutil.rmtree(BUILD / "fonts")
    shutil.copytree(ROOT / "ingest" / "fonts", BUILD / "fonts")

    env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=select_autoescape(["html", "j2"]))
    html = env.get_template("experience.html.j2").render(
        cv=cv, projects=projects, appendix=appendix, generated=dt.date.today().strftime("%d %B %Y")
    )
    out = BUILD / "experience.html"
    out.write_text(html)
    return out


def render_pdf(html_path: Path) -> None:
    from playwright.sync_api import sync_playwright
    from pypdf import PdfReader, PdfWriter

    with sync_playwright() as p:
        exe = os.environ.get("CHROMIUM_PATH")
        try:
            browser = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        except Exception:
            browser = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
        page = browser.new_page()
        page.goto(html_path.as_uri())
        page.wait_for_load_state("networkidle")
        OUT_PDF.parent.mkdir(exist_ok=True)
        page.pdf(
            path=str(OUT_PDF), format="A4", print_background=True, display_header_footer=True,
            header_template="<span></span>",
            footer_template=(
                '<div style="width:100%;font-size:7px;color:#7c84a0;padding:0 15mm;display:flex;justify-content:space-between;'
                'font-family:Inter,Arial,sans-serif"><span>Omar El Nabawi - Experience &amp; Projects</span>'
                '<span>Page <span class="pageNumber"></span> / <span class="totalPages"></span></span></div>'
            ),
            margin={"top": "16mm", "bottom": "18mm", "left": "15mm", "right": "15mm"},
        )
        browser.close()

    reader = PdfReader(str(OUT_PDF))
    writer = PdfWriter(clone_from=reader)
    writer.add_metadata({"/Title": "Omar El Nabawi - Experience & Projects", "/Author": "Omar El Nabawi",
                         "/Subject": "AI Engineer - projects verified from GitHub"})
    with open(OUT_PDF, "wb") as fh:
        writer.write(fh)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--html-only", action="store_true")
    args = ap.parse_args()
    html = build_html()
    print(f"html -> {html}")
    if not args.html_only:
        render_pdf(html)
        print(f"pdf  -> {OUT_PDF} ({OUT_PDF.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
