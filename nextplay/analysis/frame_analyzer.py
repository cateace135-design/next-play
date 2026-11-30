"""Lightweight visual analysis: motion energy + scene changes via OpenCV."""
from __future__ import annotations
from typing import Dict, Any, List
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from ..video.ffmpeg_utils import get_ffmpeg, FFmpegError

try:
    import cv2
except ImportError:
    cv2 = None  # type: ignore


def _sample_frames(
    video_path: str,
    start: float,
    end: float,
    max_frames: int = 24,
    width: int = 320,
) -> List[np.ndarray]:
    """Extract a small set of RGB frames from [start, end]."""
    if cv2 is None:
        return []
    ffmpeg = get_ffmpeg()
    duration = max(0.1, end - start)
    fps = max(1.0, max_frames / duration)
    with tempfile.TemporaryDirectory() as td:
        pattern = str(Path(td) / "f_%04d.jpg")
        cmd = [
            ffmpeg, "-y",
            "-ss", f"{start:.3f}",
            "-i", video_path,
            "-t", f"{duration:.3f}",
            "-vf", f"fps={fps:.3f},scale={width}:-2",
            "-q:v", "5",
            pattern,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if proc.returncode != 0:
            return []
        frames = []
        for p in sorted(Path(td).glob("f_*.jpg")):
            img = cv2.imread(str(p))
            if img is not None:
                frames.append(img)
            if len(frames) >= max_frames:
                break
        return frames


def chunk_visual_summary(
    video_path: str,
    chunk_start: float,
    chunk_end: float,
) -> Dict[str, Any]:
    """
    Motion energy (frame differencing) and simple scene-change flags.
    """
    if cv2 is None:
        return {
            "ok": False,
            "error": "opencv not installed",
            "motion": 0.0,
            "scene_changes": [],
            "has_scene": False,
        }

    frames = _sample_frames(video_path, chunk_start, chunk_end)
    if len(frames) < 2:
        return {
            "ok": True,
            "motion": 0.0,
            "scene_changes": [],
            "has_scene": False,
        }

    grays = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames]
    diffs = []
    scene_idx = []
    for i in range(1, len(grays)):
        d = cv2.absdiff(grays[i], grays[i - 1])
        score = float(np.mean(d) / 255.0)
        diffs.append(score)
        # histogram correlation for scene cut
        h0 = cv2.calcHist([grays[i - 1]], [0], None, [32], [0, 256])
        h1 = cv2.calcHist([grays[i]], [0], None, [32], [0, 256])
        cv2.normalize(h0, h0)
        cv2.normalize(h1, h1)
        corr = float(cv2.compareHist(h0, h1, cv2.HISTCMP_CORREL))
        if corr < 0.6 and score > 0.08:
            t = chunk_start + (i / max(1, len(grays) - 1)) * (chunk_end - chunk_start)
            scene_idx.append(round(t, 3))

    motion = float(np.mean(diffs)) if diffs else 0.0
    return {
        "ok": True,
        "motion": round(motion, 4),
        "scene_changes": scene_idx[:5],
        "has_scene": len(scene_idx) > 0,
    }
