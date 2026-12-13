import type { MicVAD } from "@ricky0123/vad-web";
import { setStrict, startMic } from "./mic";

type Options = {
  timeoutMs?: number;   // give up if she says nothing for this long (counted from relax() when listening starts early)
  joinMs?: number;      // numbers are said with pauses: pieces that follow within this time are joined into one answer
  onHearing?: () => void;
  onMaybe?: (maybe: boolean) => void; // a sound that may be speech (true), or it was only noise (false)
  early?: boolean;      // start listening while the app is still talking, so she can answer over it (barge-in)
};

/**
 * Listen for one short answer (a name, a number, yes / no) and stop. Resolves with 16 kHz samples, or null if she
 * said nothing before the timeout or the recording was cancelled, or "noMic" if the microphone could not be opened.
 * A fresh microphone stream is opened each time and always closed afterwards.
 *
 * early: the microphone opens while the question is still playing, with the stricter thresholds the conversation
 * uses while it talks (its own voice from laptop speakers must not count). Call relax() when the app stops talking:
 * normal thresholds, and the silence timeout starts then.
 */
export function recordOnce({ timeoutMs = 9000, joinMs = 0, onHearing, onMaybe, early = false }: Options = {}): {
  done: Promise<Float32Array | null | "noMic">; cancel: () => void; relax: () => void;
} {
  let vad: MicVAD | null = null;
  let finished = false;
  let strict = early;
  let speaking = false;
  let resolve!: (v: Float32Array | null | "noMic") => void;
  const done = new Promise<Float32Array | null | "noMic">((r) => { resolve = r; });
  let timer: ReturnType<typeof setTimeout> | undefined;
  const pieces: Float32Array[] = [];

  const joined = () => {
    if (!pieces.length) return null;
    const out = new Float32Array(pieces.reduce((n, p) => n + p.length + 3200, 0));
    let at = 0;
    for (const p of pieces) { out.set(p, at); at += p.length + 3200; } // 0.2 s of silence between pieces
    return out;
  };
  const finish = (value: Float32Array | null | "noMic") => {
    if (finished) return;
    finished = true;
    clearTimeout(timer);
    const v = vad;
    vad = null;
    v?.destroy();
    resolve(value);
  };
  const arm = (ms: number, then: () => void) => { clearTimeout(timer); timer = setTimeout(then, ms); };
  // While the app is still talking, there is no silence timeout: she can't be expected to answer yet.
  const waitForAnswer = () => { if (strict) clearTimeout(timer); else arm(timeoutMs, () => finish(null)); };

  startMic({
    onSpeechMaybe: () => onMaybe?.(true),
    onSpeechStart: () => { speaking = true; arm(25000, () => finish(joined())); onHearing?.(); },
    onSpeechEnd: (audio) => {
      speaking = false;
      onMaybe?.(false);
      pieces.push(audio);
      if (!joinMs) finish(joined());
      else arm(joinMs, () => finish(joined()));
    },
    onMisfire: () => {
      speaking = false;
      onMaybe?.(false);
      if (pieces.length) arm(Math.max(joinMs, 600), () => finish(joined()));
      else waitForAnswer();
    },
    onSilentMic: () => { if (!pieces.length) finish("noMic"); }, // volume 0 or muted: waiting would never help
  }).then((v) => {
    if (finished) { v.destroy(); return; }
    vad = v;
    if (strict) setStrict(v, true);
    waitForAnswer();
  }).catch(() => finish("noMic")); // blocked or no microphone: say so instead of waiting

  const relax = () => {
    if (!strict || finished) return;
    strict = false;
    if (vad) setStrict(vad, false);
    if (!speaking && !pieces.length) waitForAnswer();
  };
  return { done, cancel: () => finish(null), relax };
}
