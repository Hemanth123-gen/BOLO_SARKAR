"""SQLite storage: every conversation turn (Conversations page) and every finished case (officer dashboard).

Privacy: no names, Aadhaar, bank or phone numbers are stored. A case keeps only the reason, the pension type,
the language, the area of this centre, the follow-up date and its status. In the conversation log, numbers of 4+
digits and her name are hidden, and conversations are deleted after KEEP_DAYS days.
"""
import json
import random
import sqlite3
import string
import threading
import time
import uuid

from .settings import AREA, DATA_DIR, KEEP_DAYS

FOLLOW_UP_DAYS = 15

_lock = threading.Lock()
_db: sqlite3.Connection | None = None


def db() -> sqlite3.Connection:
    global _db
    if _db is None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        _db = sqlite3.connect(DATA_DIR / "bolo-sarkar.db", check_same_thread=False)
        _db.row_factory = sqlite3.Row
        _db.executescript(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY, lang TEXT, started_at REAL, demo INTEGER DEFAULT 0,
                reason_id TEXT, reason_title TEXT);
            CREATE TABLE IF NOT EXISTS turns (
                id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, at REAL, speaker TEXT,
                text TEXT, en TEXT, facts TEXT, stt_ms INTEGER, reply_ms INTEGER);
            CREATE TABLE IF NOT EXISTS cases (
                id TEXT PRIMARY KEY, session_id TEXT, created_at REAL, lang TEXT, area TEXT, pension_type TEXT,
                reason_id TEXT, likely INTEGER DEFAULT 0, follow_up REAL, status TEXT DEFAULT 'open',
                demo INTEGER DEFAULT 0, sample INTEGER DEFAULT 0, notes TEXT DEFAULT '');
            """
        )
        # Older databases (before the officer notes box): add the column, keep every case.
        if "notes" not in [r[1] for r in _db.execute("PRAGMA table_info(cases)").fetchall()]:
            _db.execute("ALTER TABLE cases ADD COLUMN notes TEXT DEFAULT ''")
            _db.commit()
    return _db


def new_session(lang: str, demo: bool = False) -> str:
    sid = uuid.uuid4().hex[:12]
    with _lock:
        db().execute("INSERT INTO sessions (id, lang, started_at, demo) VALUES (?, ?, ?, ?)", (sid, lang, time.time(), int(demo)))
        db().commit()
    return sid


def hide_numbers(text: str) -> str:
    """Aadhaar, phone and bank numbers never go into the log: a number of 4+ digits, or 4+ number words in a row
    ("నైన్ ఎయిట్ ఫోర్ సెవెన్"), becomes "••••". Short numbers (an age, "two years") stay."""
    from .form import DIGIT_WORDS, NATIVE_DIGITS  # here: form imports modules that import this one
    words = {w for lang in DIGIT_WORDS.values() for w in lang}

    def digits(token: str) -> int:
        core = token.strip(".,;:!?-()")
        if core.lower() in words:
            return 1
        n = sum(c.isdigit() or c in NATIVE_DIGITS for c in core)
        return n if core and n == len(core.replace("-", "")) else 0

    tokens, out, run = text.split(), [], []
    for token in tokens + [""]:
        if token and digits(token):
            run.append(token)
            continue
        if run:
            out += ["••••"] if sum(digits(t) for t in run) >= 4 else run
            run = []
        if token:
            out.append(token)
    return " ".join(out)


def hide_name(text: str, name: str | None) -> str:
    """Her name never goes into the log: "నా పేరు లక్ష్మి" -> "నా పేరు [name]" (also in the app's greeting back)."""
    if not name or not text:
        return text
    import re
    return re.sub(re.escape(name), "[name]", text, flags=re.IGNORECASE)


def add_turn(session_id: str, speaker: str, text: str, en: str = "", facts: dict | None = None,
             stt_ms: int | None = None, reply_ms: int | None = None, name: str | None = None) -> None:
    if speaker == "user":
        text = hide_numbers(text)
    text, en = hide_name(text, name), hide_name(en, name)
    with _lock:
        db().execute(
            "INSERT INTO turns (session_id, at, speaker, text, en, facts, stt_ms, reply_ms) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (session_id, time.time(), speaker, text, en, json.dumps(facts or {}, ensure_ascii=False), stt_ms, reply_ms),
        )
        db().commit()


def finish(session_id: str, reason_id: str, title: str) -> None:
    with _lock:
        db().execute("UPDATE sessions SET reason_id = ?, reason_title = ? WHERE id = ?", (reason_id, title, session_id))
        db().commit()


def list_sessions(limit: int = 50) -> list[dict]:
    rows = db().execute(
        """SELECT s.*, COUNT(t.id) AS turns, AVG(t.reply_ms) AS avg_reply_ms
           FROM sessions s LEFT JOIN turns t ON t.session_id = s.id
           GROUP BY s.id HAVING turns > 1 ORDER BY s.started_at DESC LIMIT ?""",
        (limit,),
    ).fetchall()
    return [dict(r) for r in rows]


def forget_old(days: int = KEEP_DAYS) -> int:
    """Delete conversations older than `days` (what she said, and the app's replies). Cases stay: they hold no
    personal data and the officer needs them for follow-ups. Returns how many conversations were deleted."""
    if days <= 0:
        return 0
    cutoff = time.time() - days * 86400
    with _lock:
        old = [r[0] for r in db().execute("SELECT id FROM sessions WHERE started_at < ?", (cutoff,)).fetchall()]
        db().executemany("DELETE FROM turns WHERE session_id = ?", [(s,) for s in old])
        db().execute("DELETE FROM sessions WHERE started_at < ?", (cutoff,))
        db().commit()
    return len(old)


def get_turns(session_id: str) -> list[dict]:
    rows = db().execute("SELECT * FROM turns WHERE session_id = ? ORDER BY id", (session_id,)).fetchall()
    return [{**dict(r), "facts": json.loads(r["facts"] or "{}")} for r in rows]


# ---------------------------------------------------------------- cases (officer dashboard)

def _case_id() -> str:
    return "BS-" + "".join(random.choices(string.ascii_uppercase.replace("O", "").replace("I", "") + "23456789", k=6))


def new_case(session_id: str, lang: str, result: dict, demo: bool = False) -> dict:
    """A finished conversation becomes a case with a follow-up date. Returns {"id", "follow_up"} for the page."""
    now = time.time()
    follow_up = now + FOLLOW_UP_DAYS * 86400
    with _lock:
        for _ in range(5):  # a clash of two random ids is very rare: then simply take another one
            cid = _case_id()
            try:
                db().execute(
                    "INSERT INTO cases (id, session_id, created_at, lang, area, pension_type, reason_id, likely,"
                    " follow_up, demo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (cid, session_id, now, lang, AREA, result.get("facts", {}).get("pension_type", "unknown"),
                     result["reason_id"], int(bool(result.get("likely"))), follow_up, int(demo)))
                break
            except sqlite3.IntegrityError:
                continue
        db().commit()
    return {"id": cid, "follow_up": time.strftime("%Y-%m-%d", time.localtime(follow_up))}


