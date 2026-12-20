"""Offline Python review, migration examples, prediction and refactoring practice."""

import json

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QSizePolicy,
    QStackedWidget,
    QWidget,
)
from lab import theme
from lab.bench_view import BenchView, PRESETS
from lab.coach_patterns import PATTERNS, PATTERN_START
from lab.lessons import ADVANCED_START
from lab.coach_practice import CHALLENGES, PITFALLS, DEMO, DEMO_CALL
from lab.coach_rules import analyze
from lab.editor import Editor
from lab.paint import Panels, box, btn, label, layout, mark, rule, INK, MUTED, PURPLE, GREEN, RED


MODES = (
    ("Review", "代码审查"),
    ("Java → Python", "Java → Python"),
    ("Pitfalls", "易错点"),
    ("Refactor", "重构练习"),
    ("Benchmark", "性能对比"),
)
LIBRARY = ((), PATTERNS, PITFALLS, CHALLENGES, PRESETS)
BENCHMARK = 4
GOALS = {
    "ListComp": ("List comprehension", "列表推导式"),
    "DictComp": ("Dictionary comprehension", "字典推导式"),
    "GeneratorExp": ("Generator expression", "生成器表达式"),
    "Slice": ("Slice", "切片"),
}


def shrink(widget):
    widget.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    return widget


