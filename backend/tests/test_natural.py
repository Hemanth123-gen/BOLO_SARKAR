"""Natural conversation: answers what she said, says back what it understood, honest when it doesn't know."""
from app.conversation import Conversation


def talk(lang, *turns):
    c = Conversation(lang)
    c.greet()
    return c, [c.hear(t) for t in turns]


def en(reply):
    return " ".join(l["en"] for l in reply.lines)


def test_name_is_greeted_and_invitation_repeated():
    _, (r,) = talk("te", "నా పేరు హేమంత్")
    assert r.lines[0]["text"] == "నమస్కారం హేమంత్ గారు."
    assert "pension" in r.lines[1]["en"] and r.asking is None  # then invites her to tell the problem


def test_can_you_hear_me_is_answered():
    for lang, said in [("te", "వినబడుతోందా"), ("hi", "हेलो सुन रहे हो"), ("en", "can you hear me")]:
        _, (r,) = talk(lang, said)
        assert "I can hear you" in en(r), (lang, en(r))


def test_confusion_gets_an_apology_not_a_new_question():
    _, (r,) = talk("te", "నువ్వేంటి ఇలా చెప్తున్నావు నాకు అర్థం కాలేదు")
    assert "Sorry for the confusion" in en(r) and r.asking is None


def test_who_are_you():
    _, (r,) = talk("en", "who are you")
    assert "I'm Bolo-Sarkar" in en(r)


def test_unknown_question_is_answered_honestly():
    from app import chat
    chat_off = chat.available() is False
    _, (r,) = talk("hi", "पेंशन का पैसा कौन सा विभाग भेजता है")
    assert chat_off and "I don't know that for sure" in en(r)


def test_says_back_what_it_understood_with_empathy_once():
    c, (r1, r2) = talk("te", "నా భర్త పోయి రెండేళ్ళు అయింది ఆఫీసులో ఇంట్లో ఆల్రెడీ పెన్షన్ ఉంది అన్నారు",
                       "లేదు ఆమె మా మరిది దగ్గర ఉంటుంది")
    assert "widow pension" in en(r1) and "already has a pension" in en(r1)
    assert c.comforted and r2.result["reason_id"] == "mapping_correction"
    assert en(r2).count("Okay") == 1  # no "Okay. Okay, I understand."


def test_yes_about_a_different_point_is_not_taken():
    _, (r1, r2) = talk("te", "నా భర్త పోయి రెండేళ్ళు అయింది ఆఫీసులో ఇంట్లో ఆల్రెడీ పెన్షన్ ఉంది అన్నారు",
                       "అవును మా అత్తగారికి వస్తుంది")
    assert r1.asking == "other_lives_with_you"
    assert r2.asking == "other_lives_with_you" and r2.result is None


def test_correction_after_the_answer_updates_it():
    c, rs = talk("te", "నా భర్త పోయి రెండేళ్ళు అయింది ఆఫీసులో ఇంట్లో ఆల్రెడీ పెన్షన్ ఉంది అన్నారు", "అవును",
                 "లేదు ఆమె మా మరిది దగ్గర ఉంటుంది")
    assert rs[1].result["reason_id"] == "household_rule"
    assert rs[2].result["reason_id"] == "mapping_correction" and "corrected" in en(rs[2])


def test_side_talk_is_limited_then_moves_on():
    c, rs = talk("en", "hello", "can you hear me", "who are you", "hello", "can you hear me", "can you hear me")
    assert ["Hello." in en(rs[0]), "I can hear you" in en(rs[1]), "Bolo-Sarkar" in en(rs[2])] == [True] * 3
    assert rs[-1].asking == "pension_type"  # after 5 side-talks it goes back to the pension
    assert rs[-1].lines  # never silent


def test_simple_question_is_gender_neutral():
    from app import content
    assert "your husband" not in content.facts()["pension_type"]["simple"]["en"].lower()


# ---- verified answers and the optional cloud fallback ---------------------------------------------------------

def test_verified_answers_are_given_in_every_language():
    for lang, q in [("te", "పెన్షన్ ఎంత వస్తుంది"), ("hi", "पेंशन कितनी मिलती है"), ("en", "how much is the pension")]:
        _, (r,) = talk(lang, q)
        assert "4,000 rupees" in en(r), (lang, en(r))


