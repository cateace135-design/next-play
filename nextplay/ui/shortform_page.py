"""Short-form production page — 9:16 export with captions."""
from __future__ import annotations
from pathlib import Path
from typing import Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QTextEdit, QFormLayout, QDoubleSpinBox, QComboBox, QMessageBox,
    QCheckBox, QProgressBar,
)
from PySide6.QtCore import QThread, Signal

from ..core.config import EXPORTS_DIR, load_settings
from ..core import database as db
from ..production.shortform import ShortFormSpec, export_shortform, PLATFORM_PRESETS
from ..video.ffmpeg_utils import FFmpegError


class ShortFormWorker(QThread):
    finished_ok = Signal(str)
    failed = Signal(str)

    def __init__(self, spec: ShortFormSpec):
        super().__init__()
        self.spec = spec

    def run(self) -> None:
        try:
            path = export_shortform(self.spec)
            self.finished_ok.emit(path)
        except Exception as e:
            self.failed.emit(str(e))


class ShortFormPageMixin:
    """Mixin: Short-form / platform export page for MainWindow."""

    def _build_shortform(self) -> None:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(24, 24, 24, 24)
        v.addWidget(QLabel("Short-form Studio", objectName="title"))
        sub = QLabel(
            "Export vertical 9:16 clips for YouTube Shorts, TikTok, and Instagram Reels."
        )
        sub.setObjectName("subtitle")
        v.addWidget(sub)

        form = QFormLayout()
        self.sf_platform = QComboBox()
        for key, preset in PLATFORM_PRESETS.items():
            self.sf_platform.addItem(preset["label"], key)
        form.addRow("Platform:", self.sf_platform)

        self.sf_start = QDoubleSpinBox()
        self.sf_start.setRange(0, 99999)
        self.sf_start.setDecimals(2)
        self.sf_start.setSuffix(" s")
        form.addRow("Start:", self.sf_start)

        self.sf_end = QDoubleSpinBox()
        self.sf_end.setRange(0.1, 99999)
        self.sf_end.setDecimals(2)
        self.sf_end.setSuffix(" s")
        form.addRow("End:", self.sf_end)

        self.sf_hook = QLineEdit()
        form.addRow("Hook:", self.sf_hook)
        self.sf_captions = QLineEdit()
        self.sf_captions.setPlaceholderText("Caption one | Caption two")
        form.addRow("Captions:", self.sf_captions)
        self.sf_ending = QLineEdit()
        form.addRow("Ending:", self.sf_ending)

        self.sf_burn = QCheckBox("Burn captions into video")
        self.sf_burn.setChecked(True)
        form.addRow(self.sf_burn)
        self.sf_watermark = QCheckBox("NEXT PLAY watermark")
        self.sf_watermark.setChecked(True)
        form.addRow(self.sf_watermark)

        self.sf_name = QLineEdit("short_001")
        form.addRow("Output name:", self.sf_name)
        v.addLayout(form)

        row = QHBoxLayout()
        self.btn_sf_from_story = QPushButton("Load from Story Package")
        self.btn_sf_from_story.clicked.connect(self._sf_load_story)
        row.addWidget(self.btn_sf_from_story)
        self.btn_sf_from_editor = QPushButton("Load from Clip Editor")
        self.btn_sf_from_editor.clicked.connect(self._sf_load_editor)
        row.addWidget(self.btn_sf_from_editor)
        self.btn_sf_export = QPushButton("Export 9:16 MP4")
        self.btn_sf_export.setObjectName("primary")
        self.btn_sf_export.clicked.connect(self._sf_export)
        row.addWidget(self.btn_sf_export)
        row.addStretch()
        v.addLayout(row)

        self.sf_progress = QProgressBar()
        self.sf_progress.setVisible(False)
        v.addWidget(self.sf_progress)

        self.sf_status = QLabel("Load times from a story package or the clip editor, then export.")
        self.sf_status.setStyleSheet("color: #94a3b8;")
        v.addWidget(self.sf_status)
        v.addStretch()

        self._sf_worker: Optional[ShortFormWorker] = None
        self.stack.addWidget(w)

    def _sf_load_story(self) -> None:
        if not getattr(self, "_current_story", None):
            QMessageBox.information(
                self, "No story",
                "Generate a story package on the Creative Director page first.",
            )
            return
        pkg = self._current_story
        self.sf_start.setValue(pkg.candidate_start)
        self.sf_end.setValue(pkg.candidate_start + pkg.suggested_duration)
        self.sf_hook.setText(pkg.opening_hook)
        self.sf_captions.setText(" | ".join(pkg.caption_suggestions or []))
        self.sf_ending.setText(pkg.ending_line)
        self.sf_name.setText(f"short_{pkg.style}_{int(pkg.candidate_start)}")
        self.sf_status.setText("Loaded from current story package.")

    def _sf_load_editor(self) -> None:
        if not hasattr(self, "start_spin"):
            return
        self.sf_start.setValue(self.start_spin.value())
        self.sf_end.setValue(self.end_spin.value())
        self.sf_status.setText("Loaded start/end from Clip Editor.")

    def _sf_export(self) -> None:
        if not self.current_video_path:
            QMessageBox.information(self, "No video", "Import a video first.")
            return
        start = self.sf_start.value()
        end = self.sf_end.value()
        if end <= start:
            QMessageBox.warning(self, "Invalid range", "End must be greater than start.")
            return

        settings = load_settings()
        export_dir = Path(settings.get("export_dir", str(EXPORTS_DIR)))
        export_dir.mkdir(parents=True, exist_ok=True)
        name = self.sf_name.text().strip() or "short"
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)
        platform = self.sf_platform.currentData() or "youtube_shorts"
        out_path = export_dir / f"{safe}_{platform}.mp4"

        caps = [c.strip() for c in self.sf_captions.text().split("|") if c.strip()]
        spec = ShortFormSpec(
            input_path=self.current_video_path,
            output_path=str(out_path),
            start=start,
            end=end,
            platform=platform,
            hook=self.sf_hook.text().strip(),
            captions=caps,
            ending=self.sf_ending.text().strip(),
            burn_captions=self.sf_burn.isChecked(),
            watermark=self.sf_watermark.isChecked(),
        )

        self.btn_sf_export.setEnabled(False)
        self.sf_progress.setVisible(True)
        self.sf_progress.setRange(0, 0)
        self.sf_status.setText("Rendering 9:16 short\u2026")

        self._sf_worker = ShortFormWorker(spec)
        self._sf_worker.finished_ok.connect(self._sf_done)
        self._sf_worker.failed.connect(self._sf_failed)
        self._sf_worker.start()

    def _sf_done(self, path: str) -> None:
        self.btn_sf_export.setEnabled(True)
        self.sf_progress.setVisible(False)
        if self.current_project_id:
            try:
                db.add_clip(
                    self.current_project_id,
                    self.current_video_id,
                    self.sf_name.text().strip() or "short",
                    self.sf_start.value(),
                    self.sf_end.value(),
                    path,
                    notes=f"shortform:{self.sf_platform.currentData()}",
                )
            except Exception:
                pass
        self.sf_status.setText(f"Exported: {path}")
        self.status.showMessage(f"Short-form ready: {path}")
        QMessageBox.information(self, "Export complete", f"9:16 short saved:\n{path}")

    def _sf_failed(self, msg: str) -> None:
        self.btn_sf_export.setEnabled(True)
        self.sf_progress.setVisible(False)
        self.sf_status.setText("Export failed")
        QMessageBox.critical(self, "Short-form export failed", msg)
