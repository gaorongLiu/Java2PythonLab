"""Vector teaching diagrams. Each stage advances a fixed, labeled worked example."""

import math
from PyQt5.QtCore import Qt, QPointF, QRectF
from PyQt5.QtGui import QPainter, QPen, QColor, QPainterPath
from PyQt5.QtWidgets import QWidget, QSizePolicy
from lab import theme
from lab.paint import font, INK, PURPLE, MUTED, GREEN

BLUE = "#206fb4"
AMBER = "#b66810"
LIGHT = "#b3bed5"


class Diagram(QWidget):
    def __init__(self, lab):
        super().__init__()
        self.t = lab.t
        self.key = "compiler"
        self.step = 0
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
        self.setMinimumHeight(136)

    def display(self, chapter, step):
        self.key = chapter.key
        self.step = step
        self.setAccessibleName(self.t(*chapter.title) + " · " + self.t(*chapter.stages[step][0]))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        self.p = p
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), theme.surface("#f7f9ff"))
        p.setPen(QPen(theme.surface("#e3e8f5"), 1.5, Qt.SolidLine, Qt.RoundCap))
        for x in range(10, self.width(), 19):
            for y in range(9, self.height(), 19):
                p.drawPoint(x, y)
        scale = min(self.width() / 556, self.height() / 192, 1.32)
        p.translate(self.width() / 2 - 278 * scale, self.height() / 2 - 96 * scale)
        p.scale(scale, scale)
        getattr(self, "draw_" + self.key)(self.step)
        p.end()

    def text(self, x, y, value, color=INK, size=15, mono=False, bold=True):
        self.p.setFont(font(size, 600 if bold else 400, mono))
        self.p.setPen(theme.ink(color))
        self.p.drawText(QRectF(x - 190, y - 14, 380, 28), Qt.AlignCenter, str(value))

    def node(self, x, y, w, title, sub="", on=False, color=PURPLE, h=None, mono=True):
        h = h or (58 if sub else 36)
        p = self.p
        rect = QRectF(x - w / 2, y - h / 2, w, h)
        p.setPen(Qt.NoPen)
        p.setBrush(theme.surface("#e5e8f4"))
        p.drawRoundedRect(rect.translated(0, 3), 9, 9)
        p.setBrush(theme.surface(color if on else "#ffffff"))
        p.setPen(QPen(QColor(color if on else "#ccd6e9"), 1.3))
        p.drawRoundedRect(rect, 9, 9)
        self.text(x, y - (10 if sub else 0), title, "white" if on else color, 16, mono)
        if sub:
            self.text(x, y + 11, sub, "#ffffff" if on else MUTED, 14, False, False)

    def arrow(self, x, y, u, v, color=LIGHT, dash=False, bend=0):
        p = self.p
        path = QPainterPath(QPointF(x, y))
        mx, my = (u + x) / 2, (y + v) / 2 + bend
        path.quadTo(mx, my, u, v)
        p.setPen(QPen(theme.ink(color), 2, Qt.DashLine if dash else Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        a = math.atan2(v - my, u - mx)
        p.setPen(QPen(theme.ink(color), 2, Qt.SolidLine, Qt.RoundCap))
        for d in (-0.53, 0.53):
            p.drawLine(QPointF(u, v), QPointF(u - 7 * math.cos(a + d), v - 7 * math.sin(a + d)))

    def draw_compiler(self, s):
        self.node(91, 33, 159, "qty * 3 + 1", on=s == 0)
        self.arrow(91, 52, 91, 78, PURPLE)
        for x, v, w in [(34, "qty", 44), (73, "*", 27), (105, "3", 27), (137, "+", 27), (169, "1", 27)]:
            self.node(x, 100, w, v, on=s == 0, color=BLUE)
        self.text(95, 143, self.t("5 expression tokens", "表达式的 5 个词元"), BLUE, 14)
        self.arrow(189, 100, 211, 100)
        self.arrow(290, 50, 261, 77)
        self.arrow(309, 50, 334, 77)
        self.arrow(243, 114, 225, 139)
        self.arrow(261, 114, 282, 139)
        self.node(299, 31, 53, "+", on=s == 1)
        self.node(251, 95, 52, "×", on=s == 1)
        self.node(338, 95, 42, "1", on=s == 1)
        self.node(220, 157, 60, "qty", on=s == 2, color=BLUE)
        self.node(286, 157, 39, "3", on=s == 1)
        self.arrow(365, 96, 383, 96)
        for i, v in enumerate(
            ["LOAD_FAST qty", "LOAD_CONST 3", "BINARY_MULTIPLY", "LOAD_CONST 1", "BINARY_ADD", "RETURN_VALUE"]
        ):
            self.node(
                466,
                23 + i * 29,
                156,
                v,
                on=s == 3 or (s == 2 and i == 0),
                color=BLUE if s == 2 else GREEN,
                h=25,
            )

    def draw_closure(self, s):
        self.node(98, 46, 165, "counter()", self.t("outer frame", "外层帧"), s == 0)
        self.node(98, 144, 165, "f = tick", self.t("function", "函数"), s == 2, BLUE)
        self.node(290, 144, 158, "__closure__", self.t("tuple of cells", "单元元组"), s == 2, BLUE)
        self.node(464, 91, 148, "cell  n", "0  →  1  →  2" if s == 3 else "0", s in (1, 3), GREEN)
        self.arrow(184, 46, 385, 77, PURPLE, s >= 2)
        self.arrow(185, 144, 206, 144, BLUE)
        self.arrow(373, 144, 410, 124, BLUE)
        self.text(
            282,
            24,
            self.t("returned" if s >= 2 else "local binding", "外层已返回" if s >= 2 else "局部绑定"),
            MUTED,
            14,
        )

    def draw_imports(self, s):
        self.node(91, 89, 161, "sys.modules", self.t("lookup", "查询"), s == 0)
        self.node(282, 40, 153, "finder", "ModuleSpec", s == 1, BLUE)
        self.node(462, 40, 154, "loader", "exec_module", s == 2, BLUE)
        self.node(462, 147, 154, "fractions", self.t("module", "模块对象"), s == 3, GREEN)
        self.arrow(168, 64, 200, 42)
        self.arrow(362, 40, 380, 40, BLUE)
        self.arrow(462, 74, 462, 113, GREEN)
        self.arrow(165, 118, 380, 146, GREEN, False, 35)
        self.text(274, 119, self.t("hit · same object", "命中 · 同一对象"), GREEN, 14)
        self.text(111, 33, self.t("miss", "未命中"), MUTED, 14)

    def draw_stack(self, s):
        self.text(84, 25, self.t("Locals", "局部变量"), MUTED)
        self.node(84, 71, 140, "a = 7", on=s == 0, color=BLUE)
        self.node(84, 122, 140, "b = 5", on=s == 1, color=BLUE)
        self.text(277, 25, self.t("After instruction", "执行后的值栈"), MUTED)
        self.p.setPen(QPen(QColor("#9caace"), 2))
        for x in (205, 349):
            self.p.drawLine(x, 47, x, 151)
        self.p.drawLine(205, 151, 349, 151)
        for i, num in enumerate([[7], [7, 5], [12], []][s]):
            self.node(277, 124 - i * 47, 128, str(num), on=True, color=PURPLE if s == 2 else BLUE)
        if s < 2:
            self.arrow(159, 71 + s * 51, 203, 124 - s * 47, BLUE)
        if s == 3:
            self.text(277, 116, "[  ]", MUTED)
        self.text(462, 25, self.t("Caller", "调用方"), MUTED)
        self.node(462, 97, 145, "print(12)" if s == 3 else "print(…)", on=s == 3, color=GREEN)
        self.arrow(353, 97, 385, 97, GREEN if s == 3 else LIGHT, s < 3)
        self.text(
            277, 173, ["LOAD_FAST  a", "LOAD_FAST  b", "7 + 5 → 12", "RETURN_VALUE"][s], PURPLE, 15, True
        )

    def draw_frames(self, s):
        for i in range(3):
            active = i <= s
            y = 151 - i * 57
            self.node(
                206,
                y,
                239,
                f"total({3 - i})    n = {3 - i}" if active else "· · ·",
                on=i == s,
                color=PURPLE if active else LIGHT,
            )
            if i:
                self.arrow(63, y + 56, 63, y, BLUE if i <= s else LIGHT)
            if s == 3 or s == 2 and i == 2:
                self.arrow(332, y, 383, y, GREEN)
                self.node(455, y, 128, "return " + str([6, 3, 1][i]), on=True, color=GREEN)
            elif active:
                self.text(438, y, self.t("waiting", "等待") if i < s else self.t("running", "执行中"), MUTED)
        self.text(62, 18, self.t("Call", "调用"), BLUE, 14)

    def draw_errors(self, s):
        self.node(105, 45, 175, 'int("bad")', on=s == 0, color=AMBER)
        self.node(444, 45, 183, "finally", "cleanup", s == 1)
        self.node(444, 148, 183, "read()", self.t("unwind", "退出调用"), s == 2, AMBER)
        self.node(105, 148, 175, "except", "ValueError", s == 3, GREEN)
        self.arrow(198, 45, 347, 45, AMBER)
        self.text(272, 26, "ValueError", AMBER, 14, True)
        self.arrow(444, 78, 444, 114, PURPLE)
        self.arrow(347, 148, 198, 148, GREEN)
        self.text(273, 130, self.t("handled", "被捕获"), GREEN, 14)

    def draw_class(self, s):
        self.node(100, 40, 177, "type.__prepare__", on=s == 0)
        self.node(100, 139, 177, "class Book", "title = Field()", s == 1, BLUE)
        self.node(307, 139, 180, "type.__new__", self.t("class object", "类对象"), s == 2)
        self.node(307, 38, 180, "__set_name__", on=s == 2, color=BLUE)
        self.node(478, 38, 126, "Base", self.t("subclass hook", "子类钩子"), s == 2, BLUE)
        self.node(478, 139, 126, "Book", self.t("bound name", "名称绑定"), s == 3, GREEN)
        self.arrow(100, 64, 100, 105)
        self.arrow(193, 139, 212, 139)
        self.arrow(307, 105, 307, 61)
        self.arrow(400, 38, 412, 38)
        self.arrow(478, 72, 478, 105, GREEN)

    def draw_instance(self, s):
        self.node(96, 46, 163, "Ticket(8)", "type.__call__", s == 0)
        self.node(279, 46, 145, "__new__", self.t("allocate", "创建实例"), s == 1, BLUE)
        self.node(460, 46, 158, "__init__", self.t("initialize", "初始化"), s == 2, BLUE)
        self.arrow(183, 46, 202, 46)
        self.arrow(356, 46, 376, 46)
        self.node(96, 145, 163, "item", self.t("name", "名称"), s == 3)
        self.node(407, 145, 222, "Ticket instance", "seat = 8" if s >= 2 else "{}", s >= 2, GREEN)
        self.arrow(460, 81, 460, 111, BLUE)
        self.arrow(184, 145, 291, 145, GREEN, s < 3)

    def draw_lookup(self, s):
        for i, name in enumerate(("Child", "Base", "object")):
            self.node(93 + i * 184, 31, 151, name, on=s == 0 or (i == 1 and s == 1))
            if i:
                self.arrow(173 + (i - 1) * 184, 31, 196 + (i - 1) * 184, 31)
        self.arrow(277, 53, 277, 79, BLUE)
        self.node(277, 112, 175, "property.__get__", self.t("takes priority", "优先命中"), s == 1, BLUE)
        self.arrow(369, 112, 397, 112, GREEN)
        self.node(470, 112, 138, "'property'", on=True, color=GREEN)
        self.node(92, 112, 152, "obj.__dict__", "'instance'", s == 2, AMBER)
        self.text(
            277,
            170,
            self.t("If missing   →   __getattr__", "缺失时   →   __getattr__"),
            PURPLE if s == 3 else MUTED,
        )

    def draw_memory(self, s):
        for i, name in enumerate("ab"):
            x = 143 + 268 * i
            self.node(x, 26, 102, name if s == 0 else "del " + name, on=s == 1, color=AMBER)
            if not s:
                self.arrow(x, 48, x, 74, BLUE)
            self.node(
                x,
                104,
                138,
                "Node " + name.upper() if s < 3 else "∅",
                on=s == 2,
                color=PURPLE if s < 3 else LIGHT,
                h=51,
            )
        if s < 3:
            self.arrow(217, 93, 337, 93, PURPLE, False, -28)
            self.arrow(337, 116, 217, 116, PURPLE, False, 28)
        self.text(278, 55, ".peer", PURPLE, 14, True)
        self.node(278, 168, 186, "watch() → " + ("A" if s < 3 else "None"), on=s == 3, color=GREEN)
        if s < 3:
            self.arrow(181, 166, 144, 133, GREEN, True)

    def draw_yield(self, s):
        self.node(89, 94, 148, "stream()", "GEN_CREATED", s == 0)
        self.node(277, 43, 170, "next(g)", "GEN_RUNNING", s == 1, BLUE)
        self.node(277, 146, 170, "x = 3", "GEN_SUSPENDED", s == 2)
        self.node(469, 94, 143, "done", "GEN_CLOSED", s == 3, GREEN)
        self.arrow(167, 79, 188, 62)
        self.arrow(253, 76, 253, 112, PURPLE)
        self.arrow(302, 112, 302, 76, BLUE)
        self.text(207, 94, "yield", PURPLE, 14, True)
        self.text(344, 94, "next", BLUE, 14, True)
        self.arrow(367, 53, 394, 76, GREEN)

    def draw_gil(self, s):
        self.text(49, 46, "main", INK, 15, True)
        self.text(49, 146, "worker", INK, 15, True)
        for y in [46, 146]:
            self.arrow(95, y, 538, y, LIGHT)
        self.node(149, 46, 108, "start()", on=s == 0)
        self.node(174, 146, 125, "wait()", on=s == 1, color=BLUE)
        self.node(292, 46, 116, "set()", on=s == 2)
        self.node(356, 146, 141, "print()", on=s == 2, color=BLUE)
        self.node(470, 46, 111, "join()", on=s == 3, color=GREEN)
        self.arrow(292, 69, 342, 122, BLUE)
        self.arrow(427, 140, 469, 70, GREEN)
        self.text(169, 96, self.t("one schedule", "一种调度顺序"), MUTED, 13)