def test_question_with_a_fact_answers_and_keeps_the_fact():
    c, (r,) = talk("te", "వితంతు పెన్షన్ ఎంత")
    assert "4,000 rupees" in en(r) and c.facts.get("pension_type") == "widow"


def test_questions_do_not_use_up_side_talk_turns():
    _, rs = talk("en", "hello", "can you hear me", "who are you", "how much is the pension", "when do they pay the pension")
    assert "4,000" in en(rs[3]) and "1st of every month" in en(rs[4])


def test_every_answer_has_a_source_and_all_languages():
    from app import content
    for key, a in content.answers().items():
        assert key.startswith("faq_") and a.get("source") and all(a.get(l) for l in ("te", "hi", "en")), key


def test_cloud_fallback_is_off_without_a_key(monkeypatch):
    from app import chat
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert not chat.available() and chat.reply("anything at all", "en") is None


def test_cloud_fallback_never_sends_numbers_or_her_name():
    from app import chat
    out = chat.scrub("my name is Lakshmi, aadhaar 1234 5678 9012, phone 9876543210", "Lakshmi")
    assert "Lakshmi" not in out and not any(ch.isdigit() for ch in out)


def test_cloud_reply_is_used_for_unknown_talk_then_back_to_question(monkeypatch):
    from app import chat
    monkeypatch.setattr(chat, "reply", lambda *a, **k: {"text": "అయ్యో, అలాగా.", "en": "Oh, I see.", "ai": True})
    c, (r1, r2) = talk("te", "నా భర్త పోయి రెండేళ్ళు అయింది ఆఫీసులో ఇంట్లో ఆల్రెడీ పెన్షన్ ఉంది అన్నారు",
                       "మా పక్కింటి ఆవిడ నిన్న ఏదో వింత విషయం చెప్పింది")
    assert r2.lines[0]["en"] == "Oh, I see." and r2.asking == "other_lives_with_you"


def test_without_cloud_unknown_talk_still_gets_the_question_again(monkeypatch):
    from app import chat
    monkeypatch.setattr(chat, "reply", lambda *a, **k: None)
    c, (r1, r2) = talk("te", "నా భర్త పోయి రెండేళ్ళు అయింది ఆఫీసులో ఇంట్లో ఆల్రెడీ పెన్షన్ ఉంది అన్నారు",
                       "మా పక్కింటి ఆవిడ నిన్న ఏదో వింత విషయం చెప్పింది")
    assert r2.lines and r2.asking == "other_lives_with_you"


# ---- edge cases found while writing the test guide (11 Dec 2026) -----------------------------------------------

def test_money_not_reaching_bank_is_not_a_fingerprint_problem():
    from app import understand
    got = understand.extract("వృద్ధాప్య పెన్షన్ మంజూరైంది కానీ డబ్బులు బ్యాంకులో పడటం లేదు", "te")
    assert got.get("problem") == "not_credited" and "fingerprint_ok" not in got


def test_useful_other_answer_is_used_instead_of_re_asking():
    _, (r1, r2) = talk("en", "I have a disability and I am not getting the pension", "no I do not have the sadarem certificate")
    assert r1.asking == "office_said" and r2.result["reason_id"] == "sadarem_certificate"


def test_general_phrases_do_not_create_unrelated_facts():
    from app import understand
    for text, lang, wrong in [("i cannot walk my leg does not work", "en", "fingerprint_ok"),
                              ("డెత్ సర్టిఫికేట్ తీసుకోలేదు", "te", "sadarem_ok"),
                              ("we moved to another village", "en", "other_lives_with_you"),
                              ("మా నాన్నకి పెన్షన్ కోసం", "te", "other_pensioner"),
                              ("sadarem percentage is below forty", "en", "age_ok")]:
        assert wrong not in understand.extract(text, lang), text


def test_negated_yes_phrase_is_not_taken_as_yes():
    from app import understand
    got = understand.extract("my husband died, I do not have the death certificate and my aadhaar is not linked", "en")
    assert got.get("death_certificate") != "yes" and got.get("aadhaar_linked") == "no"


def test_hindi_pension_not_coming_is_not_confusion():
    _, (r,) = talk("hi", "मेरी पेंशन नहीं आ रही")
    assert "Sorry for the confusion" not in en(r) and r.asking == "pension_type"
