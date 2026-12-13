import { type Lang, en, factLabel, t } from "../i18n";
import type { Result } from "../useVoice";

/** "How I decided": the facts she gave, the rule that matched and the facts that made it match, every other reason
 *  with the fact that ruled it out, and how fast her speech was understood. The real logic, made visible. */
export default function WhyPanel({ lang, result, sttAvg }: { lang: Lang; result: Result; sttAvg: number | null }) {
  const why = result.why!;
  const label = (fact: string, value: string) => factLabel(fact, value) ?? { te: value, hi: value, en: value };
  const said = Object.entries(result.facts).filter(([, v]) => v !== "unknown");

  return (
    <details className="how-decided">
      <summary>
        🔎 {t("howDecided", lang)}
        {result.number > 0 && <b className="rule-no"> · {t("ruleMatched", lang)} {result.number}</b>}
        <span className="en">{en("howDecided")}</span>
      </summary>

      <div className="hd-block">
        <div className="eyebrow">{t("youSaid", lang)}<span className="en">{en("youSaid")}</span></div>
        <ul className="hd-chips">
          {said.map(([k, v]) => <li key={k} className="chip">✓ {label(k, v)[lang]}{lang !== "en" && <small>{label(k, v).en}</small>}</li>)}
        </ul>
      </div>

      <div className="hd-block hd-match">
        {result.number > 0 ? (
          <>
            <div className="eyebrow">{t("ruleMatched", lang)}<span className="en">{en("ruleMatched")}</span></div>
            <p>
              <b>{result.number}. {result.title.text}</b> {t("because", lang)}:{" "}
              {why.matched.map((m) => label(m.fact, m.value)[lang]).join(" + ")}
            </p>
            {lang !== "en" && <p className="en">{result.title.en} because: {why.matched.map((m) => label(m.fact, m.value).en).join(" + ")}</p>}
          </>
        ) : (
          <p><b>{t("noRuleMatched", lang)}</b><span className="en">{en("noRuleMatched")}</span></p>
        )}
      </div>

      {why.ruled_out.length > 0 && (
        <div className="hd-block">
          <div className="eyebrow">{t("ruledOut", lang)}<span className="en">{en("ruledOut")}</span></div>
          <ul className="hd-out">
            {why.ruled_out.map((r) => (
              <li key={r.id}>
                <s>{r.number}. {r.title.text}</s> ← {label(r.fact, r.value)[lang]}
                {lang !== "en" && <span className="en">{r.title.en} ← {label(r.fact, r.value).en}</span>}
              </li>
            ))}
          </ul>
        </div>
      )}

      {why.not_needed.length > 0 && (
        <div className="hd-block">
          <div className="eyebrow">{t("notNeeded", lang)}<span className="en">{en("notNeeded")}</span></div>
          <p className="muted">{why.not_needed.map((r) => `${r.number}. ${r.title.text}`).join(" · ")}</p>
        </div>
      )}

      <p className="hd-note">
        ⚙ {t("rulesNote", lang)}
        {sttAvg != null && <> · {t("heardIn", lang)}: <b>{sttAvg.toFixed(1)} s</b></>}
        {lang !== "en" && <span className="en">{en("rulesNote")}{sttAvg != null && ` · ${en("heardIn")}: ${sttAvg.toFixed(1)} s`}</span>}
      </p>
    </details>
  );
}
