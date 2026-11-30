"""Creative Director — builds story packages from real candidate evidence only."""
from __future__ import annotations
from typing import List, Optional

from ..analysis.candidate import Candidate
from .package import StoryPackage, NARRATION_STYLES


def _clamp_duration(start: float, end: float, style: str) -> float:
    raw = max(0.1, end - start)
    preferred = {
        "gaming_news": 12.0,
        "funny": 10.0,
        "dramatic": 15.0,
        "energetic": 12.0,
        "documentary": 18.0,
        "meme_heavy": 9.0,
        "silent_captions": 12.0,
    }.get(style, 12.0)
    return round(min(raw, preferred), 2)


def _hook_for(style: str, category: str, evidence: List[str]) -> str:
    has_audio = any("audio" in e.lower() for e in evidence)
    has_motion = any("motion" in e.lower() for e in evidence)
    has_speech = any("speech:" in e.lower() for e in evidence)
    has_scene = any("scene" in e.lower() for e in evidence)

    templates = {
        "gaming_news": {
            "action": "A high-intensity stretch of gameplay — here's the key moment.",
            "reaction": "The reaction was loud. Here's why it mattered.",
            "suspense": "Tension builds — then everything shifts.",
            "moment": "A moment worth a closer look.",
        },
        "funny": {
            "action": "This play did not go as planned… or did it?",
            "reaction": "The mic pick-up says more than the scoreboard.",
            "suspense": "You can feel it coming.",
            "moment": "Short, chaotic, and somehow perfect.",
        },
        "dramatic": {
            "action": "When the pace ramps up, the story writes itself.",
            "reaction": "One beat. One reaction. Everything changes.",
            "suspense": "Hold that breath — the cut lands now.",
            "moment": "This is the sequence that defines the clip.",
        },
        "energetic": {
            "action": "Pace up. Eyes on this window.",
            "reaction": "Volume spike. Energy spike. Clip-worthy.",
            "suspense": "Build… drop.",
            "moment": "Don't blink — this is the hit.",
        },
        "documentary": {
            "action": "In this segment, motion and intensity peak together.",
            "reaction": "Audio evidence marks a clear reaction beat.",
            "suspense": "A scene transition frames the turning point.",
            "moment": "Observed signals converge on this interval.",
        },
        "meme_heavy": {
            "action": "When the chaos meter maxes out.",
            "reaction": "POV: the callout hits different.",
            "suspense": "Waiting for it…",
            "moment": "That moment. You know the one.",
        },
        "silent_captions": {
            "action": "On-screen: peak action window.",
            "reaction": "On-screen: reaction beat.",
            "suspense": "On-screen: tension into payoff.",
            "moment": "On-screen: highlight interval.",
        },
    }
    style_map = templates.get(style, templates["energetic"])
    base = style_map.get(category, style_map.get("moment", "Highlight moment."))
    extras = []
    if has_speech:
        extras.append("Voice is in the mix.")
    if has_audio and has_motion:
        extras.append("Audio and motion align.")
    if has_scene:
        extras.append("Scene shift included.")
    if extras and style != "silent_captions":
        return f"{base} {' '.join(extras)}"
    return base


def _narration(style: str, category: str, evidence: List[str], duration: float) -> str:
    evid_txt = "; ".join(evidence[:4]) if evidence else "visual and audio activity"
    if style == "silent_captions":
        return ""
    if style == "documentary":
        return (
            f"Over roughly {duration:.0f} seconds, the recording shows "
            f"{category}-level activity. Signals observed: {evid_txt}."
        )
    if style == "gaming_news":
        return (
            f"In this {duration:.0f}-second window we get a clear {category} beat. "
            f"Supporting signals: {evid_txt}."
        )
    if style == "funny":
        return (
            f"Whatever was supposed to happen, the audio and motion had other plans. "
            f"({evid_txt})"
        )
    if style == "dramatic":
        return (
            f"The intensity rises. {evid_txt}. "
            f"This {duration:.0f}-second stretch is the one to keep."
        )
    if style == "meme_heavy":
        return f"No notes. Just the {category} energy. ({evid_txt})"
    return (
        f"Locked in on a {category} beat — about {duration:.0f}s of pure signal. "
        f"{evid_txt}."
    )


