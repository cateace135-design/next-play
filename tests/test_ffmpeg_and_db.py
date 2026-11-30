"""Phase 1 automated tests — FFmpeg probe/trim + SQLite."""
import os
import sys
import tempfile
from pathlib import Path

import pytest

# Ensure package is importable
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nextplay.core import database as db
from nextplay.core.config import DATA_DIR, DB_PATH
from nextplay.video.ffmpeg_utils import probe_video, trim_export, FFmpegError, get_ffmpeg, get_ffprobe


@pytest.fixture(scope="module")
def sample_video(tmp_path_factory):
    """Generate a short test video with ffmpeg (no external media needed)."""
    out = tmp_path_factory.mktemp("media") / "test_gameplay.mp4"
    # 5-second color bars + sine tone
    cmd = (
        f'ffmpeg -y -f lavfi -i "testsrc=duration=5:size=640x360:rate=30" '
        f'-f lavfi -i "sine=frequency=440:duration=5" '
        f'-c:v libx264 -preset ultrafast -crf 28 -c:a aac -shortest "{out}"'
    )
    ret = os.system(cmd + " 2>/dev/null")
    if ret != 0 or not out.is_file():
        pytest.skip("Could not generate test video with ffmpeg")
    return str(out)


def test_ffmpeg_available():
    assert get_ffmpeg()
    assert get_ffprobe()


def test_probe(sample_video):
    meta = probe_video(sample_video)
    assert meta["duration"] > 4.5
    assert meta["width"] == 640
    assert meta["height"] == 360
    assert meta["fps"] > 0
    assert meta["codec"] in ("h264", "libx264", "avc1")
    assert meta["size_bytes"] > 0


def test_trim_export(sample_video, tmp_path):
    out = tmp_path / "clip.mp4"
    result = trim_export(sample_video, str(out), start=1.0, end=3.0)
    assert Path(result).is_file()
    assert Path(result).stat().st_size > 0
    # Re-probe the clip
    meta = probe_video(result)
    assert 1.5 < meta["duration"] < 2.5


def test_invalid_trim(sample_video, tmp_path):
    with pytest.raises(FFmpegError):
        trim_export(sample_video, str(tmp_path / "bad.mp4"), start=3.0, end=1.0)


def test_database_roundtrip(tmp_path, monkeypatch):
    # Use a temporary DB so we don't pollute the real one
    test_db = tmp_path / "test.db"
    monkeypatch.setattr(db, "DB_PATH", test_db)
    # Also patch the import path used by init
    import nextplay.core.config as cfg
    monkeypatch.setattr(cfg, "DB_PATH", test_db)

    db.init_db()
    pid = db.create_project("Test Project", "Unit test")
    assert pid >= 1

    projects = db.list_projects()
    assert any(p["id"] == pid for p in projects)

    proj = db.get_project(pid)
    assert proj["name"] == "Test Project"

    meta = {
        "file_path": "/fake/video.mp4",
        "duration": 120.0,
        "width": 1920,
        "height": 1080,
        "fps": 60.0,
        "codec": "h264",
        "size_bytes": 1_000_000,
    }
    vid = db.add_video(pid, meta)
    assert vid >= 1

    cid = db.add_clip(pid, vid, "highlight_1", 10.0, 25.0, "/tmp/out.mp4")
    assert cid >= 1

    clips = db.list_clips(pid)
    assert len(clips) == 1
    assert clips[0]["start_time"] == 10.0
    assert clips[0]["end_time"] == 25.0
