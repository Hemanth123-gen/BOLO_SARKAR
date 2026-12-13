"""She talks over the app: the app's own words picked up by the microphone are removed, hers are kept."""
from fastapi.testclient import TestClient

from app import speech_to_text
from app.understand import strip_echo

Q_TE = "మీకు ఏ పెన్షన్ రావాలి? వితంతు పెన్షనా, వృద్ధాప్య పెన్షనా, లేక వికలాంగుల పెన్షనా?"
Q_EN = "Which pension are you asking about? Widow, old-age, or disability pension?"


def test_app_words_before_hers_are_removed():
    assert strip_echo("వితంతు పెన్షనా వృద్ధాప్య పెన్షనా నాకు వృద్ధాప్య పెన్షన్", Q_TE) == "నాకు వృద్ధాప్య పెన్షన్"
    assert strip_echo("are you asking about yes it is widow", Q_EN) == "yes it is widow"


def test_echo_with_a_word_missed_by_speech_to_text():
    # "old-age" was not heard: the run still follows the app's sentence
    assert strip_echo("widow or disability pension my husband died", Q_EN) == "my husband died"


def test_only_echo_leaves_nothing():
    assert strip_echo("వితంతు పెన్షనా వృద్ధాప్య పెన్షనా", Q_TE) == ""


def test_her_short_answer_with_the_questions_words_is_kept():
    # she answers with the option's words: two words are never taken as echo
    assert strip_echo("వృద్ధాప్య పెన్షన్", Q_TE) == "వృద్ధాప్య పెన్షన్"
    assert strip_echo("widow pension", Q_EN) == "widow pension"


def test_her_own_sentence_is_kept():
    assert strip_echo("నా భర్త చనిపోయారు రెండు సంవత్సరాలు అయింది", Q_TE) == "నా భర్త చనిపోయారు రెండు సంవత్సరాలు అయింది"
    assert strip_echo("my husband passed away last year", Q_EN) == "my husband passed away last year"


def test_no_app_line_changes_nothing():
    assert strip_echo("widow or disability pension", "") == "widow or disability pension"


def test_echo_only_over_the_websocket_lets_the_app_carry_on(monkeypatch):
    """The whole recording was the app's own voice: nothing is answered (the page then carries on talking)."""
    from app.main import app

    monkeypatch.setattr(speech_to_text, "transcribe", lambda audio, lang: "are you asking about widow old age")
    with TestClient(app) as client, client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "start", "lang": "en", "turn": 0})
        ws.receive_json()
        ws.send_json({"type": "audio", "turn": 1, "pcm": "AAAAAA==", "interrupted": True, "app_said": Q_EN})
        reply = ws.receive_json()
        assert reply["lines"] == [] and reply["command"] in ("ignore", "resume")
        assert reply["heard"] == ""
