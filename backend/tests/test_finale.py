"""Finale upgrades: number reader, semantic layer, honest "most likely" answers, "also check" reasons."""
import pytest

from app import numbers, semantic, understand
from app.conversation import Conversation
from test_flows import HI_DEFAULT, TE_DEFAULT, run

needs_model = pytest.mark.skipif(not semantic.available(), reason="semantic model files not present")


@pytest.mark.parametrize("text,lang,asked,expected", [
    ("నా వయసు అరవై రెండు", "te", None, "yes"),
    ("నాకు యాభై ఎనిమిది ఏళ్ళు", "te", None, "no"),
    ("मेरी उम्र बासठ साल है", "hi", None, "yes"),
    ("अट्ठावन साल", "hi", None, "no"),
    ("i am 72 years old", "en", None, "yes"),
    ("sixty two", "en", "age_ok", "yes"),
    ("fifty five", "en", "age_ok", "no"),
])
def test_ages_in_any_form(text, lang, asked, expected):
    assert understand.extract(text, lang, asked).get("age_ok") == expected


@pytest.mark.parametrize("text", [
    "రెండు సంవత్సరాలుగా పెన్షన్ రావడం లేదు",   # a duration, not an age
    "సదరంలో నలభై శాతం ఉంది",                    # a percentage
    "मुझे पचास रुपये चाहिए",                     # money
])
def test_numbers_that_are_not_ages(text):
    assert numbers.age_facts(understand.normalize(text), "te", None, {}) == {}


def test_words_beat_numbers():
    assert understand.extract("No, I am not sixty yet.", "en", "age_ok")["age_ok"] == "no"


@needs_model
def test_long_natural_sentence_fills_several_facts():
    """The aunt's case told in one breath, in her own words: fewer questions than keywords alone needed."""
    found = understand.extract(
        "మా ఆయన పోయి రెండేళ్ళు అయింది ఆఫీసులో మీ ఇంట్లో ఆల్రెడీ ఒక పెన్షన్ ఉంది అన్నారు "
        "ఆ పెన్షన్ మా అత్తగారిది ఆమె వేరే కొడుకు దగ్గర ఉంటుంది", "te")
    assert found["pension_type"] == "widow"
    assert found["office_said"] == "mapping"
    assert found["other_pensioner"] == "yes"
    assert found["other_lives_with_you"] == "no"


@needs_model
def test_mixed_hindi_english():
    found = understand.extract("पेंशन स्टॉप हो गई है मैपिंग प्रॉब्लम बोले", "hi")
    assert found.get("problem") == "stopped" and found.get("office_said") == "mapping"


@needs_model
def test_small_talk_sets_no_fact():
    for text, lang in [("ఇవాళ వర్షం పడుతోంది", "te"), ("आज बहुत गर्मी है", "hi"), ("i like tea", "en")]:
        assert understand.extract(text, lang) == {}


@needs_model
def test_not_is_never_read_as_yes():
    assert understand.extract("my fingerprint is not getting captured", "en").get("fingerprint_ok") != "yes"


def test_dont_know_gives_most_likely_answer():
    reason, _, convo = run("te", "నా భర్త చనిపోయారు", {**TE_DEFAULT, "aadhaar_linked": "తెలియదు"})
    assert reason == "aadhaar_seeding"
    assert convo.result["likely"] is True


def test_sure_answer_is_not_marked_likely():
    reason, _, convo = run("te", "నా భర్త చనిపోయారు", {**TE_DEFAULT, "aadhaar_linked": "లేదు లింక్ కాలేదు"})
    assert reason == "aadhaar_seeding" and convo.result["likely"] is False


def test_second_reason_is_listed_to_check():
    convo = Conversation("hi")
    convo.facts = {**{"pension_type": "widow", "office_said": "none"}, "death_certificate": "no", "aadhaar_linked": "no"}
    reply = convo.next_step()
    assert reply.result["reason_id"] == "death_certificate"
    assert [a["number"] for a in reply.result["also"]] == [3]


def test_hindi_flow_still_works_with_all_upgrades():
    reason, steps, _ = run("hi", "मेरे पति गुज़र गए", {**HI_DEFAULT, "death_certificate": "नहीं है"})
    assert reason == "death_certificate" and steps <= 10
