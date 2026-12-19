"""Interactive views of recorded Python values. Painting never runs learner code."""

from PyQt5.QtCore import Qt, QRectF, QPointF, pyqtSignal
from PyQt5.QtGui import QPainter, QPen, QPainterPath
from PyQt5.QtWidgets import QWidget, QToolTip

from lab import theme
from lab.paint import font, INK, MUTED, PURPLE, GREEN, WHITE
from lab.visual_trace import pointers


def tree_positions(calls):
    """Center a parent above its visible children, allocating one column per leaf."""
    children = [[] for _ in calls]
    points = {}
    leaves = 0
    depth = 0

    def visit(node, level):
        nonlocal leaves, depth
        depth = max(depth, level)
        if children[node]:
            xs = [visit(child, level + 1) for child in children[node]]
            x = (xs[0] + xs[-1]) / 2
        else:
            x = leaves
            leaves += 1
        points[node] = (x, level)
        return x

    for i, call in enumerate(calls):
        if call["parent"] is not None:
            children[call["parent"]].append(i)
    for i, call in enumerate(calls):
        if call["parent"] is None:
            visit(i, 0)
    return points, leaves, depth


class Canvas(QWidget):
    picked = pyqtSignal(str)
    jump = pyqtSignal(int)

    def __init__(self, t):
        super().__init__()
        self.t = t
        self.setMouseTracking(True)
        self.setMinimumSize(240, 150)
        self.hits = []
        self.selected = None
        self.event = None
        self.empty = t("Press F5 to record a run", "按 F5 录制运行")
        self.kind = self.name = ""

    def display(self, report, index, option):
        self.hits.clear()
        if (self.kind, self.name) != option:
            self.selected = None
        self.kind, self.name = option
        self.index = index
        events = report.get("events", []) if report else []
        self.event = events[index] if events else None
        self.old = events[index - 1] if index and events else {}
        self.cells = []
        self.total = 0
        self.entries = {}
        w, h = 240, 150
        self.empty = self.t("Press F5 to record a run", "按 F5 录制运行")
        if self.event:
            self.fields = self.event["fields"]
            old = self.old.get("values", {}).get(self.name)
            value = self.event["values"].get(self.name)
            self.old_cells = old[1] if old and value and old[0] == value[0] else []
            if self.kind == "tree":
                self.calls = [c for c in report["calls"] if c["start"] <= index]
                self.points, self.leaves, self.depth = tree_positions(self.calls)
                w, h = max(250, self.leaves * 105 + 24), 80 * self.depth + 84
            elif not value or value[0] != ("array" if self.kind == "stack" else self.kind):
                self.empty = self.t("Variable unavailable at this step", "当前步骤没有此变量")
            else:
                _, self.cells, self.total = value
                n = len(self.cells)
                self.empty = self.t("Empty", "空") + f"  ·  {self.name}"
                if self.kind == "array":
                    w, h = max(250, 40 * n + 40), 195
                elif self.kind == "matrix":
                    w, h = max(250, max(map(len, self.cells), default=0) * 40 + 87), max(150, n * 37 + 72)
                elif self.kind == "stack":
                    w, h = 320, max(158, n * 42 + 60)
                elif self.kind == "map":
                    h = max(158, n * 45 + 62)
                for i, cell in enumerate(self.cells):
                    if self.kind == "matrix":
                        for j, item in enumerate(cell):
                            self.entries[i, j] = f"{self.name}[{i}][{j}] = {item!r}"
                    elif self.kind == "map":
                        self.entries[("key", cell[0])] = f"{self.name}[{cell[0]!r}] = {cell[1]!r}"
                    else:
                        self.entries[i] = f"{self.name}[{i}] = {cell!r}"
        self.setMinimumSize(w, h)
        self.setAccessibleName(self.name or self.t("Call tree", "调用树"))
        self.update()

    def follow(self, scroll):
        """Reveal the active item when the recording grows beyond the viewport."""
        if not self.event:
            return
        x, y = self.width() / 2, self.height() / 2
        if self.kind == "tree":
            col, row = self.points[self.event["node"]]
            x += (col - (self.leaves - 1) / 2) * min(140, (self.width() - 18) / self.leaves)
            y += (row - self.depth / 2) * min(96, (self.height() - 68) / max(1, self.depth))
        elif self.cells and self.kind == "array":
            marks = pointers(self.fields)
            index = next((marks[k] for k in ("mid", "i", "right", "j", "r") if k in marks), None)
            if index is None or not 0 <= index < len(self.cells):
                return
            x += (index - (len(self.cells) - 1) / 2) * min(70, (self.width() - 40) / len(self.cells))
        elif self.cells and self.kind == "matrix":
            marks = pointers(self.fields)
            rows, cols = len(self.cells), max(map(len, self.cells))
            if not 0 <= marks.get("i", -1) < rows or not 0 <= marks.get("j", -1) < cols:
                return
            unit = min(57, (self.width() - 80) / cols, (self.height() - 60) / rows)
            x += (marks["j"] - (cols - 1) / 2) * unit + 12
            y += (marks["i"] - (rows - 1) / 2) * unit + 16
        elif self.kind == "stack":
            y = 0
        elif self.kind == "map" and self.cells:
            match = next(
                (i for i, (k, _) in enumerate(self.cells) if k == self.fields.get("need")),
                len(self.cells) - 1,
            )
            y += (match - (len(self.cells) - 1) / 2) * min(56, (self.height() - 60) / len(self.cells))
        else:
            return
        scroll.ensureVisible(int(x), int(y), 90, 60)

    def hit(self, pos):
        return next((i for rect, i in self.hits if rect.contains(QPointF(pos))), None)

    def mouseMoveEvent(self, event):
        index = self.hit(event.pos())
        self.setCursor(Qt.PointingHandCursor if index is not None else Qt.ArrowCursor)
        if index is not None:
            QToolTip.showText(event.globalPos(), self.entries.get(index, ""), self)
        else:
            QToolTip.hideText()

    def mousePressEvent(self, event):
        index = self.hit(event.pos())
        if index is None or event.button() != Qt.LeftButton:
            return
        if self.kind == "tree":
            self.jump.emit(self.calls[index]["start"])
            return
        self.selected = None if index == self.selected else index
        self.picked.emit(self.entries.get(self.selected, ""))
        self.update()

    def text(self, rect, text, color=INK, size=14, mono=True, bold=True, align=Qt.AlignCenter):
        self.p.setPen(theme.ink(color))
        self.p.setFont(font(size, 600 if bold else 400, mono))
        msg = self.p.fontMetrics().elidedText(str(text), Qt.ElideRight, max(1, int(rect.width()) - 3))
        self.p.drawText(rect, align, msg)

    def tile(self, rect, bg, edge=None, radius=9, weight=1):
        self.p.setPen(QPen(theme.ink(edge), weight) if edge else Qt.NoPen)
        self.p.setBrush(theme.surface(bg))
        self.p.drawRoundedRect(rect, radius, radius)

    def cell(self, rect, key, value, changed=False, focus=False, dim=False):
        pinned = key == self.selected
        bg = "#6448dc" if focus else "#dff8ef" if changed else "#f1f4f9" if dim else "#efebff"
        fg = WHITE if focus else GREEN if changed else MUTED if dim else PURPLE
        self.tile(rect, bg, "#d77a15" if pinned else None, 8, 2.4)
        self.text(rect, value, fg, 16)
        self.hits.append((rect, key))

    def paintEvent(self, event):
        self.hits.clear()
        self.p = QPainter(self)
        self.p.setRenderHint(QPainter.Antialiasing)
        try:
            self.p.fillRect(self.rect(), theme.surface("#fbfcff"))
            if not self.event or self.kind != "tree" and not self.cells:
                self.text(QRectF(self.rect()), self.empty, MUTED, 15, False)
                return
            if self.kind == "tree":
                self.draw_tree()
            elif self.kind == "matrix":
                self.draw_matrix()
            elif self.kind == "stack":
                self.draw_stack()
            elif self.kind == "map":
                self.draw_map()
            else:
                self.draw_array()
        finally:
            self.p.end()

    def draw_array(self):
        n = len(self.cells)
        unit = min(70, (self.width() - 40) / n)
        x = (self.width() - unit * n) / 2
        y = self.height() * 0.60
        marks = pointers(self.fields)
        bounds = next(
            (
                (marks[a], marks[b])
                for a, b in [("left", "right"), ("lo", "hi"), ("l", "r"), ("low", "high"), ("start", "end")]
                if a in marks and b in marks
            ),
            None,
        )
        if bounds:
            lo, hi = max(0, bounds[0]), min(bounds[1], n - 1)
            if lo <= hi:
                self.tile(QRectF(x + lo * unit + 3, y + 78, (hi - lo + 1) * unit - 6, 4), "#704fe3", radius=2)
        numbers = all(type(v) in (int, float) and 0 <= v <= 1e12 for v in self.cells)
        peak = max(self.cells) or 1 if numbers else 1
        for i, value in enumerate(self.cells):
            left = x + i * unit
            names = [k for k, v in marks.items() if v == i]
            dim = bool(bounds and not bounds[0] <= i <= bounds[1])
            changed = i >= len(self.old_cells) or self.old_cells[i] != value
            active = "mid" in names or bool(names and not bounds)
            rect = QRectF(left + 3, y, unit - 6, 44)
            if numbers:
                height = max(3, (y - 69) * value / peak)
                bar = QRectF(left + unit * 0.21, y - height - 10, unit * 0.58, height)
                self.tile(
                    bar,
                    "#c9d2e3"
                    if dim
                    else "#6347d9"
                    if active
                    else "#74c7b7"
                    if names
                    else "#8271cf"
                    if theme.DARK
                    else "#beb1fa",
                    radius=5,
                )
                self.hits.append((bar, i))
            if names:
                caption = "/".join(names)
                if len(caption) * 8 > unit - 4:
                    caption = "/".join(k[0] for k in names) if len(names) > 1 else names[0]
                self.text(QRectF(left, y - 51 if not numbers else 12, unit, 23), caption, PURPLE, 12)
                self.text(QRectF(left, y - 29 if not numbers else 32, unit, 20), "↓", PURPLE, 17, False)
            self.cell(rect, i, value, changed, active, dim)
            self.text(QRectF(left, y + 48, unit, 23), i, MUTED, 12, bold=False)

    def draw_matrix(self):
        rows = len(self.cells)
        cols = max(map(len, self.cells), default=0)
        unit = min(57, (self.width() - 80) / max(cols, 1), (self.height() - 60) / rows)
        x = (self.width() - unit * cols) / 2 + 12
        y = (self.height() - unit * rows) / 2 + 16
        a, b = self.fields.get("a"), self.fields.get("b")

        def axis(word, n, count):
            if isinstance(word, str) and len(word) + 1 == count:
                return "∅" if n == 0 else word[n - 1]
            return str(n)

        for j in range(cols):
            self.text(QRectF(x + unit * j, y - 29, unit, 25), axis(b, j, cols), MUTED, 13)
        for i, row in enumerate(self.cells):
            self.text(QRectF(x - 36, y + unit * i, 32, unit), axis(a, i, rows), MUTED, 13)
            old = self.old_cells[i] if i < len(self.old_cells) else []
            for j, v in enumerate(row):
                changed = j >= len(old) or old[j] != v
                active = (i, j) == (self.fields.get("i"), self.fields.get("j"))
                self.cell(
                    QRectF(x + unit * j + 2, y + unit * i + 2, unit - 4, unit - 4), (i, j), v, changed, active
                )

    def draw_stack(self):
        n = len(self.cells)
        unit = min(53, (self.height() - 56) / n)
        x = self.width() / 2 - 80
        y = (self.height() + unit * n) / 2
        self.tile(QRectF(x - 8, y + 3, 176, 4), "#afb9cd", radius=2)
        for i, v in enumerate(self.cells):
            bottom = y - (i + 1) * unit
            self.text(QRectF(x - 45, bottom, 39, unit), i, MUTED, 12)
            self.cell(QRectF(x, bottom, 160, unit - 5), i, repr(v), focus=i == n - 1)
            if i == n - 1:
                self.text(QRectF(x + 161, bottom, 76, unit), self.t("← top", "← 栈顶"), PURPLE, 13)

    def draw_map(self):
        unit = min(56, (self.height() - 60) / len(self.cells))
        x = self.width() / 2
        w = min(165, x - 57)
        y = (self.height() - unit * len(self.cells)) / 2 + 13
        self.text(QRectF(x - w - 34, y - 32, w, 27), self.t("KEY", "键"), MUTED, 12, False)
        self.text(QRectF(x + 34, y - 32, w, 27), self.t("VALUE", "值"), MUTED, 12, False)
        for i, (k, v) in enumerate(self.cells):
            top = y + unit * i
            focus = "need" in self.fields and self.fields["need"] == k
            changed = [k, v] not in self.old_cells
            self.cell(QRectF(x - w - 34, top, w, unit - 7), ("key", k), repr(k), changed, focus)
            self.text(QRectF(x - 34, top, 68, unit - 7), "→", GREEN if focus else MUTED, 19, False)
            self.cell(QRectF(x + 34, top, w, unit - 7), ("key", k), repr(v), changed, focus)

    def draw_tree(self):
        w = min(140, (self.width() - 18) / self.leaves)
        h = min(96, (self.height() - 68) / max(1, self.depth))
        x0 = (self.width() - (self.leaves - 1) * w) / 2
        y0 = (self.height() - self.depth * h) / 2
        center = {i: QPointF(x0 + x * w, y0 + y * h) for i, (x, y) in self.points.items()}
        self.p.setBrush(Qt.NoBrush)
        for i, call in enumerate(self.calls):
            if call["parent"] is None:
                continue
            start, end = center[call["parent"]], center[i]
            mid = (start.y() + end.y()) / 2
            edge = QPainterPath(start)
            edge.cubicTo(start.x(), mid, end.x(), mid, end.x(), end.y())
            self.p.setPen(QPen(theme.ink(PURPLE if i == self.event["node"] else "#a1b1ce"), 1.8))
            self.p.drawPath(edge)
        for i, call in enumerate(self.calls):
            pt = center[i]
            done = call.get("end", self.index + 1) <= self.index
            active = i == self.event["node"]
            rect = QRectF(pt.x() - w / 2 + 5, pt.y() - 26, w - 10, 52)
            self.tile(rect, "#6448dc" if active else "#dff8ef" if done else "#eeebff")
            color = WHITE if active else GREEN if done else PURPLE
            self.text(rect.adjusted(0, 2, 0, -21), call["label"], color, 14)
            state = (
                "→ " + str(call["result"])
                if done
                else self.t("active", "执行中")
                if active
                else self.t("waiting", "等待中")
            )
            self.text(rect.adjusted(0, 25, 0, -2), state, color, 12, False, False)
            self.entries[i] = call["label"] + "  ·  " + state
            self.hits.append((rect, i))
