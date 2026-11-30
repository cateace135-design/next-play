"""Creative Director page — story packages from candidates."""
from __future__ import annotations
from typing import Optional

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QTextEdit, QFormLayout, QDoubleSpinBox, QComboBox, QMessageBox,
)

from ..creative.director import CreativeDirector
from ..creative.package import NARRATION_STYLES, StoryPackage
from ..core import database as db


class CreativePageMixin:
    """Mixin providing Creative Director page for MainWindow."""

    def _build_creative(self) -> None:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(24, 24, 24, 24)
        v.addWidget(QLabel("Creative Director", objectName="title"))
        sub = QLabel("Turn analysed candidates into editable story packages — no invented events.")
        sub.setObjectName("subtitle")
        v.addWidget(sub)

        row = QHBoxLayout()
        self.creative_style = QComboBox()
        for s in NARRATION_STYLES:
            self.creative_style.addItem(s.replace("_", " ").title(), s)
        idx = max(0, NARRATION_STYLES.index("energetic")) if "energetic" in NARRATION_STYLES else 0
        self.creative_style.setCurrentIndex(idx)
        row.addWidget(QLabel("Style:"))
        row.addWidget(self.creative_style)

        self.btn_gen_story = QPushButton("Generate Story Package")
        self.btn_gen_story.setObjectName("primary")
        self.btn_gen_story.clicked.connect(self._generate_story)
        row.addWidget(self.btn_gen_story)

        self.btn_save_story = QPushButton("Save Package")
        self.btn_save_story.clicked.connect(self._save_story)
        row.addWidget(self.btn_save_story)

        self.btn_story_to_editor = QPushButton("Send to Clip Editor")
        self.btn_story_to_editor.clicked.connect(self._story_to_editor)
        row.addWidget(self.btn_story_to_editor)
        row.addStretch()
        v.addLayout(row)

        self.creative_hint = QLabel("Select a candidate on AI Analysis, then generate a package here.")
        self.creative_hint.setStyleSheet("color: #94a3b8;")
        v.addWidget(self.creative_hint)

        form = QFormLayout()
        self.story_hook = QLineEdit()
        form.addRow("Opening hook:", self.story_hook)
        self.story_narration = QTextEdit()
        self.story_narration.setMaximumHeight(100)
        form.addRow("Narration:", self.story_narration)
        self.story_duration = QDoubleSpinBox()
        self.story_duration.setRange(1.0, 120.0)
        self.story_duration.setDecimals(2)
        self.story_duration.setSuffix(" s")
        form.addRow("Suggested duration:", self.story_duration)
        self.story_ending = QLineEdit()
        form.addRow("Ending line:", self.story_ending)
        self.story_captions = QLineEdit()
        form.addRow("Captions ( | ):", self.story_captions)
        self.story_emphasis = QLineEdit()
        form.addRow("Visual emphasis:", self.story_emphasis)
        self.story_meta = QTextEdit()
        self.story_meta.setReadOnly(True)
        self.story_meta.setMaximumHeight(90)
        form.addRow("Source evidence:", self.story_meta)
        v.addLayout(form)
        self._current_story: Optional[StoryPackage] = None
        self.stack.addWidget(w)

    def _generate_story(self) -> None:
        if not self._last_candidates:
            QMessageBox.information(
                self, "No candidates",
                "Run AI Analysis first and keep candidates in memory, or re-run analysis.",
            )
            return
        row = self.cand_list.currentRow() if hasattr(self, "cand_list") else 0
        if row < 0 or row >= len(self._last_candidates):
            row = 0
        cand = self._last_candidates[row]
        style = self.creative_style.currentData() or "energetic"
        pkg = CreativeDirector().build(cand, style=style)
        self._current_story = pkg
        self.story_hook.setText(pkg.opening_hook)
        self.story_narration.setPlainText(pkg.narration_script)
        self.story_duration.setValue(pkg.suggested_duration)
        self.story_ending.setText(pkg.ending_line)
        self.story_captions.setText(" | ".join(pkg.caption_suggestions))
        self.story_emphasis.setText(
            " · ".join(pkg.visual_emphasis + pkg.meme_suggestions + pkg.sound_effect_cues)
        )
        self.story_meta.setPlainText(
            f"{pkg.source_category} | {pkg.candidate_start:.2f}–{pkg.candidate_end:.2f}s\n"
            f"Evidence: {'; '.join(pkg.source_evidence)}\n"
            f"Reason: {pkg.source_reason}\n"
            f"Invented events: {pkg.invented}"
        )
        self.creative_hint.setText(
            f"Package generated ({style}) — edit freely, then save or send to editor."
        )
        self.status.showMessage("Story package generated")

    def _save_story(self) -> None:
        if not self.current_project_id:
            QMessageBox.information(self, "Project", "Select a project first.")
            return
        if not self._current_story:
            QMessageBox.information(self, "No package", "Generate a story package first.")
            return
        pkg = self._current_story
        pkg.opening_hook = self.story_hook.text().strip()
        pkg.narration_script = self.story_narration.toPlainText().strip()
        pkg.suggested_duration = self.story_duration.value()
        pkg.ending_line = self.story_ending.text().strip()
        pkg.caption_suggestions = [
            c.strip() for c in self.story_captions.text().split("|") if c.strip()
        ]
        sid = db.add_story_package(self.current_project_id, pkg.to_dict())
        self.status.showMessage(f"Saved story package #{sid}")
        QMessageBox.information(self, "Saved", f"Story package #{sid} saved to project.")

    def _story_to_editor(self) -> None:
        if not self._current_story or not self.current_video_path or not self.current_video_meta:
            QMessageBox.information(
                self, "Missing data", "Generate a package with a loaded video first."
            )
            return
        pkg = self._current_story
        start = pkg.candidate_start
        end = min(pkg.candidate_end, start + self.story_duration.value())
        self._load_into_editor(self.current_video_path, self.current_video_meta)
        self.start_spin.setValue(start)
        self.end_spin.setValue(end)
        self.clip_name.setText(f"story_{pkg.style}_{int(start)}")
        self.nav.setCurrentRow(4)
        self.status.showMessage("Story window loaded into Clip Editor")
