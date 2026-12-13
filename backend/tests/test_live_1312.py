"""13 Dec live test: badly heard "my pension stopped" and a cut-off "my name is..." (real transcripts)."""
import pytest

from app.conversation import Conversation


def first(text: str, lang: str):
    c = Conversation(lang)
    c.greet()
    return c, c.hear(text)


@pytest.mark.parametrize("lang,text", [
    ("te", "నా పెషను దాదాపు వారం కింద ఆగపోంది ఇందుక"),          # "pension" misheard, "stopped" misheard
    ("te", "లేదు లేదు నాకుటషన్ రావడం లేదు అతి సమస్య తీయడం లేదు ఏమి"),  # "pension" lost, "not coming" heard
    ("te", "అదే నేను చెప్తున్నా నా కొంచం ఒక నెల మందు నుంచి రావడం లేద స ఏడ నలా లేదు"),
    ("hi", "पेंसन तीन महीने से नहीं आ रही"),
    ("hi", "मेरा तो बंद हो गया जी"),
    ("en", "it is not coming for three months"),
])
def test_misheard_problem_goes_on_to_the_questions(lang, text):
    c, reply = first(text, lang)
    assert c.asking == "pension_type", reply.lines


@pytest.mark.parametrize("lang,text", [
    ("te", "బస్సు రావడం లేదు"),     # another topic: still ask for the pension problem
    ("en", "the bus is not coming"),
])
def test_other_topic_not_coming_is_not_a_pension_problem(lang, text):
    c, reply = first(text, lang)
    assert c.asking is None


@pytest.mark.parametrize("lang,text,want", [
    ("te", "నా పేరు", "పేరు సరిగ్గా వినపడలేదు"),
    ("hi", "मेरा नाम", "नाम ठीक से सुनाई नहीं"),
    ("en", "my name is", "didn't catch your name"),
])
def test_cut_off_name_is_asked_again(lang, text, want):
    c, reply = first(text, lang)
    assert want in reply.lines[0]["text"]
    assert c.name is None


def test_cut_off_name_keeps_the_question():
    c, _ = first("నా పింఛను రావడం లేదు", "te")
    assert c.asking == "pension_type"
    c.hear("నా పేరు")
    assert c.asking == "pension_type"


def test_full_name_still_greets():
    c, reply = first("నా పేరు లక్ష్మి", "te")
    assert c.name == "లక్ష్మి"
    assert "లక్ష్మి" in reply.lines[0]["text"]


@pytest.mark.parametrize("lang,text", [("te", "మే"), ("te", "జో"), ("te", "ఆ ద"), ("hi", "ते"), ("en", "uh k")])
def test_noise_scraps_are_ignored_silently(lang, text):
    c, reply = first(text, lang)
    assert reply.lines == [] and reply.command == "ignore"


@pytest.mark.parametrize("lang,text,asked", [
    ("te", "ఔను", "other_pensioner"), ("te", "లేదు", "other_pensioner"), ("hi", "जी", "other_pensioner"),
    ("hi", "ना", "other_pensioner"), ("en", "no", "other_pensioner"), ("en", "yes", "other_pensioner"),
])
def test_short_real_answers_are_kept(lang, text, asked):
    c = Conversation(lang)
    c.greet()
    c.facts = {"pension_type": "widow", "office_said": "mapping"}
    c.asking = asked
    reply = c.hear(text)
    assert reply.command != "ignore" and asked in c.facts


def test_hi_is_still_a_greeting():
    c, reply = first("hi", "en")
    assert reply.lines and reply.command != "ignore"


@pytest.mark.parametrize("lang,text", [
    ("en", "What do you actually do?"), ("en", "I'm asking about what is your work?"), ("en", "who are you"),
    ("en", "what can you do"), ("te", "నువ్వు ఏం చేస్తావు"), ("te", "మీ పని ఏంటి"), ("hi", "आप क्या करते हो"),
    ("hi", "आपका काम क्या है"),
])
def test_what_do_you_do_is_answered(lang, text):
    from app import content
    want = content.lines()["social"]["who"][lang]
    c, reply = first(text, lang)
    assert reply.lines[0]["text"] == want


def test_what_do_you_do_mid_question_answers_then_asks_again():
    from app import content
    c, _ = first("my pension is not coming", "en")
    reply = c.hear("What do you actually do?")
    assert reply.lines[0]["text"] == content.lines()["social"]["who"]["en"]
    assert c.asking == "pension_type"


def test_no_problem_misheard_is_not_asked_which_pension():
    # live: "నాకు పెన్షన్ సమస్య ఏమీ లేదు, ఏ విధంగా సాయం చేయగలవు" heard like this
    c, reply = first("నప్పు పెన్షన్ సమస్య ఏ లేదు ఏ విధంగా స్థాయి చేయగలదు", "te")
    assert c.asking is None and reply.lines


FRIEND_EN = [
    "Hey, what is your name?",
    "So before knowing that I need to know about yourself, what you actually do",
    "See I am not asking about the pension here, I am asking you yourself but suppose what you actually do, how do you help to the people?",
    "I am not asking about of that what is your work?",
    "I don't want to know about that, I just need to know about you, what you actually do, that's it.",
]


@pytest.mark.parametrize("text", FRIEND_EN)
def test_questions_about_the_app_get_answered_not_pension_questions(text):
    from app import content
    social = content.lines()["social"]
    c, reply = first(text, "en")
    assert reply.lines[0]["text"] in (social["who"]["en"], social["my_name"]["en"])
    assert c.facts == {}


@pytest.mark.parametrize("text", FRIEND_EN[1:])
def test_questions_about_the_app_mid_question_keep_the_question(text):
    from app import content
    c, _ = first("my pension is not coming", "en")
    reply = c.hear(text)
    assert reply.lines[0]["text"] == content.lines()["social"]["who"]["en"]
    assert c.asking == "pension_type" and "pension_type" not in c.facts
