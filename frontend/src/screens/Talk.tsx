import { useEffect, useRef, useState } from "react";
import { type Lang, factLabel, t } from "../i18n";
import type { useVoice } from "../useVoice";
import Avatar from "./Avatar";
import Couple from "./Couple";
import ResultCard from "./ResultCard";

type Voice = ReturnType<typeof useVoice>;

const LANGS: { id: Lang; label: string }[] = [
  { id: "te", label: "తెలుగు" }, { id: "hi", label: "हिन्दी" }, { id: "en", label: "English" },
];

/** The people's screen. Home: picture, Bolo Sarkar, language. Talking: Bolo Sarkar at the top, the chat flowing
 *  down the page, three big buttons at the bottom. Answer: one big card. One language on screen at a time. */
export default function Talk({ lang, voice, chooseLang }: { lang: Lang; voice: Voice; chooseLang: (l: Lang) => void }) {
  const { status, bubbles, current, facts, result, error, demoRunning, questionNo, holdMode } = voice;
  const [typing, setTyping] = useState(false);
  const [text, setText] = useState("");
  const end = useRef<HTMLDivElement>(null);
  const active = status !== "idle";
  const home = !active && !result && bubbles.length === 0;

  // Always show the newest message (the chat flows down the page, so scroll the page itself).
  useEffect(() => { if (!result && bubbles.length) end.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [bubbles.length, result]);
  useEffect(() => { if (result) document.getElementById("result")?.scrollIntoView({ behavior: "smooth", block: "start" }); }, [result]);
  useEffect(() => { if (status === "typing") setTyping(true); }, [status]);

  const chips = Object.entries(facts).flatMap(([name, value]) => {
    const label = factLabel(name, value);
    return label ? [{ name, label: label[lang] }] : [];
  });

  const onTap = () => {
    if (demoRunning) return;
    if (status === "typing") return voice.enableMic();
    if (status === "paused") return voice.resume();
    if (status === "idle") return voice.start();
  };
  const submit = (e: React.FormEvent) => { e.preventDefault(); voice.sendText(text); setText(""); };

  const avatar = (size: "big" | "small") => (
    <Avatar status={status} lang={lang} size={size} disabled={demoRunning || status === "connecting"} holdMode={holdMode}
      onTap={onTap} onHoldDown={voice.holdDown} onHoldUp={voice.holdUp} />
  );

  const alert = error && <div className="p-alert" role="alert">{t(error === "mic" ? "micBlocked" : error, lang)}</div>;

  const typeBox = typing && !demoRunning && (
    <form className="p-typebox" onSubmit={submit}>
      <input value={text} onChange={(e) => setText(e.target.value)} placeholder={t("typeHere", lang)} aria-label={t("typeHere", lang)} autoFocus />
      <button className="p-btn p-btn-main" type="submit">{t("send", lang)}</button>
    </form>
  );

  if (home) {
    return (
      <div className="p-home">
        <Couple lang={lang} />
        <h1 className="p-hero-title">{t("heroTitle", lang)}</h1>
        <p className="p-hero-sub">{t("heroSub", lang)}</p>

        <div className="p-home-avatar">{avatar("big")}</div>
        {alert}

        <div className="p-langs" role="radiogroup" aria-label={t("chooseLang", lang)}>
          <div className="p-langs-title">{t("chooseLang", lang)}</div>
          {LANGS.map((l) => (
            <button key={l.id} role="radio" aria-checked={lang === l.id} className={`p-lang p-lang-${l.id} ${lang === l.id ? "on" : ""}`}
              onClick={() => chooseLang(l.id)}>
              <span className="p-lang-tick" aria-hidden="true">{lang === l.id ? "✓" : ""}</span>{l.label}
            </button>
          ))}
        </div>

        <div className="p-small-actions">
          <button className="p-btn p-btn-soft" onClick={voice.startDemo}><span aria-hidden="true">▶</span> {t("watchDemo", lang)}</button>
          <button className="p-btn p-btn-soft" onClick={() => setTyping((v) => !v)} aria-expanded={typing}><span aria-hidden="true">⌨</span> {t("typeInstead", lang)}</button>
        </div>
        {typeBox}

        <label className="p-switch">
          <input type="checkbox" role="switch" checked={holdMode} onChange={(e) => voice.setHoldMode(e.target.checked)} />
          <span className="p-switch-track" aria-hidden="true"><span /></span>
          <span>{t("noisyHold", lang)}</span>
        </label>
      </div>
    );
  }

  const total = Math.max(5, questionNo);
  return (
    <div className={`p-talk ${result ? "has-result" : ""}`}>
      <div className="p-top">
        {avatar("small")}
        {current && active && !result && <div className="p-speech" aria-live="polite"><p>{current.text}</p></div>}
      </div>
      {alert}

      {!result && questionNo > 0 && (
        <div className="p-progress">
          {t("questionOf", lang).replace("{n}", String(questionNo)).replace("{m}", String(total))}
          <span className="p-progress-bar" aria-hidden="true"><span style={{ width: `${(100 * questionNo) / total}%` }} /></span>
        </div>
      )}

      {!result && chips.length > 0 && (
        <ul className="p-tags" aria-label={t("understood", lang)}>
          {chips.map((c) => <li key={c.name} className="p-tag"><span aria-hidden="true">✓</span> {c.label}</li>)}
        </ul>
      )}

      {result ? (
        <>
          <ResultCard lang={lang} result={result} onHearAgain={voice.repeat} sttAvg={voice.sttAvg} />
          {bubbles.length > 0 && (
            <details className="p-more">
              <summary>{t("showConversation", lang)}</summary>
              <Chat bubbles={bubbles} lang={lang} />
            </details>
          )}
        </>
      ) : (
        <Chat bubbles={bubbles} lang={lang} />
      )}
      {typeBox}
      <div ref={end} className="p-end" />

      <div className="p-bottom no-print">
        {demoRunning ? (
          <button className="p-btn p-btn-stop" onClick={voice.stop}><span aria-hidden="true">■</span> {t("stop", lang)}</button>
        ) : (
          <>
            <button className="p-btn" onClick={voice.repeat}><span aria-hidden="true">↻</span> {t("sayAgainBtn", lang)}</button>
            <button className="p-btn" onClick={voice.start}><span aria-hidden="true">⟲</span> {t("restart", lang)}</button>
            {active
              ? <button className="p-btn p-btn-stop" onClick={voice.stop}><span aria-hidden="true">■</span> {t("stop", lang)}</button>
              : <button className="p-btn" onClick={() => setTyping((v) => !v)} aria-expanded={typing}><span aria-hidden="true">⌨</span> {t("typeInstead", lang)}</button>}
          </>
        )}
      </div>
    </div>
  );
}

function Chat({ bubbles, lang }: { bubbles: Voice["bubbles"]; lang: Lang }) {
  return (
    <section className="p-chat" aria-label={t("conversations", lang)}>
      {bubbles.map((b, i) => (
        <div key={i} className={`p-msg p-msg-${b.who}`}>
          <span className="p-who">{b.who === "app" ? t("avatarName", lang) : t("you", lang)}</span>
          <p>{b.text}</p>
        </div>
      ))}
    </section>
  );
}
