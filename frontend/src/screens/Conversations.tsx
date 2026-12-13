import { useEffect, useState } from "react";
import { type Lang, en, t } from "../i18n";
import { LANG_NAME, locale } from "../i18n";
import { askPinAgain, staffFetch } from "../staff";

type Title = { te: string; hi: string; en: string } | null;
type Session = { id: string; lang: string; started_at: number; demo: number; title: Title; turns: number; avg_reply_ms: number | null };
type Turn = { id: number; speaker: string; text: string; en: string; stt_ms: number | null; reply_ms: number | null; at: number };

export default function Conversations({ lang }: { lang: Lang }) {
  const [sessions, setSessions] = useState<Session[] | null>(null);
  const [open, setOpen] = useState<string | null>(() => new URLSearchParams(location.hash.split("?")[1] ?? "").get("open"));
  const [turns, setTurns] = useState<Turn[]>([]);

  const [locked, setLocked] = useState(false);
  const loadList = () => staffFetch("/api/conversations").then((r) => {
    setLocked(r.status === 401);
    return r.ok ? r.json().then(setSessions) : setSessions([]);
  }).catch(() => setSessions([]));
  useEffect(() => { loadList(); }, []);
  useEffect(() => {
    if (open) staffFetch(`/api/conversations/${open}`).then((r) => (r.ok ? r.json() : [])).then(setTurns);
  }, [open]);

  return (
    <div className="convos">
      <a className="btn back-home" href="#/">← {t("backHome", lang)}<small>{en("backHome")}</small></a>
      <h1>{t("conversations", lang)}<span className="en">{en("conversations")}</span></h1>
      <p className="muted">{t("storedNote", lang)}<span className="en">{en("storedNote")}</span></p>
      {locked && <p>{t("pinNeeded", lang)}<span className="en">{en("pinNeeded")}</span>{" "}
        <button className="btn" onClick={() => { askPinAgain(); loadList(); }}>{t("enterPin", lang)}<small>{en("enterPin")}</small></button></p>}
      {sessions === null && <p className="muted">…</p>}
      {sessions?.length === 0 && <p className="empty">{t("noConversations", lang)}<span className="en">{en("noConversations")}</span></p>}
      <ul className="convo-list">
        {sessions?.map((s) => (
          <li key={s.id} className={open === s.id ? "open" : ""}>
            <button className="convo-row" onClick={() => setOpen(open === s.id ? null : s.id)} aria-expanded={open === s.id}>
              <span className="convo-when">{new Date(s.started_at * 1000).toLocaleString(locale(lang), { dateStyle: "medium", timeStyle: "short", hour12: false })}</span>
              <span className="convo-reason">{s.title ? s.title[lang] : t("notFinished", lang)}</span>
              <span className="convo-meta">
                {LANG_NAME[s.lang as Lang] ?? s.lang}{s.demo ? ` · ${t("demoTag", lang)}` : ""} · {s.turns} {t("turns", lang)}
              </span>
            </button>
            {open === s.id && (
              <ol className="turns">
                {turns.map((tu) => (
                  <li key={tu.id} className={tu.speaker}>
                    <span className="who">{tu.speaker === "user" ? t("person", lang) : t("appName", lang)}</span>
                    <span className="txt">{tu.text}{tu.en && <small className="en">{tu.en}</small>}</span>
                    {tu.speaker === "user" && tu.stt_ms != null && (
                      <span className="ms">{t("sttTime", lang)} {tu.stt_ms} {t("ms", lang)} · {t("serverTime", lang)} {tu.reply_ms} {t("ms", lang)}</span>
                    )}
                  </li>
                ))}
              </ol>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
