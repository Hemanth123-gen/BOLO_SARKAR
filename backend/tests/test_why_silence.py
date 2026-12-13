""""How I decided" panel (upgrade guide U7) and silence handling (U3)."""
import pytest
from fastapi.testclient import TestClient

from app import content, diagnose, main, storage
from app.conversation import Conversation


def talk(lang, *turns):
    c = Conversation(lang)
    c.greet()
    return c, [c.hear(t) for t in turns]


# ---------------------------------------------------------------- U7: the decision made visible
def test_why_shows_the_matching_facts_and_what_ruled_others_out():
    c, replies = talk("en", "My husband died", "they said the house already has a pension", "yes, my mother in law",
                      "no, she lives with my brother in law")
    result = next(r.result for r in replies if r.result)
    assert result["reason_id"] == "mapping_correction"
    why = result["why"]
    assert {m["fact"] for m in why["matched"]} == {"other_pensioner", "other_lives_with_you"}
    out = {r["id"]: r["fact"] for r in why["ruled_out"]}
    assert out["household_rule"] == "other_lives_with_you"      # lives elsewhere: not "household already has one"
    assert out["age_not_reached"] == "pension_type"             # widow: the old-age age rule cannot apply
    assert out["sadarem_certificate"] == "pension_type"
    assert "death_certificate" in {r["id"] for r in why["not_needed"]}  # never asked: mapping matched first


@pytest.mark.parametrize("facts", [
    {"pension_type": "old_age", "fingerprint_ok": "no", "problem": "stopped"},
    {"pension_type": "widow", "death_certificate": "no"},
    {"pension_type": "disability", "sadarem_ok": "no"},
    {"pension_type": "old_age", "age_ok": "no"},
])
def test_every_reason_is_either_chosen_ruled_out_or_not_needed(facts):
    action, reason = diagnose.decide(facts)
    assert action == "diagnose"
    why = diagnose.why(facts, reason)
    ids = {x["reason"]["id"] for x in why["ruled_out"]} | {r["id"] for r in why["not_needed"]} | {reason["id"]}
    also = {r["id"] for r in diagnose.also_check(facts, reason)}
    assert ids | also == {r["id"] for r in content.rules()["reasons"]}
    for x in why["ruled_out"]:  # the fact given really contradicts that rule
        expected = x["reason"]["when"][x["fact"]]
        assert facts[x["fact"]] not in (expected if isinstance(expected, list) else [expected])


def test_fallback_has_no_matched_rule():
    facts = {"pension_type": "old_age", "office_said": "none", "problem": "never_started", "other_pensioner": "no",
             "aadhaar_linked": "yes", "fingerprint_ok": "yes", "moved": "no", "age_ok": "yes", "eligibility_flag": "none"}
    action, reason = diagnose.decide(facts)
    assert reason["id"] == "ask_written_reason"
    assert diagnose.why(facts, reason)["matched"] == []


# ---------------------------------------------------------------- U3: silence
def test_first_silence_asks_again_simpler_then_pauses():
    c, _ = talk("en", "My husband died")
    asking = c.asking
    r1 = c.silence()
    assert r1.asking == asking and r1.command is None
    assert content.facts()[asking]["simple"]["en"] in [l["en"] for l in r1.lines]
    r2 = c.silence()
    assert r2.command == "pause" and r2.asking == asking
    assert "Tap the mic" in r2.lines[0]["en"]
    assert c.facts["pension_type"] == "widow"  # nothing lost


def test_speaking_resets_the_silence_count():
    c, _ = talk("en", "My husband died")
    c.silence()
    c.hear("they said nothing")
    assert c.silence().command is None  # a fresh silence: ask again, don't pause yet


@pytest.mark.parametrize("lang", ["te", "hi", "en"])
def test_silence_before_any_question_invites_her_in(lang):
    c = Conversation(lang)
    c.greet()
    r = c.silence()
    assert r.asking is None and r.lines[0]["text"] == content.lines()["silence_invite"][lang]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA_DIR", tmp_path)
    monkeypatch.setattr(storage, "_db", None)
    yield TestClient(main.app)
    storage._db = None


def test_silence_over_the_websocket(client):
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "start", "lang": "te", "turn": 0})
        ws.receive_json()
        ws.send_json({"type": "text", "turn": 1, "text": "నా భర్త చనిపోయారు"})
        asking = ws.receive_json()["asking"]
        ws.send_json({"type": "silence", "turn": 2})
        r = ws.receive_json()
        assert r["turn"] == 2 and r["asking"] == asking and r["command"] is None
        ws.send_json({"type": "silence", "turn": 3})
        assert ws.receive_json()["command"] == "pause"
