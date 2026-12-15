"""Turn profile/ (cv.yml, repos.yml, projects/*.md, facts/*.json) into retrieval chunks.

Only public, reviewed material is read. Chunks are short, self-describing (they start with the
project / section name) so a single chunk can answer a question on its own.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

import yaml


@dataclass
class Chunk:
    id: str
    source: str     # e.g. "project:edu-saas", "cv:experience", "repo:face-blurring"
    title: str      # human-readable, shown as the answer's source
    text: str

    def to_dict(self) -> dict:
        return asdict(self)


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def _split_front_matter(text: str) -> tuple[dict, str]:
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        return {}, text
    return yaml.safe_load(m.group(1)) or {}, m.group(2)


def _cv_chunks(cv: dict) -> list[Chunk]:
    out: list[Chunk] = []
    name = cv["name"]
    out.append(Chunk("cv-summary", "cv:summary", "Profile summary",
                     f"{name} is an {cv['title']} based in {cv['location']}. {' '.join(cv['summary'].split())}"))
    out.append(Chunk("cv-contact", "cv:contact", "Contact",
                     f"Contact {name}: email {cv['email']}; LinkedIn {cv['links']['linkedin']}; GitHub {cv['links']['github']}. "
                     f"Location: {cv['location']}."))
    if cv.get("availability"):
        out.append(Chunk("cv-availability", "cv:availability", "Availability and work preferences",
                         f"Availability of {name}: {' '.join(cv['availability'].split())}"))
    for g in cv["skills"]:
        out.append(Chunk(f"cv-skills-{_slug(g['group'])}", "cv:skills", f"Skills - {g['group']}",
                         f"Skills - {g['group']}: {', '.join(g['items'])}."))
    for i, j in enumerate(cv["experience"]):
        pts = " ".join(j["points"])
        out.append(Chunk(f"cv-exp-{i}", "cv:experience", f"Experience - {j['org']}",
                         f"Experience: {j['role']} at {j['org']} ({j['period']}). {pts}"))
    for e in cv["education"]:
        out.append(Chunk("cv-education", "cv:education", "Education",
                         f"Education: {e['degree']}, {e['school']} ({e['period']}). {'; '.join(e.get('notes', []))}".strip()))
    out.append(Chunk("cv-languages", "cv:languages", "Languages", f"Languages spoken: {'; '.join(cv['languages'])}."))
    for g in cv["certifications"]:
        out.append(Chunk(f"cv-cert-{_slug(g['group'])}", "cv:certifications", f"Certifications - {g['group']}",
                         f"Certifications ({g['group']}): {'; '.join(g['items'])}."))
    return out


def _project_chunks(path: Path, facts_dir: Path) -> list[Chunk]:
    meta, body = _split_front_matter(path.read_text())
    slug, title = meta["slug"], meta["title"]
    src = f"project:{slug}"
    stack = ", ".join(meta.get("stack", []))
    repo = f" Repository: {meta['repo']}." if meta.get("repo") else " The code is in a private repository."
    out = [Chunk(f"{slug}-overview", src, f"{title} - overview",
                 f"Project: {title}. Status: {meta.get('status', 'n/a')}. Stack: {stack}.{repo}")]
    for k, section in enumerate(re.split(r"\n(?=## )", "\n" + body)):
        section = section.strip()
        if not section.startswith("## "):
            continue
        head, _, content = section.partition("\n")
        head = head[3:].strip()
        content = " ".join(content.split())
        out.append(Chunk(f"{slug}-s{k}", src, f"{title} - {head}", f"Project: {title}. Section: {head}. {content}"))
    f = facts_dir / f"{slug}.json"
    if meta.get("repo") and f.exists():
        d = json.loads(f.read_text())
        langs = ", ".join(f"{l['name']} ({l['files']} files)" for l in d["languages"][:4])
        libs = ", ".join(d["dependencies"]) or "n/a"
        out.append(Chunk(f"{slug}-facts", src, f"{title} - verified facts",
                         f"Project: {title}. Facts counted from the repository: languages {langs}; key libraries {libs}; "
                         f"test functions {d['tests'] or 'none'}; Docker {'yes' if d['has_docker'] else 'no'}; "
                         f"files tracked {d['file_count']}."))
    return out


def build_chunks(profile_dir: Path) -> list[Chunk]:
    cv = yaml.safe_load((profile_dir / "cv.yml").read_text())
    repos = yaml.safe_load((profile_dir / "repos.yml").read_text())["repos"]
    chunks = _cv_chunks(cv)
    for r in repos:
        if r["tier"] in ("feature", "concept"):
            chunks += _project_chunks(profile_dir / "projects" / f"{r['slug']}.md", profile_dir / "facts")
        elif r["tier"] == "appendix":
            chunks.append(Chunk(f"repo-{r['slug']}", f"repo:{r['slug']}", f"Other repository - {r['repo']}",
                                f"Other GitHub repository {r['repo']} (updated {str(r['last_push'])[:7]}): {r['blurb']}"))
    faq = profile_dir / "faq.yml"
    if faq.exists():
        for f in yaml.safe_load(faq.read_text(encoding="utf-8")):
            chunks.append(Chunk(f"faq-{f['id']}", f"faq:{f['id']}", f["title"], " ".join(f["text"].split())))
    chunks.append(Chunk("meta-scope", "meta:scope", "About this assistant",
                        "This assistant answers only from the public profile documents: the CV, the project write-ups "
                        "and the public GitHub repositories. Private repositories are not included, and anything marked "
                        "'not built yet' or 'planned' is not yet part of the published code."))
    ids = [c.id for c in chunks]
    assert len(ids) == len(set(ids)), "duplicate chunk ids"
    return chunks