def _captions(style: str, category: str, evidence: List[str]) -> List[str]:
    caps = []
    if style == "silent_captions" or style == "meme_heavy":
        caps.append(category.upper())
    if any("audio" in e.lower() for e in evidence):
        caps.append("\U0001f50a")
    if any("motion" in e.lower() for e in evidence):
        caps.append("\u26a1 MOTION")
    if any("speech:" in e.lower() for e in evidence):
        for e in evidence:
            if e.lower().startswith("speech:"):
                quote = e.split(":", 1)[-1].strip().strip('"')
                if quote:
                    caps.append(quote[:80])
                break
    if not caps:
        caps.append("HIGHLIGHT")
    return caps[:5]


def _visual_emphasis(evidence: List[str], category: str) -> List[str]:
    notes = []
    if any("motion" in e.lower() for e in evidence):
        notes.append("Slight zoom on peak motion frames")
    if any("scene" in e.lower() for e in evidence):
        notes.append("Hold through scene change")
    if category in ("action", "reaction"):
        notes.append("Impact flash optional on peak audio")
    if not notes:
        notes.append("Standard center crop for vertical")
    return notes


def _meme_and_sfx(style: str, category: str):
    memes, sfx = [], []
    if style in ("meme_heavy", "funny"):
        if category == "reaction":
            memes.append("Reaction PNG / vine-boom timing")
            sfx.append("vine boom on peak")
        elif category == "action":
            memes.append("Impact frame sticker")
            sfx.append("hit marker / whoosh")
        else:
            memes.append("Optional reaction meme if user supplies asset")
            sfx.append("subtle riser")
    elif style == "energetic":
        sfx.append("riser into peak")
        sfx.append("soft hit on end")
    elif style == "dramatic":
        sfx.append("low drone under build")
    return memes, sfx


def _ending(style: str, category: str) -> str:
    return {
        "gaming_news": "That's the moment — clipped and ready.",
        "funny": "And scene.",
        "dramatic": "Cut to black on the peak.",
        "energetic": "End on the hit. Upload.",
        "documentary": "End of observed sequence.",
        "meme_heavy": "Send it.",
        "silent_captions": "",
    }.get(style, "End of clip.")


class CreativeDirector:
    """Turns a real Candidate into an editable StoryPackage. Never invents events."""

    def build(self, candidate: Candidate, style: str = "energetic") -> StoryPackage:
        if style not in NARRATION_STYLES:
            style = "energetic"
        evidence = list(candidate.evidence or [])
        duration = _clamp_duration(candidate.start, candidate.end, style)
        end = candidate.start + duration
        if end > candidate.end:
            end = candidate.end
            duration = round(end - candidate.start, 2)
        memes, sfx = _meme_and_sfx(style, candidate.category)
        hook = _hook_for(style, candidate.category, evidence)
        return StoryPackage(
            candidate_start=candidate.start,
            candidate_end=end,
            style=style,
            opening_hook=hook,
            narration_script=_narration(style, candidate.category, evidence, duration),
            suggested_duration=duration,
            pacing_notes=(
                f"Keep pacing tight around the strongest signal. "
                f"Source window {candidate.start:.1f}–{candidate.end:.1f}s."
            ),
            caption_suggestions=_captions(style, candidate.category, evidence),
            visual_emphasis=_visual_emphasis(evidence, candidate.category),
            meme_suggestions=memes,
            sound_effect_cues=sfx,
            ending_line=_ending(style, candidate.category),
            source_category=candidate.category,
            source_evidence=evidence,
            source_reason=candidate.reason or "",
            invented=False,
        )

    def build_from_dict(self, cand: dict, style: str = "energetic") -> StoryPackage:
        c = Candidate.from_dict(cand) if not isinstance(cand, Candidate) else cand
        return self.build(c, style=style)
