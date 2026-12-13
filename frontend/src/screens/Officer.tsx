import { useCallback, useEffect, useState } from "react";
import { type Lang, en, t } from "../i18n";
import { askPinAgain, staffDownload, staffFetch } from "../staff";

type Count = { key: string; n: number };
type Case = { id: string; created_at: number; area: string; pension_type: string; reason_id: string; likely: number; follow_up: number; status: string; sample: number };
type Summary = {
  total: number; open: number; resolved: number; has_sample: boolean;
  by_reason: Count[]; by_area: Count[]; by_type: Count[];
  by_area_reason: { area: string; reason_id: string; n: number }[];
  due: Case[]; recent: Case[];
  reasons: Record<string, { title: Record<Lang, string>; number: number }>;
};

const day = (ts: number, lang: Lang) => new Date(ts * 1000).toLocaleDateString(lang === "en" ? "en-IN" : `${lang}-IN`, { day: "numeric", month: "short" });

/** For village secretariat staff and officials: why pensions are stuck here, and which cases need a follow-up. */
export default function Officer({ lang }: { lang: Lang }) {
  const [data, setData] = useState<Summary | null>(null);
  const [locked, setLocked] = useState(false);
  const load = useCallback(() => {
    staffFetch("/api/officer/summary").then((r) => {
      setLocked(r.status === 401);
      return r.ok ? r.json().then(setData) : setData(null);
    }).catch(() => setData(null));
  }, []);
  useEffect(() => { load(); const id = setInterval(load, 5000); return () => clearInterval(id); }, [load]);

  if (locked) return <section className="officer"><p>{t("pinNeeded", lang)}<span className="en">{en("pinNeeded")}</span></p>
    <button className="btn" onClick={() => { askPinAgain(); load(); }}>{t("enterPin", lang)}<small>{en("enterPin")}</small></button></section>;
  if (!data) return <section className="officer"><p>…</p></section>;
  const title = (id: string) => data.reasons[id]?.title[lang] ?? id;
  const titleEn = (id: string) => data.reasons[id]?.title.en ?? id;
  const top = data.by_reason[0];
  const max = Math.max(1, ...data.by_reason.map((r) => r.n));
  const setStatus = async (id: string, status: string) => {
    await staffFetch(`/api/officer/cases/${id}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status }) });
    load();
  };
  const sample = async (add: boolean) => { await staffFetch("/api/officer/sample", { method: add ? "POST" : "DELETE" }); load(); };
  const topByArea = data.by_area.map((a) => ({ area: a.key, n: a.n, top: data.by_area_reason.find((x) => x.area === a.key) }));

  return (
    <section className="officer" aria-labelledby="officer-title">
      <div className="officer-head">
        <div>
          <h2 id="officer-title">{t("officerTitle", lang)}</h2>
          <p className="en">{en("officerTitle")}</p>
        </div>
        {data.has_sample && <span className="sample-badge">{t("sampleData", lang)}<small>{en("sampleData")}</small></span>}
      </div>

      <div className="kpis">
        <div className="kpi"><b>{data.total}</b><span>{t("casesTotal", lang)}</span><small className="en">{en("casesTotal")}</small></div>
        <div className="kpi"><b>{data.open}</b><span>{t("casesOpen", lang)}</span><small className="en">{en("casesOpen")}</small></div>
        <div className="kpi"><b>{data.resolved}</b><span>{t("casesResolved", lang)}</span><small className="en">{en("casesResolved")}</small></div>
        <div className="kpi warn"><b>{data.due.length}</b><span>{t("followUpsDue", lang)}</span><small className="en">{en("followUpsDue")}</small></div>
      </div>

      {top && data.total > 0 && (
        <p className="insight">
          💡 {Math.round((100 * top.n) / data.total)}% — {title(top.key)}
          <span className="en">{Math.round((100 * top.n) / data.total)}% of cases: {titleEn(top.key)}. {en("insightTail")}</span>
        </p>
      )}

      <h3>{t("whyStuck", lang)}<span className="en">{en("whyStuck")}</span></h3>
      <div className="bars">
        {data.by_reason.map((r) => (
          <div className="bar-row" key={r.key}>
            <span className="bar-label">{title(r.key)}<span className="en">{titleEn(r.key)}</span></span>
            <span className="bar-track"><span className="bar-fill" style={{ width: `${(100 * r.n) / max}%` }} /></span>
            <span className="bar-n">{r.n}</span>
          </div>
        ))}
        {!data.by_reason.length && <p className="muted">{t("noCases", lang)}<span className="en">{en("noCases")}</span></p>}
      </div>

      {topByArea.length > 0 && (
        <>
          <h3>{t("byArea", lang)}<span className="en">{en("byArea")}</span></h3>
          <table className="officer-table">
            <thead><tr><th>{t("area", lang)}</th><th>{t("casesTotal", lang)}</th><th>{t("topReason", lang)}</th></tr></thead>
            <tbody>
              {topByArea.map((a) => (
                <tr key={a.area}><td>{a.area}</td><td>{a.n}</td><td>{a.top ? `${title(a.top.reason_id)} (${a.top.n})` : ""}</td></tr>
              ))}
            </tbody>
          </table>
        </>
      )}

      <h3>{t("followUpsDue", lang)}<span className="en">{en("followUpsDue")}</span></h3>
      {data.due.length ? (
        <table className="officer-table">
          <thead><tr><th>{t("caseId", lang)}</th><th>{t("reason", lang)}</th><th>{t("area", lang)}</th><th>{t("followUp", lang)}</th><th /></tr></thead>
          <tbody>
            {data.due.slice(0, 10).map((c) => (
              <tr key={c.id}>
                <td><code>{c.id}</code></td><td>{title(c.reason_id)}{c.likely ? " ⚠" : ""}</td><td>{c.area}</td><td>{day(c.follow_up, lang)}</td>
                <td><button className="btn btn-quiet" onClick={() => setStatus(c.id, "resolved")}>✓ {t("markResolved", lang)}</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : <p className="muted">{t("noneDue", lang)}<span className="en">{en("noneDue")}</span></p>}

      <h3>{t("recentCases", lang)}<span className="en">{en("recentCases")}</span></h3>
      <table className="officer-table">
        <thead><tr><th>{t("caseId", lang)}</th><th>{t("reason", lang)}</th><th>{t("area", lang)}</th><th>{t("status", lang)}</th></tr></thead>
        <tbody>
          {data.recent.slice(0, 8).map((c) => (
            <tr key={c.id}>
              <td><code>{c.id}</code></td><td>{title(c.reason_id)}</td><td>{c.area}</td>
              <td>{c.status === "resolved" ? `✓ ${t("casesResolved", lang)}` : t("casesOpen", lang)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <div className="officer-actions">
        <button className="btn" onClick={() => staffDownload("/api/officer/cases.csv", "bolo-sarkar-cases.csv")}><span>⬇ CSV</span><small>{en("downloadCsv")}</small></button>
        {data.has_sample
          ? <button className="btn btn-quiet" onClick={() => sample(false)}><span>{t("removeSample", lang)}</span><small>{en("removeSample")}</small></button>
          : <button className="btn btn-quiet" onClick={() => sample(true)}><span>{t("addSample", lang)}</span><small>{en("addSample")}</small></button>}
      </div>
      <p className="privacy-note">{t("officerPrivacy", lang)}<span className="en">{en("officerPrivacy")}</span></p>
    </section>
  );
}
