"""Fixed rules (config/rules.yaml) decide why the pension is stuck. No AI guessing about government benefits.

Each rule is checked with three possible results: True (all its facts match), False (one fact rules it out),
or None (a fact is still missing). The first rule that is still open tells us which question to ask next.
"""
from . import content

MISSING = object()


def ordered_reasons(facts: dict) -> list[dict]:
    """Rules matching what the office said go first, so she is asked the most relevant question first."""
    reasons = content.rules()["reasons"]
    office = facts.get("office_said")
    return sorted(reasons, key=lambda r: 0 if office and r.get("hint") == office else 1)


def evaluate(reason: dict, facts: dict) -> tuple[bool | None, str | None]:
    """Returns (result, first missing fact)."""
    missing = None
    for name, expected in reason["when"].items():
        allowed = expected if isinstance(expected, list) else [expected]
        value = facts.get(name, MISSING)
        if value is MISSING:
            missing = missing or name
        elif value not in allowed:
            return False, None
    return (True, None) if missing is None else (None, missing)


def decide(facts: dict) -> tuple[str, object]:
    """Returns ("ask", fact name) or ("diagnose", reason dict)."""
    if "pension_type" not in facts:
        return "ask", "pension_type"
    if "office_said" not in facts and len(facts) <= 1:
        # Only ask what the office said when she has told us nothing else yet: it is a hint for which rule to
        # check first, not a requirement. A rule that needs it still asks for it below.
        return "ask", "office_said"
    results = [(reason, *evaluate(reason, facts)) for reason in ordered_reasons(facts)]
    for reason, result, _ in results:  # anything already certain wins, so no needless question is asked
        if result:
            return "diagnose", reason
    for reason, result, missing in results:
        if result is None:
            return "ask", missing
    return "diagnose", content.rules()["fallback"]


def excluded_by(reason: dict, facts: dict) -> str | None:
    """The fact that rules this reason out ("pension_type" for the death certificate when she is old-age), or None."""
    for name, expected in reason["when"].items():
        allowed = expected if isinstance(expected, list) else [expected]
        if name in facts and facts[name] not in allowed:
            return name
    return None


def why(facts: dict, chosen: dict) -> dict:
    """For the "How I decided" panel: the facts that made the chosen rule match, each other reason with the fact
    that ruled it out, and the reasons that were not needed (a rule already matched before their question)."""
    matched = [{"fact": k, "value": facts[k]} for k in chosen.get("when", {}) if k in facts]
    ruled_out, not_needed = [], []
    for r in ordered_reasons(facts):
        if r["id"] == chosen["id"]:
            continue
        fact = excluded_by(r, facts)
        if fact:
            ruled_out.append({"reason": r, "fact": fact, "value": facts[fact]})
        elif evaluate(r, facts)[0] is None:
            not_needed.append(r)
    return {"matched": matched, "ruled_out": ruled_out, "not_needed": not_needed}


def also_check(facts: dict, chosen: dict) -> list[dict]:
    """Other reasons that also fully match: real cases can have two problems at once (e.g. mapping + fingerprint)."""
    return [r for r in ordered_reasons(facts) if r["id"] != chosen["id"] and evaluate(r, facts)[0]]
