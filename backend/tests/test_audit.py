"""Mistakes found in the 13 Dec self-audit (docs/AUDIT.md), each reproduced before the fix. They must stay fixed."""
import pytest

from app import semantic, understand
from app.conversation import Conversation

needs_model = pytest.mark.skipif(not semantic.available(), reason="semantic model files not present")


def talk(lang, *turns):
    c = Conversation(lang)
    c.greet()
    return c, [c.hear(t) for t in turns]


def en(reply):
    return " ".join(l["en"] for l in reply.lines)


# ---- 1.1 / 1.2: "I am NOT a widow" is not a widow ----
@pytest.mark.parametrize("lang, said, ptype", [
    ("en", "I am not a widow", "widow"),
    ("en", "I don't have any disability, I am 67 and my pension stopped", "disability"),
    ("te", "నేను వితంతువును కాదు", "widow"),
    ("hi", "मैं विधवा नहीं हूँ", "widow"),
])
def test_denied_pension_type_is_not_taken(lang, said, ptype):
    c, (r,) = talk(lang, said)
    assert c.facts.get("pension_type") != ptype, (said, c.facts)
    assert "husband has passed away" not in en(r)


@pytest.mark.parametrize("lang, said", [
    ("en", "I am a widow and I did not get the widow pension"),
    ("en", "no widow pension for two years"),
    ("hi", "मुझे विधवा पेंशन नहीं मिली"),
    ("te", "నాకు వితంతు పెన్షన్ రాలేదు"),
])
def test_missing_widow_pension_is_still_a_widow_case(lang, said):
    assert understand.extract(said, lang).get("pension_type") == "widow", said


# ---- 1.3 / 1.4: a relative's pension is not hers ----
@pytest.mark.parametrize("lang, said", [
    ("en", "my mother in law gets the widow pension and she lives with us"),
    ("te", "మా అత్తగారికి వితంతు పెన్షన్ వస్తుంది, ఆవిడ మాతోనే ఉంటారు"),
])
def test_relatives_pension_type_is_not_hers(lang, said):
    c, (r,) = talk(lang, said)
    assert "pension_type" not in c.facts and r.result is None  # ask her type, don't answer yet
    assert c.facts.get("other_pensioner") == "yes"


def test_her_own_type_is_read_next_to_a_relatives():
    c, _ = talk("en", "my mother gets old age pension, I am a widow and I get nothing")
    assert c.facts.get("pension_type") == "widow" and c.facts.get("other_pensioner") == "yes"


# ---- 1.5: an age alone is not the old-age pension ----
@needs_model
@pytest.mark.parametrize("lang, said", [("te", "నా వయసు యాభై ఎనిమిది"), ("hi", "मेरी उम्र बासठ साल है"), ("en", "I am 58 years old")])
def test_age_alone_does_not_choose_the_pension(lang, said):
    c, (r,) = talk(lang, said)
    assert "pension_type" not in c.facts and r.result is None, c.facts


# ---- 1.6 - 1.8: yes-phrases inside a "no" sentence ----
@pytest.mark.parametrize("lang, said", [("en", "my fingerprint is working fine but pension stopped"),
                                        ("te", "వేలిముద్ర పడుతోంది, అయినా పెన్షన్ రాలేదు")])
def test_working_fingerprint_is_not_an_ekyc_problem(lang, said):
    c, _ = talk(lang, said)
    assert c.facts.get("office_said") != "ekyc" and c.facts.get("fingerprint_ok") == "yes", c.facts


def test_no_one_else_gets_a_pension_is_a_no():
    c, _ = talk("en", "no one else in my house gets a pension, my pension stopped")
    assert c.facts.get("other_pensioner") == "no"


def test_hindi_no_one_else_is_not_office_said_nothing():
    c, _ = talk("hi", "घर में किसी और को पेंशन नहीं मिलती, मेरी पेंशन रुक गई")
    assert "office_said" not in c.facts and c.facts.get("other_pensioner") == "no"


def test_office_said_nothing_still_works():
    assert understand.extract("the office did not say anything, my pension stopped", "en").get("office_said") == "none"
    assert understand.extract("उन्होंने कुछ नहीं बताया", "hi").get("office_said") == "none"


# ---- 1.9: other topics don't get pension answers ----
@pytest.mark.parametrize("lang, said", [
    ("en", "when will I get my salary"), ("en", "how much money do I have in the bank"),
    ("en", "how much is my electricity bill"), ("te", "బస్సు ఎప్పుడు వస్తుంది"), ("te", "నా జీతం ఎప్పుడు వస్తుంది"),
    ("hi", "मेरी तनख्वाह कब आएगी"), ("hi", "बिजली का बिल कितना है"),
])
def test_other_topic_gets_no_pension_answer_and_no_facts(lang, said):
    c, (r,) = talk(lang, said)
    assert c.facts == {}, c.facts
    assert "1st of every month" not in en(r) and "4,000" not in en(r), en(r)


@pytest.mark.parametrize("lang, said", [("en", "when will the pension come"), ("en", "how much pension will I get"),
                                        ("te", "పెన్షన్ ఎప్పుడు వస్తుంది"), ("hi", "पेंशन कब आएगी")])
def test_pension_questions_still_get_answers(lang, said):
    _, (r,) = talk(lang, said)
    assert "1st of every month" in en(r) or "4,000" in en(r), en(r)


# ---- 1.10: a question is not told back as her story ----
def test_question_about_widow_amount_gets_no_condolence():
    _, (r,) = talk("en", "how much is the widow pension?")
    assert "4,000" in en(r)
    assert "husband has passed away" not in en(r) and "really hard" not in en(r)


# ---- 2.2 / 2.3: corrections ----
def test_age_correction_replaces_the_old_age():
    c, (_, r) = talk("en", "I am 65 years old, my old age pension stopped", "sorry, I am 55")
    assert c.facts["age_ok"] == "no" and "corrected" in en(r)


def test_husband_alive_takes_back_widow_and_keeps_the_rest():
    c, (_, r) = talk("en", "My husband died two years ago and I never got the widow pension.",
                     "no wait, my husband is alive, I am 70")
    assert "pension_type" not in c.facts and r.asking == "pension_type"
    assert c.facts.get("age_ok") == "yes" and c.facts.get("problem") == "never_started"


def test_plain_new_fact_is_not_a_correction():
    c, (_, r) = talk("en", "I am 65 years old, my old age pension stopped", "the office said nothing")
    assert "corrected" not in en(r) and c.facts["age_ok"] == "yes"


# ---- 2.4: words that are not names ----
def test_spelled_is_not_a_name():
    _, (r,) = talk("en", "my name is spelled wrong in the pension list")
    assert "Hello" not in en(r)
    assert understand.find_name("my name is Lakshmi", "en") == "Lakshmi"
