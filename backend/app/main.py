"""Bolo-Sarkar server: one WebSocket per conversation, plus the web page, audio clips and the conversations API.

One voice turn: the browser sends her speech (16 kHz PCM) when she stops talking -> speech to text ->
understanding -> rules -> reply lines with pre-made audio. Every turn is logged with its timing.
"""
import asyncio
import base64
import csv
import hmac
import io
import logging
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, Response, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import content, form, semantic, speech_to_text, storage, text_to_speech, understand
from .conversation import Conversation, Reply
from .settings import APP_VOICE, AUDIO_CACHE_DIR, DEMO_VOICE, LANGUAGES, MODEL_THREADS, OFFICER_PIN, STATIC_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("bolo-sarkar")
state = {"ready": False}


@asynccontextmanager
async def lifespan(_: FastAPI):
    await asyncio.to_thread(speech_to_text.load)
    await asyncio.to_thread(semantic.load)
    for lang in LANGUAGES:  # load the voices now so the first live sentence is fast
        await asyncio.to_thread(text_to_speech.ensure_clip, content.lines()["greeting"][lang], APP_VOICE[lang])
    storage.db()
    forget = asyncio.create_task(_forget_old_daily())
    state["ready"] = True
    log.info("ready on http://localhost:8000 (model threads: %d)", MODEL_THREADS)
    yield
    forget.cancel()


async def _forget_old_daily() -> None:
    """Delete old conversations at start-up and then once a day (KEEP_DAYS)."""
    while True:
        n = await asyncio.to_thread(storage.forget_old)
        if n:
            log.info("deleted %d conversations older than the keep period", n)
        await asyncio.sleep(86400)


def staff_only(x_officer_pin: str = Header(default="")) -> None:
    """The conversation log and the officer view need the staff PIN when OFFICER_PIN is set."""
    if OFFICER_PIN and not hmac.compare_digest(x_officer_pin.encode(), OFFICER_PIN.encode()):
        raise HTTPException(401, "staff PIN needed")


app = FastAPI(title="Bolo-Sarkar", lifespan=lifespan)


@app.get("/api/health")
def health() -> dict:
    return {"ready": state["ready"], "languages": LANGUAGES, "model_threads": MODEL_THREADS, "staff_pin": bool(OFFICER_PIN)}


@app.get("/api/demo/{lang}")
def demo(lang: str) -> dict:
    if lang not in LANGUAGES:
        raise HTTPException(404)
    case = content.demo()[lang]
    voice = DEMO_VOICE[lang]
    clip = lambda text: {"text": text, "audio": f"/audio/{text_to_speech.ensure_clip(text, voice)}"}  # noqa: E731
    return {"opening": clip(case["opening"]), "answers": {k: clip(v) for k, v in case["answers"].items()}}


@app.get("/api/conversations", dependencies=[Depends(staff_only)])
def conversations() -> list[dict]:
    """Each session with its diagnosis title in Telugu, Hindi and English, so the page can show the chosen language."""
    rules = content.rules()
    titles = {r["id"]: r["title"] for r in rules["reasons"] + [rules["fallback"]]}
    return [{**s, "title": titles.get(s["reason_id"])} for s in storage.list_sessions()]


@app.get("/api/conversations/{session_id}", dependencies=[Depends(staff_only)])
def conversation_turns(session_id: str) -> list[dict]:
    return storage.get_turns(session_id)


def _clip(line: dict, lang: str) -> dict:
    return {**line, "audio": f"/audio/{text_to_speech.ensure_clip(line['text'], APP_VOICE[lang])}"}


@app.get("/api/form/{lang}")
def form_lines(lang: str) -> dict:
    """Spoken questions for the letter details (name, village, Aadhaar last 4, phone)."""
    if lang not in LANGUAGES:
        raise HTTPException(404)
    l = content.lines()
    return {
        "questions": {f: _clip(q, lang) for f, q in form.prompts(lang).items()},
        **{k: _clip({"text": l[k][lang], "en": l[k]["en"]}, lang) for k in ("fill_intro", "fill_retry", "fill_done", "fill_again", "fill_missing")},
    }


class FieldSpeech(BaseModel):
    lang: str
    field: str
    pcm: str                      # base64 16 kHz PCM, like the voice WebSocket
    confirm: bool = False         # True: this is her yes / no to "Is this right?"


class FieldValue(BaseModel):
    lang: str
    field: str
    value: str


