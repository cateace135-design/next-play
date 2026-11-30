"""Optional local speech transcription (faster-whisper) for evidence."""
from __future__ import annotations
import tempfile
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional

from ..video.ffmpeg_utils import get_ffmpeg, FFmpegError

# Lazy-loaded model (heavy)
_model = None
_model_name: Optional[str] = None
_model_error: Optional[str] = None


def whisper_available() -> bool:
    try:
        import faster_whisper  # noqa: F401
        return True
    except ImportError:
        return False


def get_whisper_status() -> Dict[str, Any]:
    return {
        "available": whisper_available(),
        "model_loaded": _model is not None,
        "model_name": _model_name,
        "error": _model_error,
    }


def load_whisper(model_size: str = "tiny", device: str = "cpu", compute_type: str = "int8") -> bool:
    """
    Load a local Whisper model. Defaults favour low-RAM machines.
    model_size: tiny | base | small (tiny recommended for 8 GB)
    """
    global _model, _model_name, _model_error
    if not whisper_available():
        _model_error = "faster-whisper not installed"
        return False
    if _model is not None and _model_name == model_size:
        return True
    try:
        from faster_whisper import WhisperModel
        _model = WhisperModel(model_size, device=device, compute_type=compute_type)
        _model_name = model_size
        _model_error = None
        return True
    except Exception as e:
        _model = None
        _model_name = None
        _model_error = str(e)
        return False


def extract_audio_wav(video_path: str, start: float, end: float, out_path: str) -> str:
    """Extract a short mono 16 kHz WAV segment for Whisper."""
    ffmpeg = get_ffmpeg()
    duration = max(0.1, end - start)
    cmd = [
        ffmpeg, "-y",
        "-ss", f"{start:.3f}",
        "-i", video_path,
        "-t", f"{duration:.3f}",
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        out_path,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0 or not Path(out_path).is_file():
        raise FFmpegError(f"Audio extract for Whisper failed: {proc.stderr[-400:]}")
    return out_path


def transcribe_segment(
    video_path: str,
    start: float,
    end: float,
    model_size: str = "tiny",
    language: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Transcribe [start, end] of a video.
    Returns {text, segments, language, available}.
    Does not invent speech — empty text if nothing detected.
    """
    if not load_whisper(model_size):
        return {
            "available": False,
            "text": "",
            "segments": [],
            "language": None,
            "error": _model_error or "Whisper unavailable",
        }

    assert _model is not None
    with tempfile.TemporaryDirectory() as td:
        wav = str(Path(td) / "seg.wav")
        try:
            extract_audio_wav(video_path, start, end, wav)
        except Exception as e:
            return {
                "available": True,
                "text": "",
                "segments": [],
                "language": None,
                "error": str(e),
            }

        try:
            segments_iter, info = _model.transcribe(
                wav,
                language=language,
                beam_size=1,
                vad_filter=True,
                word_timestamps=False,
            )
            segs = []
            texts = []
            for s in segments_iter:
                abs_start = start + float(s.start)
                abs_end = start + float(s.end)
                t = (s.text or "").strip()
                if t:
                    segs.append({"start": abs_start, "end": abs_end, "text": t})
                    texts.append(t)
            return {
                "available": True,
                "text": " ".join(texts).strip(),
                "segments": segs,
                "language": getattr(info, "language", None),
                "error": None,
            }
        except Exception as e:
            return {
                "available": True,
                "text": "",
                "segments": [],
                "language": None,
                "error": str(e),
            }


def speech_evidence_for_candidate(
    video_path: str,
    start: float,
    end: float,
    model_size: str = "tiny",
) -> List[str]:
    """
    Return evidence strings from speech if any clear transcript exists.
    Never fabricates player quotes beyond the actual transcript.
    """
    result = transcribe_segment(video_path, start, end, model_size=model_size)
    if not result.get("available"):
        return []
    if result.get("error"):
        return []
    text = (result.get("text") or "").strip()
    if not text:
        return []
    snippet = text if len(text) <= 120 else text[:117] + "…"
    return [f"speech: \"{snippet}\""]
