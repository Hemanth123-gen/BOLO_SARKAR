import { useState } from "react";
import { type Lang, locale, t } from "../i18n";
import type { Result } from "../useVoice";
import WhyPanel from "./WhyPanel";

/** One big card: the answer in one line, three numbered steps, the letter, and the case number. */
export default function ResultCard({ lang, result, onHearAgain, sttAvg }: { lang: Lang; result: Result; onHearAgain: () => void; sttAvg?: number | null }) {
  const [why, setWhy] = useState(false);
  const followUp = result.case ? new Date(result.case.follow_up).toLocaleDateString(locale(lang), { day: "numeric", month: "long", year: "numeric" }) : null;
  return (
    <section className="p-result" id="result" aria-labelledby="result-title">
      <div className="p-result-eyebrow">{t("answerReady", lang)}</div>
      <h2 id="result-title" className="p-result-title">{result.title.text}</h2>
      {result.likely && <p className="p-likely" role="note">⚠ {t("likely", lang)}</p>}

      <ol className="p-steps">
        <li>
          <span className="p-step-no" aria-hidden="true">1</span>
          <div>
            <h3>{t("step1", lang)}</h3>
            <ul className="p-docs">{result.documents.map((d, i) => <li key={i}>📄 {d.text}</li>)}</ul>
          </div>
        </li>
        <li>
          <span className="p-step-no" aria-hidden="true">2</span>
          <div>
            <h3>{t("step2", lang)}</h3>
            <blockquote className="p-say">“{result.say.text}”</blockquote>
          </div>
        </li>
        {followUp && (
          <li>
            <span className="p-step-no" aria-hidden="true">3</span>
            <div>
              <h3>{t("step3", lang)}</h3>
              <p className="p-date">📅 {followUp}</p>
            </div>
          </li>
        )}
      </ol>

      {!!result.also?.length && (
        <div className="p-also"><b>{t("alsoCheck", lang)}:</b> {result.also.map((a) => a.title.text).join(" · ")}</div>
      )}

      <a className="p-btn p-btn-main p-btn-wide" href="#/letter"><span aria-hidden="true">📄</span> {t("getLetter", lang)}</a>
      <div className="p-result-more">
        <button className="p-btn" onClick={onHearAgain}><span aria-hidden="true">🔊</span> {t("hearAgain", lang)}</button>
        <button className="p-btn" onClick={() => setWhy((v) => !v)} aria-expanded={why}><span aria-hidden="true">❓</span> {t("whyAnswer", lang)}</button>
      </div>

      {why && (
        <div className="p-why">
          <ol className="p-explain">{result.explain.map((l, i) => <li key={i}>{l.text}</li>)}</ol>
          {result.why && <WhyPanel lang={lang} result={result} sttAvg={sttAvg ?? null} />}
        </div>
      )}

      {result.case && (
        <div className="p-case">
          <div className="p-case-label">{t("caseId", lang)}</div>
          <div className="p-case-id">{result.case.id}</div>
          <div className="p-case-show">{t("showNumber", lang)}</div>
          <p className="p-case-note">{t("caseNote", lang)}</p>
        </div>
      )}

      <a className="p-link" href="#/complaint">{t("complaintLink", lang)}</a>
    </section>
  );
}
