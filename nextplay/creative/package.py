"""Editable story package produced by the Creative Director."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional


NARRATION_STYLES = [
    "gaming_news",
    "funny",
    "dramatic",
    "energetic",
    "documentary",
    "meme_heavy",
    "silent_captions",
]


@dataclass
class StoryPackage:
    """Creative decisions for one highlight — all editable by the user."""

    candidate_start: float
    candidate_end: float
    style: str = "energetic"
    opening_hook: str = ""
    narration_script: str = ""
    suggested_duration: float = 0.0
    pacing_notes: str = ""
    caption_suggestions: List[str] = field(default_factory=list)
    visual_emphasis: List[str] = field(default_factory=list)
    meme_suggestions: List[str] = field(default_factory=list)
    sound_effect_cues: List[str] = field(default_factory=list)
    ending_line: str = ""
    source_category: str = ""
    source_evidence: List[str] = field(default_factory=list)
    source_reason: str = ""
    invented: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "StoryPackage":
        known = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{k: v for k, v in d.items() if k in known})
