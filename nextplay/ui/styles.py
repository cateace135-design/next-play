"""NEXT PLAY dark theme — near-black + neon purple + electric blue."""

DARK_STYLE = """
QMainWindow, QWidget {
    background-color: #0d0d0f;
    color: #e0e0e0;
    font-family: "Segoe UI", "Inter", "Roboto", sans-serif;
    font-size: 13px;
}
QPushButton {
    background-color: #1a1a1f;
    border: 1px solid #3a3a45;
    border-radius: 6px;
    padding: 8px 16px;
    color: #e0e0e0;
}
QPushButton:hover {
    background-color: #2a2a35;
    border-color: #a855f7;
}
QPushButton:pressed {
    background-color: #7c3aed;
}
QPushButton#primary {
    background-color: #7c3aed;
    border-color: #a855f7;
    font-weight: 600;
}
QPushButton#primary:hover {
    background-color: #9333ea;
}
QPushButton:disabled {
    background-color: #1a1a1f;
    color: #666;
    border-color: #2a2a32;
}
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #16161a;
    border: 1px solid #3a3a45;
    border-radius: 4px;
    padding: 6px;
    color: #e0e0e0;
    selection-background-color: #7c3aed;
}
QListWidget, QTreeWidget, QTableWidget {
    background-color: #121216;
    border: 1px solid #2a2a32;
    border-radius: 4px;
    outline: none;
}
QListWidget::item:selected, QTreeWidget::item:selected {
    background-color: #7c3aed;
    color: white;
}
QListWidget::item:hover {
    background-color: #2a2a35;
}
QLabel#title {
    font-size: 22px;
    font-weight: 700;
    color: #c084fc;
}
QLabel#subtitle {
    color: #94a3b8;
    font-size: 13px;
}
QProgressBar {
    border: 1px solid #3a3a45;
    border-radius: 4px;
    text-align: center;
    background: #16161a;
    height: 18px;
}
QProgressBar::chunk {
    background-color: #7c3aed;
    border-radius: 3px;
}
QTabWidget::pane {
    border: 1px solid #2a2a32;
    background: #0d0d0f;
}
QTabBar::tab {
    background: #16161a;
    padding: 8px 16px;
    margin-right: 2px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}
QTabBar::tab:selected {
    background: #7c3aed;
    color: white;
}
QSlider::groove:horizontal {
    height: 6px;
    background: #2a2a32;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: #a855f7;
    width: 14px;
    margin: -4px 0;
    border-radius: 7px;
}
QStatusBar {
    background: #0a0a0c;
    color: #94a3b8;
}
QMenuBar {
    background: #0d0d0f;
}
QMenuBar::item:selected {
    background: #7c3aed;
}
QGroupBox {
    border: 1px solid #2a2a32;
    border-radius: 6px;
    margin-top: 12px;
    padding-top: 8px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
    color: #c084fc;
}
QScrollArea {
    border: none;
}
QSplitter::handle {
    background: #2a2a32;
}
"""
