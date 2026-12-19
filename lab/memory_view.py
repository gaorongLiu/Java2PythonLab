"""An interactive object graph and timeline for captured or paused Python executions."""

from PyQt5.QtCore import Qt, QRectF, QPointF, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF, QIcon
from PyQt5.QtWidgets import QWidget, QScrollArea, QSizePolicy, QSlider, QComboBox, QFrame
from lab import theme
from lab.paint import font, btn, layout, rule, label, mark, graphic, INK, MUTED, PURPLE
from lab.heaptrace import line_stops

BLUE = "#2869bd"
GOLD = "#aa5a0b"
PALE = "#f5f7fe"
LINE = "#d8e0ef"
TEAL = "#087e71"
COLORS = [TEAL, BLUE, "#a251ad", "#5466c9", "#107e9e", "#9e613c"]


def hue(node):
    if node.get("unrooted"):
        return GOLD
    return COLORS[(node["id"] - 1) % len(COLORS)]


def by_id(nodes):
    return {n["id"]: n for n in nodes}


def describe(now, old, t):
    """Describe differences observed across two stops without claiming to know the allocator."""
    changes = []
    if now.get("error"):
        return t("Partial snapshot", "快照不完整") + " · " + now["error"]
    old = old or {"frames": [], "objects": []}
    earlier = by_id(old["objects"])
    nodes = by_id(now["objects"])
    frames = by_id(old["frames"])
    if now["cleared"]:
        changes.append(
            t("Weak refs cleared", "弱引用已清除")
            + "  "
            + ", ".join("#" + str(n) for n in now["cleared"][:6])
        )
    for node in now["objects"]:
        n = node["id"]
        if node.get("unrooted") and not earlier.get(n, {}).get("unrooted"):
            changes.append(f"#{n} " + t("lost its visible roots", "失去可见根引用"))
        elif n not in earlier:
            changes.append(t("First seen", "首次出现") + f"  #{n} {node['title']}")
        elif node["rows"] != earlier[n]["rows"]:
            changes.append(f"#{n} " + t("changed", "发生变化"))
    for n in earlier.keys() - nodes.keys():
        if n not in now["cleared"]:
            changes.append(f"#{n} " + t("left the graph", "离开视图"))
    if now["frames"]:
        top = now["frames"][0]
        if top["id"] not in frames:
            changes.insert(0, t("Entered ", "进入 ") + top["name"])
        elif old["frames"] and old["frames"][0]["id"] != top["id"]:
            changes.insert(0, t("Resumed ", "恢复 ") + top["name"])
        for f in now["frames"]:
            if f["id"] not in frames:
                continue
            before = {r[0]: r[1:3] for r in frames[f["id"]]["rows"]}
            after = {r[0]: r[1:3] for r in f["rows"]}
            for k in before.keys() - after.keys():
                changes.append(k + t(" unbound", " 已解绑"))
            for k, (value, n) in after.items():
                if before.get(k) != [value, n]:
                    changes.append(k + (" → #" + str(n) if n else " = " + value))
    return "   ·   ".join(changes) or t("No visible binding change", "可见绑定未变化")


