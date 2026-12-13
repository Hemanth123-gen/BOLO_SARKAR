import { useCallback, useEffect, useRef, useState } from "react";
import type { MicVAD } from "@ricky0123/vad-web";
import type { Lang } from "./i18n";
import { Player, clipTo16k, floatToBase64Pcm16 } from "./voice/audio";
import { setStrict, startMic } from "./voice/mic";

export type Status = "idle" | "connecting" | "listening" | "hearing" | "thinking" | "speaking" | "typing" | "paused";
export type Line = { text: string; en: string; audio?: string };
export type Bubble = { who: "app" | "user"; text: string; en?: string; demo?: boolean; heard?: string };
export type Result = {
  reason_id: string; number: number; of?: number;
  title: Line; explain: Line[]; say: Line; documents: Line[]; facts: Record<string, string>;
  likely?: boolean; also?: { number: number; title: Line }[];
  why?: {
    matched: { fact: string; value: string }[];
    ruled_out: { number: number; id: string; title: Line; fact: string; value: string }[];
    not_needed: { number: number; id: string; title: Line }[];
  };
  case?: { id: string; follow_up: string };
  her_name?: string; // her name if she said it in the conversation: the letter starts with it filled in
  letter: { to: Line; subject: Line; details?: Line; body: Line };
  complaint: { to: Line; subject: Line; body: Line };
};
type Reply = {
  type: "reply"; turn: number; session: string; heard: string; lines: Line[]; asking: string | null;
  result: Result | null; command: string | null; facts: Record<string, string>; name?: string | null;
  timing: { stt_ms: number | null; reply_ms: number | null };
};
type Demo = { opening: { text: string; audio: string }; answers: Record<string, { text: string; audio: string }> };

const SILENCE_WAIT_MS = 600; // the VAD waits this long to be sure she finished; counted in the reply time we show
const NO_ANSWER_MS = 8000;   // listening this long with no speech at all: the server asks again, simpler (then pauses)

