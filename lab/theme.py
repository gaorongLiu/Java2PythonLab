"""The shared light and dark palettes for widgets, rich text and painted diagrams."""

import re
from functools import lru_cache
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import QTextBrowser

DARK = False


@lru_cache(maxsize=256)
def dark_color(value, role):
    c = QColor(value)
    if not c.isValid():
        return value
    h, s, light, _ = c.getHsl()
    if role == "border":
        return "#38435b" if light > 180 else "#6859ac"
    if role == "surface":
        if light >= 252:
            return "#1b2234"
        if light >= 225:
            if s > 155 and h >= 235:
                return "#352e5c"
            if s > 130 and 110 <= h <= 185:
                return "#163b3b"
            if s > 135 and (h < 55 or h > 315):
                return "#472b38"
            return "#252e43"
        if light > 165:
            return "#46526d"
        return value
    if light > 245:
        return "#ffffff"
    if s < 110 or light < 63:
        return "#e5eaf6" if light < 90 else "#afbdd6"
    return QColor.fromHsl(h, max(155, s), 191 if h > 220 else 171).name()


def tone(value, role="ink"):
    return dark_color(value, role) if DARK else value


def ink(value):
    return QColor(tone(value))


def surface(value):
    return QColor(tone(value, "surface"))


def css(text):
    if not DARK:
        return text

    def recolor(match):
        key, prefix, color = match.groups()
        role = (
            "surface" if "background" in key or key == "bgcolor" else "border" if "border" in key else "ink"
        )
        return key + prefix + tone(color, role)

    return re.sub(
        r"(selection-background-color|selection-color|background(?:-color)?|bgcolor|color|border(?:-\w+)?)"
        r'([:=]\s*"?|:\s*\d+px solid )(#(?:[\da-fA-F]{6}|[\da-fA-F]{3})\b|white\b)',
        recolor,
        text,
    )


class Browser(QTextBrowser):
    def setHtml(self, text):
        # Never recolor the learner's escaped code or output.
        if DARK:
            text = re.sub(r"<style>.*?</style>|<[^>]+>", lambda m: css(m[0]), text, flags=re.S)
        super().setHtml(text)


def stylesheet():
    text = css(STYLE)
    if DARK:
        text += """
QMainWindow, QDialog {background:#101625;}
QFrame#top, QFrame#side {background:#161e30;}
QLineEdit, QComboBox, QComboBox QAbstractItemView, QListWidget, QPlainTextEdit, QTreeWidget, QMenu {
    background:#1b2234;color:#e5eaf6;selection-color:#f4f4ff;selection-background-color:#47398c;}
QPushButton#primary {background:#6952e6;color:white;}
QPushButton#primary:hover {background:#7964ec;}
QSplitter::handle:hover {background:#4e4680;}
QToolTip {background:#303c56;color:#ffffff;}
"""
    return text


STYLE = """
QWidget {color:#1e2740;}
QMainWindow,QDialog {background:#f4f6fb;}
QFrame#top,QFrame#side {background:#fff;border:none;}
QFrame#top {border-bottom:1px solid #e0e5ee;}
QFrame#side {border-right:1px solid #e0e5ee;}
QFrame#card {background:#fff;border:1px solid #dce1ec;border-radius:13px;}
QFrame#tip {background:#f0edff;border:1px solid #e1dbff;border-radius:11px;}
QFrame#toolbar {background:#eff2f8;border-radius:10px;}
QFrame#rule {border:0;background:#e6eaf2;}
QFrame#shade {border:0;background:#f7f8fc;border-radius:9px;}
QPushButton {background:transparent;border:1px solid transparent;padding:7px 11px;color:#58677f;border-radius:7px;font-weight:600;}
QPushButton:hover {background:#eceffa;color:#42369e;}
QPushButton:pressed {background:#e1dcfc;}
QPushButton#icon {padding:2px;}
QPushButton#primary {color:white;background:#6044db;font-weight:600;padding:7px 16px;}
QPushButton#primary:hover {background:#4a32b5;}
QPushButton#primary:pressed {background:#362587;}
QPushButton#secondary {background:#fff;border:1px solid #dce1eb;color:#3b475e;}
QPushButton#secondary:hover {background:#f1effd;border:1px solid #a69adf;}
QPushButton#nav {background:none;font-size:13px;padding:6px 14px;}
QPushButton#nav:checked {background:#fff;color:#5836cc;border:1px solid #dedff1;}
QPushButton#nav:hover {color:#5530cb;}
QPushButton#link {color:#603fd1;font-size:13px;padding:4px 8px;}
QPushButton#link:hover {background:#e4defb;}
QPushButton#lesson {font-size:13px;font-weight:400;text-align:left;padding:6px 7px;}
QPushButton#lesson:checked {background:#eeeaff;color:#5939c9;font-weight:600;}
QPushButton#chapter {font-weight:600;color:#29364e;text-align:left;padding:6px 4px;}
QPushButton:disabled {color:#a4afbe;}
QPlainTextEdit#source {background:#fff;color:#26334b;selection-background-color:#ddd8ff;selection-color:#191436;border:0;}
QTextBrowser {background:transparent;border:0;selection-background-color:#dcd5fa;selection-color:#251957;}
QPlainTextEdit#input {border:1px solid #d5dbed;border-radius:8px;background:white;padding:12px;}
QScrollArea {border:0;background:transparent;}
QScrollBar:vertical {background:transparent;width:8px;}
QScrollBar:horizontal {background:transparent;height:8px;}
QScrollBar::handle {background:#c9d0de;border-radius:4px;min-width:20px;min-height:20px;}
QScrollBar::add-line,QScrollBar::sub-line {width:0;height:0;}
QScrollBar::add-page,QScrollBar::sub-page {background:transparent;}
QSlider::groove:horizontal {background:#e4e8f1;height:5px;border-radius:2px;}
QSlider::sub-page:horizontal {background:#7258df;border-radius:2px;}
QSlider::handle:horizontal {width:13px;background:#6347d9;margin:-4px 0;border-radius:6px;}
QProgressBar {background:#e9edf6;border:0;border-radius:3px;text-align:center;}
QProgressBar::chunk {background:#7256e5;border-radius:3px;}
QMenu {background:#fff;padding:6px;border:1px solid #ccd4e7;}
QMenu::item {padding:8px 16px;border-radius:5px;}
QMenu::item:selected {background:#efeaff;color:#593ace;}
QToolTip {background:#212940;color:#fff;padding:5px;border:0;}
QSplitter::handle {background:transparent;}
QSplitter::handle:hover {background:#dedaf9;border-radius:5px;}
QComboBox#visualPicker {background:white;border:1px solid #dce2ef;border-radius:7px;padding:6px 9px;color:#374767;}
QComboBox#visualPicker QAbstractItemView {background:white;border:1px solid #dce2ef;selection-background-color:#eeeaff;}
QLineEdit#visualInput {background:#f5f7fc;border:1px solid #dce2ef;padding:9px;border-radius:7px;color:#273951;}
QLineEdit#visualInput:focus {border:1px solid #8068e5;}
"""
