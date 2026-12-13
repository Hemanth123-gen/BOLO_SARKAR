// Audio helpers: encode her speech for the server, decode demo clips, and play replies one after another.

export function floatToBase64Pcm16(samples: Float32Array): string {
  const pcm = new Int16Array(samples.length);
  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    pcm[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
  }
  const bytes = new Uint8Array(pcm.buffer);
  let binary = "";
  for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(binary);
}

/** Fetch a WAV clip and return it as 16 kHz mono samples (what the server's speech model expects). */
export async function clipTo16k(url: string): Promise<Float32Array> {
  const data = await (await fetch(url)).arrayBuffer();
  const ctx = new AudioContext();
  const decoded = await ctx.decodeAudioData(data);
  await ctx.close();
  const frames = Math.ceil(decoded.duration * 16000);
  const offline = new OfflineAudioContext(1, frames, 16000);
  const src = offline.createBufferSource();
  src.buffer = decoded;
  src.connect(offline.destination);
  src.start();
  return (await offline.startRendering()).getChannelData(0);
}

/** Plays a queue of clips. stop() cuts playback at once (used when she interrupts). */
export class Player {
  private audio: HTMLAudioElement | null = null;
  private finish: ((done: boolean) => void) | null = null; // ends the clip's wait when it is cut off
  private generation = 0;
  private volume = 1;
  playing = false;

  /** Speak softly while she may be starting to talk (barge-in); full volume again if it was only noise. */
  duck(on: boolean) {
    this.volume = on ? 0.25 : 1;
    if (this.audio) this.audio.volume = this.volume;
  }

  async playAll(urls: string[], onStart?: (index: number) => void): Promise<boolean> {
    this.halt(); // never two voices at once: whatever was still playing stops here
    const gen = ++this.generation;
    this.playing = true;
    this.volume = 1; // every new reply starts at full volume
    for (let i = 0; i < urls.length; i++) {
      if (gen !== this.generation) return false;
      onStart?.(i);
      const finished = await this.playOne(urls[i], gen);
      if (!finished) return false;
      if (i < urls.length - 1) await new Promise((r) => setTimeout(r, 180)); // short pause between sentences
    }
    if (gen === this.generation) this.playing = false;
    return gen === this.generation;
  }

  private playOne(url: string, gen: number): Promise<boolean> {
    return new Promise((resolve) => {
      const audio = new Audio(url);
      audio.volume = this.volume;
      this.audio = audio;
      const end = (done: boolean) => { if (this.finish === end) this.finish = null; resolve(done); };
      this.finish = end;
      audio.onended = () => end(gen === this.generation);
      audio.onerror = () => end(gen === this.generation);
      audio.play().catch(() => end(gen === this.generation));
    });
  }

  stop() {
    this.generation++;
    this.playing = false;
    this.volume = 1;
    this.halt();
  }

  private halt() {
    if (this.audio) {
      this.audio.onended = this.audio.onerror = null;
      this.audio.pause();
      this.audio.removeAttribute("src");
      this.audio.load();
      this.audio = null;
    }
    this.finish?.(false); // the clip that was cut off counts as not finished
  }
}
