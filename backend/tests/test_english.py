"""English as a third language: the same 8 reasons by keyword rules, whole-word matching, and the letter helper."""
import pytest

from app import form, understand
from app.conversation import Conversation
from test_flows import run

EN_DEFAULT = {
    "pension_type": "widow pension", "office_said": "they said nothing", "problem": "I never got it",
    "other_pensioner": "no", "other_lives_with_you": "no", "death_certificate": "yes I have it",
    "aadhaar_linked": "yes", "fingerprint_ok": "yes", "moved": "no", "sadarem_ok": "yes", "age_ok": "yes", "eligibility_flag": "no",
}


def test_aunt_case_english_in_one_breath():
    reason, steps, _ = run("en",
        "My husband passed away. I am not getting my pension. They said our house already has a pension, house mapping. "
        "My mother in law gets a pension but she lives with my brother in law.", EN_DEFAULT)
    assert reason == "mapping_correction" and steps <= 2


def test_aunt_case_english_step_by_step():
    answers = {**EN_DEFAULT, "other_pensioner": "Yes, my mother-in-law gets a pension.",
               "other_lives_with_you": "No, she lives with my brother-in-law."}
    reason, _, _ = run("en", "My husband died and I don't get the pension.", answers)
    assert reason == "mapping_correction"


@pytest.mark.parametrize("opening,overrides,expected", [
    ("My husband died", {"death_certificate": "No, I don't have the certificate."}, "death_certificate"),
    ("My husband died", {"aadhaar_linked": "No, it is not linked."}, "aadhaar_seeding"),
    ("I need the old age pension", {"pension_type": "old age", "age_ok": "No, I am not sixty yet."}, "age_not_reached"),
    ("Old age pension. They said my fingerprint is not working", {"fingerprint_ok": "No, it does not work."}, "ekyc_failure"),
    ("I am disabled", {"sadarem_ok": "No, I don't have SADAREM."}, "sadarem_certificate"),
    ("My husband died", {"moved": "Yes, I moved to another village."}, "transfer_after_move"),
    ("My husband died", {}, "ask_written_reason"),
])
def test_each_reason_in_english(opening, overrides, expected):
    reason, steps, _ = run("en", opening, {**EN_DEFAULT, **overrides})
    assert reason == expected and steps <= 10


@pytest.mark.parametrize("text,phrase,found", [
    ("i know", "no", False), ("i do not know", "not", True), ("nothing", "no", False), ("no she does not", "no", True),
])
def test_english_matches_whole_words_only(text, phrase, found):
    assert (understand.phrase_score(text, phrase) > 0) is found


def test_english_commands_and_humming():
    convo = Conversation("en")
    convo.hear("My husband died")
    assert convo.hear("Hmm.").command == "ignore"
    assert convo.hear("Say that again").command == "repeat"
    asked = convo.asking
    thanks = convo.hear("Thank you.")  # before the answer: "you're welcome", same question, still listening
    assert thanks.command != "end" and thanks.asking == asked
    assert convo.hear("Okay goodbye.").command == "end"


@pytest.mark.parametrize("text,expected", [
    ("nine eight four seven", "9847"), ("98480 12345", "9848012345"), ("double five oh one", "5501"),
    ("My number is 9-8-4-7.", "9847"), ("I know four", "4"),
])
def test_english_digits(text, expected):
    assert form.spoken_digits(text, "en") == expected


@pytest.mark.parametrize("field,text,expected", [
    ("name", "My name is Lakshmi Devi.", "Lakshmi Devi"), ("village", "I am from Rampur.", "Rampur"),
    ("name", "I'm Sunita.", "Sunita"),
])
def test_english_name_and_village(field, text, expected):
    assert form.read_field(field, text, "en")["value"] == expected


@pytest.mark.parametrize("text,expected", [("Yes.", "yes"), ("Yeah, that's right", "yes"), ("No, it's wrong.", "no")])
def test_english_confirm(text, expected):
    assert form.confirm_answer(text, "en") == expected


@pytest.mark.parametrize("raw", ["[BLANK_AUDIO]", "[MUSIC]", "(humming)", " *coughs* "])
def test_whisper_noise_tags_are_ignored(raw):
    from app.speech_to_text import clean
    convo = Conversation("en")
    convo.hear("My husband died")
    assert clean(raw) == "" and convo.hear(clean(raw)).command == "ignore"
