#!/usr/bin/env python3
"""index.template.html -> index.html. Each  [[English || عربي]]  becomes two language spans; CSS shows one.
Run from the repo root:  python tools/build_index.py"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAIR = re.compile(r"\[\[(.+?)\s*\|\|\s*(.+?)\]\]", re.S)


def sub(m: re.Match) -> str:
    return f'<span lang="en">{m.group(1).strip()}</span><span lang="ar">{m.group(2).strip()}</span>'


def main() -> None:
    src = (ROOT / "index.template.html").read_text(encoding="utf-8")
    out = PAIR.sub(sub, src)
    left = re.findall(r"\[\[|\]\]", out)
    assert not left, "unbalanced [[ ]] markers in template"
    (ROOT / "index.html").write_text(out, encoding="utf-8")
    print(f"index.html written ({len(PAIR.findall(src))} bilingual strings)")


if __name__ == "__main__":
    main()
