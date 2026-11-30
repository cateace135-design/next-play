"""Application configuration and paths."""
from pathlib import Path
import json

APP_NAME = "NEXT PLAY"
APP_VERSION = "0.2.1"
TAGLINE = "Every game. Every great moment. One intelligent clipping studio."

# Resolve base relative to this package so it works when installed or run from source
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "nextplay.db"
PROJECTS_DIR = DATA_DIR / "projects"
LOG_DIR = DATA_DIR / "logs"
EXPORTS_DIR = DATA_DIR / "exports"

for d in (DATA_DIR, PROJECTS_DIR, LOG_DIR, EXPORTS_DIR):
    d.mkdir(parents=True, exist_ok=True)

DEFAULT_SETTINGS = {
    "ffmpeg_path": "ffmpeg",
    "ffprobe_path": "ffprobe",
    "export_dir": str(EXPORTS_DIR),
    "theme": "dark",
    "analysis_threads": 2,
    "preview_resolution": 720,
    "default_crf": 23,
    "default_preset": "medium",
}

SETTINGS_PATH = DATA_DIR / "settings.json"


def load_settings() -> dict:
    if SETTINGS_PATH.exists():
        try:
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            return {**DEFAULT_SETTINGS, **data}
        except Exception:
            pass
    return DEFAULT_SETTINGS.copy()


def save_settings(settings: dict) -> None:
    SETTINGS_PATH.write_text(json.dumps(settings, indent=2), encoding="utf-8")
