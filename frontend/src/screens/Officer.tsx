import { useCallback, useEffect, useMemo, useState } from "react";
import { type Lang, LANG_NAME, factLabel, locale, t } from "../i18n";
import { askPinAgain, staffDownload, staffFetch } from "../staff";

type L3 = Record<Lang, string>;
type Case = {
  id: string; session_id: string; created_at: number; lang: string; area: string; pension_type: string; reason_id: string;
  likely: number; follow_up: number; status: string; sample: number; notes: string;
};
type Summary = { has_sample: boolean; reasons: Record<string, { title: L3; number: number }> };
type Detail = {
  case: Case;
  reason: { number: number; title: L3; explain: Record<Lang, string[]>; say: L3; documents: L3[]; letter?: { subject: L3; body: L3 } } | null;
  turns: { id: number; speaker: string; text: string }[];
};
type Tab = "cases" | "follow" | "reports";

const DAY = 86400;
const FOLLOW_DAYS = 15;
const daysOpen = (c: Case) => Math.max(0, Math.floor((Date.now() / 1000 - c.created_at) / DAY));
const notFixed15 = (c: Case) => c.status !== "resolved" && daysOpen(c) >= FOLLOW_DAYS;

/** The secretariat officer's work screen: every case, follow-ups, and a report of why pensions stop here. */
export default function Officer({ lang }: { lang: Lang }) {
  const [cases, setCases] = useState<Case[] | null>(null);
  const [sum, setSum] = useState<Summary | null>(null);
  const [locked, setLocked] = useState(false);
  const [tab, setTab] = useState<Tab>("cases");
  const [q, setQ] = useState("");
  const [fStatus, setFStatus] = useState("");
  const [fLang, setFLang] = useState("");
  const [fReason, setFReason] = useState("");
  const [open, setOpen] = useState<string | null>(null);

  const load = useCallback(() => {
    staffFetch("/api/officer/cases").then((r) => {
      setLocked(r.status === 401);
      return r.ok ? r.json().then(setCases) : setCases(null);
    }).catch(() => setCases(null));
    staffFetch("/api/officer/summary").then((r) => (r.ok ? r.json().then(setSum) : null)).catch(() => null);
  }, []);
  useEffect(() => { load(); const id = setInterval(load, 10000); return () => clearInterval(id); }, [load]);

  const title = useCallback((id: string) => sum?.reasons[id]?.title[lang] ?? id, [sum, lang]);
  const rows = useMemo(() => {
    const words = q.trim().toLowerCase();
    return (cases ?? []).filter((c) =>
      (!fStatus || (fStatus === "resolved" ? c.status === "resolved" : c.status !== "resolved"))
      && (!fLang || c.lang === fLang) && (!fReason || c.reason_id === fReason)
      && (!words || c.id.toLowerCase().includes(words) || title(c.reason_id).toLowerCase().includes(words)
        || (sum?.reasons[c.reason_id]?.title.en ?? "").toLowerCase().includes(words)));
  }, [cases, q, fStatus, fLang, fReason, title, sum]);

  if (locked) return (
    <section className="o-card">
      <p>{t("pinNeeded", lang)}</p>
      <button className="o-btn" onClick={() => { askPinAgain(); load(); }}>{t("enterPin", lang)}</button>
    </section>
  );
  if (!cases) return <section className="o-card"><p className="muted">…</p></section>;

  const total = cases.length;
  const fixed = cases.filter((c) => c.status === "resolved").length;
  const due = cases.filter(notFixed15);
  const sample = async (add: boolean) => { await staffFetch("/api/officer/sample", { method: add ? "POST" : "DELETE" }); load(); };

  const table = (list: Case[]) => list.length ? (
    <div className="o-table-wrap">
      <table className="o-table">
        <thead><tr>
          <th>{t("caseId", lang)}</th><th>{t("colDate", lang)}</th><th>{t("colLang", lang)}</th>
          <th>{t("colReason", lang)}</th><th className="num">{t("colDays", lang)}</th><th>{t("status", lang)}</th>
        </tr></thead>
        <tbody>
          {list.map((c) => (
            <tr key={c.id} onClick={() => setOpen(c.id)} tabIndex={0} onKeyDown={(e) => { if (e.key === "Enter") setOpen(c.id); }}
              className={notFixed15(c) ? "late" : ""}>
              <td><code>{c.id}</code>{c.sample ? <span className="o-tag-sample">{t("sampleData", lang)}</span> : null}</td>
              <td>{new Date(c.created_at * 1000).toLocaleDateString(locale(lang), { day: "numeric", month: "short", year: "numeric" })}</td>
              <td>{LANG_NAME[c.lang as Lang] ?? c.lang}</td>
              <td>{title(c.reason_id)}{c.likely ? " ⚠" : ""}</td>
              <td className="num">{c.status === "resolved" ? "–" : daysOpen(c)}</td>
              <td><span className={`o-status ${c.status === "resolved" ? "fixed" : "open"}`}>{c.status === "resolved" ? t("casesFixed", lang) : t("casesOpen", lang)}</span></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  ) : <p className="muted o-empty">{t(total ? "noMatch" : "noCases", lang)}</p>;

  const reasonCounts = Object.entries(cases.reduce<Record<string, number>>((a, c) => ({ ...a, [c.reason_id]: (a[c.reason_id] ?? 0) + 1 }), {}))
    .sort((a, b) => b[1] - a[1]);
  const max = Math.max(1, ...reasonCounts.map(([, n]) => n));

  return (
    <div className="o-dash">
      <div className="o-kpis">
        <div className="o-kpi"><b>{total}</b><span>{t("casesTotal", lang)}</span></div>
        <div className="o-kpi"><b>{total - fixed}</b><span>{t("casesOpen", lang)}</span></div>
        <div className={`o-kpi ${due.length ? "red" : ""}`}><b>{due.length}</b><span>{t("followUpDue", lang)}</span></div>
        <div className="o-kpi green"><b>{fixed}</b><span>{t("casesFixed", lang)}</span></div>
      </div>

      <div className="o-tabs" role="tablist">
        {(["cases", "follow", "reports"] as Tab[]).map((k) => (
          <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>
            {t(k === "cases" ? "tabCases" : k === "follow" ? "tabFollowUps" : "tabReports", lang)}
            {k === "follow" && due.length > 0 && <span className="o-count">{due.length}</span>}
          </button>
        ))}
      </div>

      <section className="o-card">
        {tab === "cases" && (
          <>
            <div className="o-filters">
              <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("searchCases", lang)} aria-label={t("searchCases", lang)} />
              <select value={fStatus} onChange={(e) => setFStatus(e.target.value)} aria-label={t("status", lang)}>
                <option value="">{t("allStatuses", lang)}</option>
                <option value="open">{t("casesOpen", lang)}</option>
                <option value="resolved">{t("casesFixed", lang)}</option>
              </select>
              <select value={fLang} onChange={(e) => setFLang(e.target.value)} aria-label={t("colLang", lang)}>
                <option value="">{t("allLangs", lang)}</option>
                {(["te", "hi", "en"] as Lang[]).map((l) => <option key={l} value={l}>{LANG_NAME[l]}</option>)}
              </select>
              <select value={fReason} onChange={(e) => setFReason(e.target.value)} aria-label={t("colReason", lang)}>
                <option value="">{t("allReasons", lang)}</option>
                {Object.keys(sum?.reasons ?? {}).map((id) => <option key={id} value={id}>{title(id)}</option>)}
              </select>
            </div>
            {table(rows)}
          </>
        )}
        {tab === "follow" && (<><h2 className="o-h2">{t("notFixed15", lang)}</h2>{table(due)}</>)}
        {tab === "reports" && (
          <>
            <h2 className="o-h2">{t("commonReasons", lang)}</h2>
            <div className="o-bars">
              {reasonCounts.map(([id, n]) => (
                <div className="o-bar" key={id}>
                  <span className="o-bar-label">{title(id)}</span>
                  <span className="o-bar-track"><span style={{ width: `${(100 * n) / max}%` }} /></span>
                  <span className="o-bar-n">{n} <small>({Math.round((100 * n) / Math.max(1, total))}%)</small></span>
                </div>
              ))}
              {!reasonCounts.length && <p className="muted">{t("noCases", lang)}</p>}
            </div>
            <div className="o-actions">
              <button className="o-btn o-btn-main" onClick={() => staffDownload("/api/officer/cases.csv", "bolo-sarkar-cases.csv")}>⬇ {t("downloadList", lang)}</button>
              {sum?.has_sample
                ? <button className="o-btn" onClick={() => sample(false)}>{t("removeSample", lang)}</button>
                : <button className="o-btn" onClick={() => sample(true)}>{t("addSample", lang)}</button>}
            </div>
          </>
        )}
        <p className="o-privacy">🔒 {t("officerPrivacy", lang)}</p>
      </section>

      {open && <CaseDetail id={open} lang={lang} onClose={() => setOpen(null)} onChanged={load} />}
    </div>
  );
}

function CaseDetail({ id, lang, onClose, onChanged }: { id: string; lang: Lang; onClose: () => void; onChanged: () => void }) {
  const [d, setD] = useState<Detail | null>(null);
  const [notes, setNotes] = useState("");
  const [saved, setSaved] = useState(false);
  const get = useCallback(() => staffFetch(`/api/officer/case/${id}`).then((r) => (r.ok ? r.json() : null)).then((x: Detail | null) => {
    setD(x); if (x) setNotes(x.case.notes ?? "");
  }), [id]);
  useEffect(() => { get(); }, [get]);
  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    addEventListener("keydown", esc); return () => removeEventListener("keydown", esc);
  }, [onClose]);

  const setStatus = async (status: string) => {
    await staffFetch(`/api/officer/cases/${id}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status }) });
    await get(); onChanged();
  };
  const saveNotes = async () => {
    const r = await staffFetch(`/api/officer/cases/${id}/notes`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ notes }) });
    if (r.ok) { setSaved(true); setTimeout(() => setSaved(false), 2000); await get(); onChanged(); }
  };

  const cl = (d?.case.lang ?? lang) as Lang;
  const r = d?.reason;
  return (
    <div className="o-drawer-back" onClick={onClose}>
      <aside className="o-drawer" role="dialog" aria-modal="true" aria-labelledby="case-title" onClick={(e) => e.stopPropagation()}>
        <div className="o-drawer-head">
          <div>
            <h2 id="case-title"><code>{id}</code></h2>
            {d && <p className="muted">
              {new Date(d.case.created_at * 1000).toLocaleString(locale(lang), { dateStyle: "medium", timeStyle: "short" })} · {LANG_NAME[cl]}
              {" · "}{factLabel("pension_type", d.case.pension_type)?.[lang] ?? d.case.pension_type} · {d.case.area}
            </p>}
          </div>
          <button className="o-btn" onClick={onClose} autoFocus>✕ {t("close", lang)}</button>
        </div>
        {!d ? <p className="muted">…</p> : (
          <>
            <div className="o-drawer-status">
              <span className={`o-status ${d.case.status === "resolved" ? "fixed" : "open"}`}>
                {d.case.status === "resolved" ? t("casesFixed", lang) : `${t("casesOpen", lang)} · ${daysOpen(d.case)} ${t("daysShort", lang)}`}
              </span>
              {d.case.status === "resolved"
                ? <button className="o-btn" onClick={() => setStatus("open")}>{t("markOpen", lang)}</button>
                : <button className="o-btn o-btn-main" onClick={() => setStatus("resolved")}>✓ {t("markFixed", lang)}</button>}
            </div>

            <h3>{t("personSaid", lang)}</h3>
            {d.turns.length ? (
              <ol className="o-turns">
                {d.turns.map((tu) => (
                  <li key={tu.id} className={tu.speaker === "user" ? "user" : "app"}>
                    <b>{tu.speaker === "user" ? t("person", lang) : t("avatarName", lang)}:</b> {tu.text}
                  </li>
                ))}
              </ol>
            ) : <p className="muted">{t("noTurns", lang)}</p>}

            <h3>{t("decisionWhy", lang)}</h3>
            {r ? (
              <>
                <p><b>{r.number ? `${r.number}. ` : ""}{r.title[lang]}</b>{d.case.likely ? ` · ⚠ ${t("likelyShort", lang)}` : ""}</p>
                <ul className="o-list">{(r.explain?.[lang] ?? []).map((l, i) => <li key={i}>{l}</li>)}</ul>
                <p><b>{t("bring", lang)}:</b> {r.documents.map((x) => x[lang]).join(" · ")}</p>
                <p className="muted">⚙ {t("rulesNote", lang)}</p>
              </>
            ) : <p className="muted">{d.case.reason_id}</p>}

            {r?.letter && (
              <>
                <h3>{t("letter", lang)}</h3>
                <div className={`o-letter lang-${cl}`}>
                  <p><b>{t("subject", cl)}:</b> {r.letter.subject[cl]}</p>
                  <p>{r.letter.body[cl]}</p>
                </div>
              </>
            )}

            <h3>{t("notes", lang)}</h3>
            <textarea className="o-notes" value={notes} onChange={(e) => setNotes(e.target.value)} rows={4} aria-label={t("notes", lang)} />
            <div className="o-actions">
              <button className="o-btn o-btn-main" onClick={saveNotes}>{t("saveNotes", lang)}</button>
              {saved && <span className="o-saved" role="status">✓ {t("saved", lang)}</span>}
            </div>
          </>
        )}
      </aside>
    </div>
  );
}
