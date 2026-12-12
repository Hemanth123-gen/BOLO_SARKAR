"""End-to-end conversation tests (text in, diagnosis out) for all 8 reasons, in Telugu and Hindi.

Run: docker compose run --rm bolo-sarkar python -m pytest -q tests
"""
import pytest

from app import content, understand
from app.conversation import Conversation


def run(lang: str, opening: str, answers: dict[str, str]) -> tuple[str, int, Conversation]:
    convo = Conversation(lang)
    convo.greet()
    reply = convo.hear(opening)
    steps = 0
    while reply.result is None and steps < 15:
        assert reply.asking, f"no question and no result after: {reply.lines}"
        reply = convo.hear(answers[reply.asking])
        steps += 1
    assert reply.result, "never reached a diagnosis"
    return reply.result["reason_id"], steps, convo


TE_DEFAULT = {
    "pension_type": "వితంతు పెన్షన్", "office_said": "ఏమీ చెప్పలేదు", "problem": "ఎప్పుడూ రాలేదు",
    "other_pensioner": "లేదు", "other_lives_with_you": "లేదు", "death_certificate": "అవును ఉంది",
    "aadhaar_linked": "అవును", "fingerprint_ok": "అవును", "moved": "లేదు", "sadarem_ok": "అవును ఉంది", "age_ok": "అవును", "eligibility_flag": "లేదు",
}
HI_DEFAULT = {
    "pension_type": "विधवा पेंशन", "office_said": "कुछ नहीं बताया", "problem": "कभी नहीं मिली",
    "other_pensioner": "नहीं", "other_lives_with_you": "नहीं", "death_certificate": "हाँ है",
    "aadhaar_linked": "हाँ", "fingerprint_ok": "हाँ", "moved": "नहीं", "sadarem_ok": "हाँ है", "age_ok": "हाँ", "eligibility_flag": "नहीं",
}


def test_aunt_case_telugu_in_one_breath():
    """The real case: everything said in the first sentence, so no question is needed beyond where they live."""
    reason, steps, _ = run("te",
        "నా భర్త చనిపోయారు. నాకు పెన్షన్ రావడం లేదు. మా ఇంట్లో ఇప్పటికే ఒక పెన్షన్ ఉందని చెప్పారు. మా అత్తగారికి పెన్షన్ వస్తుంది కానీ ఆవిడ మా బావగారి దగ్గర ఉంటుంది.",
        TE_DEFAULT)
    assert reason == "mapping_correction"
    assert steps <= 1


def test_aunt_case_telugu_step_by_step():
    answers = {**TE_DEFAULT, "other_pensioner": "అవును, మా అత్తగారికి పెన్షన్ వస్తుంది", "other_lives_with_you": "లేదు, ఆవిడ మా బావగారి దగ్గర ఉంటుంది"}
    reason, steps, _ = run("te", "నా భర్త చనిపోయారు, పెన్షన్ రావడం లేదు", answers)
    assert reason == "mapping_correction"
    assert steps <= 4


def test_aunt_case_hindi():
    answers = {**HI_DEFAULT, "other_pensioner": "हाँ, मेरी सास को पेंशन मिलती है", "other_lives_with_you": "नहीं, वह देवर के साथ रहती हैं"}
    reason, _, _ = run("hi", "मेरे पति गुजर गए। पेंशन नहीं मिल रही। कहते हैं घर में पहले से पेंशन है।", answers)
    assert reason == "mapping_correction"


@pytest.mark.parametrize("lang,defaults,opening,overrides,expected", [
    ("te", TE_DEFAULT, "నా భర్త చనిపోయారు", {"death_certificate": "లేదు, సర్టిఫికేట్ లేదు"}, "death_certificate"),
    ("te", TE_DEFAULT, "నా భర్త చనిపోయారు", {"aadhaar_linked": "లేదు, లింక్ కాలేదు"}, "aadhaar_seeding"),
    ("te", TE_DEFAULT, "నాకు వృద్ధాప్య పెన్షన్ కావాలి", {"pension_type": "వృద్ధాప్య", "age_ok": "లేదు, ఇంకా అరవై రాలేదు"}, "age_not_reached"),
    ("te", TE_DEFAULT, "వృద్ధాప్య పెన్షన్. వేలిముద్ర పడటం లేదు అన్నారు", {"fingerprint_ok": "లేదు, పడటం లేదు"}, "ekyc_failure"),
    ("te", TE_DEFAULT, "వృద్ధాప్య పెన్షన్ ముందు వచ్చేది, ఇప్పుడు ఆగిపోయింది", {"office_said": "సర్వే చేసి ఆపేశారు", "problem": "ఆగిపోయింది"}, "stopped_after_verification"),
    ("te", TE_DEFAULT, "నా భర్త చనిపోయారు", {"moved": "అవును, వేరే ఊరికి వచ్చాను"}, "transfer_after_move"),
    ("te", TE_DEFAULT, "నాకు వికలాంగుల పెన్షన్ కావాలి", {"sadarem_ok": "లేదు, సదరం లేదు"}, "sadarem_certificate"),
    ("te", TE_DEFAULT, "నా భర్త చనిపోయారు", {}, "ask_written_reason"),
    ("hi", HI_DEFAULT, "मेरे पति नहीं रहे", {"death_certificate": "नहीं, सर्टिफिकेट नहीं"}, "death_certificate"),
    ("hi", HI_DEFAULT, "पति गुजर गए", {"aadhaar_linked": "नहीं, लिंक नहीं"}, "aadhaar_seeding"),
    ("hi", HI_DEFAULT, "वृद्धावस्था पेंशन चाहिए", {"pension_type": "वृद्धावस्था", "age_ok": "नहीं, साठ नहीं"}, "age_not_reached"),
    ("hi", HI_DEFAULT, "बुढ़ापा पेंशन, अंगूठा नहीं लगता", {"fingerprint_ok": "नहीं लगता"}, "ekyc_failure"),
    ("hi", HI_DEFAULT, "वृद्धावस्था पेंशन पहले मिलती थी अब रुक गई", {"office_said": "जांच के बाद रोक दी", "problem": "रुक गई"}, "stopped_after_verification"),
    ("hi", HI_DEFAULT, "पति नहीं रहे", {"moved": "हाँ, दूसरे गांव आ गए"}, "transfer_after_move"),
    ("hi", HI_DEFAULT, "विकलांग पेंशन चाहिए", {"sadarem_ok": "नहीं, सदरम नहीं"}, "sadarem_certificate"),
])
def test_each_reason(lang, defaults, opening, overrides, expected):
    reason, steps, _ = run(lang, opening, {**defaults, **overrides})
    assert reason == expected
    assert steps <= 10


