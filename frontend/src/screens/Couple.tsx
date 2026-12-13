import { type Lang, t } from "../i18n";

/** A warm picture of a smiling grandfather and grandmother. Drawn here (no image file), so it works offline. */
export default function Couple({ lang }: { lang: Lang }) {
  return (
    <svg className="couple" viewBox="0 0 360 170" role="img" aria-label={t("heroPicture", lang)}>
      <defs>
        <linearGradient id="cp-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#fde7c4" /><stop offset="1" stopColor="#fff6e6" />
        </linearGradient>
      </defs>
      <rect width="360" height="170" rx="22" fill="url(#cp-sky)" />
      <circle cx="300" cy="44" r="22" fill="#fbbf24" opacity=".55" />
      <path d="M0 140q90-26 180 0t180 0v30H0z" fill="#d9ead3" />
      {/* grandfather: white hair, glasses, white kurta, shawl */}
      <g transform="translate(118 30)">
        <path d="M-40 140c2-36 18-58 40-58s38 22 40 58z" fill="#f8fafc" />
        <path d="M-30 96c14 16 46 16 60 0l6 14c-20 14-52 14-72 0z" fill="#b45309" opacity=".75" />
        <rect x="-9" y="56" width="18" height="18" rx="7" fill="#a86b45" />
        <ellipse cx="0" cy="40" rx="27" ry="30" fill="#b67a52" />
        <path d="M-27 34c0-18 12-28 27-28s27 10 27 28c-6-8-10-12-12-12-8 6-22 6-30 0-2 0-6 4-12 12z" fill="#e5e7eb" />
        <ellipse cx="-27" cy="42" rx="4" ry="6" fill="#a86b45" /><ellipse cx="27" cy="42" rx="4" ry="6" fill="#a86b45" />
        <g stroke="#374151" strokeWidth="2" fill="none"><circle cx="-10" cy="38" r="7" /><circle cx="10" cy="38" r="7" /><path d="M-3 38h6" /></g>
        <circle cx="-10" cy="38" r="2" fill="#1f2937" /><circle cx="10" cy="38" r="2" fill="#1f2937" />
        <path d="M-12 54q12 8 24 0" stroke="#e5e7eb" strokeWidth="5" strokeLinecap="round" fill="none" />
        <path d="M-7 56q7 5 14 0" stroke="#7f1d1d" strokeWidth="2.4" strokeLinecap="round" fill="none" />
      </g>
      {/* grandmother: grey hair in a bun, bindi, maroon saree with gold border */}
      <g transform="translate(220 38)">
        <path d="M-40 132c2-34 18-54 40-54s38 20 40 54z" fill="#9f1239" />
        <path d="M22 84c-18 10-30 26-36 48h12c6-18 16-32 30-40z" fill="#f59e0b" />
        <rect x="-8" y="52" width="16" height="16" rx="7" fill="#a86b45" />
        <circle cx="22" cy="12" r="11" fill="#9ca3af" />
        <ellipse cx="0" cy="36" rx="25" ry="28" fill="#b67a52" />
        <path d="M-25 32c0-18 11-28 25-28s25 10 25 28c-8-8-16-14-25-16-9 2-17 8-25 16z" fill="#9ca3af" />
        <circle cx="0" cy="22" r="2.6" fill="#b91c1c" />
        <path d="M-12 34q4 3 8 0M4 34q4 3 8 0" stroke="#1f2937" strokeWidth="2.2" strokeLinecap="round" fill="none" />
        <path d="M-8 46q8 7 16 0" stroke="#7f1d1d" strokeWidth="2.4" strokeLinecap="round" fill="none" />
        <circle cx="-13" cy="42" r="4" fill="#e8846f" opacity=".35" /><circle cx="13" cy="42" r="4" fill="#e8846f" opacity=".35" />
        <circle cx="-25" cy="44" r="2.4" fill="#e0a526" /><circle cx="25" cy="44" r="2.4" fill="#e0a526" />
      </g>
      {/* hands held together */}
      <ellipse cx="168" cy="150" rx="12" ry="8" fill="#b67a52" />
    </svg>
  );
}
