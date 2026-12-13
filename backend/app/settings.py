"""Paths and runtime settings. Everything can be overridden with environment variables (see .env.example)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / "config"
MODELS_DIR = Path(os.getenv("MODELS_DIR", "/models"))
AUDIO_CACHE_DIR = Path(os.getenv("AUDIO_CACHE_DIR", "/app/audio_cache"))
DATA_DIR = Path(os.getenv("DATA_DIR", "/data"))
STATIC_DIR = Path(os.getenv("STATIC_DIR", "/app/static"))

LANGUAGES = ("te", "hi", "en")

# Name of the place this app runs (a village secretariat, a volunteer's tablet). Shown on the officer dashboard.
AREA = os.getenv("AREA", "This centre")

# Conversations (what she said) are deleted after this many days; cases (no personal data) stay. 0 = keep.
KEEP_DAYS = int(os.getenv("KEEP_DAYS", "30") or 0)

# Optional PIN for the staff pages (conversation log, officer view). Empty = no PIN: then keep BIND=127.0.0.1
# so only this laptop can open them. Set it before opening the app to other devices (BIND=0.0.0.0).
OFFICER_PIN = os.getenv("OFFICER_PIN", "").strip()

# App voice (assistant) and demo voice (the person asking for help), per language.
APP_VOICE = {"te": "te_IN-padmavathi-medium", "hi": "hi_IN-pratham-medium", "en": "en_GB-alba-medium"}
DEMO_VOICE = {"te": "te_IN-maya-medium", "hi": "hi_IN-priyamvada-medium", "en": "en_US-hfc_female-medium"}

# 15% slower than default: easier to follow for elderly listeners.
SPEECH_LENGTH_SCALE = float(os.getenv("SPEECH_LENGTH_SCALE", "1.15"))


def cpu_limit() -> int:
    """Number of CPU cores this container may use.

    ONNX Runtime otherwise starts one thread per *host* core, which makes the threads fight
    over a Docker CPU limit. Matching the limit made speech-to-text 3-4x faster in our tests.
    """
    override = os.getenv("MODEL_THREADS")
    if override:
        return max(1, int(override))
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        if quota != "max":
            return max(1, int(float(quota) / float(period)))
    except (OSError, ValueError):
        pass
    try:
        return max(1, len(os.sched_getaffinity(0)))
    except AttributeError:
        return max(1, os.cpu_count() or 1)


MODEL_THREADS = min(cpu_limit(), 8)
