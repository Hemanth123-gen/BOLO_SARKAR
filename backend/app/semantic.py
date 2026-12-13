"""Semantic layer: finds facts by MEANING, for sentences the keyword lists miss.

A small open multilingual model (multilingual-e5-small, MIT, ONNX int8, CPU) turns text into meaning vectors.
What she said is cut into short overlapping pieces; each piece is compared with the example sentences in
config/knowledge.yaml. A fact is accepted only when a piece is clearly closest to that fact: above THRESHOLD and
ahead of every other meaning (including "no fact at all") by MARGIN. Otherwise nothing is guessed and the
conversation simply asks. Rules still make every decision (diagnose.py).

If the model files are missing, the layer switches itself off and keywords work alone.
"""
import logging
import os
import time
from functools import lru_cache

import numpy as np
import yaml

from .settings import CONFIG_DIR, MODEL_THREADS, MODELS_DIR

log = logging.getLogger(__name__)

MODEL_DIR = MODELS_DIR / "e5"
THRESHOLD = 0.92   # how close a piece must be to an example (cosine similarity, 0..1)
MARGIN = 0.03      # ...and how far ahead of the next-closest meaning
WINDOWS = (3, 5)   # piece lengths in words; short sentences are also used whole
NONE = "_none"
# Some facts only make sense when the sentence is about the pension or the money itself:
# "the death certificate has not come yet" must not become "the pension never came".
NEEDS_WORD = {"problem": ("పెన్షన్", "పింఛన్", "డబ్బు", "పేంషన్", "पेंशन", "पैसा", "पैसे", "pension", "money"),
              # "she lives in another village" is about a relative, not a move: a move needs a moving word
              "moved": ("మార", "వచ్చా", "వచ్చేశా", "షిఫ్ట్", "కొత్త ఊర", "आ गय", "आ गई", "शिफ्ट", "बदल", "चले गए", "चली गई", "चला गया", "चली",
                        "mov", "shift", "came", "chang", "new village", "new town", "relocat")}

# Some values need their own word. Audit 13 Dec: an age alone was read as the old-age pension, and in Telugu a
# 58-year-old got the final answer "not sixty yet" without being asked which pension.
VALUE_NEEDS_WORD = {"pension_type=old_age": ("వృద్ధ", "ముసలి", "పెద్దవాళ్ళ", "ఓల్డ్", "వృద్ధాప్య", "वृद्ध", "बुढ़ाप",
                                             "बूढ़", "बुजुर्ग", "ओल्ड", "old", "aged", "elder", "senior")}

_state: dict = {}


@lru_cache
def knowledge() -> dict[str, list[str]]:
    return yaml.safe_load((CONFIG_DIR / "knowledge.yaml").read_text(encoding="utf-8"))


def available() -> bool:
    if os.getenv("SEMANTIC", "on").lower() == "off":  # kill switch: keywords only
        return False
    return (MODEL_DIR / "model_quantized.onnx").exists() and (MODEL_DIR / "tokenizer.json").exists()


def load() -> None:
    """Load the model once and turn every knowledge-base sentence into a vector."""
    if _state or not available():
        if not available():
            log.warning("semantic layer off: model files not found in %s", MODEL_DIR)
        return
    import onnxruntime as ort
    from tokenizers import Tokenizer

    started = time.time()
    tok = Tokenizer.from_file(str(MODEL_DIR / "tokenizer.json"))
    tok.enable_truncation(64)
    tok.enable_padding()
    so = ort.SessionOptions()
    so.intra_op_num_threads = MODEL_THREADS
    so.inter_op_num_threads = 1
    _state["tok"] = tok
    _state["session"] = ort.InferenceSession(str(MODEL_DIR / "model_quantized.onnx"), so, providers=["CPUExecutionProvider"])
    labels, sentences = [], []
    for label, examples in knowledge().items():
        for sentence in examples:
            labels.append(label)
            sentences.append(sentence)
    _state["labels"] = labels
    _state["kb"] = embed(sentences)
    log.info("semantic layer ready: %d examples in %.1fs", len(sentences), time.time() - started)


def embed(texts: list[str]) -> np.ndarray:
    """Meaning vectors (unit length), one row per text."""
    tok, session = _state["tok"], _state["session"]
    rows = []
    for i in range(0, len(texts), 64):
        enc = tok.encode_batch(["query: " + t for t in texts[i:i + 64]])
        ids = np.array([e.ids for e in enc], dtype=np.int64)
        mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
        hidden = session.run(None, {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)})[0]
        vec = (hidden * mask[..., None]).sum(1) / mask.sum(1, keepdims=True)
        rows.append(vec / np.linalg.norm(vec, axis=1, keepdims=True))
    return np.vstack(rows)


def pieces(text: str) -> list[str]:
    """The whole sentence (if short) plus overlapping word windows, so each fact in a long sentence gets its own piece."""
    words = text.split()
    out = [text] if len(words) <= 8 else []
    for size in WINDOWS:
        if len(words) > size:
            out += [" ".join(words[i:i + size]) for i in range(len(words) - size + 1)]
    return list(dict.fromkeys(out)) or [text]


