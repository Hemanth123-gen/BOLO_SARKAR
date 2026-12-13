# Bolo-Sarkar · బోలో సర్కార్ · बोलो सरकार

**Find out why your pension is stuck, and exactly what to do, just by speaking Telugu, Hindi or English.**

A voice-first assistant for Andhra Pradesh's **NTR Bharosa pensions** (widow, old-age, disability). She explains her
problem in her own words; it asks only what is missing, tells her in plain speech **why** the pension is stuck,
**what to say** at the village secretariat, **which documents** to carry, and prints a **request letter** and a
**complaint** for her. Built for *Build for Bharat* (Scaler × Wispr Flow), theme: public infrastructure and civic services.

## Run it (one command)

```bash
docker compose up
```

Then open **http://localhost:8000** in Chrome or Edge and allow the microphone.

- No API keys, no `.env` file, no login, no GPU. Everything is open-source and runs on your machine.
- The first run downloads about 750 MB of models at fixed versions (checksums verified) and takes 5-15 minutes.
  After that it starts in seconds. If a download fails because of the network, run the same command again.
- **No microphone?** Press **Watch a demo**, or *Type instead*. **Don't speak Telugu or Hindi?** Choose **English** on the home page.
  The demo: a second voice speaks our real case
  aloud, and it goes through the real pipeline (speech → text → understanding → rules). The demo answers whatever
  the app actually asks, so it is not a recording.
- Works offline once built: nothing you say leaves the computer.

## Two parts: one for the people, one for the secretariat

