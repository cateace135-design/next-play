"""Combine audio + visual signals into candidate highlight windows."""
from __future__ import annotations
from typing import List, Dict, Any
from .candidate import Candidate
from .audio_analyzer import chunk_audio_summary
from .frame_analyzer import chunk_visual_summary


def _score_from_signals(
    audio_strength: float,
    motion: float,
    has_scene: bool,
    peak_count: int,
) -> tuple:
    evidence: List[str] = []
    score = 3.0
    conf = 0.35

    if audio_strength >= 3.0:
        score += 2.5
        conf += 0.15
        evidence.append(f"strong audio peak (×{audio_strength:.1f} median)")
    elif audio_strength >= 2.0:
        score += 1.5
        conf += 0.1
        evidence.append(f"elevated audio (×{audio_strength:.1f})")
    elif audio_strength >= 1.5:
        score += 0.7
        conf += 0.05
        evidence.append(f"mild audio rise (×{audio_strength:.1f})")

    if motion >= 0.15:
        score += 2.0
        conf += 0.12
        evidence.append(f"high motion energy ({motion:.2f})")
    elif motion >= 0.08:
        score += 1.0
        conf += 0.08
        evidence.append(f"moderate motion ({motion:.2f})")
    elif motion >= 0.04:
        score += 0.4
        evidence.append(f"some motion ({motion:.2f})")

    if has_scene:
        score += 1.0
        conf += 0.1
        evidence.append("scene change detected")

    if peak_count >= 2:
        score += 0.5
        conf += 0.05

    score = max(1.0, min(10.0, score))
    conf = max(0.1, min(0.95, conf))

    if audio_strength >= 2.5 and motion >= 0.1:
        category = "action"
    elif audio_strength >= 2.0 and motion < 0.08:
        category = "reaction"
    elif has_scene and motion >= 0.1:
        category = "suspense"
    else:
        category = "moment"

    return score, conf, category, evidence


def detect_in_chunk(
    video_path: str,
    chunk_start: float,
    chunk_end: float,
    min_score: float = 4.5,
    use_speech: bool = False,
    whisper_model: str = "tiny",
) -> List[Candidate]:
    """Analyse one time chunk; optional Whisper adds speech evidence when real."""
    audio = chunk_audio_summary(video_path, chunk_start, chunk_end)
    visual = chunk_visual_summary(video_path, chunk_start, chunk_end)

    audio_strength = float(audio.get("strength") or 1.0)
    motion = float(visual.get("motion") or 0.0)
    has_scene = bool(visual.get("has_scene"))
    scene_ts = visual.get("scene_changes") or []
    peaks = audio.get("peaks") or []

    score, conf, category, evidence = _score_from_signals(
        audio_strength, motion, has_scene, len(peaks)
    )

    if score < min_score:
        return []

    if peaks:
        strongest = max(peaks, key=lambda p: p["relative_strength"])
        center = strongest["time"]
    elif scene_ts:
        center = scene_ts[0]
    else:
        center = (chunk_start + chunk_end) / 2.0

    pad_before, pad_after = 3.0, 5.0
    start = max(chunk_start, center - pad_before)
    end = min(chunk_end, center + pad_after)
    if end - start < 4.0:
        end = min(chunk_end, start + 6.0)
        start = max(chunk_start, end - 6.0)

    reason = (
        f"Signals in {chunk_start:.1f}–{chunk_end:.1f}s: "
        f"audio×{audio_strength:.1f}, motion={motion:.2f}"
        + (", scene cut" if has_scene else "")
    )

    hook = {
        "action": "Watch this play unfold",
        "reaction": "The reaction says it all",
        "suspense": "You won't believe what happens next",
        "moment": "A moment worth clipping",
    }.get(category, "Highlight moment")

    source = "heuristic"
    if use_speech:
        try:
            from .speech_analyzer import speech_evidence_for_candidate
            speech_ev = speech_evidence_for_candidate(
                video_path, start, end, model_size=whisper_model
            )
            if speech_ev:
                evidence = list(evidence) + speech_ev
                conf = min(0.95, conf + 0.08)
                score = min(10.0, score + 0.5)
                source = "hybrid"
                reason = reason + "; speech transcript available"
        except Exception:
            pass

    cand = Candidate(
        start=round(start, 3),
        end=round(end, 3),
        category=category,
        entertainment_score=round(score, 1),
        confidence=round(conf, 2),
        evidence=evidence,
        reason=reason,
        suggested_duration=round(end - start, 2),
        recommended_hook=hook,
        audio_peak=audio_strength,
        motion_score=motion,
        scene_change=has_scene,
        source=source,
    )
    return [cand]
