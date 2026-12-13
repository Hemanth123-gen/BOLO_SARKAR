# Bolo-Sarkar finale audit (13 Dec 2026)

A strict self-review against the finale criteria: what was really wrong, what we fixed, what we could not.
Every "wrong" below was reproduced by running the real code (keywords + semantic layer), not assumed.

## 1. Baseline (before any change)

| Check | Result |
|---|---|
| Automated tests (`pytest`) | 452 passed |
| Conversation cases (`scripts/run_test_cases.py`) | 166 / 166 |
| Understanding, 20 unseen sentences (`semantic_fresh.yaml`) | keywords 94% precision / 70% found; with semantic 87% / 87% (3 wrong facts) |
| Understanding, 38 sentences (`semantic_eval.yaml`) | keywords 97% / 58%; with semantic 96% / 94% |
| Audit probe: 75 off-script inputs (off-topic, negation, relatives, questions, corrections, unsupported) | 19 wrong interpretations (below) |

## 2. Confirmed weaknesses and feasibility

Severity: Critical = wrong advice or a wrong fact said back to her; High = visible mistake in a live demo;
Medium = awkward but recoverable; Low = hygiene.

### Priority 1: understanding and diagnosis accuracy

| # | Issue (reproduced) | Evidence | Severity | Correction | Feasibility | Risk | Effort | Benefit |
|---|---|---|---|---|---|---|---|---|
| 1.1 | "I am not a widow" / "నేను వితంతువును కాదు" / "मैं विधवा नहीं हूँ" → widow; the app says "the husband has passed away" | `understand.extract`: negation guard only for yes/no facts; `semantic.find` also takes it | Critical | Negation check for pension types (word before in en/hi, copula after in te/hi), only when the matched words are not "... pension" ("no widow pension" is a problem, not a denial) | Possible | Real widow sentences dropped: covered by the 166 cases + evals | 1 h | Build depth, Reliability |
| 1.2 | "I don't have any disability, I am 67" → disability pension | same | Critical | same | Possible | same | (in 1.1) | same |
| 1.3 | "My mother-in-law gets the widow pension and lives with us" → HER type = widow, and an answer is given at once without asking her type | `extract`: the type word belongs to the relative's clause | Critical | If someone else gets a pension in this sentence, the pension type is read only from clauses without a relative word | Possible | Helpers speaking for a mother ("it's for my mother, she is a widow"): kept, since that clause has no "gets" relative | 1 h | Build depth |
| 1.4 | "My mother gets old age pension, I am a widow" → old age (hers is widow) | same | Critical | same | Possible | same | (in 1.3) | same |
| 1.5 | Age alone ("నా వయసు యాభై ఎనిమిది", "मेरी उम्र बासठ साल है") → semantic layer guesses old-age pension; in Telugu a final answer ("not 60 yet") is given to a 58-year-old who may be a widow | `semantic.find` (age examples labelled old_age) | Critical | The semantic layer may set old-age only with an old-age word; an age alone never sets the type | Possible | Recall on the eval set may drop: measured | 30 min | Build depth |
| 1.6 | "My fingerprint is working fine" / "వేలిముద్ర పడుతోంది" → "they said the fingerprint is not working" | `extract`: keyword "fingerprint" → office_said=ekyc | High | Drop office_said=ekyc when the same sentence says the fingerprint works; add the Telugu/Hindi "it works" phrases | Possible | Low | 30 min | Reliability |
| 1.7 | "No one else in my house gets a pension" → someone else gets a pension | keyword match inside a "no one" sentence | High | "no one / nobody / koi nahi" before the match = no | Possible | Low | 20 min | Reliability |
| 1.8 | Hindi "किसी और को पेंशन नहीं मिलती" → "the office gave no reason" | keyword "नहीं" for office_said=none | Medium | office_said=none needs an office / reason word | Possible | Low | 20 min | Reliability |
| 1.9 | Off-topic questions get pension answers: "when will I get my salary", "బస్సు ఎప్పుడు వస్తుంది", "मेरी तनख्वाह कब आएगी" → payment-day answer; "how much money do I have in the bank", "how much is my electricity bill" → amount answer (the bill also starts pension questions) | `small_talk` keyword pieces ("when will i get", "ఎప్పుడు వస్తుంది") and semantic intent | High | A pension answer (amount / payment day) needs a pension word, or a short question with no other-topic word; questions about bills / salary / bus / bank balance without a pension word are off-topic, not facts | Possible | "How much will I get?" mid-conversation still works (short, no other topic) | 1 h | Reliability, User fit |
| 1.10 | Questions taken as statements: "how much is the widow pension?" → answer, then "Oh, that is really hard… the husband has passed away" | `Conversation.hear`: a fact from a question is acknowledged like a statement | Medium | Keep the fact, but no empathy line and no "the husband has passed away" ack for a question | Possible | Low | 30 min | User fit |
| 1.11 | "What if my fingerprint does not work?" (hypothetical) → treated as her case | `extract` | Medium | Not fixed: a hypothetical and a real report often use the same words; the app says back what it understood, so she can correct it | Partially possible (say-back exists) | — | — | — |
| 1.12 | Pension facts can go stale | `answers.yaml` has source + checked date | Medium | No silent changes. Flagged for manual re-verification before any pilot (amounts: G.O.Ms.No.43, 2024; payment day: press, Sep 2026; arrears: minister's statement, medium confidence) | Not possible to verify offline today | — | — | Risks |

### Priority 2: conversation reliability

| # | Issue | Evidence | Severity | Correction | Feasibility | Effort |
|---|---|---|---|---|---|---|
| 2.1 | "Thank you" mid-conversation ends it | `hear`: `thanks` ends only after the answer | — | Already correct (re-tested in te/hi/en) | No change | — |
| 2.2 | "Sorry, I am 55" after "I am 65" is ignored: the earlier age stays | `hear`: known facts are never overwritten unless asked | High | A new value for a known fact, with a correction word (sorry / actually / no / wait / కాదు / అసలు / नहीं / असल में), or a new age number, replaces it and says "corrected" | Possible | 45 min |
| 2.3 | "No wait, my husband is alive" after a widow case is ignored | same | High | "husband is alive" contradicts widow: the type is asked again | Possible | (in 2.2) |
| 2.4 | "My name is spelled wrong in the pension list" → "Hello Spelled." | `understand.find_name` | High | Words that cannot be a name (spelled, wrong, written, missing, not, in…) are rejected | Possible | 15 min |
| 2.5 | Two problems in one sentence ("my pension stopped and my mother's also") | `hear` handles one case at a time | Low | Not changed: after the first answer, "my mother's pension…" starts a new case (tested) | No change | — |
| 2.6 | Unsupported problems (half amount, money to another account, volunteer took money) | fall back to asking the type, then "ask for the reason in writing" | Low | Acceptable safe fallback; volunteer/bribe already answered | No change | — |

### Priority 3: voice

| # | Issue | Severity | Status |
|---|---|---|---|
| 3.1 | Letter by voice: noise / own voice counted as failed tries; "ready" said with empty boxes | High | Fixed earlier today (page test with recorded answers) |
| 3.2 | Recogniser spelling variants (गाव/गांव, doubled vowel signs, "न ही") | Medium | Fixed earlier today for the letter; conversation uses `heard_as` |
| 3.3 | Noisy rooms, strong dialects | Medium | Not possible to fix properly without recorded field data; the app says back what it heard and lets her correct or type |
| 3.4 | Latency | — | Re-measured after changes (section 4) |

### Priority 4: privacy and security

| # | Issue | Evidence | Severity | Correction | Feasibility | Effort |
|---|---|---|---|---|---|---|
| 4.1 | Conversation log keeps her words, including her name and village (numbers of 4+ digits are already hidden) | `storage.add_turn`, table `turns` | High | Her name is replaced by "[name]" before storing; a "my name is …" sentence never stores the name | Possible | 30 min |
| 4.2 | The log is kept forever | `storage` | Medium | Conversations older than `KEEP_DAYS` (default 30) are deleted at start-up and once a day; cases (no personal data) stay | Possible | 30 min |
| 4.3 | Conversations and officer pages / APIs have no login; anyone who can reach the server can read the log and change case status | `main.py` `/api/conversations*`, `/api/officer*` | High when `BIND=0.0.0.0` | Default stays "this laptop only" (127.0.0.1). New optional `OFFICER_PIN`: when set, these APIs need the PIN and the pages ask for it | Partially possible: a PIN is not real user accounts, roles or audit logs | 1 h |
| 4.4 | Secrets | `.gitignore` and `.dockerignore` exclude `.env`; no key in git history (checked) | — | No change needed | — | — |
| 4.5 | CSV export | only case id, date, area, language, type, reason, status | — | No personal data: no change | — | — |
| 4.6 | Letter details | never sent to be stored; server logs only the kind of answer | — | Fixed earlier today | — | — |

### Priority 5: accessibility

| # | Issue | Status |
|---|---|---|
| 5.1 | Needs a smartphone / laptop browser with a microphone; no keypad phones | Not possible in the time left. IVR roadmap in section 5. Not claimed. |
| 5.2 | Phone layout | Fixed earlier today (top bar wraps) |
| 5.3 | Mic blocked / silent mic | Already explained on screen in plain words |

### Priority 6: cases and officer view

| # | Issue | Evidence | Severity | Correction | Feasibility | Effort |
|---|---|---|---|---|---|---|
| 6.1 | Case id clash would crash the reply (PRIMARY KEY) | `storage.new_case` (random 6 characters, no retry) | Low (1 in ~10⁹) | Retry with a new id | Possible | 10 min |
| 6.2 | The case number could be read as a government complaint number | `ResultCard` shows "Case number" only | Medium | One plain line under it: "This number is for this help centre only. It is not sent to the government: hand in the letter at the secretariat." | Possible | 15 min |
| 6.3 | Sample data | flagged `sample=1`, labelled on screen, removable | — | Already correct | — |

## 3. Not possible today (and what it would take)

- **Real officer accounts, roles, audit trail**: needs an identity system (e.g. the department's SSO) and HTTPS. The PIN is a stop-gap.
- **Checking her actual pension record**: needs a government data-sharing agreement and API access.
- **Verified, always-current rules**: needs a named official owner of `rules.yaml` / `answers.yaml` and a review cycle.
- **Dialect and noise robustness**: needs recorded field audio from pilot villages to measure and tune.

## 4. Results after the changes (same checks, same data)

| Check | Before | After |
|---|---|---|
| Automated tests | 452 passed | 494 passed (452 old, unchanged + 42 new in `test_audit.py`, `test_privacy.py`) |
| Conversation cases | 166 / 166 | 166 / 166 |
| 20 unseen sentences, keywords + semantic | precision 87%, recall 87%, 3 wrong facts | precision **100%**, recall 87%, **0 wrong facts** |
| 38 eval sentences, keywords + semantic | 96% / 94% | 96% / 94% (no change) |
| Live speed (`check_latency.py`, real speech) | te avg ~0.6 s, hi ~0.5 s | te avg 573 ms (max 1.23 s), hi avg 518 ms (max 0.91 s): both PASS |
| Audit probe (75 inputs) | see section 2 | every item in 1.1-1.10 and 2.2-2.4 now right; 2 hypothetical questions still taken as statements (1.11) |

What changed, by file:
- `backend/app/understand.py`: `_checked()` after extraction (denied pension type, a relative's pension type,
  "no one else", fingerprint works, "office said nothing" needs an office word); `faq_fits` / `other_topic` /
  `off_topic_question`; name stop-list.
- `backend/app/semantic.py`: `VALUE_NEEDS_WORD` (old-age pension only with an old-age word).
- `backend/app/conversation.py`: `_changed()` for corrections; no condolence for a question; off-topic questions;
  privacy line true with the optional cloud reply.
- `backend/config/lines.yaml`, `facts.yaml`: the word lists those checks use (te / hi / en); new lines `privacy_cloud`.
- `backend/app/storage.py`, `main.py`, `settings.py`, `docker-compose.yml`, `.env.example`: name hidden in the log,
  `KEEP_DAYS`, optional `OFFICER_PIN`, case-id retry.
- `frontend/src/staff.ts`, `screens/Officer.tsx`, `screens/Conversations.tsx`: send the PIN when the server has one.
- `frontend/src/screens/ResultCard.tsx`, `i18n.ts`, `styles.css`: "not sent to the government" under the case number.

Checked in the running app (Docker rebuild): officer page, demo conversation to the result with the new case note,
no console errors; the stored conversation shows `[name]` instead of her name. **Not checked in a browser:** the PIN
prompt (the server side has tests; the page uses a plain browser prompt).

## 4b. Remaining risks

- Hypothetical questions ("what if my fingerprint does not work?") are still read as her situation. The app says back
  what it understood, so she can correct it, and corrections now work.
- Word lists are hand-made: new phrasings outside them fall back to the semantic layer or to asking. Tested on 58
  held-out sentences, not on field recordings.
- Pension amounts / payment day / arrears in `answers.yaml` were checked on 11 Dec 2026 against the sources named
  there. They must be re-verified by a named official before any pilot; we did not change any of them.
- The PIN is shared and not an account system; there is no audit log of who read a conversation.
- No government integration, no keypad-phone support, not production-ready: none of these are claimed.

## 4c. Score reassessment (our own estimate, raised only where there is a measured change)

| Criterion | Before | After | Evidence |
|---|---|---|---|
| Build depth (50) | 40 | 42 | 0 wrong facts on unseen sentences (was 3); 42 regression tests for real mistakes |
| Live reliability (20) | 14 | 15 | off-topic, negation, relatives, corrections fixed; speed unchanged |
| Voice-first flow (15) | 12 | 12 | no voice change in this round |
| User fit for voice (15) | 10 | 11 | no condolence for questions; corrections by voice ("sorry, I am 55") |
| Problem and market (25) | 20 | 20 | unchanged |
| Competitive edge (25) | 17 | 17 | unchanged |
| Technical depth (25) | 19 | 20 | measured precision gain without a new model |
| Risks (25) | 15 | 17 | name hiding, retention, PIN, honest case note, honest privacy line, this audit |

## 5. IVR roadmap (not built, not claimed)

For keypad phones, the same engine can sit behind a phone line:
1. A telephony provider (SIP trunk / cloud voice) streams 8 kHz call audio to a new `/call` WebSocket.
2. Resample 8 kHz → 16 kHz before IndicConformer / Whisper (both are trained on 16 kHz; accuracy must be re-measured on phone audio).
3. Voice activity detection moves to the server (Silero VAD in Python), since there is no browser.
4. `Conversation` is reused unchanged; replies are streamed back as audio (Piper output resampled to 8 kHz).
5. The result card and letter become an SMS with the case number and the "what to say" sentence; the letter is
   printed at the secretariat from the case number.
6. Needs: a provider account and number, consent wording at the start of the call, and call-volume load testing.
