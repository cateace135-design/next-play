"""Build ASS/SRT caption files from story package text."""
from __future__ import annotations
from pathlib import Path
from typing import List, Optional


def _escape_ass(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace("{", "\\{")
        .replace("}", "\\}")
        .replace("\n", "\\N")
    )


def seconds_to_ass(t: float) -> str:
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def build_caption_lines(
    captions: List[str],
    hook: str = "",
    ending: str = "",
    duration: float = 10.0,
) -> List[dict]:
    """Split story text into timed caption events across the clip duration."""
    parts: List[str] = []
    if hook:
        parts.append(hook.strip())
    for c in captions or []:
        c = (c or "").strip()
        if c and c not in parts:
            parts.append(c)
    if ending:
        parts.append(ending.strip())
    if not parts:
        parts = ["HIGHLIGHT"]

    n = len(parts)
    slot = max(1.2, duration / max(1, n))
    events = []
    t = 0.0
    for i, text in enumerate(parts):
        start = t
        end = min(duration, t + slot * 0.9)
        if i == n - 1:
            end = duration
        if end <= start:
            end = min(duration, start + 1.0)
        events.append({"start": round(start, 3), "end": round(end, 3), "text": text})
        t = start + slot
    return events


def write_ass_file(
    path: str,
    events: List[dict],
    play_res_x: int = 1080,
    play_res_y: int = 1920,
    font_size: int = 48,
) -> str:
    """Write a simple bottom-centered ASS subtitle file for burn-in."""
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {play_res_x}
PlayResY: {play_res_y}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,40,40,120,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    for e in events:
        start = seconds_to_ass(e["start"])
        end = seconds_to_ass(e["end"])
        text = _escape_ass(e["text"])
        lines.append(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{text}\n")
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(lines), encoding="utf-8")
    return str(out)