@app.post("/api/form/confirm")
def form_confirm(req: FieldValue) -> dict:
    """'Your name: Lakshmi. Is this right?' for a box that is already filled (her name from the conversation)."""
    if req.lang not in LANGUAGES or req.field not in form.FIELDS or not req.value.strip() or len(req.value) > 80:
        raise HTTPException(400)
    return _clip(form.confirm_line(req.field, req.value.strip(), req.lang), req.lang)


@app.post("/api/form/hear")
async def form_hear(req: FieldSpeech) -> dict:
    """One short answer for the letter. Nothing is stored or logged: the value only goes back to her screen."""
    if req.lang not in LANGUAGES or req.field not in form.FIELDS:
        raise HTTPException(400)
    audio = speech_to_text.pcm16_to_float(base64.b64decode(req.pcm))
    heard = await asyncio.to_thread(speech_to_text.transcribe, audio, req.lang)
    answer = None
    if form.is_echo(heard, req.field, req.lang):
        # The microphone picked up the app's own question / read-back: not her answer. The page listens again.
        log.info("form %s: echo of the app's own voice ignored", req.field)
        return {"heard": heard, "answer": None, "value": "", "ok": False, "skip": False, "confirm": None, "echo": True}
    if req.confirm:
        answer = form.confirm_answer(heard, req.lang)
        # "No, it's Kavali" / just "Kavali": take the new value and read it back, instead of asking all over again.
        # Checked after a "yes" too: "It is Kavali" counts as yes by its first words, but it carries a new value.
        out = form.correction(req.field, heard, req.lang)
        if not out["value"]:
            log.info("form %s (yes/no): heard %d chars -> %s", req.field, len(heard), answer or "unclear")
            return {"heard": heard, "answer": answer, "value": ""}
    else:
        out = form.read_field(req.field, heard, req.lang)
    confirm = None
    if out["value"]:
        confirm = await asyncio.to_thread(_clip, form.confirm_line(req.field, out["value"], req.lang), req.lang)
    # Only what kind of answer it was, never what she said: names and numbers are not logged.
    log.info("form %s%s: heard %d chars -> %s", req.field, " (yes/no)" if req.confirm else "", len(heard),
             "skip" if out.get("skip") else "value" if out["value"] else (answer or "nothing usable"))
    return {"heard": heard, **out, "confirm": confirm, "answer": answer}


def with_audio(lines: list[dict], lang: str) -> list[dict]:
    return [{**l, "audio": f"/audio/{text_to_speech.ensure_clip(l['text'], APP_VOICE[lang])}"} for l in lines]


@app.get("/api/officer/summary", dependencies=[Depends(staff_only)])
def officer_summary() -> dict:
    """Why pensions are stuck here: counts by reason, area and pension type, plus follow-ups due."""
    rules = content.rules()
    titles = {r["id"]: {"title": r["title"], "number": r["number"]} for r in rules["reasons"] + [rules["fallback"]]}
    return {**storage.officer_summary(), "reasons": titles}


class CaseStatus(BaseModel):
    status: str


@app.post("/api/officer/cases/{case_id}", dependencies=[Depends(staff_only)])
def officer_set_status(case_id: str, body: CaseStatus) -> dict:
    if body.status not in ("open", "resolved") or not storage.set_status(case_id, body.status):
        raise HTTPException(404)
    return {"ok": True}


@app.get("/api/officer/cases", dependencies=[Depends(staff_only)])
def officer_cases() -> list[dict]:
    """Every case for the officer's table (no names or numbers are stored with a case)."""
    return storage.all_cases()


class CaseNotes(BaseModel):
    notes: str


@app.post("/api/officer/cases/{case_id}/notes", dependencies=[Depends(staff_only)])
def officer_set_notes(case_id: str, body: CaseNotes) -> dict:
    if not storage.set_notes(case_id, body.notes):
        raise HTTPException(404)
    return {"ok": True}


@app.get("/api/officer/case/{case_id}", dependencies=[Depends(staff_only)])
def officer_case(case_id: str) -> dict:
    """One case in full: what the person said, the rule that decided it (from rules.yaml) and the letter text."""
    case = storage.get_case(case_id)
    if not case:
        raise HTTPException(404)
    rules = content.rules()
    reason = next((r for r in rules["reasons"] + [rules["fallback"]] if r["id"] == case["reason_id"]), None)
    keep = ("number", "title", "explain", "say", "documents", "letter")
    return {
        "case": case,
        "reason": {k: reason[k] for k in keep if k in reason} if reason else None,
        "turns": storage.get_turns(case["session_id"]) if case["session_id"] else [],
    }


