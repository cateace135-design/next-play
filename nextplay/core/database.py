"""SQLite persistence with schema versioning."""
import sqlite3
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from .config import DB_PATH

SCHEMA_VERSION = 1


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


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
    if not row:
        cur.execute("INSERT INTO schema_version (version) VALUES (?)", (SCHEMA_VERSION,))
        cur.execute("""
            CREATE TABLE projects (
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
            CREATE TABLE videos (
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
            CREATE TABLE clips (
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
    now = _utcnow()
    conn = get_connection()
    conn.execute(
        "UPDATE projects SET source_video_path = ?, updated_at = ? WHERE id = ?",
        (path, now, project_id),
    )
    conn.commit()
    conn.close()


def add_video(project_id: int, meta: dict) -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO videos
           (project_id, file_path, duration, width, height, fps, codec, size_bytes, probed_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            project_id,
            meta["file_path"],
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


def add_clip(
    project_id: int,
    video_id: Optional[int],
    name: str,
    start: float,
    end: float,
    export_path: Optional[str] = None,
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
        "SELECT * FROM clips WHERE project_id = ? ORDER BY created_at DESC", (project_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_video_for_project(project_id: int) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM videos WHERE project_id = ? ORDER BY id DESC LIMIT 1", (project_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None
