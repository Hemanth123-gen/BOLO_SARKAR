# Bolo-Sarkar: judge questions, from basic to hardest

Short answers to say out loud. Facts come from `docs/HANDOFF.md`, `docs/AUDIT.md`, `README.md` and `backend/config/`.
**[FILL IN]** = only you know the true answer. **[CHECK]** = verify before saying it.

**Golden rule when stuck:** "Honestly, we haven't measured that yet. Here is what we do today, and here is how we
would check it." Judges reward honesty more than a confident wrong answer.

---

## Level 1: Basic (everyone gets these)

**1. What is Bolo-Sarkar, in one line?**
A voice helper that tells an elderly pensioner in Andhra Pradesh, in Telugu, Hindi or English, *why* her NTR Bharosa
pension is stuck and *exactly what to do*, and prints the letter she needs.

**2. Who is the user?**
Elderly, widowed and disabled pensioners in AP. Many can't read and many speak only Telugu.

**3. Why did you build it?**
A team member's aunt, a widow, got no pension for 2 years. The office said "your house already has a pension". It was
her mother-in-law's pension, and the mother-in-law lives with another son. Nobody told her what to ask for.

**4. What does it do, step by step?**
She speaks → it asks only what is missing → fixed rules pick 1 of 9 reasons → it tells her what to say at the
secretariat and which documents to carry → it prints a request letter and a complaint letter → it creates a case
number with a 15-day follow-up, shown in the officer view.

**5. Which 9 reasons?**
Wrong household mapping · death certificate missing · Aadhaar not linked to the bank · not 60 yet · fingerprint/eKYC
fails · stopped after re-verification · moved village · SADAREM certificate missing or under 40% · rejected by an
eligibility check (electricity, land, car, government job, income tax) with a wrong record.

**6. What if her problem is not one of the 9?**
It falls back safely: "ask for the reason in writing at the secretariat". It never guesses a reason.

**7. Which languages?** Telugu, Hindi, English, and mixed speech (Telugu with English words). She can switch language
by voice ("speak in English").

**8. Does it need internet?** No. Once built, it runs fully offline on a laptop. Cloud is optional and only for small
talk.

**9. Is it connected to the government?** No. It explains and prepares the request; an official still has to act. The
case number is for this help centre only and is not sent to the government.

**10. Does it work on keypad phones?** Not today. A phone-line (IVR) design is in our roadmap, but it isn't built.

---

## Level 2: Product and user

**11. An elderly person can't use a laptop. Who actually operates it?**
It's meant for a laptop or kiosk at the village secretariat, or a volunteer's phone browser. She only has to speak;
one big button and nothing to read. **[FILL IN: did you test with a real elderly user? Who and how many?]**

**12. Why voice and not a simple form or app?**
The user can't read or type. Speaking is how she already explains the problem at the office, so the product is built
around speaking.

**13. She will go to the secretariat anyway. Why not just ask the officer?**
Today the officer gives a one-line reason ("mapping", "eKYC"). She doesn't know what it means, what to ask for, or
which paper to bring, so she makes repeated trips. We turn that one line into what to say, what to carry, and a
written letter.

**14. What if she speaks unclearly, or the app mishears?**
It says back what it understood before deciding, so she can correct it ("no, I am 55"). If an answer is unclear it
asks once more in simpler words. A helper can always type.

**15. What if she says "I don't know" to everything?**
It still gives the *most likely* reason and clearly says "get this checked first".

**16. What if she stays silent?**
After 8 seconds it asks again in simpler words. After a second silence it pauses: "tap the mic when you are ready",
without losing anything she said.

**17. Can she interrupt it?**
Yes. It stops at once when she talks. A short "hmm" / "okay" over it doesn't stop it.

**18. How does she fill her name and village in the letter if she can't write?**
"Fill details by voice": name, village, last 4 Aadhaar digits, phone. Each value is read back and confirmed by
yes/no. "My village is Nellore" puts only "Nellore" in the box.

**19. What does the officer view give the government?**
Why pensions are stuck in their area: cases by reason and area, follow-ups due, and a CSV export with no names or
numbers. The department doesn't have this data today.

**20. Why Hindi in Andhra Pradesh?**
Some people in AP speak Hindi or Urdu-Hindi (for example in towns and among migrants), and it shows the engine works for
another language. **[CHECK: give your own reason if you have a better one.]**

---

## Level 3: Technical

