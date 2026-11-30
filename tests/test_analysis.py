"""Phase 2 analysis engine tests."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nextplay.analysis.candidate import Candidate
from nextplay.analysis.ranker import merge_and_rank
from nextplay.analysis.pipeline import AnalysisPipeline
from nextplay.core import database as db
from nextplay.video.ffmpeg_utils import probe_video


def test_candidate_model():
    c = Candidate(start=1.0, end=8.0, category="action", entertainment_score=7.0, confidence=0.6)
    assert c.duration() == 7.0
    d = c.to_dict()
    assert d["start"] == 1.0
    c2 = Candidate.from_dict(d)
    assert c2.end == 8.0


def test_ranker_dedupes():
    a = Candidate(start=0, end=10, entertainment_score=8, confidence=0.8)
    b = Candidate(start=1, end=11, entertainment_score=7, confidence=0.7)
    c = Candidate(start=20, end=30, entertainment_score=6, confidence=0.6)
    ranked = merge_and_rank([a, b, c], max_results=10)
    assert len(ranked) == 2
    assert ranked[0].start == 0


def test_pipeline_runs(tmp_path):
    # Use synthetic demo if present; skip heavy path if missing
    demo = ROOT / "data" / "demo_action.mp4"
    if not demo.exists():
        # minimal: pipeline construct only
        p = AnalysisPipeline(chunk_seconds=5, hop_seconds=4, min_score=9.9)
        assert p.max_candidates == 25
        return
    result = AnalysisPipeline(chunk_seconds=8, hop_seconds=6, min_score=3.0, max_candidates=10).run(str(demo))
    assert result.duration > 0
    assert result.chunks_processed >= 1


def test_db_candidates(tmp_path, monkeypatch):
    test_db = tmp_path / "t.db"
    monkeypatch.setattr(db, "DB_PATH", test_db)
    import nextplay.core.config as cfg
    monkeypatch.setattr(cfg, "DB_PATH", test_db)
    db.init_db()
    pid = db.create_project("Analysis Test")
    cid = db.add_candidate(pid, None, {
        "start": 1.0, "end": 6.0, "category": "action",
        "entertainment_score": 7.5, "confidence": 0.7,
        "evidence": ["strong audio peak"], "reason": "test",
    })
    assert cid >= 1
    listed = db.list_candidates(pid)
    assert len(listed) == 1
    assert listed[0]["category"] == "action"