**The people's screens** (`http://localhost:8000`) are made for users aged 60 to 90:
- Light, warm colours, dark text, big letters and big buttons. Every icon has a word next to it, and each screen has one main action.
- Each screen is in one language only (Telugu, Hindi or English). There are no English lines under the text and no technical numbers.
- **Bolo Sarkar**, a friendly avatar of a young woman in a teal saree, replaces the microphone button. Tap her to talk.
  Her face shows what is happening: smiling (*Tap me and talk*), a green glow (*I'm listening*), three dots (*Let me check*),
  her mouth moving (*Bolo Sarkar is speaking*) and sleepy eyes (*Tap me when you're ready*).
- **Home:** a picture of a grandfather and grandmother, *"Pension stopped? Just tell Bolo Sarkar"*, Bolo Sarkar, three big
  language buttons, then *Watch a demo*, *Type instead* and a *Noisy place? Hold to talk* switch.
- **Talking:** Bolo Sarkar at the top with what she is saying in a big speech bubble, *Question 2 of 5*, what the app
  understood as tick-mark tags, and the chat flowing down the page. Three big buttons stay at the bottom: *Say again*, *Start over*, *Stop*.
- **Answer:** one big card with a one-line answer and 3 numbered steps (documents to carry, where to go and what to say,
  when to go again), *Get my letter*, *Hear it again*, *Why this answer?*, and the case number in large print.
- The only link to the staff side is a small *For secretariat staff* link at the bottom of the home page.

**The officer dashboard** (`#/officer`) is a work screen for a laptop, with its own header and a link back:
- 4 boxes: total cases, open cases, cases due for follow-up (red when there are any) and fixed cases.
- **Cases**: a table with case number, date, language, reason, days open and status, plus search and filters.
  Click a case to see what the person said, the decision and why (from `rules.yaml`), the letter, a notes box and *Mark fixed*.
- **Follow-ups**: cases still not fixed after 15 days. **Reports**: a chart of the most common reasons, and a CSV download.
- Conversation log (`#/conversations`) is in the same staff header.

The voice pipeline (listening, interruptions, replies) is unchanged by the redesign. Pictures are drawn in code and
fonts are bundled, so everything works offline. Every word on screen exists in Telugu, Hindi and English.

## Why it exists

Our aunt has had no widow pension for 2 years. The office says *"your house mapping already shows one pension"*.
That pension belongs to her mother-in-law, who lives with another son. She cannot read the documents and does not
know what "house mapping" means, what to ask for, or what to carry. AP pays NTR Bharosa pensions to about 62 lakh
people; the ones stuck like her are the least able to fix it. A form or an app that needs reading is useless to her.
**She can explain everything by speaking, so the product is built around speaking.**

## What it covers: one scheme, 9 reasons a pension gets stuck

| # | Why it is stuck | What she is told to do |
|---|---|---|
| 1 | Household mapping shows another pensioner who lives elsewhere | Ask for household mapping correction |
| 2 | Husband's death certificate missing (widow) | Get the certificate first |
| 3 | Aadhaar not linked to the bank, so payment fails | Aadhaar seeding at the bank |
| 4 | Not 60 yet (old-age) | Ask about other pensions; apply at 60 |
| 5 | Fingerprint / eKYC fails | Ask for iris or face authentication, or a home visit |
| 6 | Pension stopped after re-verification | Ask for the reason in writing, then appeal |
| 7 | Moved to another village or town | Ask for pension transfer |
| 8 | SADAREM certificate missing or under 40% (disability) | Apply, or ask for reassessment |
| 9 | Rejected by an eligibility check (electricity, land, car, government job, income tax) with a wrong record | Ask for a re-check, carry proof |

Plus: another pensioner who *does* live with her (ask whether her category is an exception), and a safe fallback
(ask for the reason in writing) when nothing fits. Advice is deliberately general and safe: who to ask, what to ask
for, what to carry. We never state form numbers, fees or deadlines we cannot confirm.

All rules, questions and spoken lines live in [`backend/config/`](backend/config) as YAML. **Changing advice means
editing a file, not code.**

## How it works

```
Browser (React)                              One Docker container (Python, FastAPI, port 8000)
  mic → Silero VAD (0.6 s silence = done)  →  1. Speech to text   IndicConformer te/hi, Whisper base en (ONNX int8)
                                              2. Understand       keywords + fuzzy match, then a semantic layer
                                                                  (multilingual-e5-small) over knowledge.yaml → facts
                                              3. Conversation     which facts are still missing?
                                              4. Diagnose         fixed rules in rules.yaml
                                              5. Documents        what to say, checklist, letter, complaint
  plays reply, shows captions   ←             6. Save + speak     SQLite; pre-made audio (Piper)
                                              7. Case             case number + 15-day follow-up → officer view
```

- **Understands natural, long and mixed speech.** Keywords first (exact, under 1 ms). For anything they miss, a small
  open meaning model (multilingual-e5-small, MIT, ONNX int8, CPU) compares short pieces of what she said with several
  hundred example sentences in [`knowledge.yaml`](backend/config/knowledge.yaml) (Telugu, Hindi, English, mixed). It
  only accepts a clear match, never reads "not working" as yes, and never sets a fact that cannot apply to her pension
  type. Rules still make every decision. Ages are understood in any form ("62", "అరవై రెండు", "बासठ", "sixty two").
  Kill switch: `SEMANTIC=off`.
- **Talks like a person, not a form.** It answers what she actually says (her name, "can you hear me?", "I can't
  read", "the officers don't listen", "are you the government?", "do you need my Aadhaar?"), says back what it
  understood, shows empathy, varies its wording, and then gently returns to its question. A "yes" that answers a
  different point is not taken as the answer. Corrections after the answer ("no, she lives with my brother-in-law")
  update the answer.
- **Verified answers to common questions** in [`answers.yaml`](backend/config/answers.yaml): amounts, payment day,
  how to apply, age / documents, missed months, complaints, bribes. Each has its source and date. If it doesn't know,
  it says so and points to the secretariat; it never invents a helpline number.
- **Optional cloud fallback for small talk** ([`chat.py`](backend/app/chat.py)): with `ANTHROPIC_API_KEY` set in `.env`,
  anything the offline layers don't cover gets a short, warm reply from Claude in her language. It never gives
  pension facts or decisions (the rules do); only that one sentence is sent, with numbers and her name removed; and
  with no internet, an error, or no reply within `CHAT_TIMEOUT` seconds, the offline line is used. **Without a key
  the app is fully offline** (the default).
- **Honest when unsure.** If the answer rests on something she said she doesn't know, it says "most likely" and asks
  her to get it checked first. If a second reason also fits, the result lists it under "Also check".
- **Officer dashboard** (`#/officer`): every case with search and filters, case details with notes and *Mark fixed*, follow-ups after 15 days, a reasons report and CSV export.
- **Privacy**: her name and numbers of 4+ digits are hidden in the conversation log; conversations are deleted after
  `KEEP_DAYS` (default 30), cases stay (they hold no personal data). The log and officer view are open only on this
  laptop by default (`BIND=127.0.0.1`); set `OFFICER_PIN` before opening them to other devices. The PIN is a simple
  shared PIN, not user accounts. The case number is for this help centre only and is **not** sent to the government.
- **How I decided** (on the answer card): the facts she gave, the rule that matched and why, every other reason with
  the fact that ruled it out, and the average speech-to-text time. The real rule logic, made visible.
- **Silence**: 8 s of quiet while waiting for her: the question again in simpler words; a second silence: "tap the mic
  when you are ready", and the app pauses without losing anything she said.
- **Audit**: `docs/AUDIT.md` lists the weaknesses we found in our own app, what we fixed, and what we could not.
  No names, Aadhaar, bank or phone numbers are stored. "Show sample data" fills it with clearly labelled sample cases.
  Set the centre's name with `AREA=...`.

- **Asks only what is missing.** If she says everything in her first sentence, she gets the answer straight away.
- **Asks again once, in simpler words**, if an answer is unclear; then moves on instead of repeating.
- **Fills the letter by voice:** on the letter page, *Fill details by voice* asks for her name, village, the last 4
  digits of her Aadhaar and her phone number, one at a time. Each value is shown, read back and confirmed by
  "yes / no" (or a tap), and can always be typed or corrected. Only the value goes in the box: "My village name is
  Nellore", "నేను నెల్లూరులో ఉంటాను" and "मैं नेल्लोर से हूँ" all give *Nellore*. She can answer over the question or
  say "yes" over the read-back (it stops talking at once), and correct it in one go: "No, it's Kavali" fills *Kavali*
  and reads it back. "I don't know" leaves the box for later. The details belong to one case: a new conversation
  starts with empty boxes (her name filled in if she said it while talking, then read back to confirm). A phone number
  is checked (10 digits, starts with 6-9; "+91" / "0" in front removed). Numbers spoken as words (తొమ్మిది ఎనిమిది / नौ आठ)
  become digits; only the last 4 Aadhaar digits are ever kept. The values stay in the browser and are never stored
  on the server. Empty boxes print as blank lines to fill by hand.
- **Interruptions:** speak while it is talking and it stops at once. Voice commands: *మళ్ళీ చెప్పండి / फिर से बोलिए*
  (repeat), *ఆపండి / रुकिए* (stop), *మొదటి నుంచి / शुरू से* (start over). Her first words after cutting in are kept,
  and a short "hmm" / "okay" / "అవును" said over it does not stop it: it carries on from the same line.
- **Switch language by voice:** *ఇంగ్లీష్ లో మాట్లాడండి*, *हिंदी में बोलिए* or "speak in Telugu" mid-conversation
  switches the whole app. Asking "do you know English?" is answered, not treated as a switch.
- **Never a dead end:** off-topic, rude, "what?", "I have no problem", a relative's pension, "my pension is coming"
  each get a short, kind answer and an invitation to say her problem.
- **Never searches the web during a conversation** (the optional small-talk reply above is not a search and never
  carries facts): it would add 0.5-3 s per turn, need API keys, risk unofficial
  answers about a widow's pension, fail on weak village internet, and send her details outside. Rules are a local copy
  read instantly; updating them is a separate step (edit the YAML; in a pilot, an admin page or scheduled sync).

## Speed (measured)

Reply starts about **0.9 s** after she stops speaking on a 4-core laptop, **1.1-1.3 s** on 2 cores.
Measured in Docker with no GPU. The key fix: ONNX Runtime threads are set to the container's CPU limit (it otherwise
starts one thread per host core, and they fight): speech-to-text 0.85 → 0.31 s, speech synthesis 0.70 → 0.14 s.
Every fixed reply is turned into audio at build time, so it plays instantly. Each turn's timing is logged on the
**Conversations** page.

| Choice | Measured | Rejected alternatives (measured) |
|---|---|---|
| IndicConformer te/hi ONNX int8 | 6% characters wrong; 0.3-0.5 s per short answer | Whisper small: wrong script, 44 s · Whisper large-v3-turbo: 11 s, 33% wrong · Vosk Telugu: 81% wrong |
| Keywords + semantic layer for understanding | On 20 fresh held-out sentences: facts found 70% → 87% (keywords alone → with the semantic layer) with 0 wrong facts (was 3 before the 13 Dec audit, see docs/AUDIT.md); about 20 ms per sentence. 559 automated tests pass; all 166 cases in `scripts/run_test_cases.py` pass | Local LLMs (Qwen 2.5 1.5B / 3B): 7-14 s, 1-4 of 10 facts right |
| Piper voices | 0.1-0.3 s per sentence; 97-98% heard back correctly | Indic Parler-TTS / AI4Bharat originals need a Hugging Face login |

## Tests

```bash
docker compose run --rm bolo-sarkar sh -c "pip install -q pytest httpx && python -m pytest -q tests"
```

Covers every stuck-pension reason in Telugu, Hindi and English, the real case said in one breath, off-script talk
(off-topic, rude, "what?", "I have no problem", "hmm" over the app), switching language by voice, unclear answers, voice commands, and the
letter helper (spoken numbers, names, yes / no confirmation, the letter details sentence), ages, the semantic layer,
"most likely" answers, cases and the officer API.

Run the finale test cases and off-script edge cases as text (prints every turn, PASS / FAIL each):

```bash
docker compose exec bolo-sarkar python scripts/run_test_cases.py -q
```

Measure understanding (keywords only vs with the semantic layer):

```bash
docker compose exec bolo-sarkar python scripts/evaluate_understanding.py tests/data/semantic_fresh.yaml -v
```

## Project layout

```
backend/
  app/           main.py (server) · speech_to_text · understand · semantic · numbers · conversation · chat (optional) · diagnose · documents · text_to_speech · storage
  config/        facts.yaml (questions + words) · knowledge.yaml (example sentences) · answers.yaml (verified answers) · rules.yaml (9 reasons, letters) · lines.yaml · demo.yaml
  scripts/       download_models.py (fixed versions + checksums) · pregenerate_audio.py
  tests/
frontend/src/    App · useVoice (mic, turns, interruptions) · screens (Talk, Avatar, Couple, ResultCard, Letter, Conversations, Officer) · redesign.css
```

## Models and licences

| Model | Use | Licence |
|---|---|---|
| [AI4Bharat IndicConformer Telugu / Hindi (ONNX export)](https://huggingface.co/OpenVoiceOS/ai4bharat-indicconformer-te-onnx) | Speech to text | MIT |
| [Piper](https://github.com/rhasspy/piper) voice `te_IN-padmavathi-medium` | Telugu replies | CC-BY-4.0 (IndicVoices-R) |
| Piper `hi_IN-pratham-medium` (replies), `hi_IN-priyamvada-medium` (Hindi demo voice) | Hindi | CC-BY-NC-SA 4.0: **non-commercial** |
| Piper `te_IN-maya-medium` | Telugu demo voice | IIT Madras IndicTTS licence |
| [Whisper base (ONNX int8 export)](https://huggingface.co/istupakov/whisper-base-onnx) | English speech to text | Apache-2.0 |
| Piper `en_GB-alba-medium` | English replies | CC-BY-4.0 |
| Piper `en_US-hfc_female-medium` | English demo voice | CC-BY-NC-SA 4.0: **non-commercial** |
| [Silero VAD](https://github.com/snakers4/silero-vad) via `@ricky0123/vad-web` | End of speech, in the browser | MIT |
| [multilingual-e5-small (ONNX int8 export)](https://huggingface.co/Xenova/multilingual-e5-small) | Semantic layer (meaning matching) | MIT |

The Hindi voices and the English demo voice are non-commercial; before any launch they will be replaced with recorded or commercially licensed voices.

## Limits (honest)

- It explains and prepares the right request; it **cannot change the government record**. An official still has to act.
  The request letter and the 15-day complaint are how she pushes for that.
- Checking her actual pension record would need an official government partnership: a next step, not this prototype.
- Speech recognition can mishear in noisy places; the screen always shows what was heard, and she can repeat or type.

## Next steps

Phone call and WhatsApp voice notes, admin page for rules, more schemes, more languages, SMS reminders,
a one-mandal pilot with village volunteers (targets: 200 users, 70% finish by voice alone).
