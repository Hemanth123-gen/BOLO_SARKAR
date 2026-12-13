"""Letter details by voice: spoken numbers, names, skip / confirm answers, and the extra letter sentence."""
import pytest

from app import content, documents, form
from test_flows import _finished  # pytest puts this folder on the import path


@pytest.mark.parametrize("lang,text,expected", [
    ("te", "తొమ్మిది ఎనిమిది నాలుగు ఏడు", "9847"),
    ("te", "సున్నా ఒకటి రెండు మూడు", "0123"),
    ("te", "రెండుమూడు ఐదు ఆరు", "2356"),            # words run together
    ("te", "నా నంబర్ 98 నాలుగు 7", "9847"),          # digits and words mixed; ordinary words ignored
    ("te", "౯౮౪౭", "9847"),                           # Telugu digits
    ("hi", "नौ आठ चार सात", "9847"),
    ("hi", "शून्य एक दो तीन", "0123"),
    ("hi", "पांच छह सात आठ", "5678"),
    ("hi", "दोबारा बोलूँ? चार चार", "44"),            # "दोबारा" is a word, not "दो"
    ("hi", "९८४७", "9847"),                           # Devanagari digits
    ("hi", "नौ आठ सात छः पाच चार", "987654"),         # real mis-writings from our voice test
])
def test_spoken_digits(lang, text, expected):
    assert form.spoken_digits(text, lang) == expected


def test_aadhaar_keeps_only_last_four():
    out = form.read_field("aadhaar4", "ఒకటి రెండు మూడు నాలుగు ఐదు ఆరు ఏడు ఎనిమిది తొమ్మిది సున్నా ఒకటి రెండు", "te")
    assert out == {"value": "9012", "ok": True, "skip": False}


@pytest.mark.parametrize("text,ok", [("9 8 4 7 1 2 3 4 5 6", True), ("నైన్ ఎయిట్ ఫోర్", False)])
def test_phone_needs_ten_digits(text, ok):
    assert form.read_field("phone", text, "te")["ok"] is ok


@pytest.mark.parametrize("lang,field,text,expected", [
    ("te", "name", "నా పేరు లక్ష్మి అండి", "లక్ష్మి"),
    ("te", "village", "మా ఊరు పెద్దాపురం", "పెద్దాపురం"),
    ("hi", "name", "मेरा नाम सुनीता देवी है", "सुनीता देवी"),
    ("hi", "village", "मेरा गांव रामपुर", "रामपुर"),
    ("te", "village", "ూరు పెద్దపురం", "పెద్దపురం"),          # real: first letter cut off by the recogniser
])
def test_name_and_village_drop_filler_words(lang, field, text, expected):
    assert form.read_field(field, text, lang)["value"] == expected


@pytest.mark.parametrize("lang,text", [("te", "వద్దు"), ("hi", "छोड़ो"), ("hi", "रहने दो")])
def test_skip(lang, text):
    assert form.read_field("phone", text, lang)["skip"] is True


@pytest.mark.parametrize("lang,text,expected", [
    ("te", "అవును", "yes"), ("te", "లేదు తప్పు", "no"), ("hi", "हाँ सही है", "yes"), ("hi", "नहीं", "no"), ("te", "", None),
    ("hi", "हर", "yes"), ("te", "ఏదు", "no"),
])
def test_confirm_answer(lang, text, expected):
    assert form.confirm_answer(text, lang) == expected


def test_digits_are_read_back_one_by_one():
    line = form.confirm_line("aadhaar4", "9847", "te")
    assert "తొమ్మిది ఎనిమిది నాలుగు ఏడు" in line["text"] and "9847" in line["en"]


@pytest.mark.parametrize("lang", ["te", "hi"])
def test_letter_gets_details_from_facts_without_placeholders(lang):
    convo = _finished(lang)
    details = convo.result["letter"]["details"]
    expected = content.rules()["letter_details"]["pension_type"]["widow"]
    assert expected[lang] in details["text"] and expected["en"] in details["en"]
    assert "{" not in details["text"] and "{" not in details["en"]


def test_unknown_facts_are_left_out_of_letter():
    assert documents.letter_details({"pension_type": "unknown"}, "te") == {"text": "", "en": ""}