@lru_cache(maxsize=256)
def label_scores(text: str) -> dict[str, tuple[float, str]]:
    """For each fact=value: its best score, and the piece it came from, over the pieces where it was the clear winner."""
    parts = pieces(text)
    sims = embed(parts) @ _state["kb"].T                 # pieces x examples
    labels = _state["labels"]
    names = list(dict.fromkeys(labels))
    index = {n: [j for j, l in enumerate(labels) if l == n] for n in names}
    per_label = np.stack([sims[:, idx].max(axis=1) for idx in index.values()], axis=1)  # pieces x labels
    won: dict[str, tuple[float, str]] = {}
    for piece, row in zip(parts, per_label):
        order = np.argsort(-row)
        best, second = order[0], order[1]
        name = names[best]
        if name != NONE and row[best] >= THRESHOLD and row[best] - row[second] >= MARGIN:
            if name not in won or row[best] > won[name][0]:
                won[name] = (float(row[best]), piece)
    return won


@lru_cache
def _negations() -> list[str]:
    from . import content
    from .understand import normalize  # imported here: understand.py imports this module
    words = content.lines()["no_words"]
    return [normalize(w) for lang in words for w in words[lang]]


def _has_negation(piece: str) -> bool:
    padded = f" {piece} "
    return any((f" {w} " in padded) if w.isascii() else (w in piece) for w in _negations() if w)


# Real negations only, for the words just outside a match ("వేరే" / "less" are in no_words but aren't a "not").
STRICT_NEGATIONS = ("లేదు", "లేవు", "లేదండి", "లేరు", "కాదు", "కాలేదు", "రాదు", "రాలేదు", "పడదు", "లేదే", "కాలేదే",
                    "లేదమ్మా", "ఉండదు", "ఉండరు", "नहीं", "नही", "मत", "not", "no", "never", "don't", "doesn't",
                    "didn't", "isn't", "hasn't", "haven't", "won't", "cannot", "can't", "dont", "doesnt", "didnt")


def _strict_negation(words: list[str]) -> bool:
    return any(w in STRICT_NEGATIONS or (not w.isascii() and any(n in w for n in STRICT_NEGATIONS if not n.isascii()))
               for w in words)


def _negated_around(text: str, piece: str) -> bool:
    """Is the matched piece negated, counting the words just outside it? The model matches part of a sentence, and
    the "not" is often next to that part: Telugu / Hindi put it after ("పత్రం నా దగ్గర | లేదు"), English before
    ("does not live | with us")."""
    if _has_negation(piece):
        return True
    words, part = text.split(), piece.split()
    for i in range(len(words) - len(part) + 1):
        if words[i:i + len(part)] == part:
            if piece.isascii():
                return _strict_negation(words[max(0, i - 3):i])
            return _strict_negation(words[i + len(part):i + len(part) + 2])
    return False


def find(text: str, skip: set[str] = frozenset()) -> dict[str, str]:
    """{fact: value} found by meaning, except facts in `skip` (already found by keywords)."""
    if not _state or not text.strip():
        return {}
    options: dict[str, list[tuple[float, str]]] = {}
    for label, (score, piece) in label_scores(text).items():
        if "=" not in label:
            continue  # conversation labels ("_say:...") are handled by intent()
        fact, value = label.split("=", 1)
        if fact in NEEDS_WORD and not any(w in text for w in NEEDS_WORD[fact]):
            continue
        if label in VALUE_NEEDS_WORD and not any(w in text for w in VALUE_NEEDS_WORD[label]):
            continue  # "నా వయసు యాభై ఎనిమిది": an age alone is not the old-age pension (she may be a widow)
        if value == "yes" and _negated_around(text, piece):
            continue  # meaning models often miss a "not": "fingerprint is NOT captured" is never a yes
        if fact not in skip:
            options.setdefault(fact, []).append((score, value))
    found = {}
    for fact, scored in options.items():
        scored.sort(reverse=True)
        if len(scored) > 1 and scored[0][0] - scored[1][0] < MARGIN:
            continue  # two different answers to the same fact, too close to call: guess nothing
        found[fact] = scored[0][1]
    return found


def mentions(text: str) -> set[str]:
    """Facts this sentence is about, even if a "not" kept us from taking a value ("ఆధార్ లింక్ కాలేదేమో")."""
    if not _state or not text.strip():
        return set()
    return {label.split("=", 1)[0] for label in label_scores(text) if "=" in label}


def intent(text: str) -> str | None:
    """What kind of non-pension talk this is: "hear_check", "confused", "who", "greeting", "for_other" or None."""
    if not _state or not text.strip():
        return None
    said = [(score, label) for label, (score, _) in label_scores(text).items() if label.startswith("_say:")]
    return max(said)[1].removeprefix("_say:") if said else None
