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
// 13 Dec demo practice (Bluetooth headset): fan noise, a far TV and humming still started "hearing". Now a little
// stricter (0.45 / 0.3, 400 ms) AND every piece must pass the voice check below before it counts.
// Later the same day: names and soft word endings were cut off ("నా పేరు" and no name), and laptop mics heard less.
// Start and end are looser again (0.4 / 0.25: a soft syllable no longer ends the sentence; 0.6 s of sound kept from
// before the start); the voice check below still keeps noise out.
const NORMAL = { positiveSpeechThreshold: 0.4, negativeSpeechThreshold: 0.25, minSpeechMs: 400, preSpeechPadMs: 600 };
// A little stricter while the app is talking, so its own voice from laptop speakers does not count as an
// interruption. Was 0.75 / 0.5: too strict. Echo cancellation also turns her voice down while the app talks, so a
// real interruption almost never stayed above 0.75 long enough, and the app talked on to the end of its sentence.
// The app also lowers its own volume the moment it may hear her (see useVoice), which makes the echo smaller.
// 13 Dec live test: an interruption was only caught after about two words, and those words were missing from what
// was heard. Echo cancellation turns her voice down while the app talks, so 0.55 + 350 ms of strong speech took too
// long. Now 0.5 + 200 ms to stop the app, and 0.8 s of sound kept from BEFORE that, so her first words are not lost.
// Later: 0.8 s before her voice also caught the app's own last words from the speakers, and they were mixed into what
// she said. Now 0.5 s (her first word still fits), and the server removes the app's words if any are left.
const STRICT = { positiveSpeechThreshold: 0.5, negativeSpeechThreshold: 0.33, minSpeechMs: 200, preSpeechPadMs: 500 };

// The voice check. Noise and far-away talk make the model only half sure (0.4-0.7) for a while; a real voice close
// to the microphone is very sure (0.9+) for most of each word. A piece counts only if ALL of these hold:
//  1. at least SURE_FRAMES frames (32 ms each) the model is very sure about, and enough of the piece is that sure;
//  2. it is clearly louder than the room's background noise;
//  3. it is not far softer than HER OWN voice (learned from what she said before): a TV, people talking at a
//     distance, rustling and tapping are much softer than her voice at the microphone;
//  4. it is above a minimum level at all (a whisper from across the room is not her talking to the app).
// 13 Dec evening: low noises still came through (browser noise suppression makes the "room" nearly silent, so any
// small sound was "louder than the room"). Checks 3 and 4 and the stricter numbers in 1 were added for that.
const SURE = 0.8;
const SURE_FRAMES = 8;        // about a quarter second of clear voice; even a short "అవును" / "हाँ" has more
const SURE_SHARE = 0.35;      // and at least a third of the voiced part is clear voice (noise is mostly "half sure")
const LOUDER_THAN_ROOM = 2;   // about 6 dB over the background
const HER_VOICE_SHARE = 0.3;  // not more than about 10 dB softer than her usual voice
const MIN_LEVEL = 0.004;      // about -48 dBFS: below this it is not someone talking into this microphone
const rms = (f: Float32Array) => { let s = 0; for (let i = 0; i < f.length; i++) s += f[i] * f[i]; return Math.sqrt(s / f.length); };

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
  // Voice check state for the current piece (reset when a piece ends, and in silence before one starts).
  let sure = 0, voiceSum = 0, voiceFrames = 0, inPiece = false, started = false, maybe = false;
  let room = 0;  // background level (frames the model says are not speech)
  let her = 0;   // her usual voice level, learned from the pieces that were accepted
  const reset = () => { sure = 0; voiceSum = 0; voiceFrames = 0; inPiece = false; started = false; maybe = false; };
  const level = () => voiceSum / Math.max(1, voiceFrames);
  const loudEnough = () =>
    level() >= MIN_LEVEL && (room === 0 || level() >= LOUDER_THAN_ROOM * room) && (her === 0 || level() >= HER_VOICE_SHARE * her);
  const isVoice = () => sure >= SURE_FRAMES && sure >= SURE_SHARE * voiceFrames && loudEnough();
  const vad = await MicVAD.new({
    model: "v5",
    baseAssetPath: "/vad/",
    onnxWASMBasePath: "/vad/",
    ...NORMAL,
    redemptionMs: 600, // (NORMAL also sets minSpeechMs 400: ignore a cough or a brief "hm"; "అవును" / "हाँ" are longer)
    submitUserSpeechOnPause: false,
    startOnLoad: false,
    getStream: () =>
      navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      }),
    onFrameProcessed: (p, frame) => {
      // (The library reports each frame BEFORE the start / end events that frame causes.)
      const l = rms(frame);
      if (p.isSpeech < 0.15) room = room === 0 ? l : room * 0.97 + l * 0.03;
      if (!inPiece && p.isSpeech < 0.3) { sure = 0; voiceSum = 0; voiceFrames = 0; maybe = false; }
      if (p.isSpeech >= SURE) sure++;
      if (p.isSpeech >= 0.5) { voiceSum += l; voiceFrames++; }
      // She may be starting to talk over the app: only after a few clear frames (not on every small sound).
      if (!maybe && sure >= 3 && loudEnough()) { maybe = true; events.onSpeechMaybe?.(); }
      // Library said "speech started" but it was not a clear voice yet: say it now, once it is.
      if (inPiece && !started && isVoice()) { started = true; events.onSpeechStart(); }
      events.onLevel?.(p.isSpeech);
      if (warned) return;
      for (let i = 0; i < frame.length; i++) loudest = Math.max(loudest, Math.abs(frame[i]));
      if (++frames > 90 && loudest < 0.0005) { warned = true; events.onSilentMic?.(); } // about 3 s of frames
      if (loudest >= 0.0005) warned = true; // sound is arriving: never warn
    },
    onSpeechRealStart: () => {
      inPiece = true;
      if (isVoice()) { started = true; events.onSpeechStart(); } // else: wait for a clear voice (see above)
    },
    onSpeechEnd: (audio) => {
      const ok = started || isVoice();
      // Learn her voice level: rise at once to her clear voice, sink only slowly (a soft noise that slipped through
      // first must not teach us that her voice is soft).
      if (ok) her = Math.max(level(), her * 0.8 + level() * 0.2);
      reset();
      if (ok) events.onSpeechEnd(audio);
      else events.onMisfire(); // noise, a far TV, a fan: not her. Stay listening, say nothing.
    },
    onVADMisfire: () => { reset(); events.onMisfire(); },
  });
  await vad.start();
  return vad;
}

export function setStrict(vad: MicVAD | null, strict: boolean) {
  vad?.setOptions(strict ? STRICT : NORMAL);
}
