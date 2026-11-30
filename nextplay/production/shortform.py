"""9:16 short-form export pipeline (YouTube Shorts / TikTok / Reels)."""
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Dict, Any
import subprocess

from ..video.ffmpeg_utils import get_ffmpeg, FFmpegError, probe_video
from .captions import build_caption_lines, write_ass_file


PLATFORM_PRESETS: Dict[str, Dict[str, Any]] = {
    "youtube_shorts": {
        "label": "YouTube Shorts",
        "width": 1080,
        "height": 1920,
        "max_duration": 60.0,
        "crf": 23,
    },
    "tiktok": {
        "label": "TikTok",
        "width": 1080,
        "height": 1920,
        "max_duration": 60.0,
        "crf": 23,
    },
    "instagram_reels": {
        "label": "Instagram Reels",
        "width": 1080,
        "height": 1920,
        "max_duration": 90.0,
        "crf": 23,
    },
}


@dataclass
class ShortFormSpec:
    """Specification for one short-form render."""

    input_path: str
    output_path: str
    start: float
    end: float
    platform: str = "youtube_shorts"
    hook: str = ""
    captions: List[str] = field(default_factory=list)
    ending: str = ""
    burn_captions: bool = True
    crop_x_center: float = 0.5
    watermark: bool = False
    crf: Optional[int] = None
    preset: str = "medium"

    def duration(self) -> float:
        return max(0.1, self.end - self.start)


def _vertical_filter(
    src_w: int,
    src_h: int,
    out_w: int,
    out_h: int,
    x_center: float = 0.5,
) -> str:
    """FFmpeg filter for center-weighted 9:16 crop + scale."""
    x_center = max(0.0, min(1.0, x_center))
    return (
        f"scale={out_w}:{out_h}:force_original_aspect_ratio=increase,"
        f"crop={out_w}:{out_h}:(in_w-{out_w})*{x_center}:(in_h-{out_h})/2"
    )


def export_shortform(spec: ShortFormSpec) -> str:
    """Trim + vertical crop to 9:16 + optional ASS caption burn-in. Real FFmpeg render."""
    if spec.end <= spec.start:
        raise FFmpegError("end must be greater than start")

    preset = PLATFORM_PRESETS.get(spec.platform, PLATFORM_PRESETS["youtube_shorts"])
    out_w = int(preset["width"])
    out_h = int(preset["height"])
    max_dur = float(preset["max_duration"])
    crf = spec.crf if spec.crf is not None else int(preset["crf"])

    duration = min(spec.duration(), max_dur)
    meta = probe_video(spec.input_path)
    src_w = int(meta.get("width") or 1920)
    src_h = int(meta.get("height") or 1080)

    out = Path(spec.output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    ffmpeg = get_ffmpeg()
    vf_parts = [_vertical_filter(src_w, src_h, out_w, out_h, spec.crop_x_center)]

    ass_path = None
    if spec.burn_captions:
        events = build_caption_lines(
            spec.captions, hook=spec.hook, ending=spec.ending, duration=duration
        )
        ass_path = str(out.with_suffix(".ass"))
        write_ass_file(ass_path, events, play_res_x=out_w, play_res_y=out_h)
        ass_esc = ass_path.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        vf_parts.append(f"ass='{ass_esc}'")

    if spec.watermark:
        vf_parts.append(
            "drawtext=text='NEXT PLAY':fontsize=22:fontcolor=white@0.35:"
            "x=w-tw-24:y=h-th-24"
        )

    vf = ",".join(vf_parts)
    cmd = [
        ffmpeg, "-y",
        "-ss", f"{spec.start:.3f}",
        "-i", spec.input_path,
        "-t", f"{duration:.3f}",
        "-vf", vf,
        "-c:v", "libx264",
        "-preset", spec.preset,
        "-crf", str(crf),
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "128k",
        "-ac", "2",
        "-ar", "44100",
        "-movflags", "+faststart",
        str(out),
    ]

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        if proc.returncode != 0:
            raise FFmpegError(
                f"Short-form export failed (code {proc.returncode}):\n{proc.stderr[-800:]}"
            )
    finally:
        if ass_path:
            try:
                Path(ass_path).unlink(missing_ok=True)
            except Exception:
                pass

    if not out.is_file() or out.stat().st_size < 500:
        raise FFmpegError("Short-form export produced no usable file")
    return str(out)
