"""Main application window and Phase 1 pages."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QListWidget, QListWidgetItem, QLabel, QPushButton, QFileDialog,
    QMessageBox, QLineEdit, QTextEdit, QFormLayout, QDoubleSpinBox,
    QProgressBar, QStatusBar, QGroupBox, QFrame,
)
from PySide6.QtCore import Qt, QUrl, Signal, QThread
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget

from ..core.config import APP_NAME, APP_VERSION, TAGLINE, load_settings, save_settings, DATA_DIR, EXPORTS_DIR
from ..core import database as db
from ..video.ffmpeg_utils import probe_video, trim_export, FFmpegError, get_ffmpeg, get_ffprobe


class ExportWorker(QThread):
    finished_ok = Signal(str)
    failed = Signal(str)
    progress = Signal(str)

    def __init__(self, input_path: str, output_path: str, start: float, end: float):
        super().__init__()
        self.input_path = input_path
        self.output_path = output_path
        self.start = start
        self.end = end

    def run(self) -> None:
        try:
            self.progress.emit("Exporting clip…")
            path = trim_export(self.input_path, self.output_path, self.start, self.end)
            self.finished_ok.emit(path)
        except Exception as e:
            self.failed.emit(str(e))


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — {TAGLINE}")
        self.resize(1280, 820)
        self.setMinimumSize(960, 640)

        self.current_project_id: Optional[int] = None
        self.current_video_path: Optional[str] = None
        self.current_video_meta: Optional[dict] = None
        self.current_video_id: Optional[int] = None
        self._export_worker: Optional[ExportWorker] = None

        db.init_db()

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Sidebar
        self.nav = QListWidget()
        self.nav.setFixedWidth(210)
        self.nav.setObjectName("nav")
        for name in [
            "Dashboard",
            "Video Import",
            "Clip Editor",
            "Project Manager",
            "Settings",
            "Diagnostics",
        ]:
            self.nav.addItem(QListWidgetItem(name))
        self.nav.currentRowChanged.connect(self._switch_page)
        root.addWidget(self.nav)

        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)

        self._build_dashboard()
        self._build_import()
        self._build_editor()
        self._build_projects()
        self._build_settings()
        self._build_diagnostics()

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage(f"{APP_NAME} v{APP_VERSION} — Phase 1 foundation ready")

        self.nav.setCurrentRow(0)
        self._refresh_projects()

    def _switch_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)

    # ------------------------------------------------------------------ Dashboard
    def _build_dashboard(self) -> None:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(24, 24, 24, 24)

        title = QLabel(APP_NAME)
        title.setObjectName("title")
        v.addWidget(title)

        sub = QLabel(TAGLINE)
        sub.setObjectName("subtitle")
        v.addWidget(sub)

        info = QLabel(
            "Phase 1 — Working Foundation\n"
            "• Project management (SQLite)\n"
            "• Video import + FFprobe metadata\n"
            "• Preview player\n"
            "• Accurate trim & H.264/AAC export\n"
            "• Diagnostics"
        )
        info.setStyleSheet("color: #94a3b8; margin-top: 16px;")
        v.addWidget(info)

        self.dash_info = QLabel("No project selected. Create one in Video Import or open from Project Manager.")
        self.dash_info.setWordWrap(True)
        self.dash_info.setStyleSheet("margin-top: 20px; color: #c084fc;")
        v.addWidget(self.dash_info)
        v.addStretch()
        self.stack.addWidget(w)

    # ------------------------------------------------------------------ Import
    def _build_import(self) -> None:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(24, 24, 24, 24)

        v.addWidget(QLabel("Video Import", objectName="title"))

        form = QFormLayout()
        self.proj_name = QLineEdit()
        self.proj_name.setPlaceholderText("e.g. Fortnite Session 2026-11-30")
        form.addRow("Project name:", self.proj_name)

        self.proj_desc = QTextEdit()
        self.proj_desc.setMaximumHeight(70)
        self.proj_desc.setPlaceholderText("Optional description")
        form.addRow("Description:", self.proj_desc)
        v.addLayout(form)

        btn_row = QHBoxLayout()
        self.btn_create = QPushButton("Create Project")
        self.btn_create.setObjectName("primary")
        self.btn_create.clicked.connect(self._create_project)
        btn_row.addWidget(self.btn_create)

        self.btn_browse = QPushButton("Browse Video…")
        self.btn_browse.clicked.connect(self._browse_video)
        btn_row.addWidget(self.btn_browse)
        btn_row.addStretch()
        v.addLayout(btn_row)

        self.import_meta = QTextEdit()
        self.import_meta.setReadOnly(True)
        self.import_meta.setPlaceholderText(
            "Video metadata appears here after probing.\n"
            "Supported: MP4, MKV, MOV, AVI, WebM, etc."
        )
        v.addWidget(self.import_meta)
        self.stack.addWidget(w)

    def _create_project(self) -> None:
        name = self.proj_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Name required", "Enter a project name.")
            return
        pid = db.create_project(name, self.proj_desc.toPlainText().strip())
        self.current_project_id = pid
        self.status.showMessage(f"Created project #{pid}: {name}")
        self._refresh_projects()
        self.dash_info.setText(f"Active project: {name} (id={pid})")
        QMessageBox.information(self, "Project created", f"Project “{name}” is ready.\nNow browse a video.")

    def _browse_video(self) -> None:
        if not self.current_project_id:
            QMessageBox.information(
                self, "Project required",
                "Create a project first (or select one in Project Manager)."
            )
            return
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select gameplay recording",
            "",
            "Video files (*.mp4 *.mkv *.mov *.avi *.webm *.flv *.ts);;All files (*.*)",
        )
        if not path:
            return
        try:
            meta = probe_video(path)
            self.current_video_path = path
            self.current_video_meta = meta
            db.update_project_source(self.current_project_id, path)
            self.current_video_id = db.add_video(self.current_project_id, meta)

            text = (
                f"File: {path}\n"
                f"Duration: {meta['duration']:.2f} s\n"
                f"Resolution: {meta['width']} × {meta['height']}\n"
                f"FPS: {meta['fps']:.2f}\n"
                f"Codec: {meta['codec']}\n"
                f"Size: {meta['size_bytes'] / (1024 * 1024):.1f} MB\n"
                f"Video DB id: {self.current_video_id}"
            )
            self.import_meta.setPlainText(text)
            self.status.showMessage(f"Probed: {Path(path).name}")
            self._load_into_editor(path, meta)
            self.nav.setCurrentRow(2)  # jump to Clip Editor
        except FFmpegError as e:
            QMessageBox.critical(self, "Probe failed", str(e))

    # ------------------------------------------------------------------ Clip Editor
    def _build_editor(self) -> None:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(16, 16, 16, 16)

        v.addWidget(QLabel("Clip Editor", objectName="title"))

        self.video_widget = QVideoWidget()
        self.video_widget.setMinimumHeight(340)
        self.video_widget.setStyleSheet("background: #000;")
        v.addWidget(self.video_widget)

        self.player = QMediaPlayer()
        self.audio = QAudioOutput()
        self.player.setAudioOutput(self.audio)
        self.player.setVideoOutput(self.video_widget)

        controls = QHBoxLayout()
        self.btn_play = QPushButton("Play / Pause")
        self.btn_play.clicked.connect(self._toggle_play)
        controls.addWidget(self.btn_play)

        self.btn_stop = QPushButton("Stop")
        self.btn_stop.clicked.connect(self.player.stop)
        controls.addWidget(self.btn_stop)
        controls.addStretch()
        v.addLayout(controls)

        trim_box = QGroupBox("Trim & Export")
        form = QFormLayout(trim_box)

        self.start_spin = QDoubleSpinBox()
        self.start_spin.setRange(0.0, 99999.0)
        self.start_spin.setDecimals(3)
        self.start_spin.setSingleStep(0.5)
        self.start_spin.setSuffix(" s")
        form.addRow("Start:", self.start_spin)

        self.end_spin = QDoubleSpinBox()
        self.end_spin.setRange(0.1, 99999.0)
        self.end_spin.setDecimals(3)
        self.end_spin.setSingleStep(0.5)
        self.end_spin.setSuffix(" s")
        form.addRow("End:", self.end_spin)

        self.clip_name = QLineEdit("clip_001")
        form.addRow("Clip name:", self.clip_name)

        self.btn_export = QPushButton("Export Clip (MP4 H.264/AAC)")
        self.btn_export.setObjectName("primary")
        self.btn_export.clicked.connect(self._export_clip)
        form.addRow(self.btn_export)

        self.export_progress = QProgressBar()
        self.export_progress.setVisible(False)
        form.addRow(self.export_progress)

        v.addWidget(trim_box)
        self.stack.addWidget(w)

    def _load_into_editor(self, path: str, meta: dict) -> None:
        self.player.setSource(QUrl.fromLocalFile(path))
        duration = meta.get("duration") or 30.0
        self.start_spin.setValue(0.0)
        self.start_spin.setMaximum(duration)
        self.end_spin.setValue(min(15.0, duration))
        self.end_spin.setMaximum(duration)

    def _toggle_play(self) -> None:
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def _export_clip(self) -> None:
        if not self.current_video_path or not self.current_project_id:
            QMessageBox.warning(self, "No video", "Import a video first.")
            return
        start = self.start_spin.value()
        end = self.end_spin.value()
        if end <= start:
            QMessageBox.warning(self, "Invalid range", "End must be greater than start.")
            return

        settings = load_settings()
        export_dir = Path(settings.get("export_dir", str(EXPORTS_DIR)))
        export_dir.mkdir(parents=True, exist_ok=True)
        name = self.clip_name.text().strip() or "clip"
        safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)
        out_path = export_dir / f"{safe_name}_{int(start)}_{int(end)}.mp4"

        self.btn_export.setEnabled(False)
        self.export_progress.setVisible(True)
        self.export_progress.setRange(0, 0)

        self._export_worker = ExportWorker(
            self.current_video_path, str(out_path), start, end
        )
        self._export_worker.finished_ok.connect(self._export_done)
        self._export_worker.failed.connect(self._export_failed)
        self._export_worker.start()

    def _export_done(self, path: str) -> None:
        self.export_progress.setVisible(False)
        self.btn_export.setEnabled(True)
        db.add_clip(
            self.current_project_id,
            self.current_video_id,
            self.clip_name.text().strip(),
            self.start_spin.value(),
            self.end_spin.value(),
            path,
        )
        QMessageBox.information(self, "Export complete", f"Saved:\n{path}")
        self.status.showMessage(f"Exported: {path}")

    def _export_failed(self, msg: str) -> None:
        self.export_progress.setVisible(False)
        self.btn_export.setEnabled(True)
        QMessageBox.critical(self, "Export failed", msg)

    # ------------------------------------------------------------------ Project Manager
    def _build_projects(self) -> None:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(24, 24, 24, 24)
        v.addWidget(QLabel("Project Manager", objectName="title"))

        self.proj_list = QListWidget()
        self.proj_list.itemClicked.connect(self._select_project)
        v.addWidget(self.proj_list)

        btn_row = QHBoxLayout()
        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.clicked.connect(self._refresh_projects)
        btn_row.addWidget(self.btn_refresh)
        btn_row.addStretch()
        v.addLayout(btn_row)
        self.stack.addWidget(w)

    def _refresh_projects(self) -> None:
        self.proj_list.clear()
        for p in db.list_projects():
            item = QListWidgetItem(
                f"#{p['id']}  {p['name']}  ·  {p['created_at'][:10]}"
            )
            item.setData(Qt.ItemDataRole.UserRole, p["id"])
            self.proj_list.addItem(item)

    def _select_project(self, item: QListWidgetItem) -> None:
        pid = item.data(Qt.ItemDataRole.UserRole)
        self.current_project_id = pid
        proj = db.get_project(pid)
        if not proj:
            return
        self.dash_info.setText(f"Active project: {proj['name']} (id={pid})")
        src = proj.get("source_video_path")
        if src and Path(src).is_file():
            try:
                meta = probe_video(src)
                self.current_video_path = src
                self.current_video_meta = meta
                vid = db.get_video_for_project(pid)
                self.current_video_id = vid["id"] if vid else None
                self._load_into_editor(src, meta)
                self.import_meta.setPlainText(
                    f"Loaded existing source:\n{src}\n"
                    f"Duration: {meta['duration']:.2f}s  "
                    f"{meta['width']}×{meta['height']}"
                )
            except Exception as e:
                self.status.showMessage(f"Could not re-probe source: {e}")
        self.status.showMessage(f"Selected project {pid}")

    # ------------------------------------------------------------------ Settings
    def _build_settings(self) -> None:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(24, 24, 24, 24)
        v.addWidget(QLabel("Settings", objectName="title"))

        form = QFormLayout()
        self.ffmpeg_edit = QLineEdit()
        self.ffprobe_edit = QLineEdit()
        self.export_dir_edit = QLineEdit()
        form.addRow("FFmpeg path:", self.ffmpeg_edit)
        form.addRow("FFprobe path:", self.ffprobe_edit)
        form.addRow("Export directory:", self.export_dir_edit)
        v.addLayout(form)

        btn = QPushButton("Save Settings")
        btn.setObjectName("primary")
        btn.clicked.connect(self._save_settings)
        v.addWidget(btn)
        v.addStretch()
        self.stack.addWidget(w)
        self._load_settings_ui()

    def _load_settings_ui(self) -> None:
        s = load_settings()
        self.ffmpeg_edit.setText(s.get("ffmpeg_path", "ffmpeg"))
        self.ffprobe_edit.setText(s.get("ffprobe_path", "ffprobe"))
        self.export_dir_edit.setText(s.get("export_dir", str(EXPORTS_DIR)))

    def _save_settings(self) -> None:
        s = load_settings()
        s["ffmpeg_path"] = self.ffmpeg_edit.text().strip()
        s["ffprobe_path"] = self.ffprobe_edit.text().strip()
        s["export_dir"] = self.export_dir_edit.text().strip()
        save_settings(s)
        self.status.showMessage("Settings saved")
        QMessageBox.information(self, "Settings", "Settings saved successfully.")

    # ------------------------------------------------------------------ Diagnostics
    def _build_diagnostics(self) -> None:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(24, 24, 24, 24)
        v.addWidget(QLabel("Diagnostics", objectName="title"))

        self.diag_text = QTextEdit()
        self.diag_text.setReadOnly(True)
        v.addWidget(self.diag_text)

        btn = QPushButton("Run Checks")
        btn.setObjectName("primary")
        btn.clicked.connect(self._run_diagnostics)
        v.addWidget(btn)
        self.stack.addWidget(w)

    def _run_diagnostics(self) -> None:
        lines = [
            f"App: {APP_NAME} v{APP_VERSION}",
            f"Data directory: {DATA_DIR}",
            f"Database: {DATA_DIR / 'nextplay.db'}",
            "",
        ]
        try:
            ff = get_ffmpeg()
            lines.append(f"FFmpeg: OK  ({ff})")
        except Exception as e:
            lines.append(f"FFmpeg: FAIL — {e}")

        try:
            fp = get_ffprobe()
            lines.append(f"FFprobe: OK  ({fp})")
        except Exception as e:
            lines.append(f"FFprobe: FAIL — {e}")

        try:
            conn = db.get_connection()
            conn.execute("SELECT 1")
            conn.close()
            lines.append("SQLite: OK")
        except Exception as e:
            lines.append(f"SQLite: FAIL — {e}")

        lines.append("PySide6 / Qt Multimedia: OK (running)")
        lines.append("")
        lines.append("Phase 1 status: Working foundation")
        self.diag_text.setPlainText("\n".join(lines))