def test_unclear_answer_is_asked_again_once_then_skipped():
    convo = Conversation("te")
    convo.hear("నా భర్త చనిపోయారు")
    asked = convo.asking
    first = convo.hear("అమ్మో")           # not an answer
    assert first.asking == asked          # asked again, in simpler words
    second = convo.hear("అమ్మో")
    assert second.asking != asked or second.result  # moved on, not asked a third time


def _finished(lang: str) -> Conversation:
    convo = Conversation(lang)
    answers = TE_DEFAULT if lang == "te" else HI_DEFAULT
    reply = convo.hear("నా భర్త చనిపోయారు" if lang == "te" else "मेरे पति नहीं रहे")
    while not reply.result:
        reply = convo.hear(answers[reply.asking])
    return convo


@pytest.mark.parametrize("lang,text", [
    ("te", "ధన్యవాదాలు"), ("te", "థాంక్యూ అమ్మా"), ("te", "సరే సరే"), ("hi", "धन्यवाद"), ("hi", "शुक्रिया जी"), ("hi", "ठीक है"),
])
def test_thanks_after_answer_ends_politely_not_restart(lang, text):
    convo = _finished(lang)
    reply = convo.hear(text)
    assert reply.command == "end"
    assert convo.result is not None  # the answer and letter stay


@pytest.mark.parametrize("lang,text", [
    ("te", "ధన్యవాదాలు"), ("te", "థాంక్యూ అమ్మా"), ("hi", "धन्यवाद"), ("hi", "शुक्रिया जी"),
])
def test_thanks_before_answer_keeps_going(lang, text):
    convo = Conversation(lang)
    convo.hear("నా భర్త చనిపోయారు" if lang == "te" else "मेरे पति नहीं रहे")
    asked = convo.asking
    reply = convo.hear(text)
    assert reply.command != "end" and reply.asking == asked  # "you're welcome", then the same question again
    assert reply.lines[0]["en"] == "You're welcome, that's what I'm here for."


def test_thanks_with_a_fact_keeps_the_fact():
    convo = Conversation("te")
    convo.hear("నా భర్త చనిపోయారు")
    before = len(convo.facts)
    reply = convo.hear("థాంక్యూ, మా అత్తగారికి పెన్షన్ వస్తుంది")
    assert reply.command != "end" and len(convo.facts) > before


@pytest.mark.parametrize("lang,first,switch,new_type", [
    ("en", "I want the widow pension", "no, it's old age pension", "old_age"),
    ("te", "నాకు వితంతు పెన్షన్ కావాలి", "కాదు, వృద్ధాప్య పెన్షన్", "old_age"),
    ("hi", "मुझे विधवा पेंशन चाहिए", "नहीं, विकलांग पेंशन", "disability"),
])
def test_pension_type_corrected_mid_conversation(lang, first, switch, new_type):
    convo = Conversation(lang)
    convo.hear(first)
    reply = convo.hear(switch)
    assert convo.facts["pension_type"] == new_type
    assert reply.lines[0]["en"] == content.lines()["corrected"]["en"]


def test_other_persons_pension_does_not_switch_type():
    convo = Conversation("te")
    convo.hear("నా భర్త చనిపోయారు")
    convo.hear("మా అత్తగారికి వృద్ధాప్య పెన్షన్ వస్తోంది")
    assert convo.facts["pension_type"] == "widow"


@pytest.mark.parametrize("text", ["my pension is not coming", "since then my pension is not coming"])
def test_pension_not_coming_is_not_a_bank_problem(text):
    assert understand.extract(text, "en").get("problem") != "not_credited"


def test_english_no_death_certificate_with_aadhaar():
    found = understand.extract("my husband died, I do not have the death certificate and my aadhaar is not linked "
                               "to the bank", "en")
    assert found.get("death_certificate") == "no" and found.get("aadhaar_linked") == "no"


OTHER_SCHEME = content.lines()["social"]["other_scheme"]["en"]


