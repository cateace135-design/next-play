"""Background workers for export and analysis."""
from __future__ import annotations
from typing import Optional

from PySide6.QtCore import QThread, Signal

from ..video.ffmpeg_utils import trim_export
from ..analysis.pipeline import AnalysisPipeline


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


class AnalysisWorker(QThread):
    finished_ok = Signal(object)
    failed = Signal(str)
    progress = Signal(float, str)

    def __init__(
        self,
        video_path: str,
        use_speech: bool = False,
        whisper_model: str = "tiny",
        min_score: float = 4.5,
    ):
        super().__init__()
        self.video_path = video_path
        self.use_speech = use_speech
        self.whisper_model = whisper_model
        self.min_score = min_score
        self._pipe: Optional[AnalysisPipeline] = None

    def cancel(self) -> None:
        if self._pipe:
            self._pipe.cancel()

    def run(self) -> None:
        try:
            def cb(frac: float, msg: str) -> None:
                self.progress.emit(frac, msg)

            self._pipe = AnalysisPipeline(
                chunk_seconds=16.0,
                hop_seconds=10.0,
                min_score=self.min_score,
                max_candidates=30,
                use_speech=self.use_speech,
                whisper_model=self.whisper_model,
                progress_callback=cb,
            )
            result = self._pipe.run(self.video_path)
            self.finished_ok.emit(result)
        except Exception as e:
            self.failed.emit(str(e))
