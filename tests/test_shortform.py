"""Phase 4 short-form production tests."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nextplay.production.captions import build_caption_lines, write_ass_file, seconds_to_ass
from nextplay.production.shortform import PLATFORM_PRESETS, ShortFormSpec, export_shortform
from nextplay.video.ffmpeg_utils import probe_video


def test_platform_presets():
    assert "youtube_shorts" in PLATFORM_PRESETS
    assert PLATFORM_PRESETS["tiktok"]["width"] == 1080
    assert PLATFORM_PRESETS["instagram_reels"]["height"] == 1920


def test_caption_timing():
    events = build_caption_lines(["A", "B"], hook="H", ending="E", duration=10.0)
    assert len(events) >= 3
    assert events[0]["start"] == 0.0
    assert events[-1]["end"] == 10.0
    assert seconds_to_ass(65.5).startswith("0:01:")


def test_ass_write(tmp_path):
    events = build_caption_lines(["TEST"], duration=5.0)
    path = write_ass_file(str(tmp_path / "t.ass"), events)
    text = Path(path).read_text(encoding="utf-8")
    assert "Dialogue:" in text
    assert "TEST" in text


def test_shortform_export(tmp_path):
    src = ROOT / "data" / "demo_action.mp4"
    if not src.exists():
        src = ROOT / "data" / "demo_source.mp4"
    if not src.exists():
        return  # skip if no demo asset
    out = tmp_path / "short.mp4"
    path = export_shortform(ShortFormSpec(
        input_path=str(src),
        output_path=str(out),
        start=0.5,
        end=3.5,
        platform="youtube_shorts",
        hook="Hook line",
        captions=["CAP"],
        burn_captions=True,
        watermark=False,
    ))
    meta = probe_video(path)
    assert meta["width"] == 1080
    assert meta["height"] == 1920
    assert meta["duration"] > 1.0
