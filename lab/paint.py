"""Vector UI assets at logical-pixel resolution."""

from PyQt5.QtCore import Qt, QRectF, QPointF, QSize
from PyQt5.QtGui import QColor, QPainter, QPen, QIcon, QPixmap, QPolygonF, QFont, QPainterPath
from PyQt5.QtWidgets import (
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QSplitter,
    QSplitterHandle,
    QWidget,
)
from lab.theme import tone

INK = "#1c2540"
MUTED = "#66738c"
FAINT = "#8792a8"
PURPLE = "#6245d8"
GREEN = "#087f62"
ORANGE = "#c65b1f"
RED = "#c33050"
WHITE = "#ffffff"


def font(size=14, weight=400, mono=False):
    f = QFont()
    f.setFamilies(["Consolas" if mono else "Segoe UI", "Microsoft YaHei UI"])
    f.setPixelSize(size)
    f.setWeight(75 if weight >= 700 else 63 if weight >= 600 else 50)
    return f


def graphic(name, size=20, ink=MUTED):
    ink = tone(ink)
    pix = QPixmap(size * 2, size * 2)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(p.Antialiasing)
    p.scale(size / 12, size / 12)

    def stroke(c=ink, w=1.85):
        p.setPen(QPen(QColor(c), w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)

    def fill(c):
        p.setBrush(QColor(c))
        p.setPen(Qt.NoPen)

    def line(*points, c=ink, w=1.8):
        stroke(c, w)
        p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in points]))

    def poly(c, *points):
        fill(c)
        p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in points]))

    def rect(x, y, w, h, r=1, c=None):
        if c:
            fill(c)
        else:
            stroke()
        p.drawRoundedRect(QRectF(x, y, w, h), r, r)

    def disk(x, y, r, c=None):
        if c:
            fill(c)
        else:
            stroke()
        p.drawEllipse(QPointF(x, y), r, r)

    if name == "brand":
        rect(0, 0, 24, 24, 6, PURPLE)
        line((7.5, 6.7), (3.8, 12), (7.5, 17.2), c="#ffffff", w=2.4)
        line((16.5, 6.8), (20.2, 12), (16.5, 17.3), c="#ffffff", w=2.4)
        line((13.9, 5.4), (10.1, 18.6), c="#e4d8ff", w=2.15)
    elif name == "java":
        for x, y, r in [(13.4, 1, 10), (16.7, 4, 8)]:
            stroke("#eb5e25", 1.6)
            path = QPainterPath(QPointF(x, y))
            path.cubicTo(x + 2, y + 3, x - 7, y + 3, x - 3, y + r)
            p.drawPath(path)
        stroke("#2974a7", 1.6)
        p.drawArc(QRectF(3, 10, 15, 4), 70 * 16, 275 * 16)
        p.drawArc(QRectF(5, 13, 12, 4), 170 * 16, 170 * 16)
        p.drawArc(QRectF(6, 16, 10, 3), 185 * 16, 150 * 16)
        p.drawArc(QRectF(2, 17, 19, 5), 180 * 16, 178 * 16)
        p.drawArc(QRectF(15, 10, 6, 6), -80 * 16, 141 * 16)
    elif name == "python":
        for c in ["#3076ae", "#ffc137"]:
            rect(5, 1, 12, 10, 3, c)
            rect(1, 6, 11, 11, 3, c)
            rect(5, 11, 8, 7, 2, WHITE)
            rect(4.8, 5.6, 6, 1, 0.4, WHITE)
            disk(8.3, 3.4, 0.93, WHITE)
            p.translate(24, 24)
            p.rotate(180)
    elif name == "run":
        poly(ink, (5, 3), (21, 12), (5, 21))
    elif name == "pause":
        rect(5, 4, 5, 16, 1, ink)
        rect(14, 4, 5, 16, 1, ink)
    elif name in ("prev", "next", "left", "right", "down", "up"):
        p.translate(12, 12)
        p.rotate({"prev": 180, "left": 180, "down": 90, "up": -90}.get(name, 0))
        p.translate(-12, -12)
        if name in ("prev", "next"):
            poly(ink, (5, 5), (15, 12), (5, 19))
            rect(17, 5, 2.2, 14, 1, ink)
        else:
            line((9, 6), (15, 12), (9, 18))
    elif name == "reset":
        stroke()
        p.drawArc(QRectF(4, 4, 16, 16), 146 * 16, -287 * 16)
        line((3, 4), (3, 10), (9, 10))
    elif name == "copy":
        rect(8, 8, 12, 13, 2)
        line((15, 5), (15, 3), (4, 3), (4, 15), (5, 15))
    elif name == "book":
        rect(2, 4, 10, 16, 2)
        rect(12, 4, 10, 16, 2)
    elif name == "bulb":
        stroke()
        p.drawArc(QRectF(5, 2, 14, 14), -48 * 16, 276 * 16)
        line((7.5, 14), (9, 17), (15, 17), (16.5, 14))
        line((10, 20), (14, 20))
    elif name == "check":
        line((4, 12), (10, 18), (20, 6), w=2.35)
    elif name == "visual":
        rect(3, 11, 4, 10, 1)
        rect(10, 4, 4, 17, 1)
        rect(17, 8, 4, 13, 1)
    elif name == "sun":
        disk(12, 12, 4)
        for a, b in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
            line((12 + a * 7, 12 + b * 7), (12 + a * 10, 12 + b * 10))
            line((12 + (a + b) * 5, 12 + (b - a) * 5), (12 + (a + b) * 7, 12 + (b - a) * 7))
    elif name == "moon":
        stroke()
        path = QPainterPath(QPointF(12, 3))
        path.cubicTo(0, 4, 2, 24, 15, 21)
        path.quadTo(20, 20, 21, 15)
        path.cubicTo(13, 18, 6, 9, 12, 3)
        p.drawPath(path)
    elif name == "path":
        rect(3, 3, 7, 7, 1.5)
        rect(14, 3, 7, 7, 1.5)
        rect(3, 14, 7, 7, 1.5)
        rect(14, 14, 7, 7, 1.5)
    elif name == "code":
        line((7, 7), (2, 12), (7, 17))
        line((17, 7), (22, 12), (17, 17))
        line((14, 4), (10, 20))
    elif name == "target":
        disk(12, 12, 9)
        disk(12, 12, 5)
        disk(12, 12, 1.7, ink)
    elif name == "globe":
        disk(12, 12, 9)
        stroke()
        p.drawEllipse(QRectF(8, 3, 8, 18))
        line((3, 12), (21, 12))
    elif name == "help":
        disk(12, 12, 9.5)
        stroke()
        p.drawArc(QRectF(9, 6, 6, 6), -90 * 16, 263 * 16)
        line((12, 12), (12, 13))
        disk(12, 16.8, 1.12, ink)
    elif name == "input":
        rect(3, 3, 18, 18, 3)
        line((7, 9), (11, 12), (7, 15))
        line((13, 16), (17, 16))
    elif name == "diff":
        line((4, 8), (20, 8), (16, 4))
        line((20, 16), (4, 16), (8, 20))
    elif name == "trace":
        line((4, 5), (9, 5), (9, 12), (15, 12), (15, 19), (21, 19))
        disk(4, 5, 2.5, ink)
        disk(21, 19, 2.5, ink)
    elif name == "more":
        for x in (5, 12, 19):
            disk(x, 12, 1.55, ink)
    elif name == "lab":
        line((8, 3), (16, 3))
        line((9, 4), (9, 10), (3, 20), (21, 20), (15, 10), (15, 4))
        line((7, 14), (17, 14))
    p.end()
    pix.setDevicePixelRatio(2)
    return pix


