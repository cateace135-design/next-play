"""FFmpeg / FFprobe wrappers for metadata and clip export."""
import subprocess
import json
import shutil
from pathlib import Path
from typing import Optional, Dict, Any
from ..core.config import load_settings


class FFmpegError(Exception):
    """Raised when FFmpeg or FFprobe operations fail."""


def _which(cmd: str) -> Optional[str]:
    return shutil.which(cmd)


def get_ffmpeg() -> str:
    s = load_settings()
    path = s.get("ffmpeg_path", "ffmpeg")
    if Path(path).is_file() or _which(path):
        return path
    raise FFmpegError(
        "FFmpeg not found. Install FFmpeg and set the path in Settings, "
        "or ensure 'ffmpeg' is on PATH."
    )


def get_ffprobe() -> str:
    s = load_settings()
    path = s.get("ffprobe_path", "ffprobe")
    if Path(path).is_file() or _which(path):
        return path
    raise FFmpegError(
        "FFprobe not found. Install FFmpeg (includes ffprobe) and set the path in Settings."
    )


def probe_video(file_path: str) -> Dict[str, Any]:
    """Return duration, resolution, fps, codec and size for a video file."""
    if not Path(file_path).is_file():
        raise FFmpegError(f"File does not exist: {file_path}")

    ffprobe = get_ffprobe()
    cmd = [
        ffprobe,
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        file_path,
    ]
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, check=True, timeout=60
        )
        data = json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        raise FFmpegError(f"ffprobe failed: {e.stderr or e}") from e
    except json.JSONDecodeError as e:
        raise FFmpegError(f"ffprobe returned invalid JSON: {e}") from e
    except Exception as e:
        raise FFmpegError(str(e)) from e

    video_stream = next(
        (s for s in data.get("streams", []) if s.get("codec_type") == "video"),
        None,
    )
    format_info = data.get("format", {})
    duration = float(format_info.get("duration") or 0)
    size = int(format_info.get("size") or 0)

    meta: Dict[str, Any] = {
        "file_path": file_path,
        "duration": duration,
        "size_bytes": size,
        "width": None,
        "height": None,
        "fps": None,
        "codec": None,
    }
    if video_stream:
        meta["width"] = int(video_stream.get("width") or 0)
        meta["height"] = int(video_stream.get("height") or 0)
        meta["codec"] = video_stream.get("codec_name")
        afr = video_stream.get("avg_frame_rate") or "0/1"
        try:
            num, den = map(int, afr.split("/"))
            meta["fps"] = (num / den) if den else 0.0
        except Exception:
            meta["fps"] = 0.0
    return meta


def trim_export(
    input_path: str,
    output_path: str,
    start: float,
    end: float,
    overwrite: bool = True,
    crf: int = 23,
    preset: str = "medium",
) -> str:
    """
    Accurate trim + re-encode to H.264 / AAC MP4.
    Uses -ss after -i for frame-accurate cuts (slower but precise).
    """
    if end <= start:
        raise FFmpegError("end time must be greater than start time")

    ffmpeg = get_ffmpeg()
    duration = max(0.1, end - start)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        ffmpeg,
        "-y" if overwrite else "-n",
        "-ss", f"{start:.3f}",
        "-i", input_path,
        "-t", f"{duration:.3f}",
        "-c:v", "libx264",
        "-preset", preset,
        "-crf", str(crf),
        "-c:a", "aac",
        "-b:a", "128k",
        "-movflags", "+faststart",
        str(out),
    ]
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=600
        )
        if proc.returncode != 0:
            raise FFmpegError(
                f"FFmpeg export failed (code {proc.returncode}):\n"
                f"{(proc.stderr or '')[-2000:]}"
            )
    except subprocess.TimeoutExpired as e:
        raise FFmpegError("Export timed out after 10 minutes") from e

    if not out.is_file() or out.stat().st_size == 0:
        raise FFmpegError("Export produced an empty or missing file")
    return str(out)