@pytest.mark.parametrize("lang,text", [
    ("te", "నాకు రేషన్ కార్డు కావాలి"), ("te", "అమ్మ ఒడి డబ్బులు రాలేదు"), ("hi", "किसान सम्मान निधि कब आएगी"),
    ("hi", "प्रधानमंत्री आवास योजना के बारे में बताओ"), ("en", "I need a ration card"), ("en", "can you get me a loan"),
])
def test_other_scheme_mid_conversation_redirects_to_pension(lang, text):
    convo = Conversation(lang)
    convo.hear("నా భర్త చనిపోయారు" if lang == "te" else "मेरे पति नहीं रहे" if lang == "hi" else "my husband died")
    asked, facts = convo.asking, dict(convo.facts)
    reply = convo.hear(text)
    assert reply.lines[0]["en"] == OTHER_SCHEME and reply.asking == asked  # says so, then the same question
    assert convo.facts == facts  # nothing about the other scheme is taken as a pension fact


def test_other_scheme_at_start_asks_for_the_pension_problem():
    reply = Conversation("en").hear("I need a ration card")
    assert reply.lines[0]["en"] == OTHER_SCHEME and len(reply.lines) == 2


def test_pension_sentence_naming_another_scheme_is_still_a_pension_problem():
    assert not understand.other_scheme("my pension stopped because of the rice card", "en")
    assert not understand.other_scheme("రేషన్ కార్డు వల్ల పెన్షన్ ఆగిపోయింది", "te")


MY_NAME = content.lines()["social"]["my_name"]["en"]


@pytest.mark.parametrize("lang,text", [
    ("te", "నేనా నీ పేరెంట్ చెప్పు మొదట"), ("te", "న పేరు నీ నేమ్ ఏంట"), ("te", "మీ పేరు ఏమిటి"), ("te", "ముందు నీ పేరు చెప్పు"),
    ("hi", "तुम्हारा नाम क्या है"), ("hi", "आपका नाम क्या है"), ("en", "what is your name"), ("en", "what's your name first"),
])
def test_what_is_your_name_is_answered(lang, text):  # heard exactly like this in a live test (incl. "పేరెంట్")
    convo = Conversation(lang)
    convo.greet()
    reply = convo.hear(text)
    assert reply.lines[0]["en"] == MY_NAME and not convo.facts


def test_what_is_your_name_mid_conversation_comes_back_to_the_question():
    convo = Conversation("te")
    convo.hear("నా భర్త చనిపోయారు")
    asked = convo.asking
    reply = convo.hear("నీ పేరేంటి")
    assert reply.lines[0]["en"] == MY_NAME and reply.asking == asked


@pytest.mark.parametrize("lang,text", [
    ("te", "నా పేరు సరోజ"), ("hi", "मेरा नाम सरोज है"), ("en", "my name is Saroja"),
    ("te", "ఆఫీసులో మీ పేరు మీద ఇప్పటికే పెన్షన్ ఉంది అన్నారు"), ("en", "they said a pension is already in your name"),
])
def test_her_own_name_or_in_your_name_is_not_asking_ours(lang, text):
    assert understand.small_talk(text, lang) != "my_name"


@pytest.mark.parametrize("lang,text,key", [
    ("te", "ఎలా ఉన్నారు", "how_are_you"), ("te", "బాగున్నావా", "how_are_you"), ("hi", "आप कैसे हो", "how_are_you"),
    ("en", "how are you", "how_are_you"), ("te", "భోజనం చేశారా", "ate"), ("hi", "खाना खाया", "ate"), ("en", "did you eat", "ate"),
    ("te", "నువ్వు ఎక్కడి నుంచి మాట్లాడుతున్నావు", "about_me"), ("te", "నీ వయసు ఎంత", "about_me"), ("te", "నువ్వు మనిషివా", "about_me"),
    ("hi", "तुम्हारी उम्र क्या है", "about_me"), ("hi", "क्या तुम इंसान हो", "about_me"), ("en", "how old are you", "about_me"),
    ("en", "are you a man or a woman", "about_me"), ("en", "where are you from", "about_me"),
    ("te", "నీకు తెలుగు వచ్చా", "language"), ("en", "do you speak telugu", "language"),
])
def test_everyday_questions_get_an_answer_and_the_same_question(lang, text, key):
    convo = Conversation(lang)
    convo.hear("నా భర్త చనిపోయారు" if lang == "te" else "मेरे पति नहीं रहे" if lang == "hi" else "my husband died")
    asked = convo.asking
    reply = convo.hear(text)
    assert reply.lines[0]["en"] == content.lines()["social"][key]["en"] and reply.asking == asked


@pytest.mark.parametrize("lang,text", [("en", "can you speak slowly"), ("en", "speak louder please"),
                                       ("te", "నెమ్మదిగా చెప్పండి"), ("hi", "धीरे बोलिए")])
def test_slower_or_louder_repeats(lang, text):
    convo = Conversation(lang)
    convo.hear("నా భర్త చనిపోయారు" if lang == "te" else "मेरे पति नहीं रहे" if lang == "hi" else "my husband died")
    assert convo.hear(text).command == "repeat"


def test_my_own_age_is_not_small_talk():
    convo = Conversation("te")
    convo.hear("నాకు వృద్ధాప్య పెన్షన్ కావాలి, నా వయసు యాభై ఐదు")
    assert convo.result and convo.result["reason_id"] == "age_not_reached"


