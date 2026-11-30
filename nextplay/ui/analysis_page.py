"""AI Analysis page — chunked highlight discovery UI."""
from __future__ import annotations
from typing import Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget,
    QListWidgetItem, QTextEdit, QProgressBar, QCheckBox, QDoubleSpinBox,
    QMessageBox, QAbstractItemView,
)
from PySide6.QtCore import Qt

from ..analysis.pipeline import AnalysisResult
from ..analysis.candidate import Candidate
from ..analysis.speech_analyzer import whisper_available
from ..core import database as db
from .workers import AnalysisWorker


class AnalysisPageMixin:
    """Mixin providing AI Analysis page for MainWindow."""

    def _build_analysis(self) -> None:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(24, 24, 24, 24)

        v.addWidget(QLabel("AI Analysis", objectName="title"))
        sub = QLabel(
            "Chunked highlight discovery from audio, motion, scene changes"
            + (" and local speech (Whisper)." if whisper_available() else ".")
        )
        sub.setObjectName("subtitle")
        v.addWidget(sub)

        opts = QHBoxLayout()
        self.chk_speech = QCheckBox("Use local Whisper speech evidence")
        self.chk_speech.setChecked(False)
        self.chk_speech.setEnabled(whisper_available())
        if not whisper_available():
            self.chk_speech.setToolTip("Install faster-whisper to enable")
        opts.addWidget(self.chk_speech)

        self.min_score_spin = QDoubleSpinBox()
        self.min_score_spin.setRange(1.0, 9.0)
        self.min_score_spin.setValue(4.5)
        self.min_score_spin.setSingleStep(0.5)
        self.min_score_spin.setPrefix("Min score ")
        opts.addWidget(self.min_score_spin)
        opts.addStretch()
        v.addLayout(opts)

        btn_row = QHBoxLayout()
        self.btn_run_analysis = QPushButton("Run Analysis")
        self.btn_run_analysis.setObjectName("primary")
        self.btn_run_analysis.clicked.connect(self._run_analysis)
        btn_row.addWidget(self.btn_run_analysis)

        self.btn_cancel_analysis = QPushButton("Cancel")
        self.btn_cancel_analysis.setEnabled(False)
        self.btn_cancel_analysis.clicked.connect(self._cancel_analysis)
        btn_row.addWidget(self.btn_cancel_analysis)

        self.btn_accept_cand = QPushButton("Accept \u2192 Clip Editor")
        self.btn_accept_cand.clicked.connect(self._accept_candidate)
        btn_row.addWidget(self.btn_accept_cand)
        btn_row.addStretch()
        v.addLayout(btn_row)

        self.analysis_progress = QProgressBar()
        self.analysis_progress.setVisible(False)
        v.addWidget(self.analysis_progress)

        self.analysis_status = QLabel("Import a video, then run analysis.")
        self.analysis_status.setStyleSheet("color: #94a3b8;")
        v.addWidget(self.analysis_status)

        self.cand_list = QListWidget()
        self.cand_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        v.addWidget(self.cand_list)

        self.cand_detail = QTextEdit()
        self.cand_detail.setReadOnly(True)
        self.cand_detail.setMaximumHeight(140)
        self.cand_detail.setPlaceholderText("Select a candidate to see evidence and scores.")
        v.addWidget(self.cand_detail)
        self.cand_list.currentRowChanged.connect(self._show_candidate_detail)

        self.stack.addWidget(w)

    def _run_analysis(self) -> None:
        if not self.current_video_path:
            QMessageBox.information(self, "No video", "Import a video first (Video Import page).")
            return
        if not self.current_project_id:
            QMessageBox.information(self, "No project", "Create or select a project first.")
            return

        self.btn_run_analysis.setEnabled(False)
        self.btn_cancel_analysis.setEnabled(True)
        self.analysis_progress.setVisible(True)
        self.analysis_progress.setRange(0, 100)
        self.analysis_progress.setValue(0)
        self.cand_list.clear()
        self.cand_detail.clear()
        self._last_candidates = []
        self.analysis_status.setText("Starting analysis\u2026")

        self._analysis_worker = AnalysisWorker(
            self.current_video_path,
            use_speech=self.chk_speech.isChecked(),
            whisper_model="tiny",
            min_score=self.min_score_spin.value(),
        )
        self._analysis_worker.progress.connect(self._on_analysis_progress)
        self._analysis_worker.finished_ok.connect(self._on_analysis_done)
        self._analysis_worker.failed.connect(self._on_analysis_failed)
        self._analysis_worker.start()

    def _cancel_analysis(self) -> None:
        if self._analysis_worker:
            self._analysis_worker.cancel()
            self.analysis_status.setText("Cancelling\u2026")

    def _on_analysis_progress(self, frac: float, msg: str) -> None:
        self.analysis_progress.setValue(int(frac * 100))
        self.analysis_status.setText(msg)

    def _on_analysis_done(self, result: object) -> None:
        self.btn_run_analysis.setEnabled(True)
        self.btn_cancel_analysis.setEnabled(False)
        self.analysis_progress.setVisible(False)
        assert isinstance(result, AnalysisResult)
        self._last_candidates = list(result.candidates)

        if self.current_project_id is not None:
            db.clear_candidates(self.current_project_id)
            for c in result.candidates:
                db.add_candidate(self.current_project_id, self.current_video_id, c.to_dict())

        self.cand_list.clear()
        for i, c in enumerate(result.candidates):
            label = (
                f"#{i + 1}  {c.start:.1f}\u2013{c.end:.1f}s  "
                f"score {c.entertainment_score:.1f}  [{c.category}]"
            )
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, i)
            self.cand_list.addItem(item)

        err = f" ({len(result.errors)} chunk errors)" if result.errors else ""
        self.analysis_status.setText(
            f"Done \u2014 {len(result.candidates)} candidates from "
            f"{result.chunks_processed} chunks{err}"
        )
        self.status.showMessage(f"Analysis complete: {len(result.candidates)} highlights")

    def _on_analysis_failed(self, msg: str) -> None:
        self.btn_run_analysis.setEnabled(True)
        self.btn_cancel_analysis.setEnabled(False)
        self.analysis_progress.setVisible(False)
        self.analysis_status.setText("Analysis failed")
        QMessageBox.critical(self, "Analysis failed", msg)

    def _show_candidate_detail(self, row: int) -> None:
        if row < 0 or row >= len(self._last_candidates):
            self.cand_detail.clear()
            return
        c: Candidate = self._last_candidates[row]
        lines = [
            f"Time: {c.start:.2f}s \u2192 {c.end:.2f}s  ({c.duration():.1f}s)",
            f"Category: {c.category}   Score: {c.entertainment_score}   Confidence: {c.confidence}",
            f"Source: {c.source}",
            f"Hook: {c.recommended_hook}",
            f"Reason: {c.reason}",
            "Evidence:",
        ]
        for e in c.evidence:
            lines.append(f"  \u2022 {e}")
        self.cand_detail.setPlainText("\n".join(lines))

    def _accept_candidate(self) -> None:
        row = self.cand_list.currentRow()
        if row < 0 or row >= len(self._last_candidates):
            QMessageBox.information(self, "Select candidate", "Select a candidate first.")
            return
        c: Candidate = self._last_candidates[row]
        if not self.current_video_path or not self.current_video_meta:
            QMessageBox.warning(self, "No video", "Video context missing.")
            return
        self._load_into_editor(self.current_video_path, self.current_video_meta)
        self.start_spin.setValue(c.start)
        self.end_spin.setValue(c.end)
        self.clip_name.setText(f"{c.category}_{int(c.start)}_{int(c.end)}")
        self.nav.setCurrentRow(4)
        self.status.showMessage(f"Loaded candidate {c.start:.1f}\u2013{c.end:.1f}s into editor")
