"""Phase 2 — Chunked highlight analysis engine."""
from .candidate import Candidate
from .pipeline import AnalysisPipeline, AnalysisResult
from . import speech_analyzer

__all__ = ["Candidate", "AnalysisPipeline", "AnalysisResult", "speech_analyzer"]