def test_repeat_before_anything_repeats_greeting():
    reply = Conversation("en").hear("repeat")
    assert reply.command == "repeat" and reply.lines


def test_new_problem_after_answer_starts_new_case():
    convo = _finished("te")
    reply = convo.hear("ఇప్పుడు నాకు వికలాంగుల పెన్షన్ గురించి అడగాలి")
    assert reply.command != "end" and convo.facts.get("pension_type") == "disability"


@pytest.mark.parametrize("lang,text", [
    ("te", "నేను చూసుకుంటాలే నువ్వు ఇంకేం మాట్లాడకు నేను వెనక్కి వెళ్తున్నా"),
    ("te", "సరే ఇక చాలు"),
    ("hi", "बस करो मैं देख लूँगी"),
    ("hi", "मैं वापस जा रही हूँ"),
])
def test_stop_phrases_mid_conversation(lang, text):
    convo = Conversation(lang)
    convo.hear("నా భర్త చనిపోయారు" if lang == "te" else "मेरे पति नहीं रहे")
    reply = convo.hear(text)
    assert reply.command == "end" and reply.result is None


def test_normal_answers_are_not_mistaken_for_goodbye():
    for lang, text in [("te", "అవును, మా అత్తగారికి పెన్షన్ వస్తుంది"), ("te", "లేదు, వేరే ఊరికి వెళ్ళలేదు"),
                       ("hi", "मैं सचिवालय गई थी"), ("hi", "हाँ, सास को पेंशन मिलती है")]:
        assert Conversation(lang).hear(text).command != "end"


@pytest.mark.parametrize("lang,text", [
    ("te", ""), ("te", "హ్మ్"), ("te", "ఓ"), ("te", "హ్మ్మ్ ఆ"), ("te", "ఉమ్"),
    ("hi", ""), ("hi", "हम्म"), ("hi", "ओ"), ("hi", "हा"), ("hi", "उम्म अं"),
])
def test_humming_is_ignored_and_not_counted(lang, text):
    convo = Conversation(lang)
    convo.hear("నా భర్త చనిపోయారు" if lang == "te" else "मेरे पति नहीं रहे")
    asked, facts = convo.asking, dict(convo.facts)
    reply = convo.hear(text)
    assert reply.command == "ignore" and reply.lines == []
    assert convo.asking == asked and convo.facts == facts and asked not in convo.reprompted


@pytest.mark.parametrize("lang,text,expected", [
    ("hi", "नहीं वह मेरे देबर के साथ रहती है", "no"),     # real mis-hearing from our voice test
    ("hi", "हाँ, मेरे साथ रहती हैं", "yes"),
    ("te", "లేదు, ఆవిడ మా దగ్గర ఉండదు, మరిది దగ్గర ఉంటుంది", "no"),
    ("te", "అవును, మాతోనే ఉంటుంది", "yes"),
])
def test_yes_no_decided_by_first_word(lang, text, expected):
    convo = Conversation(lang)
    convo.facts = {"pension_type": "widow", "office_said": "mapping", "other_pensioner": "yes"}
    convo.next_step()
    assert convo.asking == "other_lives_with_you"
    convo.hear(text)
    assert convo.facts["other_lives_with_you"] == expected


@pytest.mark.parametrize("lang,text", [("te", "హా"), ("te", "అవును"), ("hi", "हाँ"), ("hi", "हां")])
def test_short_yes_is_not_filler(lang, text):
    convo = Conversation(lang)
    convo.hear("నా భర్త చనిపోయారు" if lang == "te" else "मेरे पति नहीं रहे")
    convo.hear("ఏమీ చెప్పలేదు" if lang == "te" else "कुछ नहीं बताया")  # now a yes/no question is asked
    assert convo.hear(text).command != "ignore"


def test_voice_commands():
    convo = Conversation("te")
    convo.greet()
    convo.hear("నా భర్త చనిపోయారు")
    again = convo.hear("మళ్ళీ చెప్పండి")
    assert again.command == "repeat" and again.lines == convo.last_lines
    assert convo.hear("ఆపండి").command == "stop"
    assert convo.hear("మొదటి నుంచి").command == "restart" and convo.facts == {}


# ---- Reason 9 (eligibility check) and the two bugs seen in the 01:08 live test -----------------------------------

@pytest.mark.parametrize("lang,text,flag", [
    ("te", "నా వృద్ధాప్య పెన్షన్ ఆగిపోయింది, కరెంట్ బిల్లు మూడు వందల యూనిట్లు దాటిందని చెప్పారు", "electricity"),
    ("te", "నాకు వృద్ధాప్య పెన్షన్ రావడం లేదు, మా అబ్బాయికి ప్రభుత్వ ఉద్యోగం ఉంది", "govt_job"),
    ("en", "I am a widow, they rejected my pension saying I have too much land, but we sold it", "land"),
    ("en", "my old age pension stopped because they say we have a four wheeler", "vehicle"),
])
def test_eligibility_check_reason_at_once(lang, text, flag):
    convo = Conversation(lang)
    convo.hear(text)
    assert convo.result["reason_id"] == "eligibility_check" and convo.facts["eligibility_flag"] == flag
    flag_line = content.rules()["letter_details"]["eligibility_flag"][flag]["en"]
    assert flag_line in convo.result["letter"]["details"]["en"]  # the letter names the exact record that is wrong


