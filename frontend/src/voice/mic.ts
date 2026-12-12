import { MicVAD } from "@ricky0123/vad-web";

export type MicEvents = {
  onSpeechMaybe?: () => void;                 // the first frame that sounds like speech (not confirmed yet)
  onSpeechStart: () => void;                  // she started speaking (confirmed, not a cough)
  onSpeechEnd: (audio: Float32Array) => void; // she stopped: 16 kHz samples of what she said
  onMisfire: () => void;
  onLevel?: (probability: number) => void;    // live "am I being heard?" level, 0..1
  onSilentMic?: () => void;                   // the microphone gives pure silence (volume 0 or muted in the OS)
};

// Close to the library's defaults (0.3 / 0.25). Our first values (0.6) were too strict: a Bluetooth headset next
// to the mouth passed, but a laptop's built-in microphone, farther away and quieter, often did not.
const NORMAL = { positiveSpeechThreshold: 0.4, negativeSpeechThreshold: 0.28 };
// A little stricter while the app is talking, so its own voice from laptop speakers does not count as an
// interruption. Was 0.75 / 0.5: too strict. Echo cancellation also turns her voice down while the app talks, so a
// real interruption almost never stayed above 0.75 long enough, and the app talked on to the end of its sentence.
// The app also lowers its own volume the moment it may hear her (see useVoice), which makes the echo smaller.
const STRICT = { positiveSpeechThreshold: 0.55, negativeSpeechThreshold: 0.35 };

/**
 * Hands-free listening with Silero VAD running in the browser (no network delay).
 * 0.6 s of silence = she has finished. A fresh microphone stream is opened every time, so a headset that was
 * just plugged in or disconnected never leaves us listening to a dead device.
 */
export async function startMic(events: MicEvents): Promise<MicVAD> {
  // Even a quiet room has some noise. Exactly zero for 3 s means the OS input volume is 0 or muted.
  let loudest = 0;
  let frames = 0;
  let warned = false;
  const vad = await MicVAD.new({
    model: "v5",
    baseAssetPath: "/vad/",
    onnxWASMBasePath: "/vad/",
    ...NORMAL,
    redemptionMs: 600,
    preSpeechPadMs: 300,
    minSpeechMs: 350, // ignore very short sounds (a cough, a brief "hm"); "అవును" / "हाँ" are longer
    submitUserSpeechOnPause: false,
    startOnLoad: false,
    getStream: () =>
      navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      }),
    onFrameProcessed: (p, frame) => {
      events.onLevel?.(p.isSpeech);
      if (warned) return;
      for (let i = 0; i < frame.length; i++) loudest = Math.max(loudest, Math.abs(frame[i]));
      if (++frames > 90 && loudest < 0.0005) { warned = true; events.onSilentMic?.(); } // about 3 s of frames
      if (loudest >= 0.0005) warned = true; // sound is arriving: never warn
    },
    onSpeechStart: () => events.onSpeechMaybe?.(),
    onSpeechRealStart: events.onSpeechStart,
    onSpeechEnd: events.onSpeechEnd,
    onVADMisfire: events.onMisfire,
  });
  await vad.start();
  return vad;
}

export function setStrict(vad: MicVAD | null, strict: boolean) {
  vad?.setOptions(strict ? STRICT : NORMAL);
}
