"""Chunked analysis pipeline — memory-efficient, cancellable."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Callable, Optional, Dict, Any
from pathlib import Path

from ..video.ffmpeg_utils import probe_video, FFmpegError
from .candidate import Candidate
from .detector import detect_in_chunk
from .ranker import merge_and_rank


@dataclass
class AnalysisResult:
    video_path: str
    duration: float
    candidates: List[Candidate] = field(default_factory=list)
    chunks_processed: int = 0
    errors: List[str] = field(default_factory=list)
    meta: Dict[str, Any] = field(default_factory=dict)

    def top(self, n: int = 5) -> List[Candidate]:
        return self.candidates[:n]


class AnalysisPipeline:
    """
    Analyse a video in fixed-size time chunks.
    Designed for ~8 GB RAM machines: never loads the whole file.
    """

    def __init__(
        self,
        chunk_seconds: float = 20.0,
        hop_seconds: float = 12.0,
        min_score: float = 4.5,
        max_candidates: int = 25,
        use_speech: bool = False,
        whisper_model: str = "tiny",
        progress_callback: Optional[Callable[[float, str], None]] = None,
    ):
        self.chunk_seconds = chunk_seconds
        self.hop_seconds = hop_seconds
        self.min_score = min_score
        self.max_candidates = max_candidates
        self.use_speech = use_speech
        self.whisper_model = whisper_model
        self.progress_callback = progress_callback
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def _report(self, frac: float, msg: str) -> None:
        if self.progress_callback:
            try:
                self.progress_callback(frac, msg)
            except Exception:
                pass

    def run(self, video_path: str) -> AnalysisResult:
        self._cancelled = False
        path = str(Path(video_path).resolve())
        if not Path(path).is_file():
            raise FFmpegError(f"Video not found: {path}")

        meta = probe_video(path)
        duration = float(meta.get("duration") or 0.0)
        if duration <= 0:
            raise FFmpegError("Could not determine video duration")

        result = AnalysisResult(
            video_path=path,
            duration=duration,
            meta={
                "width": meta.get("width"),
                "height": meta.get("height"),
                "fps": meta.get("fps"),
                "codec": meta.get("codec"),
            },
        )

        all_cands: List[Candidate] = []
        t = 0.0
        chunk_idx = 0
        total_chunks = max(1, int((duration - self.chunk_seconds) / self.hop_seconds) + 1)

        while t < duration:
            if self._cancelled:
                result.errors.append("cancelled")
                break

            chunk_end = min(duration, t + self.chunk_seconds)
            self._report(
                min(0.99, chunk_idx / total_chunks),
                f"Analysing {t:.1f}–{chunk_end:.1f}s ({chunk_idx + 1}/{total_chunks})",
            )

            try:
                cands = detect_in_chunk(
                    path,
                    t,
                    chunk_end,
                    min_score=self.min_score,
                    use_speech=self.use_speech,
                    whisper_model=self.whisper_model,
                )
                all_cands.extend(cands)
            except Exception as e:
                result.errors.append(f"chunk {t:.1f}-{chunk_end:.1f}: {e}")

            chunk_idx += 1
            result.chunks_processed = chunk_idx
            t += self.hop_seconds

        result.candidates = merge_and_rank(all_cands, max_results=self.max_candidates)
        self._report(1.0, f"Done — {len(result.candidates)} candidates")
        return result
