import { useEffect, useState } from "react";
import { type Lang, en, t } from "./i18n";
import { useVoice } from "./useVoice";
import Talk from "./screens/Talk";
import Letter from "./screens/Letter";
import Conversations from "./screens/Conversations";
import Officer from "./screens/Officer";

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
  // English subtitles under Telugu / Hindi, for judges and helpers who don't read the language. Off by default.
  const [subs, setSubs] = useState<boolean>(() => {
    if (/[?&]subs=1/.test(location.search + location.hash)) return true;
    try { return localStorage.getItem("subs") === "1"; } catch { return false; }
  });
  const toggleSubs = () => setSubs((v) => { try { localStorage.setItem("subs", v ? "0" : "1"); } catch { /* fine */ } return !v; });

  // Switching language clears the answer, so ask first whenever there is something to lose.
  const chooseLang = (l: Lang) => {
    if (l === lang) return;
    if (voice.result || voice.status !== "idle") setAskLang(l);
    else setLang(l);
  };
  const confirmLang = () => {
    if (askLang) { setLang(askLang); if (route !== "talk" && route !== "conversations") location.hash = "#/"; }
    setAskLang(null);
  };

  // The letter page has its own microphone for the form: never let the conversation keep listening behind it.
  useEffect(() => {
    if ((route === "letter" || route === "complaint") && voice.status !== "idle") voice.stop();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [route]);

  useEffect(() => {
    const onHash = () => setRoute(routeFromHash());
    addEventListener("hashchange", onHash);
    return () => removeEventListener("hashchange", onHash);
  }, []);
  useEffect(() => {
    document.documentElement.lang = lang;
    try { localStorage.setItem("lang", lang); } catch { /* private mode: fine */ }
  }, [lang]);

  return (
    // Each screen is in one language only, unless English subtitles are switched on (for judges and helpers).
    <div className={`app lang-${lang} ${subs && lang !== "en" ? "subs" : "no-en"}`}>
      <header className="topbar no-print">
        <a className="brand" href="#/" aria-label={en("appName")}>
          <span className="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="22" height="22"><rect x="9" y="3" width="6" height="11" rx="3" fill="currentColor" /><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" /></svg>
          </span>
          <span className="brand-text">
            <span className="brand-name">{t("appName", lang)}</span>
            <span className="brand-sub">{t("brandSub", lang)}</span>
          </span>
        </a>
        <nav className="top-actions">
          <div className="seg" role="radiogroup" aria-label="Language">
            {LANGS.map((l) => (
              <button key={l.id} role="radio" aria-checked={lang === l.id} className={`lang-btn-${l.id} ${lang === l.id ? "on" : ""}`}
                onClick={() => chooseLang(l.id)}>{l.label}</button>
            ))}
          </div>
          {lang !== "en" && (
            <button className={`subs-btn ${subs ? "on" : ""}`} onClick={toggleSubs} aria-pressed={subs}
              title="Show English subtitles under every line">
              {subs ? "✓ " : ""}EN subtitles
            </button>
          )}
          <a className={`navlink ${route === "officer" ? "active" : ""}`} href="#/officer">
            <span>{t("officer", lang)}</span><small>{en("officer")}</small>
          </a>
          <a className={`navlink ${route === "conversations" ? "active" : ""}`} href="#/conversations">
            <span>{t("conversations", lang)}</span><small>{en("conversations")}</small>
          </a>
        </nav>
      </header>

      <div className="layout">
        <main className="main">
          {route === "talk" && <Talk lang={lang} voice={voice} />}
          {(route === "letter" || route === "complaint") && <Letter lang={lang} result={voice.result} kind={route} />}
          {route === "conversations" && <Conversations lang={lang} />}
          {route === "officer" && <Officer lang={lang} />}
        </main>
      </div>

      {askLang && (
        <div className="modal-back no-print" role="dialog" aria-modal="true" aria-labelledby="ask-lang-title">
          <div className={`modal lang-${askLang}`}>
            <h2 id="ask-lang-title">{t("switchTitle", askLang)}</h2>
            <p>{t("switchBody", askLang)}</p>
            <div className="modal-actions">
              <button className="btn btn-primary btn-big" onClick={confirmLang}>
                <span>{t("yesSwitch", askLang)}</span><small>{en("yesSwitch")}</small>
              </button>
              <button className="btn btn-big" onClick={() => setAskLang(null)} autoFocus>
                <span>{t("noStay", lang)}</span><small>{en("noStay")}</small>
              </button>
            </div>
          </div>
        </div>
      )}

      <footer className="footer no-print">
        <span>{t("privacy", lang)}</span>
        <small>{en("privacy")}</small>
      </footer>
    </div>
  );
}
