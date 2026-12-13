# Bolo-Sarkar: full context for whoever continues this project

Updated 13 Dec 2026 (finale day). Read this first, then `README.md`, then `docs/AUDIT.md`.
If you use Claude Code, `CLAUDE.md` in the project root points it here automatically.

---

## 1. What the project is

**Bolo-Sarkar** ("speak, government") is a voice-first helper for **Andhra Pradesh NTR Bharosa pensions**
(old-age, widow, disability). An elderly person speaks naturally in **Telugu, Hindi or English**. The app:

1. asks only the questions it still needs (by voice),
2. decides **which of 9 known reasons** is blocking the pension, using fixed rules (no AI guessing),
3. says what to tell the village secretariat, which documents to carry,
4. gives a **request letter** and a **complaint letter** (filled by voice, ready to print),
5. creates a **case number** with a 15-day follow-up date, shown in an **officer view** for staff.

Origin: a team member's aunt, a widow who got no pension for 2 years because her mother-in-law's pension was
mapped to the same household.

Scope: AP pension scheme only. It is **not** connected to any government system, does **not** submit anything to
the government, does **not** work on keypad phones, and is **not** production-ready. Never claim otherwise.

## 2. The hackathon

- Scaler × Wispr Flow **"Build for Bharat"** hackathon. **Finale: Sat 13 Dec 2026**, on campus.
  Team "Voice Attendance" (2 people). GitHub: `Hemanth123-gen/bolo-sarkar`. Goal: top 3.
- **Round 1 (mentors):** Build depth 50% · Live reliability 20% (they try it off-script) · Voice-first flow 15% ·
  User fit for voice 15%.
