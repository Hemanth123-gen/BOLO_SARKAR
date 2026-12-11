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
    assert "tell me about your pension problem" in en(r)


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
    _, (r,) = talk("hi", "पेंशन कितनी मिलती है")
    assert "I don't know that for sure" in en(r)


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
    c, rs = talk("en", "hello", "can you hear me", "who are you", "can you hear me")
    assert ["Hello." in en(rs[0]), "I can hear you" in en(rs[1]), "Bolo-Sarkar" in en(rs[2])] == [True] * 3
    assert rs[3].asking == "pension_type"  # after 3 side-talks it goes back to the pension
    assert rs[3].lines  # never silent


def test_simple_question_is_gender_neutral():
    from app import content
    assert "your husband" not in content.facts()["pension_type"]["simple"]["en"].lower()
