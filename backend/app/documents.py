"""Builds what she takes home: the spoken answer, the checklist, the request letter and the complaint."""
from . import content, diagnose, form


def _pick(entry: dict, lang: str) -> dict:
    return {"text": entry[lang], "en": entry["en"]}


def documents_for(reason: dict, facts: dict | None = None) -> list[dict]:
    """The papers to carry. A paper marked `if: {fact: [values]}` is only for that case ("if electricity: bills"):
    when we know her case is a different one, leave it out."""
    def fits(doc: dict) -> bool:
        return all(facts.get(name) in (None, "unknown", *values) for name, values in doc.get("if", {}).items())
    return [d for d in reason["documents"] if facts is None or fits(d)]


def documents_line(reason: dict, lang: str, facts: dict | None = None) -> dict:
    sep = ", "
    docs = documents_for(reason, facts)
    return {
        "text": content.lines()["documents_intro"][lang] + " " + sep.join(d[lang] for d in docs) + ".",
        "en": content.lines()["documents_intro"]["en"] + " " + sep.join(d["en"] for d in docs) + ".",
    }


def spoken_answer(reason: dict, lang: str, likely: bool = False, facts: dict | None = None) -> list[dict]:
    """Short sentences, one idea each: easier to follow for elderly listeners.
    likely: the answer rests on something she didn't know, so we say so honestly instead of sounding certain."""
    l = content.lines()
    out = [_pick(l["thinking_done"], lang)]
    if likely:
        out.append(_pick(l["likely"], lang))
    out += [{"text": t, "en": e} for t, e in zip(reason["explain"][lang], reason["explain"]["en"])]
    out += [_pick(l["say_intro"], lang), _pick(reason["say"], lang), documents_line(reason, lang, facts), _pick(l["closing"], lang)]
    return out


def all_spoken_lines(lang: str) -> list[str]:
    """Every fixed line, so they can all be turned into audio at build time."""
    rules = content.rules()
    l = content.lines()
    texts = [v[lang] for v in l["greeting_again"]]
    texts += [l[k][lang] for k in ("greeting", "didnt_hear", "thinking_done", "likely", "documents_intro",
                                  "say_intro", "closing", "restart", "goodbye", "goodbye_done", "dont_know", "corrected",
                                  "after_result_unclear", "back_short", "invite")]
    texts += [v[lang] for k, v in l["social"].items() if k != "name"]  # the name line is made live
    texts += [v[lang] for v in l["switch_to"].values()]
    texts += [v[lang] for v in l["ok_variants"] + l["empathy_variants"]]
    texts += [v[lang] for values in l["acks"].values() for v in values.values()]
    texts += [v[lang] for v in content.answers().values() if isinstance(v, dict) and lang in v]
    for fact in content.facts().values():
        texts += [fact["question"][lang], fact["simple"][lang]] + ([fact["last_try"][lang]] if "last_try" in fact else [])
    for reason in rules["reasons"] + [rules["fallback"]]:
        texts += [x["text"] for x in spoken_answer(reason, lang)]
        for name, values in {n: v for d in reason["documents"] for n, v in d.get("if", {}).items()}.items():
            for value in values:  # the shorter document lines for each case, e.g. only the electricity bills
                texts.append(documents_line(reason, lang, {name: value})["text"])
    texts += form.fixed_lines(lang)
    return list(dict.fromkeys(texts))


def letter_details(facts: dict, lang: str) -> dict:
    """One or two sentences from what she already said (pension type, what happened). Unknown facts are left out."""
    templates = content.rules().get("letter_details", {})
    picked = [templates[name][facts[name]] for name in templates if facts.get(name) in templates[name]]
    return {"text": " ".join(p[lang] for p in picked), "en": " ".join(p["en"] for p in picked)}


def _why(reason: dict, facts: dict, lang: str) -> dict:
    """The decision, made visible: which facts matched which rule, and why every other reason was ruled out."""
    w = diagnose.why(facts, reason)
    short = lambda r: {"number": r["number"], "id": r["id"], "title": _pick(r["title"], lang)}  # noqa: E731
    return {
        "matched": w["matched"],
        "ruled_out": [{**short(x["reason"]), "fact": x["fact"], "value": x["value"]} for x in w["ruled_out"]],
        "not_needed": [short(r) for r in w["not_needed"]],
    }


def build_result(reason: dict, facts: dict, lang: str, likely: bool = False, also: list | None = None) -> dict:
    rules = content.rules()
    letter = reason["letter"]
    complaint = rules["complaint"]
    return {
        "reason_id": reason["id"],
        "number": reason["number"],
        "of": max(r["number"] for r in rules["reasons"]),
        "title": _pick(reason["title"], lang),
        "explain": [{"text": t, "en": e} for t, e in zip(reason["explain"][lang], reason["explain"]["en"])],
        "say": _pick(reason["say"], lang),
        "documents": [_pick(d, lang) for d in documents_for(reason, facts)],
        "facts": facts,
        "likely": likely,
        "also": [{"number": r["number"], "title": _pick(r["title"], lang)} for r in (also or [])],
        "why": _why(reason, facts, lang),
        "letter": {
            "to": _pick(rules["letter_to"], lang),
            "subject": _pick(letter["subject"], lang),
            "details": letter_details(facts, lang),
            "body": _pick(letter["body"], lang),
        },
        "complaint": {
            "to": _pick(complaint["to"], lang),
            "subject": _pick(complaint["subject"], lang),
            "body": {
                "text": complaint["body"][lang].replace("{subject}", letter["subject"][lang]),
                "en": complaint["body"]["en"].replace("{subject}", letter["subject"]["en"]),
            },
        },
    }
