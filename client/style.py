def cascad_style():
    return """
/* Main Window - Cross-platform adaptive */
QMainWindow {
    background-color: #f1f1f1;
}

/* Toolbar with responsive gradient */
QToolBar {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0.0  #d9efff,
        stop:0.08 #bde2ff,
        stop:0.2  #a4d4f7,
        stop:0.4  #91c9f0,
        stop:0.65 #7ab7e3,
        stop:0.85 #a5d1f5,
        stop:1.0  #d7edff
    );
    border-bottom: 1px solid #6fa5d2;
    padding: 5px;
    spacing: 4px;
}

/* Tool buttons with adaptive sizing */
QToolButton {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0   #fafdff,
        stop:0.4 #d0eaff,
        stop:0.6 #a7d4f5,
        stop:1.0 #93c6ef);
    border: 1px solid #6caee0;
    border-radius: 5px;
    padding: 4px 8px;
    min-width: 60px;
    min-height: 50px;
}

QToolButton:hover {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0   #ffffff,
        stop:0.3 #e5f4ff,
        stop:0.6 #bde3ff,
        stop:1.0 #99d0f7);
    border: 1px solid #55a0dd;
}

QToolButton:pressed {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0   #a1d7f5,
        stop:0.5 #7dc2eb,
        stop:1.0 #54a8e2);
    border: 1px solid #3a94c8;
}

/* Push buttons with modern styling */
QPushButton {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0.0 #ffffff,
        stop:0.2 #eaf6ff,
        stop:0.5 #cae7ff,
        stop:0.8 #b5ddff,
        stop:1.0 #9cd1f7);
    border: 1px solid #72b6ec;
    border-radius: 6px;
    padding: 8px 16px;
    color: #1a1a1a;
    font-weight: bold;
    min-height: 36px;
}

QPushButton:hover {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0.0 #ffffff,
        stop:0.3 #def0ff,
        stop:0.6 #bde3ff,
        stop:1.0 #a3d7fa);
    border: 1px solid #55a6e8;
}

QPushButton:pressed {
    background: qlineargradient(
        x1:0, y1:0, x2:0, y2:1,
        stop:0   #a3d4f2,
        stop:0.5 #78bde5,
        stop:1.0 #53a3dc);
    border: 1px solid #368fc9;
}

QPushButton:disabled {
    background: #d0d0d0;
    border: 1px solid #a0a0a0;
    color: #808080;
}

/* Line edits with better touch targets */
QLineEdit {
    background-color: white;
    border: 1px solid #a0a0a0;
    border-radius: 4px;
    padding: 8px 12px;
    min-height: 36px;
    selection-background-color: #4a90d9;
    selection-color: white;
}

QLineEdit:focus {
    border: 1px solid #4a90d9;
}

/* Message boxes */
QMessageBox {
    background-color: #fdfdfd;
}

QMessageBox QLabel {
    color: #1a1a1a;
    font-size: 12pt;
    padding: 10px;
}

/* Labels with adaptive font */
QLabel {
    color: #1a1a1a;
    font-size: 11pt;
}

/* Status bar */
QStatusBar {
    background: #e5e5e5;
    border-top: 1px solid #999;
    padding: 4px;
}

QStatusBar QLabel {
    color: #333;
    font-size: 10pt;
}

/* Scroll areas for responsive content */
QScrollArea {
    border: none;
    background: transparent;
}

/* Radio buttons and checkboxes */
QRadioButton {
    spacing: 8px;
    font-size: 11pt;
}

QRadioButton::indicator {
    width: 20px;
    height: 20px;
}

QCheckBox {
    spacing: 8px;
    font-size: 11pt;
}

QCheckBox::indicator {
    width: 20px;
    height: 20px;
}

/* Dialog windows */
QDialog {
    background-color: #f5f5f5;
}

/* Menu bars */
QMenuBar {
    background-color: #f1f1f1;
    border-bottom: 1px solid #ddd;
    padding: 4px;
}

QMenuBar::item:selected {
    background-color: #d0e8ff;
    border-radius: 4px;
}

QMenu {
    background-color: white;
    border: 1px solid #ccc;
    border-radius: 4px;
    padding: 4px;
}

QMenu::item:selected {
    background-color: #4a90d9;
    color: white;
    border-radius: 4px;
}

/* Combo boxes */
QComboBox {
    background: white;
    border: 1px solid #a0a0a0;
    border-radius: 4px;
    padding: 6px 12px;
    min-height: 36px;
}

QComboBox:hover {
    border: 1px solid #4a90d9;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox::down-arrow {
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid #555;
    margin-right: 8px;
}
"""