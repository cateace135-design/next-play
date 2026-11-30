"""SQLite persistence with schema versioning."""
import sqlite3
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from .config import DB_PATH

SCHEMA_VERSION = 3


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _create_v1_tables(cur) -> None:
    cur.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            source_video_path TEXT,
            status TEXT DEFAULT 'active'
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            file_path TEXT NOT NULL,
            duration REAL,
            width INTEGER,
            height INTEGER,
            fps REAL,
            codec TEXT,
            size_bytes INTEGER,
            probed_at TEXT,
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS clips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            video_id INTEGER,
            name TEXT,
            start_time REAL NOT NULL,
            end_time REAL NOT NULL,
            export_path TEXT,
            created_at TEXT,
            notes TEXT,
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
            FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE SET NULL
        )
    """)


def _create_v2_tables(cur) -> None:
    cur.execute("""
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            video_id INTEGER,
            start_time REAL NOT NULL,
            end_time REAL NOT NULL,
            category TEXT,
            entertainment_score REAL,
            confidence REAL,
            evidence TEXT,
            reason TEXT,
            suggested_duration REAL,
            recommended_hook TEXT,
            audio_peak REAL,
            motion_score REAL,
            scene_change INTEGER DEFAULT 0,
            source TEXT DEFAULT 'heuristic',
            created_at TEXT,
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
            FOREIGN KEY (video_id) REFERENCES videos(id) ON DELETE SET NULL
        )
    """)


def _create_v3_tables(cur) -> None:
    cur.execute("""
        CREATE TABLE IF NOT EXISTS story_packages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            candidate_id INTEGER,
            style TEXT,
            opening_hook TEXT,
            narration_script TEXT,
            suggested_duration REAL,
            pacing_notes TEXT,
            caption_suggestions TEXT,
            visual_emphasis TEXT,
            meme_suggestions TEXT,
            sound_effect_cues TEXT,
            ending_line TEXT,
            candidate_start REAL,
            candidate_end REAL,
            source_category TEXT,
            source_evidence TEXT,
            source_reason TEXT,
            created_at TEXT,
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        )
    """)


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS schema_version (
            version INTEGER PRIMARY KEY
        )
    """)
    cur.execute("SELECT version FROM schema_version LIMIT 1")
    row = cur.fetchone()
    current = row["version"] if row else 0

    if current == 0:
        cur.execute("INSERT INTO schema_version (version) VALUES (?)", (SCHEMA_VERSION,))
        _create_v1_tables(cur)
        _create_v2_tables(cur)
        _create_v3_tables(cur)
        conn.commit()
    else:
        if current < 2:
            _create_v2_tables(cur)
        if current < 3:
            _create_v3_tables(cur)
        if current < SCHEMA_VERSION:
            cur.execute("UPDATE schema_version SET version = ?", (SCHEMA_VERSION,))
        conn.commit()
    conn.close()


def create_project(name: str, description: str = "") -> int:
    now = _utcnow()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO projects (name, description, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (name, description, now, now),
    )
    pid = cur.lastrowid
    conn.commit()
    conn.close()
    return pid


def list_projects() -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM projects ORDER BY updated_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_project(project_id: int) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_project_source(project_id: int, path: str) -> None:
    conn = get_connection()
    conn.execute(
        "UPDATE projects SET source_video_path = ?, updated_at = ? WHERE id = ?",
        (path, _utcnow(), project_id),
    )
    conn.commit()
    conn.close()


def add_video(project_id: int, meta: Dict[str, Any]) -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO videos
           (project_id, file_path, duration, width, height, fps, codec, size_bytes, probed_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            project_id,
            meta.get("path") or meta.get("file_path"),
            meta.get("duration"),
            meta.get("width"),
            meta.get("height"),
            meta.get("fps"),
            meta.get("codec"),
            meta.get("size_bytes"),
            _utcnow(),
        ),
    )
    vid = cur.lastrowid
    conn.commit()
    conn.close()
    return vid


