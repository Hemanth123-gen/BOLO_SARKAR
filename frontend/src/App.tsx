import { useEffect, useState } from "react";
import { type Lang, t } from "./i18n";
import { useVoice } from "./useVoice";
import Talk from "./screens/Talk";
import Letter from "./screens/Letter";
import Conversations from "./screens/Conversations";
import Officer from "./screens/Officer";
import { Face } from "./screens/Avatar";

type Route = "talk" | "letter" | "complaint" | "conversations" | "officer";
const routeFromHash = (): Route => {
  const h = location.hash.replace("#/", "").split("?")[0];
  return h === "letter" || h === "complaint" || h === "conversations" || h === "officer" ? h : "talk";
};

export const LANGS: { id: Lang; label: string }[] = [
  { id: "te", label: "తెలుగు" }, { id: "hi", label: "हिन्दी" }, { id: "en", label: "English" },
];

function loadLang(): Lang {
  try {
    const saved = localStorage.getItem("lang");
    return saved === "hi" || saved === "en" ? saved : "te";
  } catch { return "te"; }
}

export default function App() {
  const [lang, setLang] = useState<Lang>(loadLang);
  const [route, setRoute] = useState<Route>(routeFromHash);
  const voice = useVoice(lang, setLang); // she can also switch by voice: "speak in English"
  const [askLang, setAskLang] = useState<Lang | null>(null);
  const staff = route === "officer" || route === "conversations";

  // Switching language clears the answer, so ask first whenever there is something to lose.
  const chooseLang = (l: Lang) => {
    if (l === lang) return;
    if (!staff && (voice.result || voice.status !== "idle")) setAskLang(l);
    else setLang(l);
  };
  const confirmLang = () => {
    if (askLang) { setLang(askLang); if (route !== "talk" && !staff) location.hash = "#/"; }
    setAskLang(null);
  };

  // The letter page has its own microphone for the form, and staff pages need none: stop the conversation there.
  useEffect(() => {
    if ((route === "letter" || route === "complaint" || staff) && voice.status !== "idle") voice.stop();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [route]);

  useEffect(() => {
    const onHash = () => { setRoute(routeFromHash()); scrollTo(0, 0); };
    addEventListener("hashchange", onHash);
    return () => removeEventListener("hashchange", onHash);
  }, []);
  useEffect(() => {
    document.documentElement.lang = lang;
    try { localStorage.setItem("lang", lang); } catch { /* private mode: fine */ }
  }, [lang]);

  const atHome = route === "talk" && voice.status === "idle" && !voice.result && voice.bubbles.length === 0;

  return (
    // One language on screen at a time: no English lines under Telugu or Hindi.
    <div className={`app lang-${lang} no-en ${staff ? "staff-app" : "people-app"}`}>
      {staff ? (
        <header className="o-header no-print">
          <a className="o-brand" href="#/officer">
            <span className="o-brand-mark" aria-hidden="true"><Face status="idle" /></span>
            <span><b>{t("appName", lang)}</b> · {t("officerDashboard", lang)}</span>
          </a>
          <nav className="o-nav">
            <a className={route === "officer" ? "on" : ""} href="#/officer">{t("officerDashboard", lang)}</a>
            <a className={route === "conversations" ? "on" : ""} href="#/conversations">{t("conversations", lang)}</a>
            <select value={lang} onChange={(e) => chooseLang(e.target.value as Lang)} aria-label={t("colLang", lang)}>
              {LANGS.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
            </select>
            <a className="o-back" href="#/">← {t("backToPeople", lang)}</a>
          </nav>
        </header>
      ) : (
        !atHome && (
          <header className="p-header no-print">
            <a className="p-brand" href="#/" onClick={() => { if (voice.status !== "idle") voice.stop(); }}>
              <span className="p-brand-mark" aria-hidden="true"><Face status="idle" /></span>
              <span>{t("avatarName", lang)}</span>
            </a>
            <div className="p-header-langs" role="radiogroup" aria-label={t("chooseLang", lang)}>
              {LANGS.map((l) => (
                <button key={l.id} role="radio" aria-checked={lang === l.id} className={lang === l.id ? "on" : ""} onClick={() => chooseLang(l.id)}>{l.label}</button>
              ))}
            </div>
          </header>
        )
      )}

      <main className={staff ? "o-main" : "p-main"}>
        {route === "talk" && <Talk lang={lang} voice={voice} chooseLang={chooseLang} />}
        {(route === "letter" || route === "complaint") && <Letter lang={lang} result={voice.result} kind={route} />}
        {route === "conversations" && <Conversations lang={lang} />}
        {route === "officer" && <Officer lang={lang} />}
      </main>

      {askLang && (
        <div className="modal-back no-print" role="dialog" aria-modal="true" aria-labelledby="ask-lang-title">
          <div className={`modal lang-${askLang}`}>
            <h2 id="ask-lang-title">{t("switchTitle", askLang)}</h2>
            <p>{t("switchBody", askLang)}</p>
            <div className="modal-actions">
              <button className="p-btn p-btn-main" onClick={confirmLang}>{t("yesSwitch", askLang)}</button>
              <button className="p-btn" onClick={() => setAskLang(null)} autoFocus>{t("noStay", lang)}</button>
            </div>
          </div>
        </div>
      )}

      {!staff && (
        <footer className="p-footer no-print">
          <p>🔒 {t("privacy", lang)}</p>
          {atHome && <a className="p-staff-link" href="#/officer">{t("forStaff", lang)}</a>}
        </footer>
      )}
    </div>
  );
}