def _count(column: str) -> list[dict]:
    rows = db().execute(f"SELECT {column} AS key, COUNT(*) AS n FROM cases GROUP BY {column} ORDER BY n DESC").fetchall()
    return [dict(r) for r in rows]


def officer_summary() -> dict:
    now = time.time()
    total = db().execute("SELECT COUNT(*) FROM cases").fetchone()[0]
    resolved = db().execute("SELECT COUNT(*) FROM cases WHERE status = 'resolved'").fetchone()[0]
    due = db().execute(
        "SELECT * FROM cases WHERE status = 'open' AND follow_up <= ? ORDER BY follow_up LIMIT 50", (now + 2 * 86400,)
    ).fetchall()
    recent = db().execute("SELECT * FROM cases ORDER BY created_at DESC LIMIT 20").fetchall()
    by_area_reason = db().execute(
        "SELECT area, reason_id, COUNT(*) AS n FROM cases GROUP BY area, reason_id ORDER BY area, n DESC"
    ).fetchall()
    has_sample = db().execute("SELECT COUNT(*) FROM cases WHERE sample = 1").fetchone()[0] > 0
    return {
        "total": total, "resolved": resolved, "open": total - resolved,
        "by_reason": _count("reason_id"), "by_area": _count("area"), "by_type": _count("pension_type"),
        "by_area_reason": [dict(r) for r in by_area_reason],
        "due": [dict(r) for r in due], "recent": [dict(r) for r in recent], "has_sample": has_sample,
    }


def set_status(case_id: str, status: str) -> bool:
    with _lock:
        cur = db().execute("UPDATE cases SET status = ? WHERE id = ?", (status, case_id))
        db().commit()
    return cur.rowcount > 0


def get_case(case_id: str) -> dict | None:
    row = db().execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
    return dict(row) if row else None


def set_notes(case_id: str, notes: str) -> bool:
    """The officer's own note on a case. Long numbers are hidden, like in the conversation log."""
    with _lock:
        cur = db().execute("UPDATE cases SET notes = ? WHERE id = ?", (hide_numbers(notes)[:2000], case_id))
        db().commit()
    return cur.rowcount > 0


def all_cases() -> list[dict]:
    return [dict(r) for r in db().execute("SELECT * FROM cases ORDER BY created_at DESC").fetchall()]


# Sample data for showing the dashboard before a real pilot. Always marked sample=1 and labelled on screen.
SAMPLE_AREAS = ["Sample mandal A", "Sample mandal B", "Sample mandal C"]
SAMPLE_REASONS = {"mapping_correction": 30, "aadhaar_seeding": 20, "ekyc_failure": 16, "death_certificate": 10,
                  "stopped_after_verification": 9, "transfer_after_move": 6, "sadarem_certificate": 5,
                  "age_not_reached": 4, "household_rule": 3, "eligibility_check": 12, "ask_written_reason": 7}
TYPE_FOR = {"death_certificate": "widow", "sadarem_certificate": "disability", "age_not_reached": "old_age"}


def add_sample(n: int = 80, seed: int = 7) -> int:
    rnd = random.Random(seed)
    now = time.time()
    reasons, weights = zip(*SAMPLE_REASONS.items())
    with _lock:
        for _ in range(n):
            reason = rnd.choices(reasons, weights)[0]
            created = now - rnd.uniform(0, 30) * 86400
            ptype = TYPE_FOR.get(reason) or rnd.choices(["widow", "old_age", "disability"], [5, 4, 1])[0]
            status = "resolved" if rnd.random() < 0.3 else "open"
            db().execute(
                "INSERT INTO cases (id, session_id, created_at, lang, area, pension_type, reason_id, likely, follow_up,"
                " status, sample) VALUES (?, '', ?, ?, ?, ?, ?, ?, ?, ?, 1)",
                (_case_id(), created, rnd.choice(["te", "te", "te", "hi", "en"]), rnd.choice(SAMPLE_AREAS), ptype, reason,
                 int(rnd.random() < 0.15), created + FOLLOW_UP_DAYS * 86400, status))
        db().commit()
    return n


def clear_sample() -> None:
    with _lock:
        db().execute("DELETE FROM cases WHERE sample = 1")
        db().commit()
