"""Privacy and case fixes from the 13 Dec audit (docs/AUDIT.md 4.1-4.3, 6.1)."""
import time

import pytest
from fastapi.testclient import TestClient

from app import main, storage


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA_DIR", tmp_path)
    monkeypatch.setattr(storage, "_db", None)
    yield TestClient(main.app)
    storage._db = None


def say(client, lang, *texts):
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "start", "lang": lang, "turn": 0})
        reply = ws.receive_json()
        for i, text in enumerate(texts, start=1):
            ws.send_json({"type": "text", "turn": i, "text": text})
            reply = ws.receive_json()
    return reply


def test_her_name_is_not_stored_in_the_log(client):
    reply = say(client, "te", "నా పేరు లక్ష్మి", "నా భర్త చనిపోయారు")
    turns = client.get(f"/api/conversations/{reply['session']}").json()
    text = " ".join(t["text"] + " " + t["en"] for t in turns)
    assert "లక్ష్మి" not in text and "Lakshmi" not in text.title()
    assert "[name]" in text
    assert reply["name"] == "లక్ష్మి"  # her own screen still gets it, for the letter


def test_long_numbers_still_hidden():
    assert storage.hide_numbers("my aadhaar is 1234 5678 9012") == "my aadhaar is ••••"
    assert storage.hide_name("Hello Lakshmi garu", "lakshmi") == "Hello [name] garu"
    assert storage.hide_name("Hello", None) == "Hello"


def test_old_conversations_are_deleted_cases_stay(client):
    say(client, "en", "My husband died", "they said nothing", "I never got it", "no", "No, I don't have it")
    db = storage.db()
    assert db.execute("SELECT COUNT(*) FROM turns").fetchone()[0] > 0
    assert storage.forget_old(30) == 0  # nothing old yet
    db.execute("UPDATE sessions SET started_at = ?", (time.time() - 31 * 86400,))
    db.commit()
    assert storage.forget_old(30) == 1
    assert db.execute("SELECT COUNT(*) FROM turns").fetchone()[0] == 0
    assert db.execute("SELECT COUNT(*) FROM cases").fetchone()[0] == 1  # the officer still sees the case
    assert storage.forget_old(0) == 0  # 0 = keep


def test_staff_pin_protects_log_and_officer_view(client, monkeypatch):
    monkeypatch.setattr(main, "OFFICER_PIN", "4821")
    for url in ("/api/conversations", "/api/officer/summary", "/api/officer/cases.csv"):
        assert client.get(url).status_code == 401
        assert client.get(url, headers={"X-Officer-Pin": "0000"}).status_code == 401
        assert client.get(url, headers={"X-Officer-Pin": "4821"}).status_code == 200
    assert client.post("/api/officer/sample").status_code == 401
    assert client.get("/api/health").json()["staff_pin"] is True
    assert client.get("/api/form/en").status_code == 200  # her own pages never need a PIN


def test_no_pin_set_means_open_as_before(client):
    assert client.get("/api/conversations").status_code == 200
    assert client.get("/api/health").json()["staff_pin"] is False


def test_case_id_clash_takes_another_id(client, monkeypatch):
    ids = iter(["BS-AAAAAA", "BS-AAAAAA", "BS-BBBBBB"])
    monkeypatch.setattr(storage, "_case_id", lambda: next(ids))
    result = {"reason_id": "never_applied", "facts": {}}
    assert storage.new_case("s1", "en", result)["id"] == "BS-AAAAAA"
    assert storage.new_case("s2", "en", result)["id"] == "BS-BBBBBB"


def test_privacy_line_is_true_with_and_without_the_cloud_reply(monkeypatch):
    from app import chat
    from app.conversation import Conversation
    for cloud, words in ((False, "never goes to the internet"), (True, "may go to the internet")):
        monkeypatch.setattr(chat, "available", lambda cloud=cloud: cloud)
        c = Conversation("en")
        c.greet()
        lines = c._social_lines("privacy")
        assert words in lines[0]["en"], (cloud, lines)
