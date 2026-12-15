"""Send questions to a running backend (default: the Vercel deployment) and print sources + answer.
Usage: python -m eval.live_probe [--url URL] [--file eval/persona_questions.yml] [question ...]"""
import argparse, json, re, sys, time
import httpx, yaml

DEFAULT = "https://omar-portfolio-assistant.vercel.app"


def ask(url: str, q: str) -> dict:
    out = {"q": q, "sources": [], "answer": "", "done": {}, "error": None}
    try:
        with httpx.stream("POST", f"{url}/chat", json={"message": q, "history": []}, timeout=60) as r:
            if r.status_code != 200:
                out["error"] = f"HTTP {r.status_code}"
                return out
            ev = None
            for line in r.iter_lines():
                if line.startswith("event: "):
                    ev = line[7:]
                elif line.startswith("data: "):
                    d = json.loads(line[6:])
                    if ev == "sources":
                        out["sources"] = [s["source"] for s in d]
                    elif ev == "token":
                        out["answer"] += d["text"]
                    elif ev == "done":
                        out["done"] = d
                    elif ev == "error":
                        out["error"] = str(d)
    except Exception as e:  # noqa: BLE001
        out["error"] = repr(e)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=DEFAULT)
    ap.add_argument("--file")
    ap.add_argument("questions", nargs="*")
    a = ap.parse_args()
    qs = list(a.questions)
    if a.file:
        qs += [x["q"] if isinstance(x, dict) else x for x in yaml.safe_load(open(a.file, encoding="utf-8"))]
    for q in qs:
        r = ask(a.url, q)
        print(f"\nQ: {q}\n  sources: {r['sources']}\n  A: {r['answer'].strip()}\n  done: {r['done']} err: {r['error']}")
        time.sleep(5.5)  # stay under the 12/min per-IP limit


if __name__ == "__main__":
    main()
