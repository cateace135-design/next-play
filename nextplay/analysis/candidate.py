"""Highlight candidate data model."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional


@dataclass
class Candidate:
    """A potential highlight clip with evidence-backed scores."""

    start: float
    end: float
    category: str = "unknown"
    entertainment_score: float = 5.0
    confidence: float = 0.5
    evidence: List[str] = field(default_factory=list)
    reason: str = ""
    suggested_duration: float = 0.0
    recommended_hook: str = ""
    audio_peak: float = 0.0
    motion_score: float = 0.0
    scene_change: bool = False
    source: str = "heuristic"

    def duration(self) -> float:
        return max(0.0, self.end - self.start)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["duration"] = self.duration()
        return d

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Candidate":
        known = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in d.items() if k in known}
        return cls(**filtered)