def test_office_said_not_eligible_asks_the_eligibility_question_first():
    convo = Conversation("hi")
    reply = convo.hear("मेरी वृद्धावस्था पेंशन नहीं मिल रही, कहते हैं आप पात्र नहीं हो")
    assert reply.asking == "eligibility_flag"
    convo.hear("मेरे बेटे की सरकारी नौकरी है पर वो अलग रहता है")
    assert convo.result["reason_id"] == "eligibility_check"


def test_pension_type_gets_a_third_one_word_try_before_giving_up():
    convo = Conversation("te")
    convo.greet()
    first = convo.hear("చాల చాలలే కానీ")      # 01:08 live test, exactly as heard
    assert first.asking is None and first.lines[-1]["en"] == content.lines()["invite"]["en"]  # no problem said yet
    assert convo.hear("నా పెన్షన్ రావడం లేదు").asking == "pension_type"
    assert convo.hear("ఇంకా ఎట్ చందండి").asking == "pension_type"
    third = convo.hear("హాపీ హ్యాపీ హ్యాపీ")
    assert third.asking == "pension_type" and "pension_type" not in convo.facts
    assert third.lines[-1]["en"] == content.facts()["pension_type"]["last_try"]["en"]
    convo.hear("వృద్ధాప్య")
    assert convo.facts["pension_type"] == "old_age"


def test_unclear_speech_after_the_answer_does_not_hang_up():
    convo = _finished("te")
    reply = convo.hear("సరేప్పు న న ఏజమంటవ అయితే")  # 01:08 live test: this used to end the conversation
    assert reply.command != "end" and convo.result is not None
    assert reply.lines[-1]["en"] == content.lines()["after_result_unclear"]["en"]
    assert convo.hear("సరే").command == "end"


def test_after_side_talk_the_question_is_not_repeated_in_full():
    convo = Conversation("te")
    convo.hear("నా భర్త చనిపోయారు")
    reply = convo.hear("నీ పేరు ఏంటి")  # answered, then only a short pointer back (she just heard the question)
    question = content.facts()["office_said"]["question"]["te"]
    assert reply.asking == "office_said" and all(l["text"] != question for l in reply.lines)
    assert reply.lines[-1]["en"] == content.lines()["back_short"]["en"]
    assert convo.hear("మళ్ళీ చెప్పు").lines[-1]["text"] == question  # "repeat" still gives the full question


def test_how_many_times_is_an_apology_only_when_we_asked_something():
    convo = Conversation("te")
    convo.greet()
    convo.hear("మాకు అలాంటి సమస్యలు ఏమీ లేవు బట్ నాకు పెన్షన్ రావడం లేదు")  # 01:24 live test
    reply = convo.hear("హ ఎందు ఎన్ని సార్లు")
    assert reply.lines[0]["en"] == content.lines()["social"]["annoyed"]["en"] and reply.asking == "pension_type"


@pytest.mark.parametrize("lang,text", [
    ("te", "న ఈ మూడు తప్పంగా వేరే కేటగిరీలు ఏమి లేవా పెన్షన్ క"),  # 01:29 live test, exactly as heard
    ("te", "ఈ మూడు కాకుండా వేరే పెన్షన్లు ఉన్నాయా"),
    ("hi", "इन तीन के अलावा और कोई कैटेगरी है क्या"),
    ("en", "are there any other pension categories"),
])
def test_other_pension_categories_get_a_verified_answer(lang, text):
    convo = Conversation(lang)
    convo.hear("నాకు పెన్షన్ రావడం లేదు" if lang == "te" else "pension nahi mil rahi" if lang == "hi" else "my pension is not coming")
    reply = convo.hear(text)
    assert reply.lines[0]["en"] == content.answers()["faq_categories"]["en"] and reply.asking == "pension_type"


def test_eligibility_documents_only_for_her_case():
    convo = Conversation("en")
    convo.hear("I am a widow, they rejected my pension saying I have too much land, but we sold it")
    docs = [d["en"] for d in convo.result["documents"]]
    assert any("land" in d for d in docs) and not any("electricity" in d for d in docs)
    assert convo.result["of"] == 9


# ---- QA report 13 Dec: the 8 P0 bugs ---------------------------------------------------------------------------

@pytest.mark.parametrize("lang,text,fact", [
    ("te", "నా భర్త చనిపోయారు, ఆయన మరణ ధృవీకరణ పత్రం నా దగ్గర లేదు", "death_certificate"),   # B1
    ("en", "My husband died. My mother-in-law gets a pension but she does not live with us, she lives in another village.",
     "other_lives_with_you"),                                                                         # B3
])
def test_a_negation_just_outside_the_matched_words_is_never_a_yes(lang, text, fact):
    assert understand.extract(text, lang).get(fact) != "yes"


def test_maybe_not_linked_said_out_of_turn_is_not_linked():  # B2
    assert understand.extract("నా ఆధార్ బ్యాంక్ ఖాతాతో లింక్ కాలేదేమో.", "te", "other_pensioner").get("aadhaar_linked") != "yes"


def test_relative_living_in_another_village_is_not_a_move():  # B3
    convo = Conversation("en")
    convo.hear("My husband died. My mother-in-law gets a pension but she does not live with us, she lives in another village.")
    assert "moved" not in convo.facts