def label(text="", size=14, ink=INK, weight=400, mono=False):
    w = QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setStyleSheet("color:" + tone(ink) + ";background:transparent;")
    w.setFont(font(size, weight, mono))
    return w


def mark(name, n=19, c=MUTED):
    w = QLabel()
    w.setPixmap(graphic(name, n, c))
    w.setFixedSize(n, n)
    return w


def btn(text="", sym=None, kind="icon", hint="", c=MUTED):
    b = QPushButton(text)
    b.setFocusPolicy(Qt.NoFocus)
    b.setCursor(Qt.PointingHandCursor)
    b.setObjectName(kind)
    if kind == "icon":
        b.setFixedSize(32, 32)
    if sym:
        b.setIcon(QIcon(graphic(sym, 18, c)))
        b.setIconSize(QSize(18, 18))
    if hint:
        b.setToolTip(hint)
        b.setAccessibleName(hint)
    return b


def layout(parent=None, vertical=False, gap=0, pad=(0, 0, 0, 0)):
    x = QVBoxLayout(parent) if vertical else QHBoxLayout(parent)
    x.setSpacing(gap)
    x.setContentsMargins(*pad)
    return x


def box(parent, name="card", vertical=True, gap=0, pad=(0, 0, 0, 0), stretch=0):
    w = QFrame()
    w.setObjectName(name)
    parent.addWidget(w, stretch)
    return layout(w, vertical, gap, pad)


def rule(outer, vertical=False):
    f = QFrame()
    f.setObjectName("rule")
    if vertical:
        f.setFixedWidth(1)
    else:
        f.setFixedHeight(1)
    outer.addWidget(f)


class Grip(QSplitterHandle):
    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(tone("#b5bed2")))
        x, y = self.width() / 2, self.height() / 2
        p.drawRoundedRect(QRectF(x - 1.5, y - 17, 3, 34), 1.5, 1.5)
        p.end()

    def mouseDoubleClickEvent(self, event):
        self.splitter().reset()


class Panels(QSplitter):
    """Keep a proportional two-pane split across resizes and UI rebuilds."""

    def __init__(self, lab, key):
        super().__init__(Qt.Horizontal)
        self.lab = lab
        self.key = key
        self.weights = []
        self.setHandleWidth(14)
        self.setChildrenCollapsible(False)
        self.splitterMoved.connect(self.remember)

    def createHandle(self):
        handle = Grip(self.orientation(), self)
        handle.setToolTip(self.lab.t("Drag to resize · Double-click to reset", "拖动调整宽度 · 双击重置"))
        return handle

    def addLayout(self, column, stretch=1):
        panel = QWidget()
        panel.setLayout(column)
        self.addWidget(panel, stretch)

    def addWidget(self, pane, stretch=1):
        super().addWidget(pane)
        self.weights.append(stretch)
        if len(self.weights) == 2:
            self.restore()

    def setStretch(self, index, value):
        self.weights[index] = value
        self.restore()

    def restore(self):
        sizes = self.lab.splits.get(self.key, self.weights)
        self.setSizes([round(10000 * value / sum(sizes)) for value in sizes])

    def remember(self, *_):
        self.lab.splits[self.key] = self.sizes()
        self.lab.autosave.start()

    def reset(self):
        self.lab.splits.pop(self.key, None)
        self.restore()
        self.lab.autosave.start()
