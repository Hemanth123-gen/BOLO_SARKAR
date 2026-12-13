import { type Lang, t } from "../i18n";
import type { Status } from "../useVoice";

/** What she is doing, in words under the avatar. */
export function avatarLabel(status: Status, lang: Lang, holdMode = false): string {
  switch (status) {
    case "listening": return holdMode ? t("holdMe", lang) : t("imListening", lang);
    case "hearing": return t("imListening", lang);
    case "thinking": return t("letMeCheck", lang);
    case "speaking": return t("sheSpeaks", lang);
    case "paused": return t("tapWhenReady", lang);
    case "connecting": return t("gettingReady", lang);
    case "typing": return t("typeHere", lang);
    default: return t("tapMe", lang);
  }
}

/** Bolo Sarkar: a kind young woman in a teal saree with a saffron border. Drawn here (no image file), so it works
 *  offline. Her face shows what is happening: smiling (waiting), a green glow (listening), three dots (thinking),
 *  mouth moving (speaking), eyes closed (paused). */
export function Face({ status }: { status: Status }) {
  const sleepy = status === "paused";
  const talking = status === "speaking";
  return (
    <svg className="av-svg" viewBox="0 0 200 200" aria-hidden="true">
      <defs>
        <clipPath id="av-clip"><circle cx="100" cy="100" r="96" /></clipPath>
        <radialGradient id="av-bg" cx="50%" cy="40%" r="60%">
          <stop offset="0" stopColor="#fff7e8" /><stop offset="1" stopColor="#fde3c0" />
        </radialGradient>
      </defs>
      <g clipPath="url(#av-clip)">
        <circle cx="100" cy="100" r="96" fill="url(#av-bg)" />
        {/* hair at the back, and a bun with a jasmine string */}
        <ellipse cx="100" cy="78" rx="46" ry="48" fill="#2b1a12" />
        <circle cx="140" cy="62" r="15" fill="#2b1a12" />
        <path d="M128 52c6-6 16-6 22 0" stroke="#fffaf0" strokeWidth="4" strokeLinecap="round" strokeDasharray="1 5" fill="none" />
        {/* body: blouse, saree in teal, saffron border over the shoulder */}
        <path d="M30 200c4-40 30-62 70-62s66 22 70 62z" fill="#0f766e" />
        <path d="M70 142c-8 18-10 38-8 58h10c-2-20 2-38 10-54z" fill="#b45309" opacity=".35" />
        <path d="M124 140c-26 14-44 34-54 60h18c10-22 26-40 48-52z" fill="#f59e0b" />
        <path d="M128 144c-24 13-40 31-49 56" stroke="#fde68a" strokeWidth="2" fill="none" strokeDasharray="3 4" />
        <path d="M84 136h32l-6 12H90z" fill="#7c2d12" />
        {/* neck and face */}
        <rect x="88" y="112" width="24" height="26" rx="10" fill="#b9774e" />
        <ellipse cx="100" cy="90" rx="34" ry="38" fill="#c98a5e" />
        <ellipse cx="66" cy="94" rx="5" ry="8" fill="#b9774e" />
        <ellipse cx="134" cy="94" rx="5" ry="8" fill="#b9774e" />
        <circle cx="66" cy="104" r="3.4" fill="#e0a526" />
        <circle cx="134" cy="104" r="3.4" fill="#e0a526" />
        {/* hair at the front, parted in the middle */}
        <path d="M66 82c0-26 16-40 34-40s34 14 34 40c-10-10-22-20-34-22-12 2-24 12-34 22z" fill="#2b1a12" />
        <path d="M100 44v14" stroke="#b91c1c" strokeWidth="2.4" strokeLinecap="round" />
        {/* bindi, brows, eyes */}
        <circle cx="100" cy="70" r="3.2" fill="#b91c1c" />
        <path d="M80 76q8-5 15 0M105 76q7-5 15 0" stroke="#2b1a12" strokeWidth="2.6" strokeLinecap="round" fill="none" />
        {sleepy ? (
          <path className="av-eyes" d="M80 88q7 5 14 0M106 88q7 5 14 0" stroke="#2b1a12" strokeWidth="3" strokeLinecap="round" fill="none" />
        ) : (
          <g className="av-eyes">
            <ellipse cx="87" cy="87" rx="4.6" ry="5.4" fill="#2b1a12" />
            <ellipse cx="113" cy="87" rx="4.6" ry="5.4" fill="#2b1a12" />
            <circle cx="88.6" cy="85.4" r="1.5" fill="#fff" />
            <circle cx="114.6" cy="85.4" r="1.5" fill="#fff" />
          </g>
        )}
        <path d="M100 92q-3 9 0 11" stroke="#9a5f3c" strokeWidth="2" strokeLinecap="round" fill="none" />
        <circle cx="80" cy="102" r="6" fill="#e8846f" opacity=".35" />
        <circle cx="120" cy="102" r="6" fill="#e8846f" opacity=".35" />
        {/* mouth: a smile, or moving while she speaks, or small and calm when asleep */}
        {talking ? (
          <ellipse className="av-mouth-talk" cx="100" cy="111" rx="8" ry="5" fill="#7f1d1d" />
        ) : sleepy ? (
          <path d="M94 112q6 3 12 0" stroke="#7f1d1d" strokeWidth="3" strokeLinecap="round" fill="none" />
        ) : (
          <path d="M88 108q12 12 24 0" stroke="#7f1d1d" strokeWidth="3.4" strokeLinecap="round" fill="#fff" />
        )}
      </g>
    </svg>
  );
}

type Props = {
  status: Status; lang: Lang; size: "big" | "small"; disabled?: boolean; holdMode?: boolean;
  onTap: () => void; onHoldDown?: () => void; onHoldUp?: () => void;
};

/** The avatar is the talk button: tap her to start (or, in hold-to-talk mode, hold her while speaking). */
export default function Avatar({ status, lang, size, disabled, holdMode, onTap, onHoldDown, onHoldUp }: Props) {
  const label = avatarLabel(status, lang, holdMode);
  const holding = holdMode && (status === "listening" || status === "hearing" || status === "speaking");
  return (
    <div className={`avatar avatar-${size} av-${status}`}>
      <button
        className="av-button"
        onClick={holding ? undefined : onTap}
        onPointerDown={holding ? (e) => { e.currentTarget.setPointerCapture(e.pointerId); onHoldDown?.(); } : undefined}
        onPointerUp={holding ? onHoldUp : undefined}
        onPointerCancel={holding ? onHoldUp : undefined}
        onKeyDown={holding ? (e) => { if ((e.key === " " || e.key === "Enter") && !e.repeat) { e.preventDefault(); onHoldDown?.(); } } : undefined}
        onKeyUp={holding ? (e) => { if (e.key === " " || e.key === "Enter") onHoldUp?.(); } : undefined}
        onContextMenu={(e) => e.preventDefault()}
        disabled={disabled}
        aria-label={`${t("avatarName", lang)}: ${label}`}
      >
        <span className="av-glow" aria-hidden="true" />
        <Face status={status} />
        {(status === "thinking" || status === "connecting") && (
          <span className="av-dots" aria-hidden="true"><i /><i /><i /></span>
        )}
        {status === "paused" && <span className="av-zzz" aria-hidden="true">z<small>z</small></span>}
      </button>
      <div className="av-name">{t("avatarName", lang)}</div>
      {size === "big" && <div className="av-sub">{t("avatarSub", lang)}</div>}
      <div className={`av-state av-state-${status}`} role="status" aria-live="polite">{label}</div>
    </div>
  );
}