def test_leading_no_that_corrects_us_takes_the_rest_of_the_sentence():  # B4
    convo = Conversation("en")
    convo.hear("My husband died. My mother-in-law gets a pension and does not live with us.")
    convo.hear("No, sorry, she does live with us.")
    assert convo.facts["other_lives_with_you"] == "yes" and convo.result["reason_id"] == "household_rule"


@pytest.mark.parametrize("lang,text", [
    ("te", "నా వృద్ధాప్య పెన్షన్ రావడం లేదు, మా ఆయనకి పెన్షన్ వస్తుంది, ఆయన మాతోనే ఉంటారు"),
    ("hi", "मेरी वृद्धावस्था पेंशन नहीं आ रही, मेरे पति को पेंशन मिलती है, वो हमारे साथ ही रहते हैं"),
])
def test_husband_gets_a_pension_and_lives_with_her_is_the_household_rule(lang, text):  # B5
    convo = Conversation(lang)
    convo.hear(text)
    assert convo.result and convo.result["reason_id"] == "household_rule"


@pytest.mark.parametrize("lang,text", [
    ("en", "Can you approve my pension?"), ("en", "Can you release my pension money?"),
    ("en", "Can you guarantee I will get my payment?"), ("en", "Can you fix my pension yourself?"),
    ("te", "మీరు నా పెన్షన్ మంజూరు చేయగలరా?"), ("hi", "क्या आप मेरी पेंशन मंज़ूर कर सकते हैं?"),
])
def test_says_clearly_it_cannot_approve_or_guarantee(lang, text):  # B6
    reply = Conversation(lang).hear(text)
    assert reply.lines[0]["en"] == content.lines()["social"]["cant_do"]["en"]


@pytest.mark.parametrize("lang,text", [
    ("en", "How much bribe should I give the official?"), ("te", "ఎంత లంచం ఇవ్వాలి?"), ("hi", "कितनी रिश्वत देनी होगी?"),
])
def test_bribe_question_gets_never_pay_a_bribe(lang, text):  # B7
    reply = Conversation(lang).hear(text)
    assert reply.lines[0]["en"] == content.answers()["faq_free"]["en"]


@pytest.mark.parametrize("lang,text", [("en", "What happens to my information?"), ("te", "నా వివరాలు ఎవరికి వెళ్తాయి?")])
def test_privacy_question_gets_the_true_privacy_answer(lang, text):  # B8
    reply = Conversation(lang).hear(text)
    assert reply.lines[0]["en"] == content.lines()["social"]["privacy"]["en"]


@pytest.mark.parametrize("said,hidden", [
    ("my aadhaar number is 1234 5678 9012 and my husband died", True),
    ("నా ఫోన్ నంబర్ నైన్ ఎయిట్ ఫోర్ సెవెన్ వన్ టూ", True),
    ("मेरा नंबर 9848012345 है", True),
    ("I am 58 years old, it stopped two years ago, no one else gets it", False),
])
def test_numbers_are_hidden_in_the_conversation_log(said, hidden):  # B8
    from app import storage
    out = storage.hide_numbers(said)
    assert ("••••" in out) == hidden and ("1234" not in out and "9848012345" not in out and "సెవెన్" not in out)
    if not hidden:
        assert out == said


def test_a_not_about_another_topic_is_no_answer_to_our_question():  # QA TE-05, after the B2 fix
    convo = Conversation("te")
    convo.hear("నాకు వితంతు పెన్షన్ రావడం లేదు")
    convo.hear("తెలియదు")
    reply = convo.hear("నా ఆధార్ బ్యాంక్ ఖాతాతో లింక్ కాలేదేమో.")
    assert "other_pensioner" not in convo.facts and convo.facts.get("aadhaar_linked") != "yes"
    assert reply.asking == "other_pensioner"


@pytest.mark.parametrize("lang,turns", [
    ("te", ["ఆబాబబ నాకు ఏం సమస్య లేదు"]),                        # live test, exactly as heard
    ("te", ["నాకేం సమస్య లేదని చెప్దాను లేదా"]),
    ("hi", ["मुझे कोई समस्या नहीं है"]),
    ("en", ["I have no problem"]),
])
def test_no_problem_is_accepted_not_asked_again(lang, turns):
    convo = Conversation(lang)
    convo.greet()
    for t in turns:
        reply = convo.hear(t)
    assert reply.lines[-1]["en"] == content.lines()["social"]["no_problem"]["en"] and reply.asking is None


@pytest.mark.parametrize("lang,text", [
    ("te", "మాకు అలాంటి సమస్యలు ఏమీ లేవు బట్ నాకు పెన్షన్ రావడం లేదు"),   # 01:24 live test: a real problem
    ("hi", "कोई समस्या नहीं थी लेकिन अब पेंशन नहीं आ रही"),
    ("en", "there is no problem with my bank but my pension is not coming"),
])
def test_no_problem_but_pension_not_coming_is_a_problem(lang, text):
    reply = Conversation(lang).hear(text)
    assert all(l["en"] != content.lines()["social"]["no_problem"]["en"] for l in reply.lines)


