"""Phase 3 Creative Director tests."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nextplay.analysis.candidate import Candidate
from nextplay.creative.director import CreativeDirector
from nextplay.creative.package import NARRATION_STYLES, StoryPackage
from nextplay.core import database as db


def test_styles_list():
    assert "energetic" in NARRATION_STYLES
    assert "silent_captions" in NARRATION_STYLES


def test_build_package_no_invention():
    cand = Candidate(
        start=10.0, end=22.0, category="action",
        entertainment_score=7.5, confidence=0.7,
        evidence=["strong audio peak (×3.2 median)", "high motion energy (0.22)"],
        reason="Signals in window",
        recommended_hook="Watch this play unfold",
    )
    pkg = CreativeDirector().build(cand, style="dramatic")
    assert pkg.invented is False
    assert pkg.candidate_start == 10.0
    assert pkg.candidate_end <= 22.0
    assert pkg.opening_hook
    assert pkg.narration_script
    banned = ["clutch ace", "won the round", "1v5", "chicken dinner"]
    blob = (pkg.opening_hook + pkg.narration_script).lower()
    assert not any(b in blob for b in banned)


def test_silent_style_no_vo():
    cand = Candidate(start=0, end=8, category="moment", evidence=["some motion (0.06)"])
    pkg = CreativeDirector().build(cand, style="silent_captions")
    assert pkg.narration_script == ""


def test_package_persist(tmp_path, monkeypatch):
    test_db = tmp_path / "c.db"
    monkeypatch.setattr(db, "DB_PATH", test_db)
    import nextplay.core.config as cfg
    monkeypatch.setattr(cfg, "DB_PATH", test_db)
    db.init_db()
    pid = db.create_project("Creative Test")
    cand = Candidate(start=1, end=9, category="reaction", evidence=["elevated audio (×2.1)"], reason="test")
    pkg = CreativeDirector().build(cand, style="funny")
    sid = db.add_story_package(pid, pkg.to_dict())
    assert sid >= 1
    listed = db.list_story_packages(pid)
    assert len(listed) == 1
    assert listed[0]["style"] == "funny"
