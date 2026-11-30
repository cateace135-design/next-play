"""Lightweight audio intensity analysis via FFmpeg + numpy."""
from __future__ import annotations
import subprocess
import tempfile
from pathlib import Path
from typing import List, Dict, Any, Optional
import numpy as np

from ..video.ffmpeg_utils import get_ffmpeg, FFmpegError


def _extract_pcm(video_path: str, start: float, end: float, sample_rate: int = 16000) -> np.ndarray:
    """Extract mono PCM float32 samples for [start, end]."""
    ffmpeg = get_ffmpeg()
    duration = max(0.05, end - start)
    with tempfile.TemporaryDirectory() as td:
        out = str(Path(td) / "audio.f32")
        cmd = [
            ffmpeg, "-y",
            "-ss", f"{start:.3f}",
            "-i", video_path,
            "-t", f"{duration:.3f}",
            "-vn",
            "-ac", "1",
            "-ar", str(sample_rate),
            "-f", "f32le",
            out,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if proc.returncode != 0 or not Path(out).is_file():
            raise FFmpegError(f"Audio extract failed: {proc.stderr[-300:]}")
        data = np.fromfile(out, dtype=np.float32)
    return data


def chunk_audio_summary(
    video_path: str,
    chunk_start: float,
    chunk_end: float,
    window_sec: float = 0.25,
) -> Dict[str, Any]:
    """
    Summarise audio energy in a time chunk.
    Returns median RMS, peak relative strengths, and peak timestamps.
    """
    try:
        samples = _extract_pcm(video_path, chunk_start, chunk_end)
    except Exception as e:
        return {
            "ok": False,
            "error": str(e),
            "median_rms": 0.0,
            "max_rms": 0.0,
            "peaks": [],
            "strength": 1.0,
        }

    if samples.size == 0:
        return {
            "ok": True,
            "median_rms": 0.0,
            "max_rms": 0.0,
            "peaks": [],
            "strength": 1.0,
        }

    sr = 16000
    win = max(1, int(window_sec * sr))
    n_windows = max(1, samples.size // win)
    rms_list = []
    times = []
    for i in range(n_windows):
        seg = samples[i * win : (i + 1) * win]
        rms = float(np.sqrt(np.mean(seg ** 2) + 1e-12))
        rms_list.append(rms)
        times.append(chunk_start + (i + 0.5) * window_sec)

    arr = np.array(rms_list, dtype=np.float64)
    median = float(np.median(arr)) if arr.size else 0.0
    max_rms = float(arr.max()) if arr.size else 0.0
    strength = (max_rms / median) if median > 1e-8 else 1.0

    peaks = []
    threshold = median * 2.0 if median > 1e-8 else max_rms * 0.7
    for t, r in zip(times, rms_list):
        if r >= threshold and median > 1e-8:
            peaks.append({
                "time": round(t, 3),
                "rms": round(r, 5),
                "relative_strength": round(r / median, 2),
            })

    peaks.sort(key=lambda p: p["relative_strength"], reverse=True)

    return {
        "ok": True,
        "median_rms": round(median, 6),
        "max_rms": round(max_rms, 6),
        "peaks": peaks[:8],
        "strength": round(strength, 2),
    }