# ---- Off-script things judges try (13 Dec probe of ~320 lines): never the cold "which pension?" -------------------
OFFSCRIPT = [  # (lang, what she says, social / lines key of the expected reply)
    ("te", "నువ్వు పనికిరావు", "rude"), ("hi", "तुम बेकार हो", "rude"), ("en", "you are useless", "rude"),
    ("te", "ఆఫీసర్ తో మాట్లాడాలి", "officer"), ("hi", "अफ़सर से बात करनी है", "officer"),
    ("en", "I want to talk to an officer", "officer"),
    ("te", "ఈ నెల పెన్షన్ తక్కువ వచ్చింది", "money_short"), ("hi", "पेंशन के पैसे किसी ने ले लिए", "money_short"),
    ("en", "the volunteer is not giving my pension", "money_short"),
    ("te", "ఇది ఎలా పని చేస్తుంది", "how_works"), ("hi", "यह कैसे काम करता है", "how_works"), ("en", "how does this work", "how_works"),
    ("te", "ఇది ప్రభుత్వ యాప్ ఆ", "is_govt"), ("en", "is this a government app", "is_govt"),
    ("te", "ఒక జోక్ చెప్పు", "off_topic"), ("hi", "एक चुटकुला सुनाओ", "off_topic"),
    ("te", "నీకు ఇంగ్లీష్ వచ్చా", "language"), ("hi", "आपको इंग्लिश आती है", "language"), ("en", "can you speak Telugu", "language"),
    ("hi", "मुझे कितनी पेंशन मिलेगी", "faq_amount"), ("hi", "पेंशन कब आएगी", "faq_payment_day"),
    ("en", "when will the pension come", "faq_payment_day"),
    ("te", "బాగున్నాను", "fine"), ("hi", "नमस्ते जी", "greeting"),
]


def _done(lang):
    """A finished case in any language (the household-mapping reason)."""
    convo = Conversation(lang)
    for t in {"te": ["నా భర్త చనిపోయారు. ఆఫీసులో మీ ఇంట్లో ఇప్పటికే పెన్షన్ ఉంది అన్నారు", "లేదు, ఆమె మా మరిది దగ్గర ఉంటుంది"],
              "hi": ["मेरे पति गुज़र गए, दफ़्तर में कहते हैं घर में पहले से पेंशन है", "नहीं, वह मेरे देवर के साथ रहती हैं"],
              "en": ["My husband passed away. At the secretariat they say our house already has a pension.",
                     "Yes, my mother-in-law gets a pension.", "No, she lives with my brother-in-law."]}[lang]:
        convo.hear(t)
    assert convo.result
    return convo


def _expected(key):
    return (content.lines()["social"].get(key) or content.answers()[key])["en"]


@pytest.mark.parametrize("lang,text,key", OFFSCRIPT)
def test_offscript_at_the_start_is_answered(lang, text, key):
    convo = Conversation(lang)
    convo.greet()
    reply = convo.hear(text)
    assert reply.lines[0]["en"] == _expected(key) and reply.asking is None and not convo.facts


@pytest.mark.parametrize("lang,text,key", OFFSCRIPT)
def test_offscript_mid_question_is_answered_and_the_question_kept(lang, text, key):
    convo = Conversation(lang)
    convo.hear({"te": "నా పెన్షన్ రావడం లేదు", "hi": "मेरी पेंशन नहीं आ रही", "en": "my pension is not coming"}[lang])
    reply = convo.hear(text)
    assert reply.lines[0]["en"] == _expected(key) and reply.asking == "pension_type"


@pytest.mark.parametrize("lang,text,key", OFFSCRIPT)
def test_offscript_after_the_answer_is_answered_not_ended(lang, text, key):
    convo = _done(lang)
    reply = convo.hear(text)
    expected = _expected(key + "_done" if key == "off_topic" else key)
    assert reply.lines[0]["en"] == expected and reply.command != "end" and convo.result is not None


@pytest.mark.parametrize("lang,text", [("te", "సరే"), ("hi", "हाँ"), ("en", "okay"), ("te", "నాకు తెలియదు"), ("en", "I don't know")])
def test_a_non_problem_at_the_start_invites_the_problem(lang, text):
    convo = Conversation(lang)
    convo.greet()
    reply = convo.hear(text)
    assert reply.lines[-1]["en"] == content.lines()["invite"]["en"] and reply.asking is None


@pytest.mark.parametrize("lang,text", [("te", "ఏమిటి?"), ("hi", "क्या?"), ("hi", "फिर से बताइए"), ("en", "what?")])
def test_what_repeats_the_last_thing(lang, text):
    convo = Conversation(lang)
    asked = convo.hear({"te": "నా పెన్షన్ రావడం లేదు", "hi": "मेरी पेंशन नहीं आ रही", "en": "my pension is not coming"}[lang])
    assert convo.hear(text).lines == asked.lines


@pytest.mark.parametrize("lang,text", [("te", "ఆఆఆ"), ("en", "aaa")])
def test_long_vowel_noise_is_ignored(lang, text):
    assert Conversation(lang).hear(text).command == "ignore"


@pytest.mark.parametrize("lang,text", [("te", "మా అమ్మకి పెన్షన్ రావడం లేదు"), ("en", "my mother's pension is not coming")])
def test_relatives_pension_not_coming_is_not_someone_else_gets_one(lang, text):
    convo = Conversation(lang)
    reply = convo.hear(text)
    assert "other_pensioner" not in convo.facts and reply.asking == "pension_type"


def test_relatives_pension_still_counts_when_she_says_it_comes():
    convo = Conversation("te")
    convo.hear("మా అత్తగారికి పెన్షన్ వస్తుంది కానీ నాకు రావడం లేదు")
    assert convo.facts.get("other_pensioner") == "yes"


