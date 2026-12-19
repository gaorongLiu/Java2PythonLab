"""Interactive diagrams paired with a live, editable CPython inspector."""

import hashlib
import json
import platform
import sys
import tempfile
from html import escape
from pathlib import Path

from PyQt5.QtCore import Qt, QProcess, QTimer, QUrl
from PyQt5.QtGui import QDesktopServices, QIcon, QBrush
from PyQt5.QtWidgets import (
    QWidget,
    QFileDialog,
    QMessageBox,
    QPlainTextEdit,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QSlider,
    QProgressBar,
    QTreeWidget,
    QTreeWidgetItem,
    QHeaderView,
)
from lab import theme
from lab.paint import (
    Panels,
    font,
    btn,
    graphic,
    layout,
    box,
    rule,
    label,
    mark,
    INK,
    MUTED,
    PURPLE,
    GREEN,
    RED,
)
from lab.editor import Editor
from lab.diagrams import Diagram
from lab.memory_view import MemoryPanel
from lab.heaptrace import DEMO
from lab.inside_lessons import CHAPTERS, GROUPS

VERSION, PREVIEWS, PAIRS = json.loads(
    Path(__file__).with_name("inside_previews.json").read_text(encoding="utf-8")
)
VIEWS = ("tokens", "tree", "scope", "dis", "events", "output")
STYLE = """
QPushButton#stage {background:#f3f5fc;border:0;color:#5d6882;font-size:13px;padding:8px 2px;border-radius:7px;}
QPushButton#stage:hover {background:#ede9ff;color:#5237bd;}
QPushButton#stage:checked {background:#6245d8;color:white;}
QPushButton#view {font-size:13px;padding:6px 3px;border:0;border-radius:6px;color:#65728c;}
QPushButton#view:hover {background:#f5f6ff;}
QPushButton#view:checked {background:#ece8ff;color:#573ac7;}
QPushButton#topic {text-align:left;font-size:13px;padding:6px 7px;font-weight:500;border:0;}
QPushButton#topic:checked {background:#efebff;color:#5f41ce;font-weight:600;}
QPushButton#doc {font-size:12px;color:#536583;padding:6px 5px;}
QPlainTextEdit#readout {border:0;color:#273951;background:white;selection-background-color:#ddd8ff;}
QTreeWidget {border:0;outline:0;background:white;selection-background-color:#edeaff;selection-color:#4525b5;}
QTreeWidget::item {padding:3px 0px;}
QTreeWidget::item:hover {background:#f4f2ff;}
"""


def fluid(w):
    w.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    return w


