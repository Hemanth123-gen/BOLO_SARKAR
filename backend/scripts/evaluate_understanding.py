"""Measure understanding on held-out sentences: keywords only vs keywords + semantic layer.

Run inside the container:  python scripts/evaluate_understanding.py [tests/data/semantic_eval.yaml]
Prints facts found right / wrong / missed, precision, recall, and how long understanding takes per sentence.
A "wrong" fact is the costly error (it can change the diagnosis), so the layer is tuned to keep it low.
"""
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import semantic, understand  # noqa: E402


def score(items: list[dict], lang_of) -> dict:
    right = wrong = missed = 0
    errors, took = [], []
    for item in items:
        started = time.perf_counter()
        got = {f"{k}={v}" for k, v in understand.extract(item["text"], lang_of(item["text"])).items()}
        took.append(time.perf_counter() - started)
        expect = set(item["expect"])
        right += len(got & expect)
        wrong += len(got - expect)
        missed += len(expect - got)
        if got != expect:
            errors.append((item["text"], sorted(got - expect), sorted(expect - got)))
    return {"right": right, "wrong": wrong, "missed": missed,
            "precision": right / max(right + wrong, 1), "recall": right / max(right + missed, 1),
            "ms": 1000 * sum(took) / len(took), "errors": errors}


def lang_of(text: str) -> str:
    if any("ఀ" <= c <= "౿" for c in text):
        return "te"
    if any("ऀ" <= c <= "ॿ" for c in text):
        return "hi"
    return "en"


def main(path: str = "tests/data/semantic_eval.yaml") -> None:
    items = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    semantic.load()
    loaded = dict(semantic._state)
    semantic._state.clear()
    before = score(items, lang_of)
    semantic._state.update(loaded)
    after = score(items, lang_of) if loaded else None
    total = sum(len(i["expect"]) for i in items)
    print(f"{len(items)} sentences, {total} facts expected\n")
    print(f"{'':28}{'right':>7}{'wrong':>7}{'missed':>8}{'precision':>11}{'recall':>8}{'ms':>7}")
    for name, r in (("keywords only", before), ("keywords + semantic layer", after)):
        if r:
            print(f"{name:28}{r['right']:>7}{r['wrong']:>7}{r['missed']:>8}{r['precision']:>11.0%}{r['recall']:>8.0%}{r['ms']:>7.1f}")
    if "-v" in sys.argv and after:
        print("\nremaining differences (wrong | missed):")
        for text, wrong, missed in after["errors"]:
            print(f"  {text[:60]} | {wrong} | {missed}")


if __name__ == "__main__":
    main(*[a for a in sys.argv[1:] if a != "-v"])