def get_video_for_project(project_id: int) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM videos WHERE project_id = ? ORDER BY id DESC LIMIT 1",
        (project_id,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def add_clip(
    project_id: int,
    video_id: Optional[int],
    name: str,
    start: float,
    end: float,
    export_path: str,
    notes: str = "",
) -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO clips
           (project_id, video_id, name, start_time, end_time, export_path, created_at, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (project_id, video_id, name, start, end, export_path, _utcnow(), notes),
    )
    cid = cur.lastrowid
    conn.commit()
    conn.close()
    return cid


def list_clips(project_id: int) -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM clips WHERE project_id = ? ORDER BY created_at DESC",
        (project_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def clear_candidates(project_id: int) -> None:
    conn = get_connection()
    conn.execute("DELETE FROM candidates WHERE project_id = ?", (project_id,))
    conn.commit()
    conn.close()


def add_candidate(project_id: int, video_id: Optional[int], cand: Dict[str, Any]) -> int:
    import json
    conn = get_connection()
    cur = conn.cursor()
    evidence = cand.get("evidence") or []
    if not isinstance(evidence, str):
        evidence = json.dumps(evidence)
    cur.execute(
        """INSERT INTO candidates
           (project_id, video_id, start_time, end_time, category, entertainment_score,
            confidence, evidence, reason, suggested_duration, recommended_hook,
            audio_peak, motion_score, scene_change, source, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            project_id, video_id, cand.get("start"), cand.get("end"),
            cand.get("category"), cand.get("entertainment_score"), cand.get("confidence"),
            evidence, cand.get("reason"), cand.get("suggested_duration"),
            cand.get("recommended_hook"), cand.get("audio_peak"), cand.get("motion_score"),
            1 if cand.get("scene_change") else 0, cand.get("source", "heuristic"), _utcnow(),
        ),
    )
    cid = cur.lastrowid
    conn.commit()
    conn.close()
    return cid


def list_candidates(project_id: int) -> List[Dict[str, Any]]:
    import json
    conn = get_connection()
    rows = conn.execute(
        """SELECT * FROM candidates WHERE project_id = ?
           ORDER BY entertainment_score DESC, confidence DESC""",
        (project_id,),
    ).fetchall()
    conn.close()
    out = []
    for r in rows:
        d = dict(r)
        try:
            d["evidence"] = json.loads(d["evidence"] or "[]")
        except Exception:
            d["evidence"] = []
        out.append(d)
    return out


def add_story_package(project_id: int, package: Dict[str, Any], candidate_id: Optional[int] = None) -> int:
    import json

    def _j(val):
        if isinstance(val, (list, dict)):
            return json.dumps(val)
        return val

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO story_packages
           (project_id, candidate_id, style, opening_hook, narration_script,
            suggested_duration, pacing_notes, caption_suggestions, visual_emphasis,
            meme_suggestions, sound_effect_cues, ending_line,
            candidate_start, candidate_end, source_category, source_evidence,
            source_reason, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            project_id, candidate_id, package.get("style"), package.get("opening_hook"),
            package.get("narration_script"), package.get("suggested_duration"),
            package.get("pacing_notes"), _j(package.get("caption_suggestions") or []),
            _j(package.get("visual_emphasis") or []), _j(package.get("meme_suggestions") or []),
            _j(package.get("sound_effect_cues") or []), package.get("ending_line"),
            package.get("candidate_start"), package.get("candidate_end"),
            package.get("source_category"), _j(package.get("source_evidence") or []),
            package.get("source_reason"), _utcnow(),
        ),
    )
    sid = cur.lastrowid
    conn.commit()
    conn.close()
    return sid


def list_story_packages(project_id: int) -> List[Dict[str, Any]]:
    import json
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM story_packages WHERE project_id = ? ORDER BY created_at DESC",
        (project_id,),
    ).fetchall()
    conn.close()
    out = []
    for r in rows:
        d = dict(r)
        for key in ("caption_suggestions", "visual_emphasis", "meme_suggestions",
                    "sound_effect_cues", "source_evidence"):
            try:
                d[key] = json.loads(d.get(key) or "[]")
            except Exception:
                d[key] = []
        out.append(d)
    return out
