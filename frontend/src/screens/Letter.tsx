import { useEffect, useRef, useState } from "react";
import { type Key, type Lang, en, locale, t } from "../i18n";
import type { Line, Result } from "../useVoice";
import { Player, floatToBase64Pcm16 } from "../voice/audio";
import { recordOnce } from "../voice/once";

// A printable request letter (or complaint). Name, village, Aadhaar last 4 digits and phone can be filled by voice,
// by typing, or left blank to write by hand. Speech recognition gets names and numbers wrong more often than
// ordinary answers, so every value is shown, read back and confirmed; it can always be corrected by typing.
// The values stay in this browser (sessionStorage) and are never sent to be stored.

type Field = "name" | "village" | "aadhaar4" | "phone";
const FIELDS: Field[] = ["name", "village", "aadhaar4", "phone"];
const LABEL: Record<Field, Key> = { name: "name", village: "village", aadhaar4: "aadhaar", phone: "phone" };
const DIGITS: Partial<Record<Field, number>> = { aadhaar4: 4, phone: 10 };
type Values = Record<Field, string>;
type Phase = "asking" | "listening" | "hearing" | "checking" | "confirm";
type FormLines = { questions: Record<Field, Line>; fill_intro: Line; fill_retry: Line; fill_done: Line; fill_again: Line; fill_missing: Line };
type Heard = { heard: string; value: string; ok: boolean; skip: boolean; confirm: Line | null; answer?: string | null };
type Outcome = "done" | "skip" | "failed" | "stopped" | "noMic";

const EMPTY: Values = { name: "", village: "", aadhaar4: "", phone: "" };
// The details belong to ONE case: a new conversation or a new case starts with empty boxes (her name filled in if
// she said it while talking), never with the last person's details.
const owner = (r: Result | null) => (r ? r.case?.id ?? `${r.reason_id}:${JSON.stringify(r.facts)}` : "");
function loadValues(r: Result | null): Values {
  try {
    const saved = JSON.parse(sessionStorage.getItem("letterFields") || "null");
    if (saved && saved.owner === owner(r)) return { ...EMPTY, ...saved.values };
  } catch { /* fine */ }
  return { ...EMPTY, name: r?.her_name ?? "" };
}

const MicIcon = () => (
  <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
    <rect x="9" y="3" width="6" height="11" rx="3" fill="currentColor" />
    <path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" />
  </svg>
);

