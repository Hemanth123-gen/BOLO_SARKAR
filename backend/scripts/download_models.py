"""Download every model at a fixed version and check its SHA-256. Runs during `docker build`.

No login or key is needed: all files are public. Large model files never go into Git.
"""
import hashlib
import sys
import time
import urllib.request
from pathlib import Path

HF = "https://huggingface.co"
STT_TE = f"{HF}/OpenVoiceOS/ai4bharat-indicconformer-te-onnx/resolve/d952dec2a1d256a1569cdfc9a9615cba05a1a2e3"
STT_HI = f"{HF}/OpenVoiceOS/ai4bharat-indicconformer-hi-onnx/resolve/8960b8611af5b8c375d442d52907360176410c8b"
PIPER = f"{HF}/rhasspy/piper-voices/resolve/7d1912925c997866f80a3948d2122926c87a6058"
# English speech to text: OpenAI Whisper base, ONNX int8 export for onnx-asr (Apache-2.0, 107 MB).
STT_EN = f"{HF}/istupakov/whisper-base-onnx/resolve/998334d3bfe2deba3c8e6821f05388dbf2b706d2"
# Semantic layer: multilingual-e5-small (MIT), ONNX int8 export, 118 MB. Understands meaning in Telugu, Hindi, English.
E5 = f"{HF}/Xenova/multilingual-e5-small/resolve/761b726dd34fb83930e26aab4e9ac3899aa1fa78"

# (url, target path, sha256 or None for small text files)
FILES = [
    (f"{STT_TE}/model.int8.onnx", "stt-te/model.int8.onnx", "d615acecbfcffca3fa04ed8bc62284ba30cf48f90f537d4d0040b1b0e75f0b1c"),
    (f"{STT_TE}/config.json", "stt-te/config.json", None),
    (f"{STT_TE}/vocab.txt", "stt-te/vocab.txt", None),
    (f"{STT_HI}/model.int8.onnx", "stt-hi/model.int8.onnx", "c2044177b6d44494fe40be755466845a4c7bd1b5a5d1f6a15b33b2b4ba6011cd"),
    (f"{STT_HI}/config.json", "stt-hi/config.json", None),
    (f"{STT_HI}/vocab.txt", "stt-hi/vocab.txt", None),
    (f"{STT_EN}/whisper-base_beamsearch.int8.onnx", "stt-en/whisper-base_beamsearch.int8.onnx",
     "537719570b1b859d5d805283f509bce621d8ebbba8189609d8fb12064a68530c"),
    (f"{STT_EN}/config.json", "stt-en/config.json", None),
    (f"{STT_EN}/vocab.json", "stt-en/vocab.json", None),
    (f"{STT_EN}/added_tokens.json", "stt-en/added_tokens.json", None),
    (f"{E5}/onnx/model_quantized.onnx", "e5/model_quantized.onnx", "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193"),
    (f"{E5}/tokenizer.json", "e5/tokenizer.json", None),
]
VOICES = {
    "te_IN-padmavathi-medium": ("te/te_IN/padmavathi/medium", "414aa5960d91ceb6e45bbdf8c27fdc71af09f205130d7be4e99470f3c2cfa57d"),
    "hi_IN-pratham-medium": ("hi/hi_IN/pratham/medium", "169964b0871667f6793416d4b35e97357a68ba1ad01df8580c28048989ee7693"),
    "te_IN-maya-medium": ("te/te_IN/maya/medium", "c3518ad4e3ca8ea6059c1e002f3772068f634960f58b237a96ff629db1c6200e"),
    "hi_IN-priyamvada-medium": ("hi/hi_IN/priyamvada/medium", "aa63bcf2cd493b55a450f280e23cf77f03afc9af7015e6e5acd43b652f166c88"),
    "en_GB-alba-medium": ("en/en_GB/alba/medium", "1f9da809b6da1ef4190bb5dd6cce4f4af803274539e9cf9e0693085150bac3d7"),
    "en_US-hfc_female-medium": ("en/en_US/hfc_female/medium", "5b3d6e36a33a1eb0e50b54900c229127e3059400885eb5e8f128ff04b31cd73c"),
}
for name, (folder, sha) in VOICES.items():
    FILES.append((f"{PIPER}/{folder}/{name}.onnx", f"voices/{name}.onnx", sha))
    FILES.append((f"{PIPER}/{folder}/{name}.onnx.json", f"voices/{name}.onnx.json", None))
    FILES.append((f"{PIPER}/{folder}/MODEL_CARD", f"voices/{name}.MODEL_CARD.txt", None))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch(url: str, target: Path, expected: str | None) -> None:
    if target.exists() and (expected is None or sha256(target) == expected):
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(1, 6):
        try:
            tmp = target.with_suffix(target.suffix + ".part")
            with urllib.request.urlopen(url, timeout=120) as resp, tmp.open("wb") as out:
                while chunk := resp.read(1 << 20):
                    out.write(chunk)
            if expected and sha256(tmp) != expected:
                raise ValueError(f"checksum mismatch for {target.name}")
            tmp.replace(target)
            print(f"ok   {target}", flush=True)
            return
        except Exception as exc:  # network hiccup: retry with backoff
            print(f"retry {attempt}/5 {target.name}: {exc}", flush=True)
            time.sleep(3 * attempt)
    sys.exit(f"FAILED to download {url}. Check the internet connection and run the build again.")


def main(root: str = "/models") -> None:
    for url, rel, sha in FILES:
        fetch(url, Path(root) / rel, sha)


if __name__ == "__main__":
    main(*sys.argv[1:])