def test_form_questions_exist_for_every_field():
    for lang in ("te", "hi"):
        questions = form.prompts(lang)
        assert set(questions) == set(form.FIELDS) and all(q["text"] and q["en"] for q in questions.values())


def test_form_endpoints():
    """The letter page's two calls: the spoken questions, and one heard answer (silence -> nothing filled)."""
    import base64
    pytest.importorskip("httpx")  # FastAPI's test client needs it: pip install pytest httpx
    from fastapi.testclient import TestClient
    from app import main, speech_to_text

    speech_to_text._models.setdefault("te", type("Silent", (), {"recognize": lambda *a, **k: ""})())
    client = TestClient(main.app)  # no `with`: models are not loaded, so this stays fast
    lines = client.get("/api/form/te").json()
    assert set(lines["questions"]) == set(form.FIELDS) and lines["fill_intro"]["audio"].startswith("/audio/")
    pcm = base64.b64encode(b"\x00\x00" * 16000).decode()
    heard = client.post("/api/form/hear", json={"lang": "te", "field": "phone", "pcm": pcm}).json()
    assert heard["value"] == "" and heard["confirm"] is None
    assert client.post("/api/form/hear", json={"lang": "xx", "field": "phone", "pcm": pcm}).status_code == 400


def test_every_fixed_form_line_is_pregenerated():
    for lang in ("te", "hi"):
        lines = documents.all_spoken_lines(lang)
        assert all(text in lines for text in form.fixed_lines(lang))


# ---- 13 Dec: "my village is Nellore" went into the box as the whole sentence in other wordings ----------------
@pytest.mark.parametrize("lang,field,text,expected", [
    ("en", "village", "my village is nellore", "Nellore"),
    ("en", "village", "My village name is Nellore.", "Nellore"),
    ("en", "village", "I am from Nellore village.", "Nellore"),
    ("en", "village", "We live in Nellore.", "Nellore"),
    ("en", "village", "It's Nellore", "Nellore"),
    ("en", "village", "Village name Nellore", "Nellore"),
    ("en", "village", "Okay, my village is Nellore, sir.", "Nellore"),
    ("en", "village", "umm my village is nellore", "Nellore"),
    ("en", "village", "Nellore district", "Nellore"),
    ("en", "village", "My village is Nellore, Andhra Pradesh.", "Nellore Andhra Pradesh"),
    ("te", "village", "మా ఊరు పేరు నెల్లూరు", "నెల్లూరు"),
    ("te", "village", "నేను నెల్లూరులో ఉంటాను", "నెల్లూరు"),
    ("te", "village", "మాది నెల్లూరు", "నెల్లూరు"),
    ("te", "village", "మా గ్రామం పేరు నెల్లూరు", "నెల్లూరు"),
    ("te", "village", "మై విలేజ్ ఈజ్ నెల్లూరు", "నెల్లూరు"),       # English said in Telugu mode
    ("hi", "village", "मेरे गांव का नाम नेल्लोर है", "नेल्लोर"),
    ("hi", "village", "मैं नेल्लोर से हूँ", "नेल्लोर"),
    ("hi", "village", "हम नेल्लोर में रहते हैं", "नेल्लोर"),
    ("hi", "village", "माई विलेज इज नेल्लोर", "नेल्लोर"),
    ("hi", "village", "मेरे गाव का नाम मेलोर है", "मेलोर"),          # real: गाव without the nasal mark
    ("te", "village", "కావలిి", "కావలి"),                            # real: vowel sign written twice
    ("te", "name", "పేరు లక్ష్మిీ", "లక్ష్మి"),                       # real: two different vowel signs
    ("en", "name", "I am Lakshmi.", "Lakshmi"),
    ("en", "name", "This is Lakshmi speaking", "Lakshmi"),
    ("en", "name", "my name is rani okay", "Rani"),
    ("en", "name", "My name is K Lakshmi", "K Lakshmi"),            # an initial is not a hum
    ("te", "name", "నేను లక్ష్మి", "లక్ష్మి"),
    ("te", "name", "మై నేమ్ ఈజ్ లక్ష్మి", "లక్ష్మి"),
    ("hi", "name", "मैं लक्ष्मी हूँ", "लक्ष्मी"),
    ("en", "name", "Hmm.", ""),
    ("te", "name", "హ్మ్", ""),
])
def test_value_without_the_words_around_it(lang, field, text, expected):
    assert form.read_field(field, text, lang)["value"] == expected


