import { useState } from "react";
import { type Lang, en, t } from "../i18n";
import type { Result } from "../useVoice";
import WhyPanel from "./WhyPanel";

// Order matters for someone who reads slowly: why → what to say → what to carry → the letter. The longer
// explanation is still one tap away (and was already spoken aloud).
export default function ResultCard({ lang, result, onNew, sttAvg }: { lang: Lang; result: Result; onNew: () => void; sttAvg?: number | null }) {
  const [ticked, setTicked] = useState<boolean[]>(() => result.documents.map(() => false));
  return (
    <section className="result" id="result" aria-labelledby="result-title">
      <div className="result-head">
        {result.number > 0 && <span className="badge">{result.number}/{result.of ?? 9}</span>}
        <div>
          <div className="eyebrow">{t("reason", lang)}<span className="en">{en("reason")}</span></div>
          <h2 id="result-title">{result.title.text}</h2>
          <p className="en">{result.title.en}</p>
        </div>
      </div>

      {result.likely && (
        <p className="likely" role="note">⚠ {t("likely", lang)}<span className="en">{en("likely")}</span></p>
      )}

      <div className="say">
        <div className="eyebrow">{t("whatToSay", lang)}<span className="en">{en("whatToSay")}</span></div>
        <blockquote><p>“{result.say.text}”</p><p className="en">{result.say.en}</p></blockquote>
      </div>

      <div className="docs">
        <div className="eyebrow">{t("bring", lang)}<span className="en">{en("bring")}</span></div>
        <ul>
          {result.documents.map((d, i) => (
            <li key={i}>
              <label>
                <input type="checkbox" checked={ticked[i]} onChange={() => setTicked((x) => x.map((v, j) => (j === i ? !v : v)))} />
                <span><span className={ticked[i] ? "done" : ""}>{d.text}</span><span className="en">{d.en}</span></span>
              </label>
            </li>
          ))}
        </ul>
      </div>

      {!!result.also?.length && (
        <div className="also">
          <div className="eyebrow">{t("alsoCheck", lang)}<span className="en">{en("alsoCheck")}</span></div>
          <ul>{result.also.map((a) => <li key={a.number}>{a.title.text}<span className="en">{a.title.en}</span></li>)}</ul>
        </div>
      )}

      {result.case && (
        <div className="case-id">
          <span>{t("caseId", lang)}: <b>{result.case.id}</b></span>
          <span>{t("followUp", lang)}: <b>{new Date(result.case.follow_up).toLocaleDateString(lang === "en" ? "en-IN" : `${lang}-IN`)}</b></span>
          <small className="case-note">{t("caseNote", lang)}{lang !== "en" && <span className="en">{en("caseNote")}</span>}</small>
        </div>
      )}

      <div className="result-actions">
        <a className="btn btn-primary btn-big" href="#/letter">
          <span>📄 {t("letter", lang)}</span><small>{en("letter")}</small>
        </a>
        <a className="btn btn-big" href="#/complaint"><span>{t("complaint", lang)}</span><small>{en("complaint")}</small></a>
      </div>

      {result.why && <WhyPanel lang={lang} result={result} sttAvg={sttAvg ?? null} />}

      <details className="why">
        <summary>{t("whyLong", lang)}<span className="en">{en("whyLong")}</span></summary>
        <ol className="explain">
          {result.explain.map((l, i) => (
            <li key={i}><p>{l.text}</p><p className="en">{l.en}</p></li>
          ))}
        </ol>
      </details>

      <div className="result-foot">
        <button className="btn btn-quiet" onClick={onNew}><span>{t("newCase", lang)}</span><small>{en("newCase")}</small></button>
      </div>
    </section>
  );
}
