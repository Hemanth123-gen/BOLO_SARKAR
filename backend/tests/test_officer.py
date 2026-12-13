"""Cases and the officer dashboard API: a finished conversation becomes a case with a 15-day follow-up."""
import pytest
from fastapi.testclient import TestClient

from app import main, storage


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA_DIR", tmp_path)
    monkeypatch.setattr(storage, "_db", None)
    yield TestClient(main.app)  # no lifespan: text conversations don't need the speech models
    storage._db = None


def talk(client, lang: str, messages: list[str]) -> dict:
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "start", "lang": lang, "turn": 0})
        reply = ws.receive_json()
        for i, text in enumerate(messages, start=1):
            ws.send_json({"type": "text", "turn": i, "text": text})
            reply = ws.receive_json()
            if reply["result"]:
                return reply
    return reply


def test_finished_conversation_becomes_a_case(client):
    reply = talk(client, "en", ["My husband died", "they said nothing", "I never got it", "no", "No, I don't have it"])
    case = reply["result"]["case"]
    assert case["id"].startswith("BS-") and len(case["follow_up"]) == 10
    summary = client.get("/api/officer/summary").json()
    assert summary["total"] == 1 and summary["open"] == 1
    assert summary["by_reason"][0]["key"] == reply["result"]["reason_id"]
    assert client.post(f"/api/officer/cases/{case['id']}", json={"status": "resolved"}).json() == {"ok": True}
    assert client.get("/api/officer/summary").json()["resolved"] == 1


def test_csv_has_no_personal_details(client):
    talk(client, "en", ["My husband died", "they said nothing", "I never got it", "no", "No, I don't have it"])
    csv = client.get("/api/officer/cases.csv").text
    header = csv.splitlines()[0]
    assert header.startswith("id,created,area")
    for private in ("name", "aadhaar", "phone", "bank"):
        assert private not in header


def test_sample_data_is_marked_and_removable(client):
    client.post("/api/officer/sample")
    summary = client.get("/api/officer/summary").json()
    assert summary["has_sample"] and summary["total"] == 80
    client.delete("/api/officer/sample")
    assert client.get("/api/officer/summary").json()["total"] == 0


def test_unknown_status_is_refused(client):
    assert client.post("/api/officer/cases/BS-NOPE", json={"status": "deleted"}).status_code == 404


def test_case_list_details_and_notes(client):
    reply = talk(client, "en", ["My husband died", "they said nothing", "I never got it", "no", "No, I don't have it"])
    cid = reply["result"]["case"]["id"]
    cases = client.get("/api/officer/cases").json()
    assert [c["id"] for c in cases] == [cid] and cases[0]["notes"] == ""
    detail = client.get(f"/api/officer/case/{cid}").json()
    assert detail["reason"]["title"]["en"] == reply["result"]["title"]["en"]
    assert detail["reason"]["letter"]["body"]["en"]
    assert any(t["speaker"] == "user" for t in detail["turns"])
    assert client.post(f"/api/officer/cases/{cid}/notes", json={"notes": "Came back, phone 9876543210"}).json() == {"ok": True}
    notes = client.get(f"/api/officer/case/{cid}").json()["case"]["notes"]
    assert notes.startswith("Came back") and "9876543210" not in notes


def test_unknown_case_is_404(client):
    assert client.get("/api/officer/case/BS-NOPE").status_code == 404
    assert client.post("/api/officer/cases/BS-NOPE/notes", json={"notes": "x"}).status_code == 404