@pytest.mark.parametrize("lang,text", [("en", "I don't know"), ("te", "తెలియదు"), ("hi", "पता नहीं"), ("te", "గుర్తు లేదు")])
def test_dont_know_skips_the_field(lang, text):
    assert form.read_field("village", text, lang)["skip"] is True


@pytest.mark.parametrize("lang,field,text,expected", [
    ("en", "village", "No, it is Kavali", "Kavali"),
    ("en", "village", "Kavali", "Kavali"),
    ("en", "village", "Kavali, not Nellore", "Kavali"),
    ("en", "village", "It is Kavali", "Kavali"),
    ("en", "name", "No, my name is Sita", "Sita"),
    ("te", "village", "కాదు, కావలి", "కావలి"),
    ("hi", "village", "नहीं, कावली", "कावली"),
    ("hi", "village", "न ही कागदी", "कागदी"),                       # real: "नहीं" heard as "न ही"
    ("hi", "village", "नहीं ही कावली", "कावली"),                     # real
    ("en", "phone", "no, nine eight four eight zero one two three four five", "9848012345"),
    # Not a new value:
    ("en", "village", "No, that's wrong", ""), ("en", "village", "what?", ""), ("en", "village", "Yes", ""),
    ("en", "village", "Yes, go ahead", ""), ("en", "village", "hmm", ""), ("en", "village", "say again", ""),
    ("te", "village", "కాదు తప్పు", ""), ("te", "village", "అవును సరైనది", ""),
    ("hi", "village", "नहीं गलत है", ""), ("hi", "phone", "हाँ एक दम सही", ""),
])
def test_correction_in_the_yes_no_answer(lang, field, text, expected):
    assert form.correction(field, text, lang)["value"] == expected


@pytest.mark.parametrize("text,value,ok", [
    ("plus nine one nine eight four eight zero one two three four five", "9848012345", True),   # +91
    ("zero nine eight four eight zero one two three four five", "9848012345", True),            # 0 in front
    ("five eight four eight zero one two three four five", "5848012345", False),                # not a mobile
    ("nine eight four eight zero", "98480", False),                                              # too short
])
def test_phone_number_checks(text, value, ok):
    out = form.read_field("phone", text, "en")
    assert (out["value"], out["ok"]) == (value, ok)


def test_confirm_line_for_a_box_already_filled():
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    from app import main
    client = TestClient(main.app)
    line = client.post("/api/form/confirm", json={"lang": "en", "field": "name", "value": "Lakshmi"}).json()
    assert "Lakshmi" in line["en"] and line["audio"].startswith("/audio/")
    assert client.post("/api/form/confirm", json={"lang": "en", "field": "name", "value": " "}).status_code == 400
    assert client.post("/api/form/confirm", json={"lang": "en", "field": "x", "value": "a"}).status_code == 400


@pytest.mark.parametrize("lang,field,text,echo", [
    ("en", "village", "Your village: Nellore. Is this right? Say yes or no.", True),   # the read-back, heard back
    ("en", "village", "Is this right? Say yes or no", True),
    ("te", "village", "ఇది సరైనదేనా? అవును లేదా లేదు అని చెప్పండి", True),
    ("hi", "village", "क्या यह सही है? हाँ या नहीं बोलिए", True),
    ("en", "village", "My village is Nellore", False),                                  # her real answers
    ("en", "village", "My village name is Nellore.", False),          # real: was taken for an echo in the page test
    ("en", "village", "Say the name of your village or ward.", True), # the question itself, heard back
    ("en", "name", "Please say your name.", True),
    ("en", "village", "No, it is Kavali", False), ("en", "village", "Yes", False),
    ("te", "village", "మా ఊరు నెల్లూరు", False), ("hi", "name", "मेरा नाम सुनीता है", False),
])
def test_the_apps_own_voice_is_not_her_answer(lang, field, text, echo):
    assert form.is_echo(text, field, lang) is echo


def test_letter_never_says_ready_with_empty_boxes_line_exists():
    for lang in ("te", "hi", "en"):
        l = content.lines()
        assert l["fill_missing"][lang] and l["fill_again"][lang]
        assert l["fill_missing"][lang] in form.fixed_lines(lang)
