"""Python algorithm studio with independently saved drafts and one replay timeline."""

import json
from pathlib import Path

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import (
    QWidget,
    QLineEdit,
    QScrollArea,
    QSlider,
    QComboBox,
    QSizePolicy,
    QFileDialog,
    QMessageBox,
)

from lab import theme
from lab.algorithms import EXAMPLES, BY_KEY
from lab.editor import Editor
from lab.paint import (
    layout,
    label,
    btn,
    mark,
    graphic,
    box,
    rule,
    Panels,
    INK,
    MUTED,
    PURPLE,
    GREEN,
    RED,
    WHITE,
)
from lab.visual_canvas import Canvas
from lab.visual_trace import choices, parse_input, pointers

RECORDINGS = json.loads(Path(__file__).with_name("algorithm_previews.json").read_text(encoding="utf-8"))
TITLES = {
    "array": ("Array", "数组"),
    "stack": ("Stack", "栈"),
    "map": ("Map", "哈希表"),
    "matrix": ("Matrix", "矩阵"),
    "tree": ("Call tree", "调用树"),
}


def flexible(widget):
    widget.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    return widget


def picker():
    combo = QComboBox()
    combo.setObjectName("visualPicker")
    combo.setCursor(Qt.PointingHandCursor)
    return combo


class VisualLab(QWidget):
    def __init__(self, lab):
        super().__init__()
        self.lab, self.t = lab, lab.t
        self.path = lab.profile / "visuals.json"
        self.report = None
        self.index = 0
        self.guard = True
        self.sample = EXAMPLES[0]
        self.player = QTimer(self, interval=570)
        self.player.timeout.connect(self.advance)
        self.timer = QTimer(self, interval=450, singleShot=True)
        self.timer.timeout.connect(self.save)
        try:
            state = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(state, dict):
                state = {}
        except (OSError, ValueError):
            state = {}
        saved = state.get("drafts")
        self.drafts = (
            {
                k: v
                for k, v in saved.items()
                if k in BY_KEY and isinstance(v, list) and len(v) == 3 and all(isinstance(s, str) for s in v)
            }
            if isinstance(saved, dict)
            else {}
        )
        content = layout(self)
        self.sidebar(content)
        main = layout(vertical=True, gap=13, pad=(18, 15, 18, 17))
        content.addLayout(main, 1)
        self.heading(main)
        self.panels = Panels(lab, "visual")
        main.addWidget(self.panels, 1)
        self.source_panel()
        self.visual_panel()
        self.controls(main)
        key = state.get("key")
        self.select(BY_KEY.get(key, EXAMPLES[0]) if isinstance(key, str) else EXAMPLES[0])

    def sidebar(self, content):
        t = self.t
        bar = box(content, "side", True, 8, (13, 20, 13, 15))
        self.side = bar.parentWidget()
        self.side.setFixedWidth(201)
        bar.addWidget(label(t("Algorithms", "算法实验室"), 19, INK, 700))
        bar.addSpacing(8)
        self.buttons = {}
        for i, sample in enumerate(EXAMPLES):
            if i in (0, 3, 5, 7):
                group = {
                    0: ("ARRAYS", "数组"),
                    3: ("COLLECTIONS", "集合"),
                    5: ("TABLES & CALLS", "动态规划与递归"),
                    7: ("PLAYGROUND", "自由编程"),
                }[i]
                bar.addWidget(label(t(*group), 11, MUTED, 600))
            button = btn(f"{i + 1:02}   " + t(*sample.title), kind="lesson")
            button.setCheckable(True)
            button.clicked.connect(lambda _, item=sample: self.select(item))
            self.buttons[sample.key] = button
            bar.addWidget(button)
        bar.addStretch()
        self.copy_playground = btn(t("From Playground", "导入自由编程代码"), kind="secondary")
        self.copy_playground.clicked.connect(self.from_playground)
        bar.addWidget(self.copy_playground)

    def heading(self, main):
        t = self.t
        row = layout(gap=10)
        main.addLayout(row)
        self.title = label("", 23, INK, 700)
        row.addWidget(self.title)
        row.addStretch()
        self.source = label("", 13, PURPLE, 600)
        row.addWidget(self.source)
        reset = btn(
            t(" Reset", " 重置"),
            "reset",
            "secondary",
            t("Restore this example and its input", "恢复示例及输入"),
        )
        reset.clicked.connect(self.reset)
        row.addWidget(reset)
        self.tip = label("", 14, MUTED)
        self.tip.setWordWrap(True)
        main.addWidget(self.tip)

    def source_panel(self):
        t = self.t
        col = box(self.panels, stretch=43)
        header = layout(gap=9, pad=(15, 13, 12, 12))
        col.addLayout(header)
        header.addWidget(mark("python", 22))
        header.addWidget(label("Python 3.10", 15, INK, 600))
        header.addStretch()
        self.line = label("", 12, MUTED, mono=True)
        header.addWidget(self.line)
        rule(col)
        self.edit = Editor(replay=True)
        self.edit.numbers.setCursor(Qt.PointingHandCursor)
        self.edit.numbers.setToolTip(t("Toggle a replay breakpoint · F8", "切换回放断点 · F8"))
        self.edit.textChanged.connect(self.edited)
        col.addSpacing(8)
        col.addWidget(self.edit, 1)
        col.addSpacing(6)
        rule(col)
        fields = layout(vertical=True, gap=7, pad=(15, 12, 15, 14))
        col.addLayout(fields)
        fields.addWidget(label(t("JSON input   ·   data", "JSON 输入   ·   data"), 13, INK, 600))
        self.input = QLineEdit()
        self.input.setObjectName("visualInput")
        self.input.setAccessibleName(t("JSON value for data", "变量 data 的 JSON 值"))
        self.input.setFont(self.edit.font())
        self.input.textChanged.connect(self.edited)
        self.input.returnPressed.connect(self.run)
        fields.addWidget(self.input)
        self.console = flexible(label("", 13, GREEN, 600, True))
        self.console.setMinimumHeight(22)
        fields.addWidget(self.console)

    def visual_panel(self):
        t = self.t
        col = box(self.panels, stretch=57)
        header = layout(gap=8, pad=(14, 9, 13, 9))
        col.addLayout(header)
        header.addWidget(mark("visual", 20, PURPLE))
        self.view = flexible(picker())
        self.view.setAccessibleName(t("Visualization and variable", "图示和变量"))
        self.view.currentIndexChanged.connect(self.view_changed)
        header.addWidget(self.view, 1)
        self.count = label("", 12, MUTED, 600)
        header.addWidget(self.count)
        rule(col)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.canvas = Canvas(t)
        self.scroll.setWidget(self.canvas)
        self.canvas.picked.connect(self.inspect)
        self.canvas.jump.connect(self.seek)
        col.addWidget(self.scroll, 1)
        rule(col)
        info = layout(vertical=True, gap=7, pad=(14, 10, 14, 13))
        col.addLayout(info)
        self.detail = flexible(label("", 13, PURPLE, 600))
        self.detail.setMinimumHeight(20)
        info.addWidget(self.detail)
        self.fields = theme.Browser()
        self.fields.setMaximumHeight(69)
        self.fields.setMinimumHeight(51)
        self.fields.document().setDocumentMargin(0)
        self.fields.setFont(self.edit.font())
        info.addWidget(self.fields)

    def controls(self, main):
        t = self.t
        bar = box(main, "card", False, 6, (12, 10, 12, 10))
        self.rewind = btn(sym="reset", hint=t("First step", "第一步"))
        self.prev = btn(sym="prev", hint=t("Previous · F9", "后退 · F9"))
        self.go = btn(sym="run", kind="primary", hint=t("Play or pause · F6", "播放或暂停 · F6"), c=WHITE)
        self.go.setFixedSize(40, 34)
        self.next = btn(sym="next", hint=t("Next · F10", "前进 · F10"))
        self.rewind.clicked.connect(lambda: self.seek(0))
        self.prev.clicked.connect(lambda: self.step(-1))
        self.go.clicked.connect(self.play)
        self.next.clicked.connect(lambda: self.step(1))
        for b in (self.rewind, self.prev, self.go, self.next):
            bar.addWidget(b)
        self.track = QSlider(Qt.Horizontal)
        self.track.valueChanged.connect(self.seek)
        self.track.setAccessibleName(t("Recorded steps", "录制步骤"))
        bar.addWidget(self.track, 1)
        self.position = label("", 13, MUTED, 600, True)
        bar.addWidget(self.position)
        self.speed = picker()
        self.speed.setAccessibleName(t("Playback speed", "回放速度"))
        self.speed.addItems(["0.5×", "1×", "2×", "4×"])
        self.speed.setCurrentIndex(1)
        self.speed.currentIndexChanged.connect(lambda i: self.player.setInterval([1140, 570, 285, 142][i]))
        bar.addWidget(self.speed)
        self.change = btn(t("Next change", "下一处变化"), kind="link")
        self.change.clicked.connect(self.next_change)
        bar.addWidget(self.change)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.side.setFixedWidth(186 if self.width() < 1200 else 210)
        self.edit.size_font(13 if self.width() < 1380 or self.height() < 750 else 15)
        self.fields.setFixedHeight(52 if self.height() < 750 else 69)

    def session(self):
        lines = [n for n in range(1, self.edit.blockCount() + 1) if self.edit.has_breakpoint(n)]
        return (
            self.report,
            self.index,
            self.view.currentData(),
            self.speed.currentIndex(),
            lines,
            self.canvas.selected,
        )

    def restore(self, state):
        report, index, option, speed, lines, pin = state
        self.speed.setCurrentIndex(speed)
        if report:
            self.show_report(report, index, option)
            self.canvas.selected = pin
            self.seek(index)
        for n in lines:
            self.edit.toggle_breakpoint(self.edit.document().findBlockByNumber(n - 1))

    def save(self):
        self.timer.stop()
        try:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(dict(key=self.sample.key, drafts=self.drafts)), encoding="utf-8")
            tmp.replace(self.path)
        except OSError:
            self.lab.setWindowTitle(self.t("Could not save visualization draft", "无法保存可视化草稿"))

    def select(self, sample):
        self.pause()
        if "visual" in self.lab.jobs:
            self.lab.cancel()
        self.guard = True
        self.sample = sample
        for k, b in self.buttons.items():
            b.setChecked(k == sample.key)
        self.title.setText(self.t(*sample.title))
        self.tip.setText(self.t(*sample.tip))
        code, data, self.stdin = self.drafts.get(sample.key, [sample.code, sample.data, ""])
        self.input.setText(data)
        self.edit.setPlainText(code)
        self.guard = False
        self.load_preview()
        self.timer.start()

    def load_preview(self):
        sample = self.sample
        digest, report, index = RECORDINGS[sample.key]
        if sample.key not in self.drafts and digest == sample.digest:
            self.show_report(report, index)
        else:
            self.show_report(None)

    def edited(self):
        if self.guard:
            return
        if "visual" in self.lab.jobs:
            self.lab.cancel()
        self.pause()
        values = [self.edit.toPlainText(), self.input.text(), self.stdin]
        if values == [self.sample.code, self.sample.data, ""]:
            self.drafts.pop(self.sample.key, None)
        else:
            self.drafts[self.sample.key] = values
        self.timer.start()
        self.load_preview()

    def reset(self):
        self.stdin = ""
        self.guard = True
        self.edit.selectAll()
        self.edit.insertPlainText(self.sample.code)
        self.input.setText(self.sample.data)
        self.guard = False
        self.edited()

    def from_playground(self):
        from lab.window import DEFAULT_PY

        if self.lab.tab == 2 and not self.lab.trace_source:
            self.import_program(self.lab.edits["python"].toPlainText(), self.lab.stdin)
        else:
            _, code, stdin = self.lab.drafts.get("sandbox", ["", DEFAULT_PY, ""])
            self.import_program(code, stdin)

    def import_program(self, code, stdin, data="null"):
        if "scratch" in self.drafts and self.drafts["scratch"] != [code, data, stdin]:
            if (
                QMessageBox.question(
                    self,
                    self.t("My code", "我的代码"),
                    self.t(
                        "Replace your visualization draft with a copy from the editor?",
                        "用编辑器中的代码副本替换当前可视化草稿吗？",
                    ),
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                != QMessageBox.Yes
            ):
                return
        self.drafts["scratch"] = [code, data, stdin]
        self.lab.open_visual()
        self.select(BY_KEY["scratch"])

    def export(self):
        try:
            data = parse_input(self.input.text())
        except (ValueError, RecursionError):
            self.message(self.t("Check the JSON input before exporting.", "请先检查 JSON 输入。"), RED)
            return
        path, _ = QFileDialog.getSaveFileName(self, self.t("Export", "导出"), self.sample.key + ".py")
        if path:
            try:
                Path(path).write_text(
                    "data = " + repr(data) + "\n\n" + self.edit.toPlainText(), encoding="utf-8"
                )
            except OSError as err:
                QMessageBox.warning(self, "Java2Python Lab", str(err))

    def message(self, text, color=MUTED):
        self.console.setStyleSheet(theme.css(f"color:{color};background:transparent"))
        self.console.setText(text.replace("\n", "  ↵  "))
        self.console.setToolTip(text)

    def run(self):
        if "visual" in self.lab.jobs:
            self.lab.cancel()
            return
        self.pause()
        code, text = self.edit.toPlainText(), self.input.text()
        try:
            parse_input(text)
        except (ValueError, RecursionError):
            self.message(
                self.t("Invalid JSON · maximum 16,000 characters", "JSON 格式错误或超出 16,000 字符"), RED
            )
            self.input.setFocus()
            return
        self.save()
        self.show_report(None)
        self.source.setText(self.t("Recording…", "录制中…"))
        self.message(self.t("Running…", "运行中…"))
        self.lab.start_jobs(["visual"], dict(visual=text, code=code, stdin=self.stdin))

    def finished(self, result):
        self.show_report(result)
        if result is None:
            self.message(self.t("Stopped", "已停止"))

    def show_report(self, report, index=None, option=None):
        t = self.t
        self.pause()
        self.report = report
        self.canvas.selected = None
        events = report.get("events", []) if report else []
        self.track.blockSignals(True)
        self.track.setRange(0, max(0, len(events) - 1))
        self.track.blockSignals(False)
        self.view.blockSignals(True)
        self.view.clear()
        options = choices(events) if events else []
        for kind, name in options:
            title = t(*TITLES[kind]) + ("   ·   " + name if name else "")
            self.view.addItem(title, (kind, name))
        preferred = option or (self.sample.view, self.sample.variable)
        if not option and self.sample.key == "scratch" and self.sample.key in self.drafts and options:
            preferred = next(
                (v for v in options if v[0] in ("matrix", "map") and v[1] != "data"),
                ("stack", "stack") if ("stack", "stack") in options else options[0],
            )
        if preferred in options:
            self.view.setCurrentIndex(options.index(preferred))
        self.view.blockSignals(False)
        for w in (self.track, self.go, self.change, self.view):
            w.setEnabled(bool(events))
        if not report:
            self.source.setText(t("Edited · F5 to run", "已编辑 · F5 运行"))
            self.message(
                t(
                    "Run trusted code only. The worker has your permissions.",
                    "仅运行可信代码。程序拥有当前账户权限。",
                )
            )
        else:
            preview = report is RECORDINGS[self.sample.key][1]
            title = t("Example recording", "示例录制") if preview else t("Recorded", "已录制")
            if report.get("trace_clipped"):
                title = t("Trace limit reached", "已达到追踪上限")
            if report.get("error"):
                title = t("Run error", "执行错误")
            self.source.setText(title)
            if index is None and events:
                name = self.view.currentData()[1]
                index = next((i for i, e in enumerate(events) if name in e["values"]), 0)
        self.seek(index or 0)
        if report and report.get("error"):
            self.message(report["error"], RED)
            self.edit.point(report.get("line", 0), True)

    def view_changed(self):
        self.canvas.selected = None
        self.scroll.horizontalScrollBar().setValue(0)
        self.scroll.verticalScrollBar().setValue(0)
        self.seek(self.index)

    def inspect(self, value=""):
        t = self.t
        if not self.report or not self.report.get("events"):
            self.detail.clear()
            return
        if self.canvas.selected is not None:
            value = self.canvas.entries.get(
                self.canvas.selected, t("Outside the current view", "不在当前视图内")
            )
        if not value:
            if self.canvas.kind == "tree":
                value = t("Select a node to revisit its call.", "点击节点跳转到该调用。")
            else:
                value = t(
                    "Click a cell to pin its value. Green marks changes.",
                    "点击单元格置顶数值。绿色表示变化。",
                )
        self.detail.setText(value)
        self.detail.setToolTip(value)

    def seek(self, index, auto=False):
        from html import escape

        if not auto:
            self.pause()
        events = self.report.get("events", []) if self.report else []
        self.index = index = max(0, min(index, len(events) - 1))
        self.track.blockSignals(True)
        self.track.setValue(index)
        self.track.blockSignals(False)
        self.prev.setEnabled(index > 0)
        self.rewind.setEnabled(index > 0)
        self.next.setEnabled(index < len(events) - 1)
        self.position.setText(f"{index + 1 if events else 0} / {len(events)}")
        option = self.view.currentData() or ("", "")
        self.canvas.display(self.report, index, option)
        self.canvas.follow(self.scroll)
        self.inspect()
        if not events:
            self.line.clear()
            self.edit.point(0)
            self.count.clear()
            self.fields.clear()
            return
        t = self.t
        event = events[index]
        self.edit.point(event["line"])
        self.line.setText(
            (t("Return", "返回") if event["after"] else t("Before", "执行前")) + f"  L{event['line']}"
        )
        if self.canvas.kind == "tree":
            count = len(self.canvas.calls)
            text = t(f"{count} calls", f"{count} 次调用")
        elif self.canvas.kind == "matrix":
            count = self.canvas.total
            text = t(f"{count} rows", f"{count} 行")
        else:
            count = self.canvas.total
            text = t(f"{count} items", f"{count} 个元素")
        self.count.setText(text + (t(" · partial", " · 部分") if event["partial"] else ""))
        fields = event["fields"]
        old = events[index - 1]["fields"] if index else {}
        parts = []
        for k, v in fields.items():
            color = PURPLE if k not in old or old[k] != v else INK
            parts.append(
                f'<span style="color:{MUTED}">{escape(k)}</span> '
                f'<b style="color:{color}">{escape(repr(v))}</b>'
            )
        self.fields.setHtml(" &nbsp; · &nbsp; ".join(parts) or t("No scalar variables yet", "暂无标量变量"))
        output = self.report.get("output", "").rstrip()
        if self.report.get("error"):
            self.message(self.report["error"], RED)
        else:
            self.message(t("Final output", "最终输出") + "   " + (output or "∅"), GREEN)

    def pause(self):
        self.player.stop()
        self.go.setIcon(QIcon(graphic("run", 18, WHITE)))

    def play(self):
        if self.player.isActive():
            self.pause()
        elif self.report and self.report.get("events"):
            if self.index == self.track.maximum():
                self.seek(0)
            self.player.start()
            self.go.setIcon(QIcon(graphic("pause", 18, WHITE)))

    def advance(self):
        if self.index >= self.track.maximum():
            self.pause()
            return
        self.seek(self.index + 1, True)
        if self.index == self.track.maximum() or self.edit.has_breakpoint(self.edit.marker):
            self.pause()

    def step(self, delta):
        self.seek(self.index + delta)

    def next_change(self):
        if not self.report or not self.report.get("events"):
            return
        events = self.report["events"]
        kind, name = self.view.currentData()

        def state(event):
            if kind == "tree":
                return event["node"], event["after"]
            return event["values"].get(name), pointers(event["fields"]) if kind in (
                "array",
                "matrix",
            ) else None

        current = state(events[self.index])
        for i in range(self.index + 1, len(events)):
            if state(events[i]) != current:
                self.seek(i)
                return
        self.seek(0)