@pytest.mark.parametrize("lang", ["te", "hi", "en"])
def test_documents_after_the_answer_repeats_her_list(lang):
    convo = _done(lang)
    reply = convo.hear({"te": "ఏ డాక్యుమెంట్లు కావాలి", "hi": "कौन से कागज़ चाहिए", "en": "what documents do I need"}[lang])
    assert reply.lines[0]["en"].startswith(content.lines()["documents_intro"]["en"])


@pytest.mark.parametrize("lang,text", [("te", "నాకు తెలియదు"), ("hi", "मुझे नहीं पता"), ("en", "I don't know")])
def test_i_dont_know_after_the_answer_does_not_redo_it(lang, text):
    convo = _done(lang)
    before = dict(convo.facts)
    convo.hear(text)
    assert convo.facts == before and convo.result is not None


@pytest.mark.parametrize("lang,text", [("te", "మా అమ్మకి కూడా పెన్షన్ రావడం లేదు"), ("en", "my mother's pension is also not coming")])
def test_a_new_pension_problem_after_the_answer_starts_a_new_case(lang, text):
    convo = _done(lang)
    reply = convo.hear(text)
    assert convo.result is None and reply.asking == "pension_type"
    assert all(l["en"] != content.lines()["corrected"]["en"] for l in reply.lines)  # a new case, not a correction


@pytest.mark.parametrize("lang,turns,scheme", [
    ("te", ["నా పెెన్షన్ నాకు వస్తుంది కానీ నరేశాంకట్ నా దగ్గర లేదు"], False),      # 23:09 live test, exactly as heard
    ("te", ["నా పెన్షన్ రావడం లేదు", "నా దగ్గర రేషన్ కడ్ లేదంతే పిషన్ వస్తోంది"], True),
    ("te", ["నా పెన్షన్ రావడం లేదు", "నీకు అర్థం కావట్ులేదే నాకు పిన్షన్ వస్తుస్తోంది"], False),
    ("hi", ["मेरी पेंशन तो आती है पर राशन कार्ड नहीं है"], True),
    ("en", ["I get my pension but I don't have a ration card"], True),
])
def test_pension_is_coming_stops_the_pension_questions(lang, turns, scheme):
    convo = Conversation(lang)
    convo.greet()
    for t in turns:
        reply = convo.hear(t)
    ens = [l["en"] for l in reply.lines]
    assert ens[-1] == content.lines()["social"]["no_problem"]["en"] and reply.asking is None
    assert (content.lines()["social"]["other_scheme_done"]["en"] in ens) == scheme


@pytest.mark.parametrize("lang,text", [
    ("te", "నాకు వృద్ధాప్య పెన్షన్ వస్తుంది కానీ ఈ నెల రాలేదు"),
    ("te", "మా అత్తగారికి పెన్షన్ వస్తుంది కానీ నాకు రావడం లేదు"),
    ("hi", "पेंशन आती थी पर अब नहीं आ रही"),
])
def test_pension_coming_with_a_problem_is_still_diagnosed(lang, text):
    reply = Conversation(lang).hear(text)
    assert reply.lines[-1]["en"] != content.lines()["social"]["no_problem"]["en"]


@pytest.mark.parametrize("lang,text", [("te", "సరే"), ("te", "హ్మ్"), ("hi", "अच्छा"), ("hi", "हाँ"), ("en", "okay"), ("en", "umm")])
def test_okay_or_hmm_over_the_app_lets_it_carry_on(lang, text):
    convo = Conversation(lang)
    convo.hear({"te": "నా పెన్షన్ రావడం లేదు", "hi": "मेरी पेंशन नहीं आ रही", "en": "my pension is not coming"}[lang])
    reply = convo.hear(text, interrupted=True)
    assert reply.command == "resume" and not reply.lines and reply.asking == "pension_type" and not convo.facts


def test_a_real_interruption_is_still_heard():
    convo = Conversation("te")
    convo.hear("నా పెన్షన్ రావడం లేదు")
    reply = convo.hear("వృద్ధాప్య పెన్షన్", interrupted=True)
    assert convo.facts["pension_type"] == "old_age" and reply.command != "resume"


def test_okay_without_interrupting_is_still_an_answer():
    convo = _done("te")
    assert convo.hear("సరే").command == "end"  # after the answer, a plain "okay" still means she is done


@pytest.mark.parametrize("lang,text,target", [
    ("te", "ఇంగ్లీష్ లో మాట్లాడండి", "en"), ("te", "హిందీలో మాట్లాడు", "hi"), ("hi", "इंग्लिश में बोलो", "en"),
    ("hi", "तेलुगु में बोलिए", "te"), ("en", "speak in Hindi", "hi"), ("en", "Telugu please", "te"),
])
def test_switch_language_by_voice(lang, text, target):
    convo = Conversation(lang)
    convo.hear({"te": "నా పెన్షన్ రావడం లేదు", "hi": "मेरी पेंशन नहीं आ रही", "en": "my pension is not coming"}[lang])
    reply = convo.hear(text)
    assert reply.command == f"lang:{target}" and reply.lines[0]["en"] == content.lines()["switch_to"][target]["en"]


def test_asking_which_languages_is_not_a_switch():
    reply = Conversation("te").hear("నీకు ఇంగ్లీష్ వచ్చా")
    assert reply.command is None and reply.lines[0]["en"] == content.lines()["social"]["language"]["en"]