class ObjectGraph(QWidget):
    picked = pyqtSignal(int)

    def __init__(self, t):
        super().__init__()
        self.t = t
        self.selected = 0
        self.cards = []
        self.nodes = {}
        self.state = None
        self.before = None
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_state(self, state, old):
        self.state, self.before = state, old
        self.nodes = by_id(state["objects"]) if state else {}
        if self.selected not in self.nodes:
            self.selected = 0
        self.reflow()
        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow()

    def reflow(self):
        self.cards = []
        if not self.state:
            self.setMinimumHeight(120)
            return
        w = self.width()
        self.fw = w * 0.36
        self.hx = w * 0.515
        self.hw = w * 0.485 - min(78, w * 0.1)
        bottom = 110
        for isframe, group in ((True, "frames"), (False, "objects")):
            old = by_id(self.before[group]) if self.before else {}
            y = 43
            for index, node in enumerate(self.state[group]):
                rect = QRectF(
                    14 if isframe else self.hx,
                    y,
                    self.fw if isframe else self.hw,
                    47 + max(1, len(node["rows"])) * 25,
                )
                self.cards.append((isframe, node, rect, index, old.get(node["id"])))
                y += rect.height() + 17
            bottom = max(bottom, y)
        self.setMinimumHeight(int(max(bottom, y + 63 * len(self.state["cleared"]))))

    def hit(self, pos):
        for isframe, node, rect, i, old in self.cards:
            if not rect.contains(pos):
                continue
            row = int((pos.y() - rect.y() - 37) // 25)
            if 0 <= row < len(node["rows"]) and node["rows"][row][2]:
                return node["rows"][row][2]
            if not isframe:
                return node["id"]
        return 0

    def mouseMoveEvent(self, e):
        token = self.hit(e.pos())
        self.setCursor(Qt.PointingHandCursor if token else Qt.ArrowCursor)
        details = []
        for frame, node, r, i, old in self.cards:
            if r.contains(e.pos()):
                for k, v, target, weak in node["rows"]:
                    details.append(k + (" ⇢ " if weak else " → ") + ("#" + str(target) if target else v))
        self.setToolTip("\n".join(details))

    def mousePressEvent(self, e):
        token = self.hit(e.pos())
        self.selected = 0 if token == self.selected else token
        self.update()
        self.picked.emit(self.selected)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), theme.surface(PALE))
        t = self.t
        w = self.width()

        def text(x, y, width, msg, ink=INK, size=14, bold=False, mono=False, align=Qt.AlignLeft):
            p.setPen(theme.ink(ink))
            p.setFont(font(size, 600 if bold else 400, mono))
            s = p.fontMetrics().elidedText(str(msg), Qt.ElideRight, max(1, int(width)))
            p.drawText(QRectF(x, y - 12, width, 24), align | Qt.AlignVCenter, s)

        def rect(r, bg, border=None, radius=9, dashed=False):
            p.setPen(
                QPen(QColor(border), 1.35, Qt.DashLine if dashed else Qt.SolidLine) if border else Qt.NoPen
            )
            p.setBrush(theme.surface(bg))
            p.drawRoundedRect(r, radius, radius)

        if not self.state:
            text(
                10,
                self.height() / 2 - 18,
                w - 20,
                t("Ready for your code", "准备运行你的代码"),
                PURPLE,
                18,
                True,
                align=Qt.AlignCenter,
            )
            text(
                10,
                self.height() / 2 + 16,
                w - 20,
                t(
                    "Live step pauses before the first line. F5 records a replay.",
                    "「实时单步」停在首行前。F5 记录回放。",
                ),
                MUTED,
                14,
                align=Qt.AlignCenter,
            )
            p.end()
            return
        for x in range(12, w, 19):
            for y in range(event.rect().top() // 19 * 19, event.rect().bottom() + 1, 19):
                p.setPen(theme.surface("#dce3f1"))
                p.drawPoint(x, y)
        text(
            16,
            22,
            self.fw + 15,
            t("CALL STACK", "调用栈") + f"   {len(self.state['frames'])}",
            MUTED,
            13,
            True,
        )
        text(
            self.hx, 22, self.hw + 22, t("HEAP OBJECTS", "堆对象") + f"   {len(self.nodes)}", MUTED, 13, True
        )
        targets = {n["id"]: r for frame, n, r, i, old in self.cards if not frame}
        total = sum(n.get("size") or 0 for n in self.nodes.values())
        if self.nodes:
            text(
                self.hx,
                22,
                self.hw,
                f"{total:,} B" + ("+" if any(n.get("size") is None for n in self.nodes.values()) else ""),
                MUTED,
                13,
                True,
                True,
                Qt.AlignRight,
            )
        if not targets and not self.state["cleared"]:
            text(self.hx, 72, self.hw + 26, t("No expanded objects", "没有可展开的对象"), MUTED, 14)
            text(self.hx, 101, self.hw + 26, t("Scalars appear inline", "标量直接显示在行内"), MUTED, 13)
        arrows = []
        for frame, node, r, i, old in self.cards:
            x, y, width = r.x(), r.y(), r.width()
            active = frame and i == 0
            color = PURPLE if active else MUTED if frame else hue(node)
            chosen = not frame and self.selected == node["id"]
            orphan = node.get("unrooted", False)
            rect(r.translated(0, 2), "#e5eaf5")
            rect(
                r,
                "#fffbf2" if orphan else "#ffffff",
                color if active or chosen or orphan else LINE,
                dashed=orphan,
            )
            rect(
                QRectF(x + 1, y + 1, width - 2, 31),
                color if active or chosen else "#fff0d7" if orphan else "#edf1fa",
                radius=8,
            )
            ink = "white" if active or chosen else color
            if frame:
                name = node["name"]
                text(x + 10, y + 17, width - 65, name, ink, 14, True, True)
                text(
                    x + width - 51,
                    y + 17,
                    42,
                    "L" + str(node["line"]) if node["line"] else "—",
                    ink,
                    13,
                    True,
                    True,
                    Qt.AlignRight,
                )
            else:
                text(x + 10, y + 17, width - 113, f"#{node['id']}  " + node["title"], ink, 14, True, True)
                if node.get("size") is not None:
                    text(
                        x + width - 106,
                        y + 17,
                        69,
                        str(node["size"]) + " B",
                        ink,
                        12,
                        True,
                        True,
                        Qt.AlignRight,
                    )
                text(
                    x + width - 36,
                    y + 17,
                    27,
                    "!" if orphan else "GC" if node["tracked"] else "",
                    ink,
                    12,
                    True,
                    align=Qt.AlignRight,
                )
            if not node["rows"]:
                text(
                    x + 12,
                    y + 50,
                    width - 22,
                    t("No visible locals", "暂无可见变量")
                    if frame
                    else t("No visible fields", "暂无可见字段"),
                    MUTED,
                    13,
                )
            prior = {row[0]: row[1:] for row in old["rows"]} if old else {}
            for j, (k, v, target, weak) in enumerate(node["rows"]):
                yy = y + 49 + j * 25
                if self.before and prior.get(k) != [v, target, weak]:
                    rect(QRectF(x + 5, yy - 11, width - 10, 23), "#e9f9ef", radius=4)
                val = "#" + str(target) if target else v
                value_color = hue(self.nodes[target]) if target else BLUE
                gap = width - 68 if target else width * 0.47
                text(x + 11, yy, gap - 13, k, INK, 14, False, True)
                text(x + gap, yy, width - gap - 14, val, value_color, 14, True, True, Qt.AlignRight)
                if target:
                    arrows.append((x + width, yy, target, weak, frame, 0 if frame else node["id"]))
            if node.get("more"):
                text(x + width / 2 - 10, r.bottom() - 7, 25, "…", MUTED)
        if self.state["cleared"]:
            base = max((r.bottom() + 16 for r in targets.values()), default=43)
            previous = by_id(self.before["objects"]) if self.before else {}
            for token in self.state["cleared"]:
                ghost = QRectF(self.hx, base, self.hw, 52)
                rect(ghost, "#fff4f1", "#dc9f92", dashed=True)
                text(
                    self.hx + 12,
                    base + 15,
                    self.hw - 24,
                    f"#{token}  " + previous.get(token, {}).get("title", ""),
                    "#944438",
                    14,
                    True,
                    True,
                )
                text(
                    self.hx + 12,
                    base + 36,
                    self.hw - 24,
                    t("Weak reference cleared", "弱引用已失效"),
                    "#925544",
                    13,
                )
                base += 63
        for n, (x, y, target, weak, frame, owner) in enumerate(arrows):
            if target not in targets:
                continue
            dst = targets[target]
            bright = not self.selected or self.selected in (target, owner)
            color = QColor(hue(self.nodes[target]))
            if weak:
                color = QColor("#a07037")
            if not bright:
                color.setAlpha(34)
            path = QPainterPath(QPointF(x, y))
            end = dst.top() + 17
            if frame:
                stop = dst.left()
                middle = (stop - x) * 0.52
                path.cubicTo(x + middle, y, stop - middle, end, stop - 4, end)
                direction = 1
            else:
                stop = dst.right()
                lane = stop + min(w - stop - 10, 20 + ((owner * 3 + n) % 6) * 9)
                path.cubicTo(lane, y, lane, end, stop + 4, end)
                direction = -1
            p.setBrush(Qt.NoBrush)
            p.setPen(
                QPen(
                    color,
                    2.8 if self.selected and bright else 1.7,
                    Qt.DashLine if weak else Qt.SolidLine,
                    Qt.RoundCap,
                )
            )
            p.drawPath(path)
            p.setPen(Qt.NoPen)
            p.setBrush(color)
            p.drawEllipse(QPointF(x, y), 3.2, 3.2)
            p.drawPolygon(
                QPolygonF(
                    [
                        QPointF(stop, end),
                        QPointF(stop - direction * 8, end - 4),
                        QPointF(stop - direction * 8, end + 4),
                    ]
                )
            )
        p.end()


class HeapHistory(QWidget):
    """A step plot of shallow sizes for the displayed objects only."""

    def __init__(self, panel):
        super().__init__()
        self.panel = panel
        self.setFixedHeight(57)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(
            panel.t(
                "Sum of displayed shallow sizes. Click to jump. Referenced contents count only on their own card.",
                "已显示对象的浅层大小之和。点击跳转。引用目标只在自己的卡片计入。",
            )
        )

    def mousePressEvent(self, event):
        n = len(self.panel.stops)
        if n and event.x() >= 124:
            self.panel.jump(
                max(0, min(n - 1, round((event.x() - 124) * (n - 1) / max(1, self.width() - 144))))
            )

    def paintEvent(self, event):
        b = self.panel
        if not b.stops:
            return
        values = [sum(obj.get("size") or 0 for obj in b.states[idx]["objects"]) for idx in b.stops]
        peak = max(1, max(values))
        step = (self.width() - 144) / max(1, len(values) - 1)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(theme.ink(MUTED))
        p.setFont(font(12, 600))
        p.drawText(15, 21, b.t("Shown heap", "图中堆对象"))
        current = b.slider.value()
        p.setFont(font(15, 600, True))
        p.setPen(QColor(TEAL))
        p.drawText(15, 41, f"{values[current]:,} B")

        def y(i):
            return 45 - 31 * values[i] / peak

        area = QPainterPath(QPointF(124, 45))
        path = QPainterPath(QPointF(124, y(0)))
        for i in range(1, len(values)):
            path.lineTo(124 + step * i, y(i - 1))
            path.lineTo(124 + step * i, y(i))
        area.connectPath(path)
        area.lineTo(self.width() - 20, 45)
        area.closeSubpath()
        p.fillPath(area, theme.surface("#e4f6f1"))
        p.setPen(QPen(QColor("#b3cbd1"), 1))
        p.drawLine(124, 45, self.width() - 20, 45)
        p.setPen(QPen(QColor(TEAL), 2))
        p.drawPath(path)
        for i in b.slider.marks:
            x = 124 + step * i
            p.setPen(QPen(QColor(GOLD), 1.5, Qt.DashLine))
            p.drawLine(QPointF(x, 9), QPointF(x, 49))
        x = 124 + step * current
        p.setPen(QPen(QColor(PURPLE), 1.5))
        p.drawLine(QPointF(x, 8), QPointF(x, 49))
        p.setBrush(QColor(PURPLE))
        p.setPen(QPen(QColor("white"), 1.5))
        p.drawEllipse(QPointF(x, y(current)), 5, 5)
        p.end()


class Timeline(QSlider):
    def __init__(self):
        super().__init__(Qt.Horizontal)
        self.marks = []
        self.setMinimumHeight(28)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.maximum():
            p = QPainter(self)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(GOLD))
            for i in self.marks:
                p.drawEllipse(
                    QPointF(8 + i * (self.width() - 16) / self.maximum(), self.height() / 2 + 9), 2.6, 2.6
                )
            p.end()