**21. Explain the architecture.**
Browser mic with Silero VAD (detects the end of speech) → WebSocket → speech to text (AI4Bharat IndicConformer for
te/hi, Whisper base for en) → understanding: keywords, then a number reader, then a meaning layer
(multilingual-e5-small) → conversation manager (asks what's missing) → **fixed rules in `rules.yaml` decide** →
documents and letters → Piper voice. FastAPI, SQLite, React, one Docker image, CPU only.

**22. What did YOU build, and what is borrowed?**
Borrowed: the speech, voice and meaning *models* (all open source). Built by us: the whole pipeline around them, the
understanding layer and word lists in 3 languages, negation and relative handling, corrections, the conversation
manager, the 9-reason rules, letters, the officer view, privacy features, and 506 tests + 166 conversation cases.

**23. Where is the AI? Isn't this just if-else?**
The AI is in hearing and understanding: speech recognition in Telugu and Hindi, and a meaning model that understands
sentences it has never seen. The *decision* is deliberately rules, because a pension decision must never be guessed.
AI hears; rules decide.

**24. Why not use an LLM like ChatGPT?**
Three reasons. (1) An LLM can invent pension facts; for a widow's pension that is dangerous. (2) It needs internet
and paid API calls; villages have weak internet. (3) We tested local LLMs (Qwen 2.5, 1.5B and 3B): 7-14 seconds per
reply and only 1-4 of 10 facts right.

**25. How fast is it?**
Processing takes about 0.5-0.6 s per reply, plus a 0.6 s wait to be sure she has stopped speaking. So the reply starts
about 1 s after she stops, on a normal laptop with no GPU.

**26. How accurate is it?**
On 20 unseen sentences: 87% of facts found, **100% precision (0 wrong facts)**. On 38 eval sentences: 94% found, 96%
precision. Speech to text for te/hi: about 6% of characters wrong on our tests. 506 automated tests and 166/166
conversation cases pass.

**27. 87% found means 13% missed. Isn't that bad?**
A missed fact is safe: the app simply asks the question. A *wrong* fact is dangerous, and we have 0 on the unseen set.
We chose precision over recall on purpose.

**28. Your test sentences were written by you. Isn't that overfitting?**
Fair point. The 20 "fresh" sentences were held out and never used for tuning, but they are still written, not field
recordings. Real proof needs field audio from a pilot village; we say that openly.

**29. How does the meaning layer avoid mistakes?**
It only accepts a very clear match (threshold 0.92 and a margin over the second-best), never reads "not working" as
yes, and can't set a fact that doesn't fit her pension type. It can be switched off with `SEMANTIC=off`.

**30. How do you handle "I am NOT a widow" or "my mother gets the pension"?**
We found these bugs in our own audit and fixed them: negation checks in all 3 languages, and a relative's pension is
not taken as hers. There are regression tests for each.

**31. Why did you choose IndicConformer?**
Measured: about 6% of characters wrong and 0.3-0.5 s per answer. Whisper small gave the wrong script and took 44 s;
Whisper large-v3-turbo took 11 s with 33% wrong; Vosk Telugu had 81% wrong.

**32. Hardware needed?**
A normal laptop, CPU only, about 750 MB of models. Docker Desktop. No GPU, no API key.

**33. How do you change a rule when the government issues a new G.O.?**
Rules, questions and answers are plain YAML files in `backend/config/`. Changing advice means editing a file, not code,
and then running the tests.

**34. Can it handle two problems in one sentence?**
It handles one case at a time. After the first answer she can say "my mother's pension…" and it starts a new case. If a
second reason also fits, the result shows it under "Also check".

---

## Level 4: Tricky questions (where teams get confused)

**35. How do you know your 9 reasons and the advice are correct? Did a government official verify them?**
They come from public sources and real cases, and each amount has a source and date (for example ₹4,000 old-age/widow
and ₹6,000 disability, from G.O.Ms.No.43). An official has **not** verified them yet; that is required before any
pilot, and we say so openly. **[FILL IN if you did talk to any official or volunteer.]**

**36. If the app gives wrong advice, who is responsible?**
The advice is deliberately general and safe: who to ask, what to ask for, what to carry. It never states form numbers,
fees or deadlines we can't confirm, and it says "confirm at the secretariat". The decision stays with the official.

**37. What is the helpline number?**
We deliberately don't give one, because we couldn't confirm a current number. The app says "I don't know it for sure"
and points to the secretariat and the MPDO.

**38. Show me something it gets wrong.**
Be honest: "What if my fingerprint does not work?" is still read as her own case. It says back what it understood, so
she can correct it. Also "my wife died" is treated like the widow case; we have no widower rule.

**39. Noisy office, strong dialect: does it still work?**
We haven't measured on real field recordings. The app says back what it heard, asks again in simpler words, and a helper
can type. Field audio from a pilot is our next step.

**40. How many real users tested it?**
**[FILL IN with the truth.]** If it's only family and the team, say so, plus: "our next step is a one-mandal pilot:
200 users, target 70% finish by voice alone."

**41. Did you use Wispr Flow?**
No. Answer honestly.

**42. 506 tests sounds big. Are they meaningful?**
They cover every reason in all 3 languages, off-script talk, corrections, the letter helper, privacy, and 42 tests for
real mistakes we found in our own audit (`docs/AUDIT.md`).

**43. Your demo is scripted. Let me try it off-script.**
Hand them the headset. Known good: off-topic, "thank you", jokes, changing their mind, mixed languages, ages in
words, "I don't know", rude remarks, switching language. Known weak: hypothetical questions.

**44. Is this production-ready?**
No. It's a working prototype. Before a pilot we need: rules verified by the department, field audio testing, real
officer logins instead of a shared PIN, and commercially licensed Hindi voices.

**45. Isn't the officer PIN weak security?**
Yes, it's a stop-gap. By default the log and officer view open only on this laptop. Real logins need the department's
identity system and HTTPS.

**46. What about the DPDP Act / data privacy?**
We never ask for full Aadhaar or bank numbers; only the last 4 Aadhaar digits go in the letter, and those stay in the
browser. Her name is hidden in the stored log, numbers with 4+ digits are hidden, conversations are deleted after 30
days, and the CSV has no personal data. We don't claim legal compliance; a consent step would be needed for a pilot.

**47. Your Hindi voice licence is non-commercial. Isn't that a problem?**
Yes for a commercial launch. We would swap it for a recorded or commercially licensed voice. The Telugu reply voice
is CC-BY-4.0.

**48. Does a case number mean the complaint is registered with the government?**
No, and the screen says so. It's for this help centre's follow-up only. She hands the letter in at the secretariat.

**49. What if someone lies to get a pension?**
The app doesn't grant anything. It only explains and prepares a request; the officer checks the records.

---

## Level 5: Market, business and competition (Round 2 jury)

**50. How big is the problem?**
NTR Bharosa pays about 62 lakh pensioners every month **[CHECK on the official dashboard before saying]**. Every state
runs social pensions with the same "stuck, nobody explains why" problem.

**51. How many pensions are actually stuck?**
**[Don't invent a number.]** "We don't have an official figure; that is exactly the data our officer view would
produce."

**52. Who pays?**
The state (B2G): a licence per secretariat, or part of the secretariat IT budget. Running cost is near zero: offline on
an existing laptop, no per-call API fees. **[Don't quote a price unless you have worked one out.]**

**53. Why won't the government or a big company just build this?**
They can copy an app, but not the work: the failure-reason rules, phrasing tuned on real Telugu/Hindi, and the
officer data. We'd rather partner with them in a one-mandal pilot than compete.

**54. Existing grievance portals and helplines already exist. Why you?**
They take complaints; they don't diagnose. IVR menus can't understand a free-form story, WhatsApp needs reading and
typing, and a general chatbot can invent facts. We diagnose by voice, offline, and hand her the letter.

**55. What's your competitive edge, in one line?**
Diagnosis plus action (what to say, what to carry, the letter), by voice, offline, in her language, with rules that
never make up facts.

**56. How do you get adoption?**
A laptop or kiosk at the village secretariat, used by volunteers, and a pilot in one mandal. The officer dashboard is the
reason for the department to keep it.

**57. How do you scale to other states and schemes?**
The engine stays the same; the YAML rules and answers change. New languages need a speech model and voices for that
language, plus testing.

**58. What would you do with 3 more months, or with funding?**
Verify rules with the department, record field audio and measure, a one-mandal pilot (200 users), a phone line for
keypad phones, real officer logins, licensed voices.

**59. What's the biggest risk?**
Mishearing in a noisy office. That's why it says back what it heard, lets her correct it, and lets a helper type.

**60. What's the second-biggest risk?**
Rules going out of date. They are plain files with source and date, and need a named official owner and a review cycle.

---

## Level 6: Team and process

**61. Who did what?** **[FILL IN: both members' roles.]**

**62. What was the hardest part?**
Understanding natural, mixed speech without an LLM. We tried local LLMs and rejected them (slow and inaccurate), and
built keywords + a strict meaning layer + rules instead.

**63. What failed during the build?**
Whisper small (wrong script, 44 s), local LLMs (7-14 s, 1-4/10 facts), and the bugs we found in our own audit (negation,
relatives, off-topic questions), which we fixed with regression tests.

**64. What did you do on finale day?**
Self-audit with fixes (negation, relatives, corrections, privacy), letter filling by voice, the "How I decided" panel,
and silence handling.

**65. If you had to cut one feature, which one?** **[Your choice; a good answer: the optional cloud small talk, since
everything important works offline.]**

---

## Off-script attacks mentors may try (practise these live)

| They say | Expected behaviour |
|---|---|
| "widow… no, old-age pension" | "Okay, I've corrected that" |
| "sorry, I am 55" (after saying 65) | Age corrected |
| "thank you" mid-conversation | "You're welcome" + same question |
| a joke, a song, "when is the bus" | "I only help with pension problems", then back |
| "what is the helpline number" | "I don't know it for sure" |
| "speak in English" / "हिंदी में बोलिए" | Switches language |
| mixed: "నా husband died, office లో mapping problem అన్నారు" | Understood |
| "I don't know" to everything | Most likely reason + check-first note |
| humming / gibberish | Stays quiet or repeats; never crashes |
| ration card / Amma Vodi | "Different scheme; let's finish the pension first" |
| **"what if my fingerprint doesn't work?"** | **Weak: treated as her case. Point out the say-back.** |
| **"my wife died"** | **Weak: treated like widow. Admit it.** |

If something breaks live: say "start over", or click **Play demo case**. Stay calm and explain why it happened.
