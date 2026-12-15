#!/usr/bin/env python3
"""Build the classic 2-page CV (assets/omar-cv.pdf) from profile/cv.yml + profile/cv_projects.yml."""
from pathlib import Path

import os

import segno
import yaml
from jinja2 import Environment, FileSystemLoader
from playwright.sync_api import sync_playwright
from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
OUT_HTML, OUT_PDF = ROOT / "ingest/build/cv.html", ROOT / "assets/omar-cv.pdf"


def main() -> None:
    cv = yaml.safe_load((ROOT / "profile/cv.yml").read_text(encoding="utf-8"))
    pr = yaml.safe_load((ROOT / "profile/cv_projects.yml").read_text(encoding="utf-8"))
    env = Environment(loader=FileSystemLoader(ROOT / "ingest/templates"), autoescape=True)
    qr_url = cv["links"]["portfolio"].rstrip("/") + "/assets/omar-cv.pdf"
    qr = segno.make(qr_url, error="m").svg_data_uri(scale=6, border=2, dark="#000", light="#fff")
    html = env.get_template("cv.html.j2").render(qr=qr, qr_url=qr_url, cv=cv, projects=pr["projects"], cert_link=pr["certifications_link"])
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    with sync_playwright() as p:
        exe = os.environ.get("CHROMIUM_PATH")
        try:
            b = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        except Exception:
            b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
        page = b.new_page()
        page.goto(OUT_HTML.as_uri())
        page.pdf(path=str(OUT_PDF), format="Letter", print_background=True, prefer_css_page_size=True)
        b.close()
    w = PdfWriter(clone_from=PdfReader(OUT_PDF))
    w.add_metadata({"/Title": "Omar El Nabawi - CV", "/Author": cv["name"]})
    w.write(OUT_PDF)
    print(f"{OUT_PDF} ({len(PdfReader(OUT_PDF).pages)} pages)")


if __name__ == "__main__":
    main()