class Coach(QWidget):
    def __init__(self, lab):
        super().__init__()
        self.lab, self.t = lab, lab.t
        self.path = lab.profile / "coach.json"
        self.guard = True
        self.notes = []
        self.revealed = False
        self.save_timer = QTimer(self, interval=420, singleShot=True)
        self.save_timer.timeout.connect(self.save)
        self.review_timer = QTimer(self, interval=180, singleShot=True)
        self.review_timer.timeout.connect(self.review)
        try:
            s = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(s, dict):
                s = {}
        except (OSError, ValueError):
            s = {}
        self.mode = s.get("mode") if type(s.get("mode")) is int and 0 <= s["mode"] < len(MODES) else 0
        self.indices = [0] * len(MODES)
        for i, entries in enumerate(LIBRARY):
            v = s.get(f"index{i}", 0)
            if type(v) is int and 0 <= v < len(entries):
                self.indices[i] = v
        raw = s.get("drafts", {})
        self.drafts = {k: v for k, v in raw.items() if isinstance(v, str)} if isinstance(raw, dict) else {}
        self.baseline = s["baseline"] if isinstance(s.get("baseline"), str) else DEMO
        self.stdin = s["stdin"] if isinstance(s.get("stdin"), str) else ""
        self.completed = (
            {v for v in s["completed"] if type(v) is int and 0 <= v < len(CHALLENGES)}
            if isinstance(s.get("completed"), list)
            else set()
        )
        self.setStyleSheet(
            theme.css("""
            QListWidget#coachList {background:transparent;border:0;outline:0;}
            QListWidget#coachList::item {padding:9px 7px;border-radius:7px;color:#4b5a76;font-size:13px;}
            QListWidget#coachList::item:hover {background:#f3f5fc;}
            QListWidget#coachList::item:selected {background:#edeaff;color:#5939c9;font-weight:600;}
        """)
        )
        root = layout(self)
        self.sidebar(root)
        self.workbook = QWidget()
        main = layout(self.workbook, vertical=True, gap=13, pad=(18, 16, 18, 17))
        root.addWidget(self.workbook, 1)
        self.heading(main)
        style = s.get("pair_style")
        if type(style) is int and 0 <= style < self.pair_style.count():
            self.pair_style.setCurrentIndex(style)
        self.panels = Panels(lab, "coach")
        main.addWidget(self.panels, 1)
        self.panes()
        self.footer(main)
        self.bench = BenchView(self, s.get("shape", 0))
        root.addWidget(self.bench, 1)
        self.guard = False
        self.select(self.mode)

    @property
    def key(self):
        if self.mode == 1 and self.pair_style.currentIndex() == 1:
            return self.port_key
        return f"{self.mode}.{self.indices[self.mode] if self.mode else 0}"

    @property
    def port_key(self):
        return f"1.{self.indices[1]}.direct"

    @property
    def lesson(self):
        return LIBRARY[self.mode][self.indices[self.mode]] if self.mode else None

    def original(self):
        if not self.mode:
            return self.baseline
        if self.mode == 1:
            return self.lesson.direct if self.pair_style.currentIndex() == 1 else self.lesson.python
        if self.mode == 2:
            return self.lesson.original
        return self.lesson.script()

    def goal_label(self):
        goal = self.lesson.goal
        return self.t(*GOALS[goal]) if goal in GOALS else goal

    def sidebar(self, root):
        t = self.t
        side = box(root, "side", True, 8, (12, 18, 12, 13))
        self.side = side.parentWidget()
        self.side.setFixedWidth(233)
        side.addWidget(label(t("Code Coach", "编程教练"), 20, INK, 700))
        self.tabs = []
        for i, pair in enumerate(MODES):
            name = t(*pair)
            if i:
                name += f"   ·   {len(LIBRARY[i])}"
            button = btn(name, ["bulb", "diff", "help", "target", "visual"][i], "lesson", c=PURPLE)
            button.setCheckable(True)
            button.clicked.connect(lambda _, m=i: self.select(m))
            side.addWidget(button)
            self.tabs.append(button)
        rule(side)
        self.section = label("", 12, MUTED, 600)
        side.addWidget(self.section)
        self.list = QListWidget()
        self.list.setObjectName("coachList")
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.currentRowChanged.connect(self.choose)
        side.addWidget(self.list, 1)
        self.score = label("", 13, PURPLE, 600)
        side.addWidget(self.score)

    def heading(self, main):
        t = self.t
        row = layout(gap=6)
        main.addLayout(row)
        self.title = shrink(label("", 23, INK, 700))
        row.addWidget(self.title, 1)
        self.pair_style = QComboBox()
        self.pair_style.setObjectName("visualPicker")
        self.pair_style.setAccessibleName(t("Choose two implementations", "选择两种实现"))
        self.pair_style.addItems(
            [
                t("Idiom vs Java", "惯用写法与 Java"),
                t("Direct port vs Java", "直接移植与 Java"),
                t("Idiom vs direct port", "惯用写法与直接移植"),
            ]
        )
        self.pair_style.currentIndexChanged.connect(self.change_pair)
        row.addWidget(self.pair_style)
        self.lesson_btn = btn(t("Open lesson", "进入课程"), kind="secondary")
        self.lesson_btn.clicked.connect(lambda: self.lab.navigate(index=self.lesson.lesson_index, tab=0))
        row.addWidget(self.lesson_btn)
        self.demo_btn = btn(t("Loop demo", "循环示例"), kind="secondary")
        self.demo_btn.clicked.connect(lambda: self.import_program(DEMO, ""))
        self.time_btn = btn(
            t("Time demo", "示例测速"),
            kind="secondary",
            hint=t("Run the two built-in loops on 10,000 integers", "用一万个整数测试两种内置循环"),
        )
        self.time_btn.clicked.connect(self.benchmark)
        self.memory_btn = btn(t("Memory lab", "内存实验室"), kind="secondary")
        self.memory_btn.clicked.connect(self.open_memory)
        self.reset_btn = btn(
            sym="reset", hint=t("Restore starter · Ctrl+Z to undo", "重置代码 · Ctrl+Z 撤销")
        )
        self.reset_btn.clicked.connect(lambda: self.replace(self.original()))
        for b in (self.demo_btn, self.time_btn, self.memory_btn, self.reset_btn):
            row.addWidget(b)
        self.summary = label("", 14, MUTED)
        self.summary.setWordWrap(True)
        main.addWidget(self.summary)

    def panes(self):
        t = self.t
        left = box(self.panels, stretch=1)
        top = layout(gap=8, pad=(14, 9, 12, 9))
        left.addLayout(top)
        top.addWidget(mark("python", 22))
        self.edit_title = label("", 15, INK, 600)
        top.addWidget(self.edit_title)
        top.addStretch()
        self.undo_btn = btn(t("Undo", "撤销"), kind="link", hint=t("Undo the last edit", "撤销上次修改"))
        top.addWidget(self.undo_btn)
        rule(left)
        left.addSpacing(8)
        self.edit = Editor()
        left.addWidget(self.edit, 1)
        left.addSpacing(8)
        self.edit.textChanged.connect(self.edited)
        self.edit.undoAvailable.connect(self.undo_btn.setEnabled)
        self.undo_btn.clicked.connect(self.edit.undo)
        right = box(self.panels, stretch=1)
        top = layout(gap=8, pad=(14, 9, 12, 9))
        right.addLayout(top)
        top.addWidget(mark("diff", 20, PURPLE))
        self.other_title = shrink(label("", 15, INK, 600))
        top.addWidget(self.other_title, 1)
        self.apply_btn = btn(t("Apply edit", "应用修改"), kind="link")
        self.apply_btn.clicked.connect(self.apply)
        self.compare = QCheckBox(t("Run original too", "同时运行原始副本"))
        self.compare.toggled.connect(self.lab.set_run)
        top.addWidget(self.compare)
        self.reveal_btn = btn(t("Show solution", "查看解法"), kind="link")
        self.reveal_btn.clicked.connect(self.reveal)
        top.addWidget(self.apply_btn)
        top.addWidget(self.reveal_btn)
        self.port_reset = btn(
            sym="reset", hint=t("Reset direct port · Ctrl+Z to undo", "重置直接移植版 · Ctrl+Z 撤销")
        )
        self.port_reset.clicked.connect(self.reset_port)
        top.addWidget(self.port_reset)
        rule(right)
        right.addSpacing(8)
        self.other = QStackedWidget()
        self.python = Editor()
        self.java = Editor(True)
        for editor in (self.python, self.java):
            editor.setReadOnly(True)
            self.other.addWidget(editor)
        self.port_edit = Editor()
        self.port_edit.setAccessibleName(t("Direct Python port", "Python 直接移植"))
        self.port_edit.textChanged.connect(self.port_changed)
        self.other.addWidget(self.port_edit)
        right.addWidget(self.other, 1)
        right.addSpacing(8)

    def footer(self, main):
        t = self.t
        area = box(main, "tip", True, 7, (15, 11, 15, 12))
        row = layout(gap=8)
        area.addLayout(row)
        row.addWidget(mark("bulb", 21, PURPLE))
        self.reason = shrink(label("", 15, PURPLE, 600))
        row.addWidget(self.reason, 1)
        self.predict = QComboBox()
        self.predict.setObjectName("visualPicker")
        self.predict.setMinimumWidth(205)
        self.predict.setAccessibleName(t("Predict the left output", "预测左侧输出"))
        self.predict.currentIndexChanged.connect(self.predict_answer)
        row.addWidget(self.predict)
        self.review_btn = btn(t("Review this code", "审查这段代码"), kind="link")
        self.review_btn.clicked.connect(lambda: self.import_program(self.active_editor().toPlainText(), ""))
        row.addWidget(self.review_btn)
        self.tip = label("", 14, INK)
        self.tip.setWordWrap(True)
        area.addWidget(self.tip)
        self.result = theme.Browser()
        self.result.setFixedHeight(60)
        self.result.document().setDocumentMargin(1)
        area.addWidget(self.result)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        compact = self.width() < 1250
        self.side.setFixedWidth(211 if compact else 247)
        for editor in (self.edit, self.python, self.java, self.port_edit):
            editor.size_font(13 if compact or self.height() < 770 else 15)

    def session(self):
        return self.list.currentRow(), self.predict.currentIndex(), self.revealed, self.bench.report

    def restore(self, state):
        row, prediction, revealed, timing = state
        if self.mode == BENCHMARK and timing:
            self.bench.finished(timing)
        if self.mode == 0 and 0 <= row < len(self.notes):
            self.list.setCurrentRow(row)
        if self.mode == 2 and prediction > 0:
            self.predict.setCurrentIndex(prediction)
        elif revealed:
            self.reveal()

    def save(self):
        self.save_timer.stop()
        s = dict(
            mode=self.mode,
            baseline=self.baseline,
            stdin=self.stdin,
            drafts=self.drafts,
            completed=sorted(self.completed),
            shape=self.bench.shape.currentIndex(),
            pair_style=self.pair_style.currentIndex(),
        )
        s.update({f"index{i}": v for i, v in enumerate(self.indices)})
        try:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(s), encoding="utf-8")
            tmp.replace(self.path)
        except OSError:
            self.lab.setWindowTitle(self.t("Could not save Coach drafts", "无法保存教练草稿"))

    def change_pair(self):
        if self.guard or self.mode != 1:
            return
        if "coach" in self.lab.jobs:
            self.lab.cancel()
        self.load()
        self.save_timer.start()

    def compare_lesson(self, index):
        self.lab.open_coach()
        self.indices[1] = PATTERN_START + index - ADVANCED_START
        self.pair_style.blockSignals(True)
        self.pair_style.setCurrentIndex(2)
        self.pair_style.blockSignals(False)
        self.select(1)
        self.list.scrollToItem(self.list.currentItem())

    def select(self, mode):
        if "coach" in self.lab.jobs:
            self.lab.cancel()
        self.review_timer.stop()
        self.mode = mode
        self.workbook.setVisible(mode != BENCHMARK)
        self.bench.setVisible(mode == BENCHMARK)
        self.revealed = False
        self.guard = True
        for i, b in enumerate(self.tabs):
            b.setChecked(i == mode)
        self.demo_btn.setVisible(mode == 0)
        self.time_btn.setVisible(mode == 0)
        self.pair_style.setVisible(mode == 1)
        self.review_btn.setVisible(mode != 0)
        self.predict.setVisible(mode == 2)
        self.reveal_btn.setVisible(mode == 3)
        self.apply_btn.hide()
        self.compare.hide()
        self.compare.setChecked(False)
        self.list.clear()
        self.other.setCurrentWidget(self.java if mode == 1 else self.python)
        if mode:
            for i, lesson in enumerate(LIBRARY[mode]):
                prefix = "✓" if mode == 3 and i in self.completed else f"{i + 1:02}"
                item = QListWidgetItem(prefix + "   " + self.t(*lesson.title))
                item.setToolTip(self.t(*lesson.title))
                self.list.addItem(item)
            self.list.setCurrentRow(self.indices[mode])
        self.guard = False
        self.load()
        self.save_timer.start()

    def choose(self, index):
        if self.guard or index < 0:
            return
        if "coach" in self.lab.jobs:
            self.lab.cancel()
        if self.mode:
            self.indices[self.mode] = index
            self.load()
            self.save_timer.start()
        else:
            self.show_note(index, reveal=True)

    def load(self):
        t = self.t
        self.port_reset.setVisible(self.mode == 1 and self.pair_style.currentIndex() == 2)
        self.edit_title.setText(t("Your Python", "你的 Python"))
        self.lesson_btn.setVisible(self.mode == 1 and self.lesson.lesson_index is not None)
        self.score.setText(
            t(f"{len(self.completed)} / 20 refactored", f"已完成 {len(self.completed)} / 20 项重构")
        )
        if self.mode == BENCHMARK:
            self.section.setText(t("EDITABLE PAIRS", "可编辑对照组"))
            self.bench.load()
            if self.lab.coach_open:
                self.lab.set_run()
            return
        self.guard = True
        self.revealed = False
        self.edit.setPlainText(self.drafts.get(self.key, self.original()))
        self.undo_btn.setEnabled(False)
        self.guard = False
        self.clear_result()
        self.reveal_btn.setVisible(self.mode == 3)
        if self.lab.coach_open:
            self.lab.set_run()
        if not self.mode:
            self.review()
            return
        item = self.lesson
        self.section.setText(self.t(*MODES[self.mode]).upper())
        self.title.setText(t(*item.title))
        self.tip.setText(t(*item.tip))
        if self.mode == 1:
            style = self.pair_style.currentIndex()
            self.edit_title.setText(
                t("Direct Python port", "Python 直接移植")
                if style == 1
                else t("Python idiom", "Python 惯用写法")
            )
            if style == 2:
                self.summary.setText(t("Try it   ·   ", "动手试试   ·   ") + t(*item.port.experiment))
                self.other.setCurrentWidget(self.port_edit)
                self.other_title.setText(t("Direct Python port", "Python 直接移植"))
                self.guard = True
                self.port_edit.setPlainText(self.drafts.get(self.port_key, item.direct))
                self.guard = False
            else:
                self.summary.setText(
                    t(
                        "Edit the Python version and compare with Java 17. Choose “Idiom vs direct port” to experiment with both Python drafts.",
                        "编辑 Python 代码并与 Java 17 比较。选择「惯用写法与直接移植」即可同时编辑两个 Python 草稿并进行实验。",
                    )
                )
                self.other.setCurrentWidget(self.java)
                self.other_title.setText(t("Java 17 reference", "Java 17 参考代码"))
                self.java.setPlainText(item.java)
            if style:
                self.tip.setText(t(*item.port.tradeoff))
            self.reason.setText(t("Porting note", "迁移提示"))
        elif self.mode == 2:
            self.summary.setText(
                t(
                    "Predict what the original prints, then run both versions.",
                    "预测原始代码的输出，然后运行两个版本。",
                )
            )
            self.predict.blockSignals(True)
            self.predict.clear()
            self.predict.addItem(t("Predict output…", "预测输出…"))
            choices = [item.before, item.after]
            if self.indices[2] % 2:
                choices.reverse()
            self.predict.addItems(choices)
            self.predict.blockSignals(False)
            self.predict.setEnabled(self.edit.toPlainText() == item.original)
            self.reason.setText(t("What will it print?", "会输出什么？"))
            self.other_title.setText(t("Alternative", "另一种写法"))
            self.python.setPlainText(t("# Predict or press F5 to reveal", "# 选择预测结果或按 F5 查看"))
            self.tip.setText(
                t(
                    "Look closely at how values and references change. Memory lab can help.",
                    "观察值和引用的变化。可在内存实验室中验证。",
                )
            )
        else:
            self.summary.setText(
                t(
                    "Refactor solve(nums) without changing the input. F5 checks behavior and the requested construct.",
                    "重构 solve(nums)，保持输入不变。F5 检查结果和指定的语法结构。",
                )
            )
            self.other_title.setText(t("Test cases", "测试用例"))
            self.reason.setText(t("Goal", "目标") + "  ·  " + self.goal_label())
            self.reveal_btn.setText(t("Show solution", "查看解法"))
            self.python.setPlainText(
                "\n\n".join(f"solve({nums!r})\n# → {expected!r}" for nums, expected in item.cases)
            )

    def reveal(self):
        self.revealed = True
        if self.mode == 3:
            self.other_title.setText(self.t("One solution", "参考解法"))
            self.python.setPlainText(self.lesson.script(True))
            self.reveal_btn.hide()
        elif self.mode == 2:
            self.python.setPlainText(self.lesson.revised)
            self.tip.setText(self.t(*self.lesson.tip))

    def predict_answer(self, i):
        if self.mode != 2 or i < 1:
            return
        self.reveal()
        ok = self.predict.currentText() == self.lesson.before
        self.reason.setText(self.t("Correct", "正确") if ok else self.t("Look again", "再想一想"))
        self.message(
            self.t("Original output", "原始输出") + "  ·  " + self.lesson.before, GREEN if ok else RED
        )

    def active_editor(self):
        if self.mode == 1 and self.port_edit.hasFocus():
            return self.port_edit
        return self.edit

    def reset_port(self):
        self.port_edit.selectAll()
        self.port_edit.insertPlainText(self.lesson.direct)
        self.port_edit.moveCursor(self.port_edit.textCursor().Start)
        self.port_edit.setFocus()

    def port_changed(self):
        if self.guard or self.mode != 1:
            return
        if "coach" in self.lab.jobs:
            self.lab.cancel()
        source = self.port_edit.toPlainText()
        if source == self.lesson.direct:
            self.drafts.pop(self.port_key, None)
        else:
            self.drafts[self.port_key] = source
        self.port_edit.point(0)
        self.save_timer.start()
        self.clear_result()

    def edited(self):
        if self.guard:
            return
        if "coach" in self.lab.jobs:
            self.lab.cancel()
        code = self.edit.toPlainText()
        if code == self.original():
            self.drafts.pop(self.key, None)
        else:
            self.drafts[self.key] = code
        self.save_timer.start()
        self.clear_result()
        if self.mode == 0:
            self.notes = []
            self.apply_btn.hide()
            self.compare.hide()
            self.compare.setChecked(False)
            self.review_timer.start()
        if self.mode == 2:
            self.predict.setEnabled(code == self.lesson.original)

    def review(self):
        self.review_timer.stop()
        if self.mode:
            return
        t = self.t
        code = self.edit.toPlainText()
        self.notes = analyze(code)
        self.title.setText(t("Python code review", "Python 代码审查"))
        self.summary.setText(
            t(
                "Edit for local feedback. Press F5 to run trusted code and check the output.",
                "编辑草稿即可获得本地反馈。按 F5 运行可信代码并核对输出。",
            )
        )
        self.section.setText(t(f"FINDINGS   ·   {len(self.notes)}", f"建议   ·   {len(self.notes)}"))
        self.guard = True
        self.list.clear()
        for note in self.notes:
            item = QListWidgetItem(f"L{note.line}  " + t(*note.title))
            item.setToolTip(t(*note.title))
            self.list.addItem(item)
        self.list.setCurrentRow(0)
        self.guard = False
        self.show_note(0)

    def show_note(self, i, reveal=False):
        self.indices[0] = i
        t = self.t
        note = self.notes[i] if 0 <= i < len(self.notes) else None
        patch = note.replacement if note else ""
        self.other_title.setText(t("Suggested edit", "修改建议") if patch else t("Original copy", "原始副本"))
        self.python.setPlainText(patch or self.baseline)
        self.apply_btn.setVisible(bool(patch))
        self.compare.setVisible(not patch and self.edit.toPlainText() != self.baseline)
        self.edit.point(note.line if note else 0, bool(note and note.rule == "syntax"), reveal)
        self.python.point(note.line if patch else 0)
        self.reason.setText(t(*note.title) if note else t("No matching rules", "未命中规则"))
        self.tip.setText(
            t(*note.tip)
            if note
            else t(
                "Check the outputs on representative inputs. Static review cannot prove correctness.",
                "请使用有代表性的输入核对结果。静态审查无法证明程序正确。",
            )
        )
        self.clear_result()
        if self.lab.coach_open:
            self.lab.set_run()

    def clear_result(self):
        if self.mode == 3:
            self.message(
                self.t(
                    "F5 calls solve on each sample input. Run trusted code only.",
                    "F5 会对每个示例输入调用 solve。请只运行可信代码。",
                )
            )
            return
        self.message(
            self.t(
                "Run trusted code only. Running both versions can repeat side effects.",
                "仅运行可信代码。同时运行两个版本可能重复产生副作用。",
            )
        )

    def replace(self, code):
        self.edit.selectAll()
        self.edit.insertPlainText(code)
        self.edit.moveCursor(self.edit.textCursor().Start)
        self.edit.setFocus()
        self.review()

    def apply(self):
        i = self.list.currentRow()
        if self.mode == 0 and 0 <= i < len(self.notes) and self.notes[i].replacement:
            self.replace(self.notes[i].replacement)

    def import_program(self, code, stdin):
        if self.drafts.get("0.0") and self.drafts["0.0"] != code:
            if (
                QMessageBox.question(
                    self,
                    self.t("Replace review draft?", "替换审查草稿？"),
                    self.t(
                        "Replace the edited Coach draft with this copy?", "用此副本替换已编辑的教练草稿？"
                    ),
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                != QMessageBox.Yes
            ):
                return
        self.drafts.pop("0.0", None)
        self.baseline, self.stdin = code, stdin
        self.lab.open_coach()
        self.select(0)

    def review_pair(self):
        draft = self.drafts.get("0.0", self.baseline)
        notes = analyze(draft)
        index = self.indices[0]
        edit = notes[index].replacement if 0 <= index < len(notes) else ""
        pair = (draft, edit) if edit else (self.baseline, draft)
        return tuple(code.removesuffix(DEMO_CALL) for code in pair)

    def runnable(self):
        if self.mode == BENCHMARK:
            a, b = self.bench.editors
            return (a if a.hasFocus() else b).toPlainText()
        code = self.active_editor().toPlainText()
        if self.mode == 3:
            code += f"\nprint(solve({self.lesson.cases[0][0]!r}))\n"
        return code

    def open_memory(self):
        self.lab.inside.import_program(self.runnable())

    def export(self):
        code = self.runnable()
        name, _ = QFileDialog.getSaveFileName(self, self.t("Export", "导出"), "coach.py")
        if name:
            try:
                from pathlib import Path

                Path(name).write_text(code, encoding="utf-8")
            except OSError as exc:
                QMessageBox.warning(self, "Java2Python Lab", str(exc))

    def message(self, text, color=MUTED):
        self.result.setStyleSheet(theme.css(f"color:{color};background:transparent;border:0"))
        self.result.setPlainText(text)

    def benchmark(self):
        if self.lab.jobs:
            return
        if self.review_timer.isActive():
            self.review()
        self.message(self.t("Timing both built-in functions…", "正在测量两个内置函数…"))
        self.lab.start_jobs(["coach"], dict(coach="benchmark", code=""))

    def run_both(self):
        if self.mode:
            return self.mode in (1, 2)
        return not self.apply_btn.isHidden() or (not self.compare.isHidden() and self.compare.isChecked())

    def run_label(self):
        if self.mode == BENCHMARK:
            return self.t("Time pair    F5", "对比测速    F5")
        if self.mode == 3:
            return self.t("Check    F5", "检查    F5")
        if not self.run_both():
            return self.t("Run    F5", "运行    F5")
        return self.t("Run both    F5", "同时运行    F5")

    def run(self):
        if self.lab.jobs:
            self.lab.cancel()
            return
        if self.mode == BENCHMARK:
            self.bench.run()
            return
        if self.review_timer.isActive():
            self.review()
        if self.mode == 2:
            self.reveal()
        code = self.edit.toPlainText()
        other = self.other.currentWidget().toPlainText()
        action = ("review", "pattern", "pitfall", "challenge")[self.mode]
        if self.mode == 1 and self.pair_style.currentIndex() == 2:
            action = "review"
        req = dict(
            coach=action,
            code=code,
            other=other if self.run_both() else None,
            stdin=self.stdin if not self.mode else "",
            index=self.indices[self.mode],
        )
        self.message(self.t("Running…", "运行中…"))
        self.save()
        self.lab.start_jobs(["coach"], req)

    def finished(self, report):
        if self.mode == BENCHMARK:
            self.bench.finished(report)
            return
        t = self.t
        if report is None:
            self.message(t("Stopped", "已停止"))
            return
        if report.get("error"):
            self.message(report["error"], RED)
            self.edit.point(report.get("line", 0), True)
            return
        if "timings" in report:
            data = report["timings"]
            a, b = data["original"], data["revised"]
            self.message(
                t(
                    "Built-in demo · 10,000 integers · median of 9 batches",
                    "内置示例 · 一万个整数 · 九批次的中位数",
                )
                + f"\n{t('Loop', '循环')}  {a:.1f} µs     {t('Comprehension', '推导式')}  {b:.1f} µs     {t('Time ratio', '耗时比')}  {a / b:.2f}×",
                PURPLE,
            )
            return
        if "pair" in report:
            pair = report["pair"]
            left = pair[0]
            if self.mode or left["error"]:
                self.edit.point(left["line"], bool(left["error"]))
            if self.mode == 1 and self.pair_style.currentIndex() == 2 and len(pair) == 2:
                self.port_edit.point(pair[1]["line"], bool(pair[1]["error"]))
            labels = [self.edit_title.text(), self.other_title.text()]
            text = "\n".join(
                f"{name}   ·   " + (r["error"] or r["output"].rstrip() or "∅")
                for name, r in zip(labels, pair)
            )
            error = any(r["error"] for r in pair)
            if any(r.get("clipped") for r in pair):
                text = t("Output limit reached", "输出达到上限") + "\n" + text
            elif len(pair) == 2 and not error:
                match = left["output"] == pair[1]["output"]
                text = (
                    t("Outputs match", "输出一致") + "\n" + text
                    if match
                    else t("Outputs differ", "输出不同") + "\n" + text
                )
            self.message(text, RED if error else INK)
            return
        checks = report["checks"]
        ok = sum(c["ok"] for c in checks)
        lines = [
            f"{ok}/{len(checks)} "
            + t("cases passed", "用例通过")
            + "   ·   "
            + self.goal_label()
            + (" ✓" if report["goal"] else t(" still missing", " 尚未使用"))
        ]
        first = next((c for c in checks if not c["ok"]), None)
        if first:
            lines.append(
                f"solve({first['args']})   →   {first['actual']}   ·   {t('Expected', '预期')} {first['expected']}"
            )
            if first["mutated"]:
                lines.append(t("The input changed.", "输入被修改。"))
        elif report["goal"]:
            self.completed.add(self.indices[3])
            self.list.currentItem().setText("✓   " + self.t(*self.lesson.title))
            self.score.setText(
                t(f"{len(self.completed)} / 20 refactored", f"已完成 {len(self.completed)} / 20 项重构")
            )
            self.save()
        self.message("\n".join(lines), RED if first else GREEN if report["goal"] else PURPLE)
