#!/usr/bin/env python3
"""Collect verifiable facts about each repo from a local clone.

No LLM involved: everything written to profile/facts/<slug>.json is counted or
parsed from the files, so the PDF / RAG can only repeat what the code shows.

Usage:
    python ingest/collect_facts.py --repos-dir ~/clones            # all repos in profile/repos.yml
    python ingest/collect_facts.py --repos-dir ~/clones --only mini-rag
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
LANG_BY_EXT = {
    ".py": "Python", ".ipynb": "Jupyter Notebook", ".js": "JavaScript", ".jsx": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript", ".html": "HTML", ".css": "CSS", ".sql": "SQL",
    ".sh": "Shell", ".php": "PHP", ".java": "Java", ".cpp": "C++", ".c": "C", ".r": "R", ".pbix": "Power BI",
}
SKIP_DIRS = {"node_modules", "__pycache__", ".git", ".venv", "venv", ".next", "dist", "build"}
# Dependency names worth showing (lower-case). Anything else is ignored to keep facts short.
NOTABLE = {
    "fastapi", "uvicorn", "langchain", "langchain_core", "langchain-core", "langchain_groq", "langchain-groq",
    "langchain_google_genai", "langchain-google-genai", "langgraph", "groq", "openai", "anthropic",
    "transformers", "torch", "torchvision", "tensorflow", "keras", "scikit-learn", "sklearn", "xgboost",
    "lightgbm", "pandas", "numpy", "matplotlib", "seaborn", "opencv-python", "opencv", "mediapipe", "streamlit",
    "pydantic", "pydantic_settings", "pydantic-settings", "motor", "pymongo", "sqlalchemy", "alembic",
    "supabase", "psycopg", "psycopg2", "httpx", "pytest", "next", "react", "tailwindcss", "faiss-cpu", "faiss",
    "easyocr", "pytesseract", "nltk", "tensorboard", "pycaret", "flask", "gradio", "python-dotenv", "aiofiles",
    "sentence-transformers", "chromadb", "pgvector",
}


def sh(cmd: list[str], cwd: Path) -> str:
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:
        return ""


def tracked_files(repo: Path) -> list[str]:
    out = sh(["git", "ls-files"], repo)
    files = out.splitlines() if out else [str(p.relative_to(repo)) for p in repo.rglob("*") if p.is_file()]
    return [f for f in files if not (set(Path(f).parts) & SKIP_DIRS)]


def parse_deps(repo: Path, files: list[str]) -> list[str]:
    found: set[str] = set()
    for f in files:
        name = Path(f).name.lower()
        p = repo / f
        try:
            if name in {"requirements.txt", "requirment.txt", "requirments.txt", "requirement.txt"}:
                for line in p.read_text(errors="ignore").splitlines():
                    m = re.match(r"\s*([A-Za-z0-9_.\-]+)", line)
                    if m and not line.strip().startswith("#"):
                        found.add(m.group(1).lower())
            elif name == "package.json":
                data = json.loads(p.read_text(errors="ignore"))
                for k in ("dependencies", "devDependencies"):
                    found.update(n.lower() for n in data.get(k, {}))
            elif name == "pyproject.toml":
                text = p.read_text(errors="ignore")
                for m in re.finditer(r'^\s*"([A-Za-z0-9_.\-]+)\s*[<>=!~\[]', text, re.M):
                    found.add(m.group(1).lower())
        except Exception:
            continue
    return sorted(d for d in found if d in NOTABLE)


def count_tests(repo: Path, files: list[str]) -> int:
    n = 0
    for f in files:
        base = Path(f).name
        if f.endswith(".py") and (base.startswith("test_") or base.endswith("_test.py")):
            n += len(re.findall(r"^\s*(?:async\s+)?def\s+test_", (repo / f).read_text(errors="ignore"), re.M))
        elif re.search(r"\.(test|spec)\.[jt]sx?$", base):
            n += len(re.findall(r"\b(?:it|test)\(", (repo / f).read_text(errors="ignore")))
    return n


def readme_text(repo: Path) -> str:
    for name in ("README.md", "readme.md", "Readme.md", "README.rst", "README.txt"):
        p = repo / name
        if p.exists():
            return p.read_text(errors="ignore")
    return ""


def collect(repo: Path, meta: dict) -> dict:
    files = tracked_files(repo)
    langs = Counter(LANG_BY_EXT[Path(f).suffix.lower()] for f in files if Path(f).suffix.lower() in LANG_BY_EXT)
    lower = [f.lower() for f in files]
    readme = readme_text(repo)
    return {
        "slug": meta["slug"],
        "repo": meta["repo"],
        "visibility": meta.get("visibility", "public"),
        "last_push": meta.get("last_push"),
        "file_count": len(files),
        "languages": [{"name": k, "files": v} for k, v in langs.most_common()],
        "dependencies": parse_deps(repo, files),
        "tests": count_tests(repo, files),
        "has_docker": any(Path(f).name in {"dockerfile", "docker-compose.yml", "docker-compose.yaml"} for f in lower),
        "has_ci": any(f.startswith(".github/workflows/") for f in lower),
        "has_readme": bool(readme),
        "readme_chars": len(readme),
        "has_notebooks": any(f.endswith(".ipynb") for f in lower),
        "model_weights_committed": sum(1 for f in lower if f.endswith((".pth", ".pt", ".h5", ".onnx", ".pkl"))),
        "env_file_committed": any(Path(f).name == ".env" for f in files),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos-dir", required=True, type=Path, help="folder holding one clone per repo")
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()

    repos = yaml.safe_load((ROOT / "profile" / "repos.yml").read_text())["repos"]
    out_dir = ROOT / "profile" / "facts"
    out_dir.mkdir(parents=True, exist_ok=True)
    for meta in repos:
        if args.only and meta["slug"] not in args.only:
            continue
        if meta.get("tier") == "concept":      # private project: never read from a clone
            continue
        clone = args.repos_dir / meta["clone_dir"]
        if not clone.exists():
            print(f"skip {meta['slug']}: no clone at {clone}")
            continue
        facts = collect(clone, meta)
        (out_dir / f"{meta['slug']}.json").write_text(json.dumps(facts, indent=2, ensure_ascii=False) + "\n")
        flag = "  !! .env committed" if facts["env_file_committed"] else ""
        print(f"ok   {meta['slug']:<28} files={facts['file_count']:<4} tests={facts['tests']:<3}{flag}")


if __name__ == "__main__":
    main()