export default function Letter({ lang, result, kind }: { lang: Lang; result: Result | null; kind: "letter" | "complaint" }) {
  const [english, setEnglish] = useState(false);
  const [values, setValues] = useState<Values>(() => loadValues(result));
  const caseKey = owner(result);
  const [active, setActive] = useState<Field | null>(null);
  const [phase, setPhase] = useState<Phase | null>(null);
  const [question, setQuestion] = useState<Line | null>(null);
  type Note = "notHeardField" | "checkDigits" | "micBlocked";
  const [notes, setNotes] = useState<Partial<Record<Field, Note>>>({});
  const [guided, setGuided] = useState(false);
  const player = useRef(new Player());
  const run = useRef(0);
  const cancelRec = useRef<(() => void) | null>(null);
  const linesCache = useRef<{ lang: Lang; lines: FormLines } | null>(null);

  useEffect(() => { // a different case while this page is open: its own details, not these
    stopAll();
    setValues(loadValues(result));
    setNotes({});
  }, [caseKey]);
  useEffect(() => {
    try { sessionStorage.setItem("letterFields", JSON.stringify({ owner: caseKey, values })); } catch { /* fine */ }
  }, [values, caseKey]);
  useEffect(() => () => stopAll(), []); // leaving the page: stop talking and close the microphone

  const setValue = (f: Field, v: string) => setValues((x) => ({ ...x, [f]: v }));
  const setNote = (f: Field, n: Note | null) =>
    setNotes((x) => { const y = { ...x }; if (n) y[f] = n; else delete y[f]; return y; });

  function stopAll() {
    run.current++;
    player.current.stop();
    cancelRec.current?.();
    cancelRec.current = null;
    setActive(null); setPhase(null); setQuestion(null); setGuided(false);
  }

  async function formLines(): Promise<FormLines> {
    if (linesCache.current?.lang !== lang) linesCache.current = { lang, lines: await (await fetch(`/api/form/${lang}`)).json() };
    return linesCache.current.lines;
  }

  async function say(line: Line, ask = false) {
    if (ask) setQuestion(line);
    return player.current.playAll([line.audio!]);
  }

  /**
   * Say a line (or nothing) and listen for her answer. With a line, the microphone opens while it is still playing,
   * so she can answer over it (barge-in): the app stops talking at once and her first words are kept.
   * Resolves with her speech and whether it began while the app was talking, null (nothing said, or she tapped
   * "Correct"), "noMic", or "stopped" (Stop pressed / another field started).
   */
  async function sayThenListen(line: Line | null, id: number, opts: { joinMs: number; timeoutMs: number; ask: boolean; keep: Phase }) {
    const live = () => id === run.current;
    let barged = false;
    let talking = !!line;
    const rec = recordOnce({
      joinMs: opts.joinMs, timeoutMs: opts.timeoutMs, early: talking,
      onMaybe: (maybe) => player.current.duck(maybe), // speak softly while it may be her, full volume if it was noise
      onHearing: () => {
        if (!live()) return;
        if (talking) { barged = true; player.current.stop(); }
        if (opts.keep !== "confirm") setPhase("hearing");
      },
    });
    cancelRec.current = rec.cancel;
    if (line && opts.ask) setQuestion(line);
    setPhase(opts.keep === "confirm" ? "confirm" : line ? "asking" : "listening");
    if (line) await player.current.playAll([line.audio!]);
    talking = false;
    if (!live()) { rec.cancel(); return "stopped" as const; }
    rec.relax();
    if (!barged && opts.keep !== "confirm") setPhase("listening");
    const samples = await rec.done;
    if (cancelRec.current === rec.cancel) cancelRec.current = null;
    if (!live()) return "stopped" as const;
    return samples === null || samples === "noMic" ? samples : { samples, barged };
  }

  async function hear(field: Field, samples: Float32Array, confirm = false): Promise<Heard> {
    const res = await fetch("/api/form/hear", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lang, field, pcm: floatToBase64Pcm16(samples), confirm }),
    });
    return res.json();
  }

  async function fetchConfirmLine(field: Field, value: string): Promise<Line | null> {
    const res = await fetch("/api/form/confirm", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ lang, field, value }),
    });
    return res.ok ? res.json() : null;
  }

  /**
   * Ask for one field, hear it, read it back and wait for yes / no.
   * - She can answer over the question, say "yes" over the read-back, or correct it in one go ("No, it's Kavali").
   * - A noise, a hum or the app's own voice picked up by the microphone is NOT a failed try: it just listens again
   *   (up to 3 times), without asking again.
   * - Three real misses (silence, or "no" without a new value) and the box is left for typing.
   */
  async function fillOne(field: Field, id: number, lines: FormLines, existing = ""): Promise<Outcome> {
    const live = () => id === run.current;
    const joinMs = DIGITS[field] ? 1500 : 0;
    setActive(field);
    setNote(field, null);
    let misses = 0;
    let relistens = 0;
    let prompt: Line | null = lines.questions[field];
    let pending: Heard | null = null; // a value waiting for her yes / no
    if (existing) { // already filled (typed, or her name from the conversation): only read it back and confirm
      const confirm = await fetchConfirmLine(field, existing);
      if (!live()) return "stopped";
      if (confirm) pending = { heard: "", value: existing, ok: true, skip: false, confirm };
    }
    for (let round = 0; round < 12 && misses < 3; round++) {
      if (!pending) {
        const got = await sayThenListen(prompt, id, { joinMs, timeoutMs: 10000, ask: true, keep: "asking" });
        if (got === "stopped" || !live()) return "stopped";
        if (got === "noMic") { setNote(field, "micBlocked"); return "noMic"; }
        if (!got) { setNote(field, "notHeardField"); misses++; prompt = lines.fill_retry; continue; } // silence: ask again
        setPhase("checking");
        const res = await hear(field, got.samples);
        if (!live()) return "stopped";
        if (res.skip) { setPhase(null); return "skip"; }
        if (!res.value) {
          // Noise, a hum, or the app's own voice: listen again without asking (she may be about to answer).
          if (relistens++ < 3) { prompt = null; continue; }
          setNote(field, "notHeardField"); misses++; relistens = 0; prompt = lines.fill_retry; continue;
        }
        pending = res;
      }
      const value = pending.value;
      setValue(field, value);
      setNote(field, !pending.ok && DIGITS[field] ? "checkDigits" : null);
      let readBack: Line | null = pending.confirm;
      pending = null;
      if (!readBack) { setPhase(null); return "done"; }
      // Wait for yes / no. Noise or the app's own read-back heard by the microphone: listen again, don't decide.
      let decided = false;
      for (let tries = 0; tries < 3 && !decided; tries++) {
        const got = await sayThenListen(readBack, id, { joinMs, timeoutMs: 8000, ask: false, keep: "confirm" });
        readBack = null;
        if (got === "stopped" || !live()) return "stopped";
        if (!got || got === "noMic") { setPhase(null); return "done"; } // no answer, or she tapped "Correct": keep it
        setPhase("checking");
        const yn = await hear(field, got.samples, true);
        if (!live()) return "stopped";
        setPhase("confirm");
        if (yn.value && yn.value !== value) { pending = yn; decided = true; break; } // "No, it's Kavali": read it back
        if (yn.answer === "yes" || (yn.value && yn.value === value)) { setPhase(null); return "done"; }
        if (yn.answer === "no") { setValue(field, ""); misses++; prompt = lines.fill_retry; decided = true; break; }
        // Neither yes nor no (noise, a hum, an echo): listen once more.
      }
      if (!decided) { setPhase(null); return "done"; } // nothing clear three times: keep what is shown
    }
    setPhase(null);
    return "failed";
  }

  async function startField(field: Field) {
    stopAll();
    const id = run.current;
    const lines = await formLines();
    if (id !== run.current) return;
    await fillOne(field, id, lines);
    if (id === run.current) { setActive(null); setPhase(null); setQuestion(null); }
  }

  /** What is in a box right now (the screen is the truth: voice, typing or a correction may have changed it). */
  const boxValue = (f: Field) => (document.getElementById(`f-${f}`) as HTMLInputElement | null)?.value.trim() ?? "";

  async function fillAll() {
    stopAll();
    const id = run.current;
    const start = { ...values };
    setGuided(true);
    const lines = await formLines();
    if (id !== run.current) return;
    setQuestion(lines.fill_intro);
    if (!(await say(lines.fill_intro)) || id !== run.current) return;
    const skipped = new Set<Field>();
    const settle = () => new Promise((r) => setTimeout(r, 60)); // let the box show its new value before reading it
    // First pass: every box. Second pass: only the boxes still empty that she did not skip.
    for (let pass = 0; pass < 2; pass++) {
      if (pass === 1) {
        await settle();
        if (FIELDS.every((f) => boxValue(f) || skipped.has(f))) break;
        setActive(null); setPhase(null); setQuestion(lines.fill_again);
        if (!(await say(lines.fill_again)) || id !== run.current) return;
      }
      for (const field of FIELDS) {
        await settle();
        if (pass === 1 && (boxValue(field) || skipped.has(field))) continue;
        const outcome = await fillOne(field, id, lines, pass === 0 ? start[field].trim() : "");
        if (outcome === "stopped") return;
        if (outcome === "noMic") { stopAll(); return; } // no microphone: asking the next field would not help
        if (outcome === "skip") skipped.add(field);
      }
    }
    await settle();
    // Never "your letter is ready" while a box is empty: say which way to finish it instead.
    const end = FIELDS.some((f) => !boxValue(f)) ? lines.fill_missing : lines.fill_done;
    setActive(null); setPhase(null); setQuestion(end);
    await say(end);
    if (id === run.current) { setQuestion(null); setGuided(false); }
  }

  if (!result) {
    return (
      <div className="empty">
        <p>{t("start", lang)}</p>
        <a className="btn btn-primary" href="#/">{t("back", lang)} <small>{en("back")}</small></a>
      </div>
    );
  }
  const doc = kind === "letter" ? result.letter : result.complaint;
  const details = kind === "letter" ? result.letter.details : undefined;
  const pick = (l: { text: string; en: string }) => (english ? l.en : l.text);
  const L = (key: Key) => (english ? en(key) : t(key, lang));
  const today = new Date().toLocaleDateString(english ? "en-IN" : locale(lang), { day: "numeric", month: "long", year: "numeric" });
  const busy = active !== null || guided;

  const status = (f: Field) => {
    if (active !== f || !phase) return null;
    if (phase === "confirm") {
      return (
        <div className="field-status confirm no-print" role="status">
          <b>{t("isRight", lang)}</b><span className="en">{en("isRight")}</span>
          <div className="field-actions">
            <button className="btn btn-primary" onClick={() => { player.current.stop(); cancelRec.current?.(); }}>✓ {t("correct", lang)}<small>{en("correct")}</small></button>
            <button className="btn" onClick={() => startField(f)}>↻ {t("sayAgain", lang)}<small>{en("sayAgain")}</small></button>
          </div>
        </div>
      );
    }
    const key: Key = phase === "asking" ? "speakField" : phase === "checking" ? "thinking" : phase;
    return (
      <div className={`field-status no-print phase-${phase}`} role="status">
        {phase === "asking" && question ? question.text : t(key, lang)}
        <span className="en">{phase === "asking" && question ? question.en : en(key)}</span>
      </div>
    );
  };

  return (
    <div className="letter-page">
      <div className="letter-tools no-print">
        <a className="btn" href="#/">← {t("back", lang)} <small>{en("back")}</small></a>
        {lang !== "en" && (
          <button className="btn" onClick={() => setEnglish((v) => !v)}>{english ? t("showNative", lang) : t("showEnglish", lang)}</button>
        )}
        {FIELDS.some((f) => values[f]) && (
          <button className="btn" onClick={() => { stopAll(); setValues(EMPTY); setNotes({}); }}>
            {t("clearDetails", lang)} <small>{en("clearDetails")}</small>
          </button>
        )}
        <button className="btn btn-primary" onClick={() => { stopAll(); print(); }}>{t("print", lang)} <small>{en("print")}</small></button>
      </div>

      <section className="fill no-print">
        <button className={`btn btn-big ${busy ? "" : "btn-primary"}`} onClick={busy ? stopAll : fillAll}>
          {busy ? <span>■ {t("stop", lang)}</span> : <span className="fill-label"><MicIcon /> {t("fillByVoice", lang)}</span>}
          <small>{busy ? en("stop") : en("fillByVoice")}</small>
        </button>
        <div>
          <p className="fill-hint">{t("fillHint", lang)}<span className="en">{en("fillHint")}</span></p>
          {guided && question && !active && <p className="fill-now">{question.text}<span className="en">{question.en}</span></p>}
          <p className="muted">🔒 {t("detailsPrivate", lang)}</p>
        </div>
      </section>

      <article className={`paper ${english ? "" : `lang-${lang}`}`}>
        <div className="paper-row">
          <div className="fields">
            {FIELDS.map((f) => (
              <div key={f} className={`field-wrap ${active === f ? "field-active" : ""}`}>
                <div className="field">
                  <label htmlFor={`f-${f}`}>{L(LABEL[f])}:</label>
                  <input
                    id={`f-${f}`}
                    value={values[f]}
                    inputMode={DIGITS[f] ? "numeric" : "text"}
                    maxLength={DIGITS[f] ? undefined : 80}
                    autoComplete="off"
                    onChange={(e) => {
                      setValue(f, DIGITS[f] ? e.target.value.replace(/\D/g, "").slice(0, DIGITS[f]) : e.target.value);
                      setNote(f, null);
                    }}
                  />
                  <button
                    className={`field-mic no-print ${active === f ? "on" : ""}`}
                    onClick={() => (active === f ? stopAll() : startField(f))}
                    aria-label={`${en("speakField")}: ${en(LABEL[f])}`}
                    title={t("speakField", lang)}
                  >
                    {active === f ? <span aria-hidden="true">■</span> : <MicIcon />}
                  </button>
                </div>
                {status(f)}
                {notes[f] && active !== f && (
                  <div className="field-note no-print">{t(notes[f]!, lang)}<span className="en">{en(notes[f]!)}</span></div>
                )}
              </div>
            ))}
          </div>
          <div className="date">{L("date")}: {today}</div>
        </div>

        <p className="to">{pick(doc.to)}</p>
        <p className="subject"><b>{L("subject")}:</b> {pick(doc.subject)}</p>
        <p>{english || lang === "en" ? en("respected") : `${t("respected", lang)},`}</p>
        {details?.text && <p className="body">{pick(details)}</p>}
        <p className="body">{pick(doc.body)}</p>

        <div className="sign">
          <p>{L("yoursFaithfully")},</p>
          {values.name && <p className="sign-name">{values.name}</p>}
          <div className="sign-line" />
          <p>{L("signature")}</p>
        </div>
        <p className="made-with">{english ? "Bolo-Sarkar" : t("appName", lang)} · {pick(result.title)}</p>
      </article>
    </div>
  );
}
