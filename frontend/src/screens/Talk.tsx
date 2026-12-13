import { useEffect, useRef, useState } from "react";
import { type Lang, en, factLabel, t } from "../i18n";
import type { useVoice } from "../useVoice";
import ResultCard from "./ResultCard";

type Voice = ReturnType<typeof useVoice>;

const statusKey = {
  idle: "start", connecting: "connecting", listening: "listening", hearing: "hearing", thinking: "thinking",
  speaking: "speaking", typing: "typing", paused: "paused",
} as const;

const StatusIcon = ({ status }: { status: Voice["status"] }) => {
  const path = {
    idle: "M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3ZM5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21",
    connecting: "M12 4a8 8 0 1 0 8 8",
    listening: "M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3ZM5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21",
    hearing: "M4 12h2M8 8v8M12 5v14M16 8v8M20 12h-2",
    thinking: "M6 12h.01M12 12h.01M18 12h.01",
    speaking: "M4 10v4h4l5 4V6L8 10H4Zm12-1a4 4 0 0 1 0 6",
    typing: "M3 7h18v10H3zM7 11h.01M11 11h.01M15 11h.01M7 14h10",
    paused: "M9 6v12M15 6v12",
  }[status];
  return (
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
      <path d={path} fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
};

export default function Talk({ lang, voice }: { lang: Lang; voice: Voice }) {
  const { status, bubbles, current, facts, result, replySeconds, error, demoRunning, questionNo } = voice;
  const [typing, setTyping] = useState(false);
  const [text, setText] = useState("");
  const transcriptEnd = useRef<HTMLDivElement>(null);
  const active = status !== "idle";
  const asking = active && !result && questionNo > 0 && status !== "connecting";

  useEffect(() => { if (!result) transcriptEnd.current?.scrollIntoView({ behavior: "smooth", block: "nearest" }); }, [bubbles.length, result]);
  useEffect(() => { if (result) document.getElementById("result")?.scrollIntoView({ behavior: "smooth", block: "start" }); }, [result]);
  useEffect(() => { if (status === "typing") setTyping(true); }, [status]);

  const chips = Object.entries(facts).flatMap(([name, value]) => {
    const label = factLabel(name, value);
    return label ? [{ name, label }] : [];
  });

  const onMic = () => {
    if (status === "typing") return voice.enableMic();
    if (status === "paused") return voice.resume();
    return active && !demoRunning ? voice.stop() : voice.start();
  };
  const submit = (e: React.FormEvent) => { e.preventDefault(); voice.sendText(text); setText(""); };

  const factsSection = chips.length > 0 && (
    <section className="facts" aria-label={en("understood")}>
      <h2>{t("understood", lang)}<span className="en">{en("understood")}</span></h2>
      <ul>
        {chips.map((c) => (
          <li key={c.name} className="chip">
            <span aria-hidden="true">✓</span> {c.label[lang]} <small>{c.label.en}</small>
          </li>
        ))}
      </ul>
    </section>
  );

  const transcript = bubbles.length > 0 && (
    <section className="transcript" aria-label="Conversation">
      {bubbles.map((b, i) => (
        <div key={i} className={`bubble from-${b.who}`}>
          {b.who === "user" && <span className="who">{t("heard", lang)}{b.demo ? ` · ${t("demoTag", lang)}` : ""}</span>}
          <p>{b.text}</p>
          {b.en && <p className="en">{b.en}</p>}
          {b.heard && <p className="heard"><span className="who">{t("heardBy", lang)}</span>{b.heard}</p>}
        </div>
      ))}
      <div ref={transcriptEnd} />
    </section>
  );

  return (
    <div className="talk">
      {!active && !result && (
        <section className="intro">
          <h1>{t("tagline", lang)}</h1>
          <p className="en">{en("tagline")}</p>
        </section>
      )}

      <section className={`stage stage-${status} ${result && !active ? "stage-compact" : ""}`} aria-live="polite">
        {asking && (
          <div className="progress">
            {t("question", lang)} {questionNo}
            <span className="en">{en("question")} {questionNo}</span>
          </div>
        )}

        <button
          className={`mic mic-${status} ${demoRunning ? "mic-demo" : ""}`}
          onClick={onMic}
          disabled={demoRunning || status === "connecting"}
          aria-label={status === "typing" || status === "paused" ? en("speakField") : active ? en("stop") : en("start")}
        >
          <span className="mic-ring" aria-hidden="true" />
          <span className="mic-ring two" aria-hidden="true" />
          <svg viewBox="0 0 24 24" width="56" height="56" aria-hidden="true">
            {active && !demoRunning && status !== "typing" && status !== "paused" ? (
              <rect x="7" y="7" width="10" height="10" rx="2" fill="currentColor" />
            ) : (
              <>
                <rect x="9" y="3" width="6" height="11" rx="3" fill="currentColor" />
                <path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" />
              </>
            )}
          </svg>
        </button>

        <div className="status">
          <div className={`status-pill pill-${status}`}>
            <StatusIcon status={status} />
            <span>{demoRunning && status === "hearing" ? t("demoRunning", lang) : t(statusKey[status], lang)}</span>
          </div>
          <div className="en">{demoRunning && status === "hearing" ? en("demoRunning") : en(statusKey[status])}</div>
          {!active && !result && <p className="hint">{t("startHint", lang)} <span className="en">{en("startHint")}</span></p>}
        </div>

        {current && active && (
          <div className={`now-saying ${asking ? "now-question" : ""}`}>
            <p className="now-native">{current.text}</p>
            <p className="en">{current.en}</p>
          </div>
        )}

        {error && (
          <div className="alert" role="alert">
            {t(error === "mic" ? "micBlocked" : error, lang)}
            <span className="en">{en(error === "mic" ? "micBlocked" : error)}</span>
          </div>
        )}

        <div className="controls">
          {!active && (
            <button className="btn btn-demo" onClick={voice.startDemo}>
              <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M8 5v14l11-7z" fill="currentColor" /></svg>
              <span>{t("demo", lang)}</span><small>{en("demo")}</small>
            </button>
          )}
          {active && !demoRunning && (
            <>
              <button className="btn" onClick={voice.repeat}><span>{t("repeat", lang)}</span><small>{en("repeat")}</small></button>
              <button className="btn" onClick={voice.start}><span>{t("restart", lang)}</span><small>{en("restart")}</small></button>
            </>
          )}
          {demoRunning && (
            <button className="btn" onClick={voice.stop}><span>{t("stop", lang)}</span><small>{en("stop")}</small></button>
          )}
          {!demoRunning && (
            <button className="btn btn-quiet" onClick={() => setTyping((v) => !v)} aria-expanded={typing}>
              <span>⌨ {t("typeInstead", lang)}</span><small>{en("typeInstead")}</small>
            </button>
          )}
        </div>

        {typing && !demoRunning && (
          <form className="typebox" onSubmit={submit}>
            <input value={text} onChange={(e) => setText(e.target.value)} placeholder={t("typeInstead", lang)} aria-label={en("typeInstead")} autoFocus />
            <button className="btn btn-primary" type="submit">{t("send", lang)}</button>
          </form>
        )}

        {replySeconds !== null && (
          <div className="latency" title="Time from the end of your speech to the start of the reply">
            {t("replyTime", lang)}: {replySeconds.toFixed(1)} {t("seconds", lang)}
            <span className="en">{en("replyTime")}: {replySeconds.toFixed(1)} s</span>
          </div>
        )}
      </section>

      {result ? (
        <>
          <ResultCard lang={lang} result={result} onNew={voice.start} sttAvg={voice.sttAvg} />
          {(chips.length > 0 || bubbles.length > 0) && (
            <details className="more">
              <summary>{t("showConversation", lang)}<span className="en">{en("showConversation")}</span></summary>
              {factsSection}
              {transcript}
            </details>
          )}
        </>
      ) : (
        <>
          {factsSection}
          {transcript}
        </>
      )}
    </div>
  );
}