export function useVoice(lang: Lang, onSwitchLang?: (l: Lang) => void) {
  const switchLang = useRef(onSwitchLang);
  switchLang.current = onSwitchLang;
  const [status, setStatus] = useState<Status>("idle");
  const [bubbles, setBubbles] = useState<Bubble[]>([]);
  const [current, setCurrent] = useState<Line | null>(null);
  const [facts, setFacts] = useState<Record<string, string>>({});
  const [result, setResultState] = useState<Result | null>(() => {
    try { return JSON.parse(sessionStorage.getItem("result") || "null"); } catch { return null; }
  });
  const setResult = (r: Result | null) => {
    setResultState(r);
    try {
      if (r) sessionStorage.setItem("result", JSON.stringify(r));
      else { sessionStorage.removeItem("result"); sessionStorage.removeItem("letterFields"); } // new conversation: no old letter details
    } catch { /* fine */ }
  };
  const [replySeconds, setReplySeconds] = useState<number | null>(null);
  const [error, setError] = useState<"mic" | "offline" | "silentMic" | null>(null);
  const [demoRunning, setDemoRunning] = useState(false);
  const [session, setSession] = useState("");
  const [questionNo, setQuestionNo] = useState(0);
  const sttTimes = useRef<number[]>([]);
  const [sttAvg, setSttAvg] = useState<number | null>(null); // average speech-to-text time, shown in "How I decided"
  const lastAsking = useRef<string | null>(null);
  const textMode = useRef(false); // typing instead of speaking (no microphone)
  // "Noisy place? Hold to talk": the microphone only listens while she holds the avatar. Off by default; when off,
  // listening works exactly as before.
  const hold = useRef(false);
  const [holdMode, setHoldModeState] = useState(false);
  const holdTimer = useRef<number | undefined>(undefined);

  const ws = useRef<WebSocket | null>(null);
  const vad = useRef<MicVAD | null>(null);
  const player = useRef(new Player());
  const turn = useRef(0);
  const pending = useRef(0);
  const speechEndedAt = useRef(0);
  const unduck = useRef<number | undefined>(undefined);
  const lastLines = useRef<Line[]>([]);
  const playing = useRef<{ reply: Reply; index: number } | null>(null); // the reply being spoken, and its line
  const cutIn = useRef<{ reply: Reply; index: number } | null>(null);   // where she talked over it
  const demo = useRef<{ data: Demo; steps: number } | null>(null);
  const statusRef = useRef<Status>("idle");
  const langRef = useRef(lang);
  const setS = (s: Status) => { statusRef.current = s; setStatus(s); };
  /** What to show while waiting for her next answer. */
  const waiting = (): Status => (textMode.current && ws.current ? "typing" : vad.current ? "listening" : "idle");

  const send = (msg: object) => ws.current?.readyState === WebSocket.OPEN && ws.current.send(JSON.stringify(msg));

  const afterSpeaking = useCallback(async (reply: Reply) => {
    setStrict(vad.current, false);
    if (reply.command?.startsWith("lang:")) { // "speak in English": the page switches and starts afresh in it
      switchLang.current?.(reply.command.slice(5) as Lang);
      return;
    }
    if (reply.command === "pause") { // silent twice: stop listening, keep the conversation; the mic button resumes
      await vad.current?.pause();
      setS("paused");
      return;
    }
    if (reply.command === "end") { // she said thanks / "I'll handle it": stop listening, keep the result on screen
      demo.current = null; setDemoRunning(false);
      await vad.current?.pause();
      const socket = ws.current; ws.current = null; socket?.close();
      setS("idle");
      return;
    }
    const d = demo.current;
    if (d) {
      if (reply.result || d.steps > 12) { demo.current = null; setDemoRunning(false); setS("idle"); return; }
      const next = d.steps === 0 ? d.data.opening : reply.asking ? d.data.answers[reply.asking] : null;
      if (!next) { demo.current = null; setDemoRunning(false); setS("idle"); return; }
      d.steps++;
      setS("hearing");
      setBubbles((b) => [...b, { who: "user", text: next.text, demo: true }]);
      const [samples] = await Promise.all([clipTo16k(next.audio), player.current.playAll([next.audio])]);
      if (demo.current !== d) return; // the demo was stopped or restarted meanwhile
      submitAudio(samples);
      return;
    }
    setS(waiting());
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const onReply = useCallback(async (reply: Reply) => {
    if (reply.turn < pending.current) return; // an older reply she already talked over
    const cut = cutIn.current;
    cutIn.current = null;
    if ((reply.command === "resume" || reply.command === "ignore") && cut) {
      // She only said "hmm" / "okay" over the app: carry on from the sentence she cut into (no new bubbles).
      speak(cut.reply, cut.index);
      return;
    }
    if (reply.command === "ignore" || reply.command === "resume") { setS(waiting()); return; } // only humming
    setSession(reply.session);
    setFacts(reply.facts);
    if (reply.timing?.stt_ms != null && !demo.current) {
      sttTimes.current.push(reply.timing.stt_ms);
      setSttAvg(sttTimes.current.reduce((a, b) => a + b, 0) / sttTimes.current.length / 1000);
    }
    if (reply.asking && reply.asking !== lastAsking.current) setQuestionNo((n) => n + 1);
    lastAsking.current = reply.asking;
    if (reply.heard) {
      setBubbles((b) => {
        if (!demo.current) return [...b, { who: "user" as const, text: reply.heard }];
        // Demo: show what speech recognition really heard under the demo sentence.
        const i = b.map((x) => x.who).lastIndexOf("user");
        return i < 0 ? b : b.map((x, j) => (j === i ? { ...x, heard: reply.heard } : x));
      });
    }
    if (reply.result) setResult({ ...reply.result, her_name: reply.name ?? undefined });
    if (reply.command === "stop") { player.current.stop(); setS(waiting()); return; }
    if (reply.command === "restart") { setResult(null); setFacts({}); setQuestionNo(0); lastAsking.current = null; }
    if (!reply.lines.length) { afterSpeaking(reply); return; }
    lastLines.current = reply.lines;
    setBubbles((b) => [...b, ...reply.lines.map((l) => ({ who: "app" as const, text: l.text, en: l.en }))]);
    speak(reply, 0);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [afterSpeaking]);

  /** Speak a reply's lines from `from` on (from > 0: carrying on after she only said "hmm" over it). */
  async function speak(reply: Reply, from: number) {
    setS("speaking");
    setStrict(vad.current, true);
    let first = from === 0;
    const done = await player.current.playAll(reply.lines.slice(from).map((l) => l.audio!), (i) => {
      playing.current = { reply, index: from + i };
      setCurrent(reply.lines[from + i]);
      if (first && reply.turn > 0 && speechEndedAt.current) {
        setReplySeconds((performance.now() - speechEndedAt.current + (demo.current ? 0 : SILENCE_WAIT_MS)) / 1000);
      }
      first = false;
    });
    if (done) { playing.current = null; afterSpeaking(reply); }
  }

  const connect = useCallback((isDemo: boolean) => new Promise<void>((resolve) => {
    ws.current?.close();
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const socket = new WebSocket(`${proto}://${location.host}/ws`);
    ws.current = socket;
    socket.onopen = () => {
      setError(null);
      turn.current = 0; pending.current = 0;
      socket.send(JSON.stringify({ type: "start", lang: langRef.current, demo: isDemo, turn: 0 }));
      resolve();
    };
    socket.onmessage = (e) => onReply(JSON.parse(e.data));
    socket.onclose = () => { if (ws.current === socket && statusRef.current !== "idle") setError("offline"); };
  }), [onReply]);

  function submitAudio(samples: Float32Array) {
    const id = ++turn.current;
    pending.current = id;
    speechEndedAt.current = performance.now();
    setS("thinking");
    // Cut in before the last line (the question)? Then "okay" / "hmm" only means she is listening along.
    const cut = cutIn.current;
    const early = !!cut && cut.index < cut.reply.lines.length - 1;
    // What the app was saying when she cut in (that sentence and the one before): the server removes it if the
    // microphone also picked it up from the speakers, so her words are not mixed with the app's.
    const appSaid = cut ? cut.reply.lines.slice(Math.max(0, cut.index - 1), cut.index + 1).map((l) => l.text).join(" ") : "";
    send({ type: "audio", turn: id, pcm: floatToBase64Pcm16(samples), interrupted: early, app_said: appSaid });
  }

  /** Always a fresh microphone stream: the device may have changed (headset connected or disconnected). */
  async function openMic() {
    const old = vad.current;
    vad.current = null;
    await old?.destroy();
    vad.current = await startMic({
      onSpeechMaybe: () => {
        // She may be starting to talk over the app: speak softly at once (she hears it is listening, and the echo
        // gets smaller so her voice is detected sooner). Back to full volume if it is not confirmed soon.
        if (demo.current || !player.current.playing) return;
        player.current.duck(true);
        clearTimeout(unduck.current);
        unduck.current = window.setTimeout(() => player.current.duck(false), 1500);
      },
      onSpeechStart: () => {
        if (demo.current) return;
        clearTimeout(unduck.current);
        if (player.current.playing) { // she interrupted: stop talking at once, but remember where
          cutIn.current = playing.current;
          player.current.stop();
        }
        if (statusRef.current === "thinking") send({ type: "cancel", turn: pending.current });
        setS("hearing");
      },
      onSpeechEnd: (audio) => { if (!demo.current) submitAudio(audio); },
      onMisfire: () => {
        clearTimeout(unduck.current);
        player.current.duck(false); // only a noise: full volume again
        if (statusRef.current === "hearing") setS("listening");
      },
      onLevel: (p) => document.documentElement.style.setProperty("--level", p.toFixed(2)),
      onSilentMic: () => setError("silentMic"),
    });
    setStrict(vad.current, player.current.playing);
    if (hold.current) await vad.current.pause(); // hold to talk: wait until she presses
  }

  // Silence: listening with no speech for 8 s while the conversation is open (not after the answer, not in the
  // demo, not while typing). The timer restarts every time the status changes (she spoke, the app spoke...).
  useEffect(() => {
    if (status !== "listening" || result || demo.current || textMode.current || hold.current) return;
    const id = window.setTimeout(() => {
      if (statusRef.current !== "listening" || ws.current?.readyState !== WebSocket.OPEN) return;
      const t = ++turn.current;
      pending.current = t;
      speechEndedAt.current = 0;
      setS("thinking");
      send({ type: "silence", turn: t });
    }, NO_ANSWER_MS);
    return () => clearTimeout(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, result]);

  /** After a pause: listen again, same conversation. */
  const resume = useCallback(async () => {
    if (ws.current?.readyState !== WebSocket.OPEN) return start();
    try {
      if (!hold.current) await vad.current?.start();
    } catch {
      setError("mic");
      return;
    }
    setS("listening");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // A headset was plugged in or removed while talking: switch to the new microphone without losing the conversation.
  useEffect(() => {
    const onChange = () => {
      if (vad.current && !demo.current && statusRef.current !== "idle") openMic().catch(() => setError("mic"));
    };
    navigator.mediaDevices?.addEventListener?.("devicechange", onChange);
    return () => navigator.mediaDevices?.removeEventListener?.("devicechange", onChange);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const resetView = () => {
    setBubbles([]); setResult(null); setFacts({}); setCurrent(null); setReplySeconds(null); setQuestionNo(0); lastAsking.current = null;
    sttTimes.current = []; setSttAvg(null);
  };

  const start = useCallback(async () => {
    stopDemo();
    textMode.current = false;
    resetView();
    setS("connecting");
    try {
      await openMic();
    } catch {
      setError("mic");
      setS("idle");
      return;
    }
    await connect(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [connect]);

  const startDemo = useCallback(async () => {
    textMode.current = false;
    player.current.stop();
    await vad.current?.pause();
    resetView();
    setS("connecting");
    const data: Demo = await (await fetch(`/api/demo/${langRef.current}`)).json();
    demo.current = { data, steps: 0 };
    setDemoRunning(true);
    await connect(true);
  }, [connect]);

  function stopDemo() {
    if (demo.current) { demo.current = null; setDemoRunning(false); }
  }

  const stop = useCallback(async () => {
    stopDemo();
    textMode.current = false;
    player.current.stop();
    await vad.current?.pause();
    ws.current?.close();
    ws.current = null;
    setS("idle");
  }, []);

  const repeat = useCallback(() => {
    if (!lastLines.current.length) return;
    onReply({ type: "reply", turn: pending.current, session, heard: "", lines: lastLines.current, asking: null, result: null, command: null, facts, timing: { stt_ms: null, reply_ms: null } });
  }, [onReply, session, facts]);

  const sendText = useCallback(async (text: string) => {
    if (!text.trim()) return;
    if (ws.current?.readyState !== WebSocket.OPEN) { // typing from the start screen: open a text-only conversation
      stopDemo();
      textMode.current = !vad.current || statusRef.current === "idle";
      if (textMode.current) await vad.current?.pause();
      resetView();
      setS("connecting");
      await connect(false);
    }
    const id = ++turn.current;
    pending.current = id;
    speechEndedAt.current = 0;
    player.current.stop();
    setS("thinking");
    send({ type: "text", turn: id, text });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [connect]);

  /** Was typing, now wants to speak: switch on the microphone without losing the conversation. */
  const enableMic = useCallback(async () => {
    try {
      await openMic();
    } catch {
      setError("mic");
      return;
    }
    textMode.current = false;
    setS(player.current.playing ? "speaking" : "listening");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Switching language starts a fresh conversation in that language.
  useEffect(() => {
    if (langRef.current === lang) return;
    langRef.current = lang;
    if (demo.current) { startDemo(); return; } // restart the demo in the new language
    if (statusRef.current === "idle") { resetView(); return; } // an old answer in the other language would confuse
    if (statusRef.current !== "idle") { player.current.stop(); resetView(); setS("connecting"); connect(false); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang]);

  const setHoldMode = useCallback(async (on: boolean) => {
    hold.current = on;
    setHoldModeState(on);
    clearTimeout(holdTimer.current);
    const s = statusRef.current;
    if (!vad.current || demo.current || textMode.current || s === "idle" || s === "paused") return;
    if (on) await vad.current.pause();
    else await vad.current.start();
  }, []);
  /** Hold to talk: she pressed the avatar. Listen (talking over the app still stops it, as usual). */
  const holdDown = useCallback(async () => {
    clearTimeout(holdTimer.current);
    if (hold.current && vad.current && !demo.current) await vad.current.start();
  }, []);
  /** She let go: keep listening a moment so the end of her sentence is caught, then stop. */
  const holdUp = useCallback(() => {
    clearTimeout(holdTimer.current);
    if (hold.current) holdTimer.current = window.setTimeout(() => { if (hold.current) vad.current?.pause(); }, 1500);
  }, []);

  useEffect(() => () => { player.current.stop(); vad.current?.destroy(); ws.current?.close(); }, []);

  return {
    status, bubbles, current, facts, result, replySeconds, error, demoRunning, session, questionNo, sttAvg,
    start, startDemo, stop, repeat, sendText, enableMic, resume, holdMode, setHoldMode, holdDown, holdUp,
  };
}