@app.get("/api/officer/cases.csv", dependencies=[Depends(staff_only)])
def officer_csv() -> Response:
    rows = storage.all_cases()
    cols = ["id", "created", "area", "lang", "pension_type", "reason_id", "likely", "follow_up", "status", "sample"]
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(cols)
    day = lambda t: time.strftime("%Y-%m-%d", time.localtime(t))  # noqa: E731
    for r in rows:
        writer.writerow([r["id"], day(r["created_at"]), r["area"], r["lang"], r["pension_type"], r["reason_id"],
                         r["likely"], day(r["follow_up"]), r["status"], r["sample"]])
    return Response(out.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": "attachment; filename=bolo-sarkar-cases.csv"})


@app.post("/api/officer/sample", dependencies=[Depends(staff_only)])
def officer_add_sample() -> dict:
    return {"added": storage.add_sample()}


@app.delete("/api/officer/sample", dependencies=[Depends(staff_only)])
def officer_clear_sample() -> dict:
    storage.clear_sample()
    return {"ok": True}


@app.websocket("/ws")
async def voice(ws: WebSocket) -> None:
    await ws.accept()
    convo: Conversation | None = None
    session = ""
    is_demo = False
    cancelled: set[int] = set()

    async def send(reply: Reply, turn: int, heard: str = "", stt_ms: int | None = None, started: float | None = None):
        lines = await asyncio.to_thread(with_audio, reply.lines, convo.lang)
        if turn in cancelled:  # she interrupted: drop this reply
            return
        reply_ms = int((time.perf_counter() - started) * 1000) if started else None
        for l in reply.lines:
            storage.add_turn(session, "app", l["text"], l["en"], convo.facts, None, None, name=convo.name)
        if reply.result:
            storage.finish(session, reply.result["reason_id"], reply.result["title"]["en"])
            if "case" not in reply.result:  # once per answer, even if she says "repeat" afterwards
                reply.result["case"] = storage.new_case(session, convo.lang, reply.result, demo=is_demo)
        await ws.send_json({
            "type": "reply", "turn": turn, "session": session, "heard": heard, "lines": lines,
            "asking": reply.asking, "result": reply.result, "command": reply.command, "facts": convo.facts,
            "name": convo.name,  # her name if she said it: the letter page fills it in (only her own screen sees it)
            "timing": {"stt_ms": stt_ms, "reply_ms": reply_ms},
        })

    try:
        while True:
            msg = await ws.receive_json()
            kind = msg.get("type")
            turn = int(msg.get("turn", 0))
            if kind == "start":
                lang = msg.get("lang") if msg.get("lang") in LANGUAGES else "te"
                convo = Conversation(lang)
                is_demo = bool(msg.get("demo"))
                session = storage.new_session(lang, is_demo)
                await send(convo.greet(), turn)
            elif kind == "cancel":
                cancelled.add(turn)
            elif convo and kind == "silence":  # 8 s with no speech while waiting for her
                await send(convo.silence(), turn)
            elif convo and kind in ("audio", "text"):
                started = time.perf_counter()
                stt_ms = None
                if kind == "audio":
                    audio = speech_to_text.pcm16_to_float(base64.b64decode(msg["pcm"]))
                    text = await asyncio.to_thread(speech_to_text.transcribe, audio, convo.lang)
                    stt_ms = int((time.perf_counter() - started) * 1000)
                else:
                    text = str(msg.get("text", ""))[:500]
                if turn in cancelled:
                    continue
                if kind == "audio" and msg.get("app_said"):  # she talked over the app: drop its own words (echo)
                    without = understand.strip_echo(text, str(msg["app_said"])[:1000])
                    if without != text:
                        log.info("echo removed: %d of %d words", len(text.split()) - len(without.split()), len(text.split()))
                    text = without
                # interrupted: she spoke over the app before its last line (the app may carry on: see hear)
                reply = await asyncio.to_thread(convo.hear, text, bool(msg.get("interrupted")))
                storage.add_turn(session, "user", text, "", convo.facts, stt_ms,
                                 int((time.perf_counter() - started) * 1000), name=convo.name)
                await send(reply, turn, heard=text, stt_ms=stt_ms, started=started)
    except WebSocketDisconnect:
        pass


@app.middleware("http")
async def fresh_page(request, call_next):
    """The page itself is never cached, so a rebuilt app shows at once (no hard refresh). Its scripts have a hash in
    their name and can still be cached."""
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.endswith(".html"):
        response.headers["Cache-Control"] = "no-cache"
    return response


AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/audio", StaticFiles(directory=AUDIO_CACHE_DIR), name="audio")
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="web")
