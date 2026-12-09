"""Tokenisation shared by BM25 and the Arabic-detection heuristic."""
import re

_AR_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟـ]")
_TOKEN = re.compile(r"[\w#+.]+", re.UNICODE)
_AR_RANGE = re.compile(r"[؀-ۿ]")


def normalize_arabic(text: str) -> str:
    text = _AR_DIACRITICS.sub("", text)
    text = re.sub("[إأآا]", "ا", text)
    text = text.replace("ى", "ي").replace("ة", "ه")
    return text


def tokenize(text: str) -> list[str]:
    text = normalize_arabic(text.lower())
    return [t.strip(".") for t in _TOKEN.findall(text) if len(t.strip(".")) > 1 or t.isdigit()]


def arabic_ratio(text: str) -> float:
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for c in letters if _AR_RANGE.match(c)) / len(letters)