class Internals(QWidget):
    def __init__(self, lab):
        super().__init__()
        self.lab = lab
        self.t = lab.t
        self.tr_pair = lab.text
        self.setStyleSheet(theme.css(STYLE))
        self.file = lab.profile / "internals.json"
        self.index = 0
        self.stage = 0
        self.job = None
        self.custom = False
        self.memory = False
        self.live = False
        self.waiting = False
        self.poll = QTimer(self, interval=24)
        self.poll.timeout.connect(self.receive)
        self.guard = False
        self.result = None
        self.view = "tokens"
        self.recorded = False
        self.timer = QTimer(self, interval=450, singleShot=True)
        self.timer.timeout.connect(self.save)
        self.player = QTimer(self, interval=720)
        self.player.timeout.connect(self.advance)
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                data = {}
        except (ValueError, OSError):
            data = {}
        keys = [c.key for c in CHAPTERS] + ["demo"]
        self.mastered = (
            {k for k in keys if k in data["mastered"]} if isinstance(data.get("mastered"), list) else set()
        )
        self.drafts = (
            {k: v for k, v in data["drafts"].items() if k in keys and isinstance(v, str)}
            if isinstance(data.get("drafts"), dict)
            else {}
        )
        if data.get("topic") in keys[:-1]:
            self.index = keys.index(data["topic"])
        if type(data.get("stage")) is int and 0 <= data["stage"] < 4:
            self.stage = data["stage"]
        outer = layout(self)
        self.sidebar(outer)
        main = layout(vertical=True, gap=14, pad=(20, 18, 20, 17))
        self.main = main
        outer.addLayout(main, 1)
        self.heading(main)
        self.memory_header(main)
        columns = Panels(lab, "internals")
        self.columns = columns
        main.addWidget(columns, 1)
        self.left = QStackedWidget()
        columns.addWidget(self.left, 11)
        example = QWidget()
        self.left.addWidget(example)
        self.worked_example(layout(example))
        self.board = MemoryPanel(self)
        self.left.addWidget(self.board)
        self.experiment(columns)
        self.select(self.index, self.stage)
        self.fit()

    @property
    def chapter(self):
        return CHAPTERS[self.index]

    def sidebar(self, outer):
        t = self.t
        panel = box(outer, "side", True, 9, (13, 19, 13, 13))
        self.side = panel.parentWidget()
        row = layout(gap=6, pad=(4, 0, 4, 0))
        panel.addLayout(row)
        row.addWidget(label(t("Python internals", "Python 底层原理"), 17, INK, 700))
        row.addStretch()
        self.score = label("", 13, PURPLE, 600)
        row.addWidget(self.score)
        self.progress = QProgressBar()
        self.progress.setFixedHeight(5)
        self.progress.setRange(0, len(CHAPTERS))
        self.progress.setTextVisible(False)
        panel.addWidget(self.progress)
        self.lab_btn = btn(t(" Memory lab", " 内存实验室"), "trace", "secondary", c=PURPLE)
        self.lab_btn.clicked.connect(lambda: self.open_memory())
        panel.addWidget(self.lab_btn)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        panel.addWidget(self.scroll, 1)
        inside = QWidget()
        inside.setObjectName("topicList")
        inside.setStyleSheet(theme.css("QWidget#topicList{background:white}"))
        self.scroll.setWidget(inside)
        col = layout(inside, True, 3)
        self.topics = []
        for i, c in enumerate(CHAPTERS):
            if not i % 3:
                col.addSpacing(11)
                group = label(" " + self.tr_pair(GROUPS[i // 3]).upper(), 12, MUTED, 600)
                col.addWidget(group)
                col.addSpacing(3)
            b = btn(kind="topic", hint=self.tr_pair(c.title))
            b.setCheckable(True)
            b.clicked.connect(lambda _, k=i: self.select(k))
            col.addWidget(b)
            self.topics.append(b)
        col.addStretch()
        self.runtime = label(
            "  " + platform.python_implementation() + "  " + platform.python_version(), 13, MUTED, 600, True
        )
        panel.addWidget(self.runtime)

    def heading(self, main):
        t = self.t
        self.lesson_header = QWidget()
        main.addWidget(self.lesson_header)
        top = layout(self.lesson_header, gap=6)
        col = layout(vertical=True, gap=3)
        top.addLayout(col, 1)
        self.title = fluid(label("", 25, INK, 700))
        self.subtitle = fluid(label("", 14, MUTED))
        col.addWidget(self.title)
        col.addWidget(self.subtitle)
        self.vm_btn = btn(t(" Compare VMs", " 虚拟机对照"), "diff", "secondary", c=PURPLE)
        self.vm_btn.clicked.connect(self.compare)
        top.addWidget(self.vm_btn)
        self.quiz_btn = btn(t(" Quick check", " 随堂测验"), "target", "secondary", c=PURPLE)
        self.quiz_btn.clicked.connect(self.quiz)
        top.addWidget(self.quiz_btn)
        top.addSpacing(5)
        self.prev = btn(sym="left", hint=t("Previous lesson", "上一课"))
        self.next = btn(sym="right", hint=t("Next lesson", "下一课"))
        self.prev.clicked.connect(lambda: self.select(self.index - 1))
        self.next.clicked.connect(lambda: self.select(self.index + 1))
        top.addWidget(self.prev)
        top.addWidget(self.next)

    def memory_header(self, main):
        t = self.t
        self.mem_header = QWidget()
        main.addWidget(self.mem_header)
        bar = layout(self.mem_header, gap=9)
        back = btn(t(" Lessons", " 返回课程"), "left", "secondary")
        back.clicked.connect(self.leave_memory)
        bar.addWidget(back)
        self.mem_title = fluid(label(t("Memory lab", "内存实验室"), 20, INK, 700))
        bar.addWidget(self.mem_title, 1)
        self.load_btn = btn(t("Open .py", "打开 .py"), kind="secondary")
        self.load_btn.clicked.connect(self.open_source)
        bar.addWidget(self.load_btn)
        self.live_btn = btn(
            t(" Live step", " 实时单步"),
            "trace",
            "secondary",
            c=PURPLE,
            hint=t("Execute trusted code one line at a time", "逐步执行可信代码"),
        )
        self.live_btn.clicked.connect(self.start_live)
        bar.addWidget(self.live_btn)
        self.mem_header.hide()

    def worked_example(self, columns):
        t = self.t
        left = box(columns, stretch=11)
        bar = layout(gap=6, pad=(15, 10, 11, 5))
        left.addLayout(bar)
        bar.addWidget(mark("path", 17, PURPLE))
        bar.addWidget(label(t("Worked example", "原例图解"), 15, INK, 600))
        bar.addStretch()
        self.part = label("", 13, MUTED, 600)
        bar.addWidget(self.part)
        self.back = btn(sym="left", hint=t("Previous stage", "上一步"))
        self.ahead = btn(sym="right", hint=t("Next stage", "下一步"))
        self.back.clicked.connect(lambda: self.change_stage(self.stage - 1))
        self.ahead.clicked.connect(lambda: self.change_stage(self.stage + 1))
        bar.addWidget(self.back)
        bar.addWidget(self.ahead)
        stages = layout(gap=5, pad=(13, 1, 13, 13))
        left.addLayout(stages)
        self.steps = []
        for i in range(4):
            b = btn(kind="stage")
            b.setCheckable(True)
            b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            b.clicked.connect(lambda _, k=i: self.change_stage(k))
            stages.addWidget(b, 1)
            self.steps.append(b)
        self.diagram = Diagram(self.lab)
        left.addWidget(self.diagram, 9)
        self.notes = theme.Browser()
        self.notes.setFont(font(15))
        self.notes.document().setDocumentMargin(17)
        left.addWidget(self.notes, 14)
        rule(left)
        links = layout(gap=5, pad=(13, 5, 12, 5))
        left.addLayout(links)
        self.docs = []
        for i, title in enumerate(
            [
                t("Python docs", "Python 文档"),
                t("Java spec", "Java 规范"),
                t("CPython source", "CPython 源码"),
            ]
        ):
            b = btn(title + " ↗", kind="doc")
            b.clicked.connect(lambda _, k=i: QDesktopServices.openUrl(QUrl(self.chapter.links[k])))
            links.addWidget(b)
            self.docs.append(b)
        links.addStretch()

    def experiment(self, columns):
        t = self.t
        column = layout(vertical=True, gap=12)
        self.right_column = column
        columns.addLayout(column, 10)
        code = box(column, stretch=9)
        bar = layout(gap=5, pad=(15, 9, 11, 8))
        code.addLayout(bar)
        bar.addWidget(mark("python", 20))
        bar.addWidget(label(t("Experiment", "实验代码"), 15, INK, 600))
        bar.addStretch()
        self.inspect_btn = btn(
            t("Memory", "内存图"),
            kind="link",
            hint=t("Inspect this code in the memory lab", "在内存实验室查看当前代码"),
        )
        self.inspect_btn.clicked.connect(lambda: self.show_memory(True))
        bar.addWidget(self.inspect_btn)
        self.compile = btn(
            t("Compile", "仅编译"), kind="link", hint=t("Inspect without executing", "只分析代码，不执行")
        )
        self.compile.clicked.connect(lambda: self.run(False))
        bar.addWidget(self.compile)
        for icon, tip, fn in [
            ("reset", t("Restore example · Ctrl+Z to undo", "恢复原例 · Ctrl+Z 撤销"), self.reset),
            ("copy", t("Copy code", "复制代码"), self.copy),
        ]:
            b = btn(sym=icon, hint=tip)
            b.clicked.connect(fn)
            bar.addWidget(b)
        rule(code)
        code.addSpacing(7)
        self.edit = Editor(False)
        self.edit.textChanged.connect(self.edited)
        code.addWidget(self.edit, 1)
        code.addSpacing(7)
        inspect = box(column, stretch=11)
        nav = layout(gap=2, pad=(9, 10, 9, 9))
        inspect.addLayout(nav)
        self.tabs = {}
        for key, en, cn in [
            ("tokens", "Tokens", "词元"),
            ("tree", "AST", "语法树"),
            ("scope", "Scope", "作用域"),
            ("dis", "Bytecode", "字节码"),
            ("events", "Trace", "追踪"),
            ("output", "Output", "输出"),
        ]:
            b = btn(t(en, cn), kind="view")
            b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            b.setCheckable(True)
            b.clicked.connect(lambda _, k=key: self.display(k))
            self.tabs[key] = b
            nav.addWidget(b, len(t(en, cn)) + 3)
        rule(inspect)
        info = layout(pad=(14, 7, 14, 5))
        inspect.addLayout(info)
        self.status = fluid(label("", 12, MUTED, 600))
        info.addWidget(self.status)
        self.details = QStackedWidget()
        inspect.addWidget(self.details, 1)
        self.readout = QPlainTextEdit()
        self.readout.setReadOnly(True)
        self.readout.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.readout.setObjectName("readout")
        self.readout.document().setDocumentMargin(10)
        self.details.addWidget(self.readout)
        self.trace = theme.Browser()
        self.trace.setFont(font(14))
        self.trace.document().setDocumentMargin(13)
        self.details.addWidget(self.trace)
        self.tree = QTreeWidget()
        self.tree.setColumnCount(2)
        self.tree.setHeaderHidden(True)
        self.tree.header().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tree.setIndentation(16)
        self.tree.setUniformRowHeights(True)
        self.tree.setFont(font(13, 400, True))
        self.tree.currentItemChanged.connect(
            lambda item, _: self.edit.point(item.data(0, Qt.UserRole) if item else 0)
        )
        self.details.addWidget(self.tree)
        self.controls = QWidget()
        inspect.addWidget(self.controls)
        row = layout(self.controls, gap=4, pad=(12, 2, 12, 3))
        self.go = btn(sym="run", hint=t("Play or pause · F6", "播放或暂停 · F6"), c=PURPLE)
        self.go.clicked.connect(self.play)
        row.addWidget(self.go)
        for d, icon, key in [(-1, "left", "F9"), (1, "right", "F10")]:
            b = btn(sym=icon, hint=key)
            b.clicked.connect(lambda _, delta=d: self.step(delta))
            row.addWidget(b)
        self.track = QSlider(Qt.Horizontal)
        self.track.valueChanged.connect(self.seek)
        self.track.sliderPressed.connect(self.pause)
        row.addWidget(self.track, 1)
        self.position = label("", 13, PURPLE, 600, True)
        row.addWidget(self.position)
        inspect.addSpacing(8)

    def fit(self):
        small = self.lab.width() < 1300
        short = self.lab.height() < 805
        self.side.setFixedWidth(225 if small else 259)
        self.title.setFont(font(21 if small else 25, 700))
        self.subtitle.setFont(font(13 if small else 14))
        self.subtitle.setWordWrap(True)
        for b in self.steps:
            b.setStyleSheet(theme.css("font-size:12px" if small else ""))
        self.edit.size_font(13 if small or short else 15)
        self.readout.setFont(font(13 if small else 14, 400, True))
        self.notes.setFont(font(14 if short else 15))
        self.main.setContentsMargins(*((12, 10, 12, 11) if small or short else (20, 18, 20, 17)))
        self.main.setSpacing(10 if short else 14)
        for b in self.topics:
            b.setFixedHeight(33 if short else 39)
        self.update_topics()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.memory and self.edit.marker:
            self.edit.point(self.edit.marker, self.edit.error)

    def update_topics(self):
        self.score.setText(f"{len(self.mastered)} / {len(CHAPTERS)}")
        self.progress.setValue(len(self.mastered))
        compact_titles = [
            "Source to bytecode",
            "Closure cells",
            "Imports and .pyc",
            "Bytecode loop",
            "Call frames",
            "Exceptions",
            "Class creation",
            "New instances",
            "Attribute lookup",
            "References and GC",
            "Generators",
            "Threads and GIL",
        ]
        for i, (c, b) in enumerate(zip(CHAPTERS, self.topics)):
            b.setChecked(i == self.index)
            tag = "✓ " if c.key in self.mastered else f"{i + 1:02}"
            title = (
                compact_titles[i] if self.side.width() < 240 and not self.lab.cn else self.tr_pair(c.title)
            )
            b.setText(tag + "   " + b.fontMetrics().elidedText(title, Qt.ElideRight, self.side.width() - 80))
        self.quiz_btn.setIcon(
            QIcon(graphic("check" if self.chapter.key in self.mastered else "target", 18, PURPLE))
        )

    def select(self, index, stage=0):
        if not 0 <= index < len(CHAPTERS):
            return
        self.cancel()
        self.index = index
        c = self.chapter
        self.title.setText(self.tr_pair(c.title))
        self.subtitle.setText(self.tr_pair(c.subtitle))
        self.subtitle.setToolTip(self.subtitle.text())
        self.prev.setEnabled(index > 0)
        self.next.setEnabled(index < len(CHAPTERS) - 1)
        for b, url in zip(self.docs, c.links):
            b.setToolTip(url)
        self.guard = True
        self.edit.setPlainText(self.drafts.get(c.key, c.code))
        self.guard = False
        self.update_topics()
        self.preview()
        self.change_stage(stage)
        self.scroll.ensureWidgetVisible(self.topics[index], 0, 20)

    def change_stage(self, i):
        if not 0 <= i < 4:
            return
        self.stage = i
        self.part.setText(f"{i + 1} / 4")
        self.back.setEnabled(i > 0)
        self.ahead.setEnabled(i < 3)
        c = self.chapter
        for k, (b, (name, _)) in enumerate(zip(self.steps, c.stages)):
            b.setChecked(i == k)
            b.setText(self.tr_pair(name))
        self.diagram.display(c, i)
        self.notes.setHtml(
            "<style>p{line-height:130%;margin:0 0 10px 0;} h3{font-size:15px;margin-top:9px;margin-bottom:3px;}</style>"
            + "<p>"
            + escape(self.tr_pair(c.stages[i][1]))
            + "</p>"
            + '<h3 style="color:#6245d8">'
            + self.t("Java comparison", "对照 Java")
            + "</h3><p>"
            + escape(self.tr_pair(c.java))
            + "</p>"
            + '<h3 style="color:#087f62">'
            + self.t("Try it", "动手验证")
            + "</h3><p>"
            + escape(self.tr_pair(c.experiment))
            + "</p>"
        )
        if self.recorded and c.key == "compiler":
            self.display(["tokens", "tree", "scope", "dis"][i])
        elif self.recorded and c.key == "stack":
            self.display("events")
            indices = [j for j, e in enumerate(self.result["events"]) if e[4][-1] == "add"]
            if i < len(indices):
                self.track.setValue(indices[i])
        self.timer.start()

    def preview(self):
        self.result = None
        self.recorded = False
        if self.draft_key not in self.drafts and VERSION == platform.python_version():
            digest, report = PREVIEWS[self.draft_key]
            if digest == hashlib.sha256(self.original.encode()).hexdigest():
                self.recorded = True
                self.result = report
        self.init_trace()
        if self.memory:
            self.board.set_report(self.result)
        self.display("output")

    def reset(self):
        self.edit.selectAll()
        self.edit.insertPlainText(self.original)
        self.edit.moveCursor(self.edit.textCursor().Start)
        self.edit.setFocus()

    def copy(self):
        from PyQt5.QtWidgets import QApplication

        QApplication.clipboard().setText(self.edit.toPlainText())

    def edited(self):
        if self.guard:
            return
        self.cancel()
        text = self.edit.toPlainText()
        if text == self.original:
            self.drafts.pop(self.draft_key, None)
        else:
            self.drafts[self.draft_key] = text
        self.timer.start()
        if self.result or self.draft_key not in self.drafts:
            self.preview()

    def save(self):
        self.timer.stop()
        state = dict(
            topic=self.chapter.key, stage=self.stage, drafts=self.drafts, mastered=sorted(self.mastered)
        )
        try:
            temp = self.file.with_suffix(".tmp")
            temp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
            temp.replace(self.file)
        except OSError:
            self.lab.setWindowTitle(
                self.t("Java2Python Lab · Could not save draft", "Java2Python Lab · 保存草稿失败")
            )

    def export(self):
        path, _ = QFileDialog.getSaveFileName(self, self.t("Export", "导出"), self.draft_key + ".py")
        if path:
            try:
                Path(path).write_text(self.edit.toPlainText(), encoding="utf-8")
            except OSError as exc:
                QMessageBox.warning(self, "Java2Python Lab", str(exc))

    def display(self, key):
        self.pause()
        self.view = key
        t = self.t
        r = self.result
        for k, b in self.tabs.items():
            b.setChecked(k == key)
        tracing = bool(key == "events" and r and r.get("events"))
        self.details.setCurrentIndex(int(tracing))
        self.controls.setVisible(tracing and not self.memory)
        self.edit.point(0)
        if self.job and not (self.live and r):
            self.status.setText(t("Inspecting…", "正在分析…"))
            self.readout.clear()
            return
        if not r:
            self.status.setText(t("Changed · results cleared", "代码有修改 · 结果已清空"))
            self.readout.setPlainText(
                t(
                    "Compile to inspect without running.\nPress F5 to execute and trace.",
                    "点击「仅编译」分析代码。\n按 F5 执行并追踪。",
                )
            )
            return
        if self.memory and self.board.states:
            self.edit.point(r["events"][self.board.idx][0])
        state = (
            t("Live", "实时")
            if self.live
            else t("Example recording", "原例记录")
            if self.recorded
            else t("Run", "本次运行")
            if r.get("executed")
            else t("Compile only", "仅编译")
        )
        help_text = {
            "tokens": t("line · column    type    text", "行 · 列    类型    文本"),
            "tree": t("Abstract syntax tree", "抽象语法树"),
            "scope": t("Symbol tables by block", "各代码块的符号表"),
            "dis": t("Line   offset   opcode   argument", "行号   偏移量   操作码   参数"),
            "events": t("Before opcode · main thread", "执行指令前 · 主线程"),
            "output": t("Standard output and errors", "标准输出与错误"),
        }
        self.status.setText(
            state
            + "   ·   "
            + help_text[key]
            + (t(" (limit)", "（已截断）") if key == "events" and r.get("clipped") else "")
        )
        if key == "tree" and r.get("tree"):
            self.status.setText(
                state + "  ·  " + t("Select a node to locate its source line", "选择节点定位到源码行")
            )
            self.details.setCurrentWidget(self.tree)
            self.tree.clear()
            nodes = []
            self.tree.setUpdatesEnabled(False)
            for parent, line, field, kind, detail in r["tree"]:
                text = (field + " · " if field else "") + kind
                item = QTreeWidgetItem(self.tree if parent < 0 else nodes[parent], [text, detail])
                item.setForeground(
                    0,
                    QBrush(
                        theme.ink(
                            PURPLE
                            if kind in ("Assign", "FunctionDef", "ClassDef", "BinOp", "Return", "Call")
                            else INK
                        )
                    ),
                )
                item.setForeground(1, QBrush(theme.ink(GREEN)))
                item.setData(0, Qt.UserRole, line)
                item.setToolTip(0, f"L{line}  {text}" if line else text)
                nodes.append(item)
            self.tree.expandAll()
            self.tree.setUpdatesEnabled(True)
            return
        if tracing:
            self.seek(self.track.value())
            return
        if key == "output":
            txt = r.get("output", "")
            if (
                self.memory
                and self.board.states
                and not r.get("error")
                and (self.live or self.custom)
                and not (r.get("clipped") and not self.live)
            ):
                txt = txt[: self.board.states[self.board.idx]["out"]]
            if not txt and not r.get("error"):
                txt = (
                    t("No output", "没有输出")
                    if r.get("executed")
                    else t("Compiled. Press F5 to execute.", "编译完成，按 F5 运行。")
                )
        elif key == "events":
            txt = (
                t("Press F5 to record instructions.", "按 F5 记录执行的指令。") if not r.get("error") else ""
            )
        else:
            txt = r.get(key, "")
        if r.get("error") and (key == "output" or not txt):
            self.edit.point(r.get("line", 0), True)
            txt += ("\n" if txt else "") + r["error"]
        self.readout.setPlainText(txt)

    def init_trace(self):
        events = (self.result or {}).get("events", [])
        self.track.blockSignals(True)
        self.track.setRange(0, max(0, len(events) - 1))
        self.track.setValue(0)
        self.track.blockSignals(False)

    def seek(self, index):
        if not self.result or not self.result.get("events"):
            return
        if self.memory and self.board.states:
            self.board.show_at(index)
            self.edit.point(self.result["events"][index][0])
        if self.view != "events":
            return
        events = self.result["events"]
        line, offset, op, arg, frames, values = events[index]
        self.position.setText(f"{index + 1}/{len(events)}")
        self.edit.point(line)
        t = self.t
        location = f"L{line}" if line else t("No source line", "无对应源码行")
        self.trace.setHtml(
            "<style>p{margin-top:2px;margin-bottom:9px;}code{font-family:Consolas;font-size:14px;}</style>"
            + f'<p style="color:#6343cf"><b>{location}  ·  {offset:04d} &nbsp; {escape(op)} &nbsp; {escape(arg)}</b></p>'
            + "<b>"
            + t("Call stack", "调用栈")
            + "</b><p><code>"
            + escape(" → ".join(frames))
            + "</code></p>"
            + "<b>"
            + t("Frame locals", "当前帧局部变量")
            + "</b><p><code>"
            + ("<br>".join(map(escape, values)) or "—")
            + "</code></p>"
        )

    def pause(self):
        if self.player.isActive():
            self.player.stop()
            self.board.set_playing(False)
            self.go.setIcon(QIcon(graphic("run", 18, PURPLE)))

    def step(self, delta):
        self.pause()
        if self.memory:
            if not self.custom and not self.live and self.view != "events":
                self.display("events")
                return
            self.memory_step(delta)
            return
        if self.view != "events":
            self.display("events")
        else:
            self.track.setValue(self.track.value() + delta)

    def play(self):
        if self.player.isActive():
            self.pause()
        elif self.result and self.result.get("events"):
            if not self.memory:
                self.display("events")
            if self.memory and self.board.idx == len(self.board.states) - 1 and not self.live:
                self.memory_seek(0)
            elif not self.memory and self.track.value() == self.track.maximum():
                self.track.setValue(0)
            self.go.setIcon(QIcon(graphic("pause", 18, PURPLE)))
            self.board.set_playing(True)
            self.player.start()

    def advance(self):
        if self.memory:
            self.memory_step(1)
            return
        if self.track.value() >= self.track.maximum():
            self.pause()
        else:
            self.track.setValue(self.track.value() + 1)

    def run(self, execute=True, live=False):
        if self.job:
            self.cancel()
            return
        self.pause()
        self.save()
        req = dict(inspect="live" if live else "run" if execute else "compile", code=self.edit.toPlainText())
        self.recorded = False
        self.result = None
        if self.memory:
            self.board.set_report(None)
        try:
            tmp = tempfile.TemporaryDirectory(prefix="j2p-inspect-")
            wd = Path(tmp.name)
            (wd / "in.json").write_text(json.dumps(req), encoding="utf-8")
        except OSError as exc:
            self.result = {"error": str(exc)}
            self.display("output")
            return
        proc = QProcess(self)
        proc.setWorkingDirectory(str(wd))
        proc.setStandardOutputFile(QProcess.nullDevice())
        proc.setStandardErrorFile(QProcess.nullDevice())
        timer = QTimer(proc, interval=5000, singleShot=True)
        self.job = (proc, tmp, timer)
        self.live = live
        self.waiting = False
        if live:
            self.poll.start()
        self.live_controls()
        timer.timeout.connect(lambda: self.finish(proc, "timeout"))
        proc.finished.connect(lambda code, status: self.finish(proc, "error" if code else ""))
        proc.errorOccurred.connect(
            lambda e: self.finish(proc, "error") if e == QProcess.FailedToStart else None
        )
        self.compile.setEnabled(False)
        self.lab.set_run()
        self.display("output" if execute else "dis")
        args = ["--worker", str(wd)]
        if not getattr(sys, "frozen", False):
            args = ["-B", str(Path(__file__).resolve().parents[1] / "main.py")] + args
        timer.start()
        proc.start(sys.executable, args)

    def cancel(self):
        self.pause()
        if self.job:
            self.finish(self.job[0], "cancel")

    def finish(self, proc, reason):
        if not self.job or self.job[0] is not proc:
            return
        _, tmp, timer = self.job
        was_live = self.live
        self.poll.stop()
        self.pause()
        self.live = False
        self.waiting = False
        self.job = None
        timer.stop()
        if proc.state() != QProcess.NotRunning:
            proc.kill()
            proc.waitForFinished(1300)
        try:
            if was_live and reason and self.result and self.result.get("states"):
                self.result["error"] = (
                    self.t("Time limit reached.", "运行超时。")
                    if reason == "timeout"
                    else self.t("Live run stopped.", "实时运行已停止。")
                )
            elif reason == "cancel":
                self.result = {"error": self.t("Stopped.", "已停止。")}
            elif reason == "timeout":
                self.result = {
                    "error": self.t(
                        "Time limit reached. Check your loops and waits.", "运行超时。请检查循环与等待。"
                    )
                }
            elif reason:
                raise ValueError
            else:
                self.result = json.loads((Path(tmp.name) / "result.json").read_text(encoding="utf-8"))
        except (ValueError, OSError):
            self.result = {"error": self.t("Inspector stopped without a result.", "未收到分析结果。")}
        finally:
            proc.deleteLater()
            try:
                tmp.cleanup()
            except OSError:
                pass
            self.lab.set_run()
            self.compile.setEnabled(True)
            self.live_controls()
        self.init_trace()
        if self.result.get("states"):
            if not self.memory:
                self.board.grain.setCurrentIndex(1)
                self.show_memory(True)
            end = len(self.result["states"]) - 1
            idx = end if was_live or self.result.get("error") else 0
            self.board.set_report(self.result, idx)
            self.memory_seek(idx)
        elif self.memory:
            self.board.set_report(None)
        self.display("output" if self.result.get("error") or self.result.get("executed") else "dis")
        if self.custom and not was_live and not reason and not self.result.get("error") and self.board.states:
            self.play()

    def quiz(self):
        self.pause()
        c = self.chapter
        t = self.t
        d, outer = self.lab.dialog(
            t("Quick check", "随堂测验") + "   ·   " + self.tr_pair(c.title), self.tr_pair(c.question)
        )
        buttons = []
        for i, choice in enumerate(c.choices):
            b = btn(chr(65 + i) + "    " + self.tr_pair(choice), kind="secondary")
            b.clicked.connect(lambda _, n=i: answer(n))
            outer.addWidget(b)
            buttons.append(b)
        feedback = label("", 15, INK)
        feedback.setWordWrap(True)
        outer.addWidget(feedback, 1)
        close = btn(t("Close", "关闭"), kind="primary")
        close.clicked.connect(d.accept)
        outer.addWidget(close)

        def answer(i):
            ok = i == c.answer
            color = GREEN if ok else RED
            buttons[i].setStyleSheet(theme.css("color:" + color + ";border:1px solid " + color))
            feedback.setText(
                (t("Correct. ", "答对了。") if ok else t("Try again. ", "再想一想。")) + self.tr_pair(c.why)
            )
            if ok:
                for b in buttons:
                    b.setEnabled(False)
                self.mastered.add(c.key)
                self.update_topics()
                self.save()

        d.exec_()
        d.deleteLater()

    def compare(self):
        self.pause()
        t = self.t
        d, outer = self.lab.dialog(
            t("JVM and CPython", "JVM 与 CPython"),
            t(
                "These fixed examples were compiled during the build. The numbers on the left of each instruction are byte offsets.",
                "以下固定示例在构建时编译。每条指令左侧的数字表示字节偏移量。",
            ),
        )
        d.resize(min(1000, self.lab.width() - 60), min(665, self.lab.height() - 50))
        tabs = layout(gap=8)
        outer.addLayout(tabs)
        options = {
            "add": (
                t("Addition", "加法"),
                t(
                    "Both machines load two local values. JVM iadd requires int operands. In CPython 3.10, BINARY_ADD chooses behavior using the runtime types. Change add(7, 5) to add('7', '5') in lesson 4 to test this.",
                    "两者都加载两个局部值。JVM 的 iadd 需要 int 操作数。CPython 3.10 的 BINARY_ADD 根据运行时类型选择行为。试试在第 4 课把 add(7, 5) 换成 add('7', '5')。",
                ),
            ),
            "branch": (
                t("Branching", "分支"),
                t(
                    "Follow n = −2. The JVM branches on ifle to offset 8. CPython first produces a comparison result and branches to offset 12. Both return zero. The offsets belong to separate instruction streams.",
                    "让 n = −2。JVM 用 ifle 跳到偏移 8。CPython 先产生比较结果，再跳到偏移 12。两者均返回零。各自的偏移量仅在自己的指令流中有意义。",
                ),
            ),
            "class": (
                t("Class initialization", "类初始化"),
                t(
                    "Java's <clinit> writes a static field during class initialization. The Python class body stores a name in a namespace that will be passed to the metaclass. These two events occur at different points in class creation and use.",
                    "Java 的 <clinit> 在类初始化时写入静态字段。Python 类体则把名称写进将要交给元类的命名空间。这两个事件在类的创建与使用期间发生的时机不同。",
                ),
            ),
            "new": (
                t("Instance creation", "实例创建"),
                t(
                    "new allocates, dup keeps a reference and invokespecial invokes the Java constructor. The Python call goes through the class's metaclass. Its default behavior coordinates __new__ and __init__. See lesson 8 for the hook order.",
                    "new 分配对象，dup 留下引用，invokespecial 调用 Java 构造器。Python 的类调用经过元类，默认行为会协调 __new__ 和 __init__。第 8 课演示钩子顺序。",
                ),
            ),
        }
        buttons = {}
        for k, (name, _) in options.items():
            b = btn(name, kind="secondary")
            b.setCheckable(True)
            b.setStyleSheet(
                theme.css("QPushButton:checked{background:#eeeaff;color:#5638c7;border:1px solid #a396e8;}")
            )
            b.clicked.connect(lambda _, key=k: select(key))
            tabs.addWidget(b)
            buttons[k] = b
        tabs.addStretch()
        columns = layout(gap=14)
        outer.addLayout(columns, 1)
        panels = []
        for lang in ["java", "python"]:
            card = box(columns, "shade", True, 6, (13, 11, 12, 10), 1)
            head = layout(gap=6)
            card.addLayout(head)
            head.addWidget(mark(lang, 18))
            name = label("", 14, INK, 600)
            head.addWidget(name)
            view = theme.Browser()
            view.setFont(font(14, 400, True))
            card.addWidget(view, 1)
            panels.append((name, view))
        description = label("", 15, INK)
        description.setWordWrap(True)
        outer.addWidget(description)
        close = btn(t("Close", "关闭"), kind="primary")
        close.clicked.connect(d.accept)
        outer.addWidget(close, 0, Qt.AlignRight)

        def select(k):
            for key, b in buttons.items():
                b.setChecked(k == key)
            java, jmethod, jvm, python, pymethod, cpy = PAIRS[k]
            for (title, view), header, source, ops in zip(
                panels,
                [
                    "JVM 17   ·   javap -c   ·   " + jmethod,
                    "CPython " + VERSION + "   ·   dis   ·   " + pymethod,
                ],
                [java, python],
                [jvm, cpy],
            ):
                title.setText(header)
                ops = ops.replace("                  // ", "  // ")
                view.setHtml(
                    "<style>pre{font-family:Consolas;font-size:14px;}</style><pre>"
                    + escape(source)
                    + "</pre><hr><pre style='color:#5238bd'>"
                    + escape(ops)
                    + "</pre>"
                )
            description.setText(options[k][1])

        select(
            {"class": "class", "instance": "new", "frames": "branch", "lookup": "class"}.get(
                self.chapter.key, "add"
            )
        )
        d.exec_()
        d.deleteLater()

    @property
    def draft_key(self):
        return "demo" if self.custom else self.chapter.key

    @property
    def original(self):
        return DEMO if self.custom else self.chapter.code

    def open_memory(self, source=None):
        self.cancel()
        self.custom = True
        self.guard = True
        self.edit.setPlainText(self.drafts.get("demo", DEMO))
        self.guard = False
        self.preview()
        self.show_memory(True)
        if source is not None:
            self.edit.selectAll()
            self.edit.insertPlainText(source)
            self.edit.moveCursor(self.edit.textCursor().Start)
        elif self.recorded:
            self.display("events")
            example = next(
                (i for i, e in enumerate(self.result["events"]) if e[0] == 11 and e[4][-1] == "connect"), 0
            )
            self.memory_seek(example)

    def leave_memory(self):
        self.cancel()
        self.show_memory(False)
        self.board.set_report(None)
        if self.custom:
            self.custom = False
            self.select(self.index, self.stage)
        else:
            self.display(self.view)

    def show_memory(self, enabled):
        self.memory = enabled
        self.side.setVisible(not enabled)
        self.lesson_header.setVisible(not enabled)
        self.mem_header.setVisible(enabled)
        self.left.setCurrentIndex(int(enabled))
        self.inspect_btn.setVisible(not enabled)
        self.columns.setStretch(0, 14 if enabled else 11)
        self.right_column.setStretch(0, 17 if enabled else 9)
        self.mem_title.setText(
            self.t("Memory lab", "内存实验室")
            + ("" if self.custom else "   /   " + self.tr_pair(self.chapter.title))
        )
        self.controls.setVisible(
            not enabled and self.view == "events" and bool(self.result and self.result.get("events"))
        )
        if enabled:
            self.board.set_report(self.result, self.track.value())
            if self.board.states:
                self.memory_seek(self.board.idx)

    def open_source(self):
        self.pause()
        path, _ = QFileDialog.getOpenFileName(
            self, self.t("Open trusted Python source", "打开可信的 Python 文件"), "", "Python (*.py)"
        )
        if not path:
            return
        try:
            if Path(path).stat().st_size > 240000:
                raise ValueError(self.t("File is too large", "文件过大"))
            text = Path(path).read_text(encoding="utf-8-sig")
            if len(text) > 60000:
                raise ValueError(self.t("Maximum 60,000 characters", "最多 60,000 个字符"))
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, "Java2Python Lab", str(exc))
            return
        self.import_program(text)

    def import_program(self, text):
        if (
            "demo" in self.drafts
            and self.drafts["demo"] != text
            and QMessageBox.question(
                self.lab,
                "Java2Python Lab",
                self.t(
                    "Replace this experiment? Ctrl+Z undoes the change.", "替换当前实验？可按 Ctrl+Z 撤销。"
                ),
            )
            != QMessageBox.Yes
        ):
            return
        self.lab.open_internals()
        self.open_memory(text)

    def memory_seek(self, index):
        if not self.memory or not self.board.states:
            return
        self.track.blockSignals(True)
        self.track.setValue(index)
        self.track.blockSignals(False)
        self.seek(index)
        if (
            self.view == "output"
            and (self.live or self.custom)
            and not self.result.get("error")
            and not (self.result.get("clipped") and not self.live)
        ):
            s = self.result["states"][index]
            self.readout.setPlainText(
                self.result.get("output", "")[: s["out"]] or self.t("No output yet", "暂无输出")
            )
            self.readout.moveCursor(self.readout.textCursor().End)

    def memory_step(self, delta):
        if not self.board.states:
            return
        idx = self.board.idx
        future = [j for j in self.board.stops if (j - idx) * delta > 0]
        if future:
            self.memory_seek(future[0] if delta > 0 else future[-1])
        elif self.live and delta > 0 and not self.result.get("clipped"):
            if self.waiting:
                self.resume()
        else:
            self.pause()

    def start_live(self):
        if self.live:
            self.pause()
            self.resume(finish=True)
        else:
            self.run(True, live=True)

    def live_controls(self):
        self.live_btn.setText(
            self.t(" Finish run", " 执行到结束") if self.live else self.t(" Live step", " 实时单步")
        )
        self.live_btn.setEnabled(self.waiting if self.live else not self.job)
        self.load_btn.setEnabled(not self.job)
        self.edit.setReadOnly(self.live)
        for name, b in self.tabs.items():
            b.setEnabled(not self.live or name in ("events", "output"))
        self.board.set_playing(self.player.isActive())

    def resume(self, finish=False):
        if not self.waiting or not self.job:
            return
        if self.result.get("clipped") and not finish:
            return
        proc, tmp, timer = self.job
        self.waiting = False
        self.live_controls()
        mode = "finish" if finish else "opcode" if self.board.grain.currentIndex() else "line"
        folder = Path(tmp.name)
        try:
            signal = folder / "resume.tmp"
            signal.write_text(mode, encoding="ascii")
            signal.replace(folder / "resume")
        except OSError:
            self.finish(proc, "error")
            return
        timer.start()
        self.poll.start()

    def receive(self):
        if not self.job or not self.live or self.waiting:
            return
        proc, tmp, timer = self.job
        f = Path(tmp.name) / "packet.json"
        if not f.exists():
            return
        try:
            packet = json.loads(f.read_text(encoding="utf-8"))
            f.unlink()
            if not self.result:
                self.result = dict(events=[], states=[], output="", error="", executed=True)
            if packet["at"] != len(self.result["events"]):
                raise ValueError
            self.result["states"].extend(packet["states"])
            self.result["events"].extend(packet["events"])
            self.result["output"] += packet["output"]
        except (ValueError, KeyError, OSError):
            self.finish(proc, "error")
            return
        self.poll.stop()
        timer.stop()
        self.waiting = True
        self.result["clipped"] = packet.get("clipped", False)
        if self.result["clipped"]:
            self.pause()
        idx = len(self.result["events"]) - 1
        self.init_trace()
        self.board.set_report(self.result, idx)
        if self.view not in ("events", "output") or idx == 0:
            self.display("events")
        self.memory_seek(idx)
        if self.result["clipped"]:
            self.board.changes.setText(
                self.t(
                    "600 steps recorded. Choose Finish run to continue without tracing or Stop.",
                    "已记录 600 步。请选择执行到结束（不再记录）或停止。",
                )
            )
        self.live_controls()