class MemoryPanel(QFrame):
    def __init__(self, host):
        super().__init__()
        self.setObjectName("card")
        self.host = host
        t = self.t = host.t
        self.idx = 0
        self.states = []
        self.stops = []
        self.gcs = []
        main = layout(self, True)
        header = layout(gap=7, pad=(14, 10, 12, 9))
        main.addLayout(header)
        header.addWidget(mark("path", 19, PURPLE))
        self.mode = label("", 14, PURPLE, 600)
        header.addWidget(self.mode)
        self.here = label("", 13, INK, 600, True)
        self.here.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        header.addWidget(self.here, 1)
        self.gc_btn = btn(
            t("Next GC", "下次 GC"),
            kind="link",
            hint=t("Jump to the next observed collection", "跳到下次已记录的垃圾回收"),
        )
        self.gc_btn.clicked.connect(self.next_gc)
        header.addWidget(self.gc_btn)
        info = btn(sym="help", hint=t("Reading the diagram", "如何读图"))
        info.clicked.connect(self.help)
        header.addWidget(info)
        rule(main)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.canvas = ObjectGraph(t)
        self.canvas.picked.connect(self.explain)
        self.scroll.setWidget(self.canvas)
        main.addWidget(self.scroll, 1)
        rule(main)
        self.history = HeapHistory(self)
        main.addWidget(self.history)
        rule(main)
        data = layout(vertical=True, gap=4, pad=(15, 8, 14, 4))
        main.addLayout(data)
        self.changes = label("", 13, INK, 600)
        self.gc_text = label("", 13, MUTED)
        for line in (self.changes, self.gc_text):
            line.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            data.addWidget(line)
        nav = layout(gap=4, pad=(9, 3, 10, 9))
        main.addLayout(nav)
        self.nav = []
        for key, hint, fn in [
            ("reset", t("First snapshot", "首步"), lambda: self.jump(0)),
            ("left", "F9", lambda: host.step(-1)),
            ("run", "F6", host.play),
            ("right", "F10", lambda: host.step(1)),
        ]:
            b = btn(sym=key, hint=hint, c=PURPLE)
            b.clicked.connect(fn)
            nav.addWidget(b)
            self.nav.append(b)
        self.slider = Timeline()
        nav.addWidget(self.slider, 1)
        self.slider.sliderPressed.connect(host.pause)
        self.slider.valueChanged.connect(self.jump)
        self.count = label("", 12, PURPLE, 600, True)
        nav.addWidget(self.count)
        nav.addSpacing(3)
        self.grain = QComboBox()
        self.grain.addItems([t("Line", "按行"), t("Opcode", "按指令")])
        self.grain.setToolTip(t("Step size", "单步粒度"))
        self.grain.currentIndexChanged.connect(self.update_stops)
        self.speed = QComboBox()
        self.speed.addItems(["0.5×", "1×", "2×", "4×"])
        self.speed.setCurrentIndex(1)
        self.speed.currentIndexChanged.connect(lambda i: host.player.setInterval([1440, 720, 360, 180][i]))
        for menu in [self.grain, self.speed]:
            menu.setStyleSheet(
                theme.css(
                    "QComboBox{background:#f5f7fc;border:1px solid #dce2f0;padding:4px;border-radius:5px;font-size:13px;}"
                )
            )
            nav.addWidget(menu)

    def set_report(self, report, index=0):
        self.states = (report or {}).get("states", [])
        self.gcs = [i for i, s in enumerate(self.states) if s["gc"]]
        self.idx = max(0, min(len(self.states) - 1, index))
        self.update_stops()

    def update_stops(self):
        self.history.setVisible(bool(self.states))
        self.stops = (
            line_stops(self.states) if not self.grain.currentIndex() else list(range(len(self.states)))
        )
        self.gc_btn.setEnabled(bool(self.gcs))
        self.slider.blockSignals(True)
        self.slider.setRange(0, max(0, len(self.stops) - 1))
        self.slider.marks = [j for j, i in enumerate(self.stops) if self.states[i]["gc"]]
        self.slider.blockSignals(False)
        self.show_at(self.idx)

    def jump(self, position):
        if self.stops:
            self.host.pause()
            self.host.memory_seek(self.stops[position])

    def next_gc(self):
        self.host.pause()
        if self.gcs:
            self.host.memory_seek(next((i for i in self.gcs if i > self.idx), self.gcs[0]))

    def set_playing(self, on):
        self.nav[2].setIcon(QIcon(graphic("pause" if on else "run", 18, PURPLE)))

    def show_at(self, index):
        t = self.t
        h = self.host
        live = h.live
        self.mode.setText(
            t("Live", "实时")
            if live
            else t("Example", "原例")
            if h.recorded
            else t("Replay", "回放")
            if self.states
            else t("Memory", "内存")
        )
        for b in self.nav:
            b.setEnabled(bool(self.states))
        if not self.states:
            self.here.clear()
            self.canvas.set_state(None, None)
            self.count.clear()
            self.changes.setText(
                t(
                    "Run trusted code only. The worker has your account permissions.",
                    "请只运行可信代码。运行器使用当前账户的权限。",
                )
            )
            self.gc_text.setText(
                t("The diagram shows objects reached from visible frames.", "图中展示从可见帧发现的对象。")
            )
            return
        self.idx = index
        stop = max(0, sum(i <= index for i in self.stops) - 1)
        self.slider.blockSignals(True)
        self.slider.setValue(stop)
        self.slider.blockSignals(False)
        self.history.update()
        self.count.setText(f"{stop + 1}/{len(self.stops)}")
        state = self.states[index]
        previous = self.stops[stop - 1] if stop and index == self.stops[stop] else index - 1
        old = self.states[previous] if previous >= 0 else None
        self.canvas.set_state(state, old)
        line, offset, op, arg = h.result["events"][index][:4]
        loc = "L" + str(line) if line else "—"
        prefix = t("History", "历史") if live and index != len(self.states) - 1 else t("Before", "执行前")
        suffix = t(" · limited", " · 已限制") if state["limited"] or h.result.get("clipped") else ""
        self.here.setText(f"  {prefix}  {loc}   {op}" + suffix)
        self.here.setToolTip(f"{loc}   {offset}  {op}  {arg}" + suffix)
        self.nav[0].setEnabled(index > 0)
        self.nav[1].setEnabled(index > 0)
        self.nav[3].setEnabled(index < len(self.states) - 1 or live and not h.result.get("clipped"))
        self.change_text = describe(state, old, t)
        self.explain(self.canvas.selected)
        latest = next((k for k in reversed(self.gcs) if k <= index), None)
        if latest is not None:
            rows = self.states[latest]["gc"]
            total = sum(c for g, c, u in rows)
            failed = sum(u for g, c, u in rows)
            prefix = t("GC now", "本步 GC") if latest == index else t("Last GC", "上次 GC")
            msg = (
                prefix
                + f"  ·  Gen {rows[-1][0]}  ·  "
                + t(f"{total} collected across worker", f"进程共回收 {total} 个对象")
            )
            if failed:
                msg += t(f"  ·  {failed} uncollectable", f"  ·  {failed} 个无法回收")
            self.gc_text.setStyleSheet(theme.css("color:" + (GOLD if latest == index else MUTED)))
        else:
            msg = t(
                "GC tracked  ·  Dashed arrow = weak  ·  Amber = no visible root",
                "GC 表示受跟踪  ·  虚线箭头表示弱引用  ·  橙色表示无可见根",
            )
            self.gc_text.setStyleSheet(theme.css("color:" + MUTED))
        self.gc_text.setText(msg)
        self.gc_text.setToolTip(msg)

    def explain(self, n):
        t = self.t
        msg = self.change_text
        if n and n in self.canvas.nodes:
            node = self.canvas.nodes[n]
            paths = []
            for isframe, card, *_ in self.canvas.cards:
                for name, v, target, weak in card["rows"]:
                    if n == target:
                        owner = card["name"] if isframe else "#" + str(card["id"])
                        paths.append(owner + " · " + name + (" (weak)" if weak else ""))
            msg = f"#{n} {node['title']}  ←  " + (
                ", ".join(paths) or t("No visible incoming references", "无可见入边")
            )
        self.changes.setText(
            self.changes.fontMetrics().elidedText(msg, Qt.ElideRight, max(350, self.width() - 45))
        )
        self.changes.setToolTip(msg)

    def help(self):
        self.host.pause()
        t = self.t
        self.host.lab.info(
            t("Reading the memory diagram", "内存图解"),
            t(
                "Snapshots are taken before an instruction on the main thread. Live step pauses the worker. Previous steps replay without undoing side effects.",
                "快照采自主线程执行指令之前。实时单步会暂停运行器。后退只回看快照，不会撤销副作用。",
            ),
            t(
                """<h3>Frames and references</h3><p>The top frame is active. Names share an object when their arrows end at the same numbered card. Select a card to highlight its incoming and outgoing links. Green rows changed. Dashed arrows are weak references. Small values are shown inline.</p>
            <p>The chart adds the shallow sizes of displayed objects once each. It excludes objects stored elsewhere and inline values. A plus sign means a size was unavailable.</p>
            <h3>Lifetime</h3><p>GC marks objects tracked by the cycle collector. Amber means no strong path from a displayed variable. Hidden roots, temporaries or other threads may still own it. Losing a path alone does not prove collection. A cleared weak reference is reported separately.</p>
            <p>Orange ticks mark completed GC cycles. Counts come from CPython across the worker, including the inspector. Reference counting can release objects between cycles. Identity labels rely on observed addresses and, where possible, weak references. Addresses can be reused.</p>
            <h3>Scope</h3><p>Up to 10 user frames, 14 local names per frame, 28 expanded objects, 10 entries per object and 600 opcodes. Native internals, the evaluation stack and unrelated objects are outside this view. Tracing can affect lifetimes and scheduling.</p>""",
                """<h3>帧与引用</h3><p>顶端是当前帧。箭头指向相同编号的卡片表示共享对象。点击卡片可高亮相关引用。绿色行表示变化，虚线表示弱引用。标量直接显示在行内。</p>
            <p>图表对显示对象的浅层大小去重求和，不含其他位置的对象与行内值。加号表示部分大小不可用。</p>
            <h3>生命周期</h3><p>GC 表示循环收集器正在跟踪该对象。橙色表示图中没有从变量出发的强引用路径，临时变量、其他线程或未显示的根仍可能持有它。离开视图不代表已回收。弱引用失效会单独标明。</p>
            <p>橙色时间点表示 GC 完成。统计覆盖运行器整个进程，包含追踪工具。引用计数可以在两次 GC 之间释放对象。对象编号依据观察到的地址，并尽可能结合弱引用。地址可能被复用。</p>
            <h3>范围</h3><p>最多显示 10 个用户帧、每帧 14 个局部名称、28 个展开对象、每个对象 10 个字段、600 条指令。底层原生数据、操作数栈及无关对象不在图中。追踪可能影响生命周期和线程调度。</p>""",
            ),
        )