- **Round 2 (jury, top 15):** Problem & market · Competitive edge & adoption · Technical depth · Risks (25% each).
- Do **not** say the team used Wispr Flow (it didn't).

## 3. Where things are

| What | Where |
|---|---|
| Code | `https://github.com/Hemanth123-gen/bolo-sarkar` |
| Working branch | **`finale`**. Latest commit `f53b73d` (audit fixes). |
| `main` | Older version (up to `98fdc96`). The last instructions said: **do not modify `main`.** |
| Other branches | `fiale222`, `switch`, `origin/version1`: old experiments, ignore them. |
| Docs outside git (on the original laptop, `C:\Users\gener\Documents\`) | `Bolo-Sarkar_Demo_Script.md` (demo + jury Q&A), `Bolo-Sarkar_Finale_Test_Cases.pdf` (~108 test cases), pitch deck, architecture PDF, user testing guide, video script, thumbnails. Ask the owner to send them. |
| Old live demo | `https://hemanthdfdgh-bolo-sarkar.hf.space`: an **old** version, not updated. |

Get the code:
```
git clone -b finale https://github.com/Hemanth123-gen/bolo-sarkar.git
```
(The owner must push `finale` first: `git push origin finale`. Until then GitHub may have an older `finale`.)

## 4. How to run it

Only **Docker Desktop** is needed. No API keys, no `.env`, no GPU, no internet after the build.

```
docker compose up -d --build      # first build downloads the models: 10-20 min
```
Open **http://localhost:8000** in Chrome or Edge, allow the microphone. Wait until `http://localhost:8000/api/health`
shows `"ready": true`.

- English subtitles under every line: `http://localhost:8000/?subs=1`
- Officer view: `#/officer` · Conversation log: `#/conversations` · Letter: `#/letter`
- "Play demo case" button: a second voice plays the aunt's case through the real pipeline.
- Stop: `docker compose down`. **Wipe all test cases and conversations** (do this before a demo):
  `docker compose down -v` then `docker compose up -d` (this deletes the saved data volume `bolo-data`).

Optional settings (copy `.env.example` to `.env`; **never commit `.env`**):
`BIND` (127.0.0.1 = this laptop only; 0.0.0.0 = other devices), `OFFICER_PIN` (set one before using 0.0.0.0),
`KEEP_DAYS` (default 30), `AREA` (centre name), `SEMANTIC=off` (keywords only), `ANTHROPIC_API_KEY` (optional cloud
small-talk reply; without it the app is fully offline).

## 5. How it works (one voice turn)

```
Browser mic (Silero VAD finds when she stops, 0.6 s wait)
  → /ws WebSocket (backend/app/main.py)
  → speech to text: AI4Bharat IndicConformer (te, hi), Whisper base (en), ONNX int8 on CPU
  → understanding: keywords (config/facts.yaml) → age reader (numbers.py) → meaning layer
       (multilingual-e5-small over config/knowledge.yaml, strict: threshold 0.92, margin 0.03) → safety checks
  → conversation.py: remembers facts, answers side-talk, asks only what is missing, handles corrections
  → diagnose.py + config/rules.yaml: fixed rules pick the reason (the ONLY place decisions are made)
  → documents.py: answer, checklist, letters → text_to_speech.py (Piper voices, fixed lines pre-recorded)
  → back to the browser; case saved in SQLite (/data/bolo-sarkar.db)
```

Stack: FastAPI + Uvicorn, SQLite, React 19 + Vite + TypeScript, one Docker image, models pinned with checksums.
Rejected on purpose: local LLMs (7-14 s per reply, 1-4 of 10 facts right). No paid services needed.

The file-by-file guide is in `README.md` ("Project layout"); short version:
- `backend/app/`: code (main, speech_to_text, understand, semantic, numbers, conversation, diagnose, documents,
  form = letter by voice, text_to_speech, storage, chat = optional cloud reply, content, settings).
- `backend/config/`: **all words, questions, rules and answers in YAML** (edit these, not code, to change wording):
  `rules.yaml` (9 reasons), `facts.yaml` (questions + answer words), `lines.yaml` (everything else said + word lists),
  `answers.yaml` (checked FAQ answers with source and date), `knowledge.yaml` (example sentences), `demo.yaml`.
- `backend/tests/`: pytest. `backend/scripts/`: model download, audio pre-recording, test cases, accuracy, latency.
- `frontend/src/`: `App.tsx`, `useVoice.ts` (talks to the server), `screens/` (Talk, ResultCard, Letter, Officer,
  Conversations), `voice/` (mic, one-answer listening, audio), `i18n.ts` (all labels in 3 languages), `staff.ts`.

## 6. Current status (measured 13 Dec, after the audit)

| Check | Result |
|---|---|
| Automated tests | **506 pass** |
| Conversation cases (`run_test_cases.py`, incl. the finale PDF cases + off-script) | **166 / 166** |
| 20 unseen sentences, understanding | 87% of facts found, **100% precision (0 wrong facts)** |
| 38 eval sentences | 94% found, 96% precision |
| Live speed (real speech) | reply ~0.5-0.6 s on average (+0.6 s end-of-speech wait) |

Done on finale day:
- Letter filled by voice: only the value goes in the box; she can talk over the app and correct it; noise and the
  app's own voice are ignored; it never says "ready" with empty boxes; details belong to one case.
- Self-audit (`docs/AUDIT.md`), with fixes:
  - "I am not a widow" no longer counts as widow; a relative's pension is not taken as hers;
  - salary, bill and bus questions get no pension answer; "sorry, I am 55" corrects the age;
  - her name is hidden in the stored log; old conversations are deleted after `KEEP_DAYS`;
  - optional staff PIN; the case card says the case is **not** sent to the government.

Added later on finale day (from the upgrade guide): a **"How I decided"** panel on the answer card (rule matched,
reasons ruled out and by which fact) and **silence handling** (8 s: ask again in simpler words; second silence: pause,
tap the mic to resume).

## 7. Open items (what to do next)

1. **Owner pushes `finale`** (`git push origin finale`). Whether `finale` should be merged into `main` is the
   owner's decision; it has not been done.
2. Before the demo: `docker compose down -v` then `up -d` to clear test cases; test with Wi-Fi off; headset mic.
3. Not checked in a browser yet: the staff PIN prompt (`OFFICER_PIN`). The server side has tests.
4. Known gaps (also in `docs/AUDIT.md`):
   - hypothetical questions ("what if my fingerprint does not work?") are still read as her case;
   - "my wife died" is treated like the widow case (no widower rule);
   - noisy rooms and strong dialects are not measured on field audio.
5. Pension facts in `config/answers.yaml` were checked on 11 Dec 2026, with sources:
   - ₹4,000 old-age/widow, ₹6,000 disability (G.O.Ms.No.43);
   - paid on the 1st of the month at home;
   - arrears: medium confidence;
   - no helpline number is given, because it is unconfirmed.
   **Never change these without a source.** Flag anything unverified instead.
6. Optional: a cloud key in `.env` to test the small-talk fallback (`CHAT_MODEL`, default `claude-opus-5-5`).
7. Optional: update the old Hugging Face Space, but only with the owner's OK.

## 8. Rules to keep following

- Work on `finale`. **Do not modify `main`.** Only the owner pushes to GitHub.
- Never commit `.env`, keys or model files. Don't paste tokens into chats.
- Don't install packages on your computer: everything runs in Docker.
- Keep Telugu, Hindi and English working; keep the AP pension scope; keep the 0.6 s end-of-speech wait.
- Rules decide answers; no AI may invent pension rules, amounts, procedures or sources.
- Don't change test expectations just to make tests pass; don't hide failing tests.
- Don't claim government integration, keypad/IVR support, production readiness, or that a case is submitted to the
  government.
- Explain things simply: the owner prefers plain, short explanations.

## 9. Testing commands

```
# all automated tests (inside Docker)
docker compose run --rm bolo-sarkar sh -c "pip install -q pytest httpx && python -m pytest -q tests"

# with the app running (docker compose up -d):
docker compose exec bolo-sarkar python scripts/run_test_cases.py -q
docker compose exec bolo-sarkar python scripts/evaluate_understanding.py tests/data/semantic_fresh.yaml -v
docker compose exec bolo-sarkar python scripts/check_latency.py
```
After changing backend code, rebuild with `docker compose up -d --build` (the app runs the code baked into the image).
On Windows Git Bash, prefix `docker` commands that contain `/app/...` paths with `MSYS_NO_PATHCONV=1`.
