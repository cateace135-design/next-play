"""Application bootstrap."""
import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from .ui.main_window import MainWindow
from .ui.styles import DARK_STYLE
from .core.database import init_db
from .core.config import APP_NAME


def run() -> int:
    init_db()
    # High-DPI support
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("NEXT PLAY")
    app.setStyle("Fusion")
    app.setStyleSheet(DARK_STYLE)

    window = MainWindow()
    window.show()
    return app.exec()
