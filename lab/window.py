import json
import hashlib
import os
import tempfile
import sys
from pathlib import Path
from html import escape

from PyQt5.QtCore import QProcess, Qt, QTimer, QStandardPaths, QRectF
from PyQt5.QtGui import QIcon, QKeySequence, QPainter, QPixmap
from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QSizePolicy,
    QShortcut,
    QDialog,
    QScrollArea,
    QMenu,
    QProgressBar,
    QPlainTextEdit,
    QSlider,
    QFileDialog,
    QMessageBox,
)
from lab import theme
from lab.paint import (
    INK,
    MUTED,
    FAINT,
    PURPLE,
    WHITE,
    GREEN,
    RED,
    ORANGE,
    layout,
    Panels,
    label,
    btn,
    box,
    rule,
    mark,
    graphic,
    font,
)
from lab import __version__
from lab.editor import Editor
from lab.lessons import LESSONS, CHAPTERS, ADVANCED_START
from lab.guides import GUIDES
from lab.stretch import STRETCH, CASE_TIPS
from lab.execution import failure, LIMIT, OUT
from lab.alignment import first_difference
from lab.replay import TracePaths, locals_html
from lab.quiz import QUIZ, LESSON_OFFSET
from lab.problems import ProblemBank, reference_pair
from lab.internals import Internals
from lab.visuals import VisualLab
from lab.coach import Coach

LANGS = ("java", "python")
DEFAULT_JAVA = """public class Main {
    public static void main(String[] args) {
        String name = "world";
        System.out.println("Hello, " + name);
    }
}
"""
DEFAULT_PY = 'name = "world"\nprint(f"Hello, {name}")\n'
PREVIEWS = json.loads(Path(__file__).with_name("previews.json").read_text(encoding="utf-8"))


def badge(text, fg, bg, size=12):
    w = label(text, size, fg, 600)
    w.setStyleSheet(theme.css(f"background:{bg};color:{fg};border-radius:6px;padding:3px 8px;"))
    return w


def shrink(w):
    w.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    return w


def number_image(n, passed, active):
    pix = QPixmap(48, 48)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(theme.surface("#e0f6ed" if passed else PURPLE if active else "#eff2f7"))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(QRectF(1, 1, 46, 46), 12, 12)
    if passed:
        p.drawPixmap(6, 6, 36, 36, graphic("check", 18, GREEN))
    else:
        p.setFont(font(23, 600))
        p.setPen(theme.ink(WHITE if active else MUTED))
        p.drawText(pix.rect(), Qt.AlignCenter, str(n))
    p.end()
    pix.setDevicePixelRatio(2)
    return pix


class Lab(QMainWindow):
    def __init__(self, profile=None):
        super().__init__()
        self.profile = Path(profile or QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
        self.profile.mkdir(parents=True, exist_ok=True)
        self.file = self.profile / "progress.json"
        self.cn = False
        self.dark = False
        self.splits = {}
        self.index = 0
        self.drafts = {}
        self.passed = set()
        self.stretch_passed = set()
        self.stretch = False
        self.walk_at = None
        self.solved = set()
        if self.file.exists():
            try:
                s = json.loads(self.file.read_text(encoding="utf-8"))
                self.cn = bool(s["cn"])
                self.dark = s.get("dark") is True
                if isinstance(s.get("splits"), dict):
                    self.splits = {
                        k: v
                        for k, v in s["splits"].items()
                        if isinstance(v, list)
                        and len(v) == 2
                        and all(type(n) is int and 0 < n < 50000 for n in v)
                    }
                self.index = max(0, min(len(LESSONS) - 1, int(s["index"])))
                self.passed = {i for i in s["passed"] if isinstance(i, int) and 0 <= i < len(LESSONS)}
                self.stretch_passed = {
                    i for i in s.get("stretch_passed", []) if type(i) is int and 0 <= i < len(STRETCH)
                }
                self.solved = {i for i in s.get("solved", []) if isinstance(i, int) and 0 <= i < len(QUIZ)}
                self.drafts = {
                    k: v
                    for k, v in s["drafts"].items()
                    if isinstance(v, list) and len(v) == 3 and all(isinstance(t, str) for t in v)
                }
            except (ValueError, KeyError, TypeError, AttributeError):
                pass
        self.setWindowTitle("Java2Python Lab")
        self.setWindowIcon(QIcon(graphic("brand", 64)))
        self.setMinimumSize(1090, 690)
        self.resize(1510, 910)
        self.tab = 0
        self.in_bank = False
        self.internals_open = False
        self.visual_open = False
        self.coach_open = False
        self.trace_source = None
        self.link = 0
        self.opened = {self.index // 4}
        if self.index < 4:
            self.opened.add(1)
        self.results = {}
        self.codes = {}
        self.jobs = {}
        self.guard = True
        self.path = []
        self.paths = TracePaths()
        self.watches = {lang: [] for lang in LANGS}
        self.autosave = QTimer(self, interval=480, singleShot=True)
        self.autosave.timeout.connect(self.persist)
        self.player = QTimer(self, interval=510)
        self.player.timeout.connect(self.forward)
        self.make_ui()
        self.enter()
        for key, fn in [
            ("F5", self.run),
            ("F1", self.guide),
            ("Ctrl+Return", self.run),
            ("F9", lambda: self.step(-1)),
            ("F10", lambda: self.step(1)),
            ("F6", self.play),
            ("Ctrl+S", self.export_active),
            ("Escape", self.cancel),
        ]:
            QShortcut(QKeySequence(key), self, activated=fn)

    def t(self, en, zh):
        return zh if self.cn else en

    def text(self, pair):
        return pair[int(self.cn)]

    def make_ui(self):
        self.guard = True
        theme.DARK = self.dark
        app = QApplication.instance()
        style = theme.stylesheet()
        if app.styleSheet() != style:
            app.setStyleSheet(style)
        self.edits = {}
        self.outputs = {}
        self.vars = {}
        self.pills = {}
        self.single = {}
        self.counter = {}
        self.watch_buttons = {}
        self.filenames = {}
        self.modes = []
        self.chapters = []
        self.lessons = []
        root = QWidget()
        self.setCentralWidget(root)
        stack = layout(root, True)
        header = self.header = box(stack, "top", False, 10, (23, 0, 24, 0))
        header.parentWidget().setFixedHeight(72)
        header.addWidget(mark("brand", 36))
        self.brand = brand = label("Java2Python Lab", 21, INK, 700)
        brand.setTextFormat(Qt.RichText)
        brand.setText(theme.css('Java2Python <span style="color:#6347d9">Lab</span>'))
        header.addWidget(brand)
        header.addStretch()
        modes = box(header, "toolbar", False, 2, (4, 4, 4, 4))
        modes.parentWidget().setFixedHeight(42)
        for i, (symbol, name) in enumerate(
            [
                ("book", self.t("Learn", "学习")),
                ("target", self.t("Practice", "练习")),
                ("code", self.t("Playground", "自由编程")),
                ("lab", self.t("Problems", "题库")),
                ("path", self.t("Internals", "底层原理")),
                ("visual", self.t("Visualize", "可视化")),
                ("bulb", self.t("Coach", "教练")),
            ]
        ):
            b = btn("  " + name, symbol, "nav")
            b.setCheckable(True)
            b.clicked.connect(lambda _, k=i: self.navigate(tab=k))
            self.modes.append(b)
            modes.addWidget(b)
        header.addStretch()
        self.theme_btn = btn(
            sym="sun" if self.dark else "moon",
            hint=(self.t("Light mode", "浅色模式") if self.dark else self.t("Dark mode", "深色模式")),
        )
        self.theme_btn.clicked.connect(self.toggle_theme)
        header.addWidget(self.theme_btn)
        language = btn(
            " " + self.t("English", "简体中文"), "globe", "plain", self.t("Switch to Chinese", "切换为英语")
        )
        language.clicked.connect(self.translate)
        header.addWidget(language)
        help_btn = btn(sym="help", hint=self.t("Guide and shortcuts  ·  F1", "指南与快捷键  ·  F1"))
        help_btn.clicked.connect(self.guide)
        header.addWidget(help_btn)
        header.addSpacing(5)
        self.start = btn("", "run", "primary", c=WHITE)
        self.start.setFixedHeight(40)
        self.start.clicked.connect(self.run)
        header.addWidget(self.start)
        self.classroom = QWidget()
        stack.addWidget(self.classroom, 1)
        body = layout(self.classroom)
        self.sidebar(body)
        workspace = layout(vertical=True, gap=15, pad=(24, 18, 24, 19))
        body.addLayout(workspace, 1)
        self.workspace = workspace
        self.heading(workspace)
        self.columns = Panels(self, "editors")
        workspace.addWidget(self.columns, 1)
        for lang in LANGS:
            self.editor_panel(lang)
        self.execution_bar(workspace)
        self.advice(workspace)
        self.bank = ProblemBank(self)
        stack.addWidget(self.bank, 1)
        self.bank.hide()
        self.inside = Internals(self)
        stack.addWidget(self.inside, 1)
        self.inside.hide()
        self.visual = VisualLab(self)
        stack.addWidget(self.visual, 1)
        self.visual.hide()
        self.coach = Coach(self)
        stack.addWidget(self.coach, 1)
        self.coach.hide()
        self.fit()
        self.guard = False

    def sidebar(self, body):
        side = box(body, "side", True, 0)
        self.side = side.parentWidget()
        stats = layout(vertical=True, gap=11, pad=(21, 24, 20, 14))
        side.addLayout(stats)
        title = layout(gap=5)
        stats.addLayout(title)
        self.path_title = label("", 17, INK, 700)
        title.addWidget(self.path_title)
        title.addStretch()
        self.done_count = badge("", PURPLE, "#f0ecff")
        title.addWidget(self.done_count)
        self.progress = QProgressBar()
        self.progress.setRange(0, len(LESSONS))
        self.progress.setFixedHeight(6)
        self.progress.setTextVisible(False)
        stats.addWidget(self.progress)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        side.addWidget(scroll, 1)
        inside = QWidget()
        inside.setStyleSheet(theme.css("QWidget#chapters{background:#fff}"))
        inside.setObjectName("chapters")
        scroll.setWidget(inside)
        listing = layout(inside, True, 4, (12, 1, 12, 12))
        self.scroller = scroll
        for i, chapter in enumerate(CHAPTERS):
            group = btn(self.text(chapter).replace("&", "&&"), kind="chapter")
            group.setFixedHeight(38)
            group.clicked.connect(lambda _, k=i: self.fold(k))
            listing.addWidget(group)
            self.chapters.append(group)
            for k in range(4 * i, 4 * i + 4):
                b = btn("  " + self.text(LESSONS[k].title).replace("&", "&&"), kind="lesson")
                b.setIconSize(graphic("brand", 12).size())
                b.setFixedHeight(39)
                b.setCheckable(True)
                b.clicked.connect(lambda _, n=k: self.navigate(index=n, tab=0 if self.tab == 2 else self.tab))
                listing.addWidget(b)
                self.lessons.append(b)
        listing.addStretch()
        rule(side)
        foot = layout(vertical=True, gap=2, pad=(13, 10, 13, 12))
        side.addLayout(foot)
        self.quiz_button = btn("", "lab", "link", c=PURPLE)
        self.quiz_button.clicked.connect(lambda: self.quiz())
        foot.addWidget(self.quiz_button)
        ref = btn("  " + self.t("Quick reference", "语法速查"), "book", "secondary", c=PURPLE)
        ref.clicked.connect(self.reference)
        foot.addWidget(ref)

    def heading(self, workspace):
        row = layout(gap=6)
        workspace.addLayout(row)
        titles = layout(vertical=True, gap=3)
        row.addLayout(titles, 1)
        self.kicker = label("", 11, PURPLE, 700)
        self.title = label("", 26, INK, 700)
        self.sub = shrink(label("", 14, MUTED))
        for w in (self.kicker, self.title, self.sub):
            titles.addWidget(w)
        self.sub.setWordWrap(True)
        self.port_btn = btn(
            self.t("Compare styles", "对比写法"),
            kind="secondary",
            hint=self.t("Compare both Python versions in Coach", "在教练中对比两种 Python 写法"),
        )
        self.port_btn.clicked.connect(lambda: self.coach.compare_lesson(self.index))
        row.addWidget(self.port_btn)
        self.walk_btn = btn(self.t("Walkthrough", "分步讲解"), "book", "secondary", c=PURPLE)
        self.walk_btn.clicked.connect(self.toggle_walk)
        row.addWidget(self.walk_btn)
        levels = box(row, "toolbar", False, 2, (3, 3, 3, 3))
        self.level_bar = levels.parentWidget()
        self.level_bar.setFixedHeight(39)
        self.level_buttons = []
        for i, title in enumerate((self.t("Core", "基础"), self.t("Stretch", "进阶"))):
            button = btn(title, kind="nav")
            button.setCheckable(True)
            button.clicked.connect(lambda _, advanced=bool(i): self.set_level(advanced))
            levels.addWidget(button)
            self.level_buttons.append(button)
        self.stdin_button = btn(
            " " + self.t("Input", "输入"),
            "input",
            "secondary",
            self.t("Shared standard input", "共享标准输入"),
        )
        self.stdin_button.clicked.connect(self.input_dialog)
        row.addWidget(self.stdin_button)
        row.addSpacing(6)
        self.prev = btn(sym="left", kind="secondary", hint=self.t("Previous lesson", "上一课"))
        self.next = btn(sym="right", kind="secondary", hint=self.t("Next lesson", "下一课"))
        self.prev.clicked.connect(lambda: self.navigate(index=self.index - 1))
        self.next.clicked.connect(lambda: self.navigate(index=self.index + 1))
        for w in [self.prev, self.next]:
            w.setFixedSize(36, 36)
            row.addWidget(w)

    def editor_panel(self, lang):
        t = self.t
        java = lang == "java"
        pane = box(self.columns, stretch=1)
        bar = layout(gap=8, pad=(15, 9, 11, 9))
        pane.addLayout(bar)
        bar.addWidget(mark(lang, 25))
        bar.addWidget(label("Java" if java else "Python", 16, INK, 600))
        bar.addWidget(badge("17" if java else "3.10", MUTED, "#eef1f7", 11))
        bar.addSpacing(5)
        filename = self.filenames[lang] = label("Main.java" if java else "main.py", 12, FAINT, mono=True)
        bar.addWidget(filename)
        bar.addStretch()
        actions = [
            ("run", t("Run this side", "运行单侧"), lambda: self.run_one(lang)),
            ("copy", t("Copy code", "复制代码"), lambda: self.copy(lang)),
            ("more", t("Open, export or reset", "打开、导出或重置"), lambda: self.options(lang)),
        ]
        for sym, tip, handler in actions:
            b = btn(sym=sym, hint=tip, c=GREEN if sym == "run" else MUTED)
            b.setFixedSize(27, 28)
            b.clicked.connect(handler)
            bar.addWidget(b)
            if sym == "run":
                self.single[lang] = b
        rule(pane)
        edit = self.edits[lang] = Editor(java, replay=True)
        edit.numbers.setCursor(Qt.PointingHandCursor)
        edit.numbers.setToolTip(
            t("Click a line number or press F8 to pause replay here", "点击行号或按 F8 在此暂停回放")
        )
        edit.textChanged.connect(lambda: self.edited(lang))
        pane.addSpacing(8)
        pane.addWidget(edit, 1)
        pane.addSpacing(4)
        rule(pane)
        out = layout(gap=9, pad=(15, 8, 10, 8))
        pane.addLayout(out)
        out.addWidget(label(t("Output", "输出"), 13, MUTED, 600))
        out.addWidget(label("›", 17, FAINT))
        value = self.outputs[lang] = shrink(label("", 14, INK, 600, True))
        out.addWidget(value, 1)
        more = btn(sym="more", hint=t("Full output and errors", "查看完整输出和错误"))
        more.clicked.connect(lambda: self.output_dialog(lang))
        more.setFixedSize(27, 26)
        out.addWidget(more)

    def execution_bar(self, workspace):
        t = self.t
        area = box(workspace)
        bar = layout(gap=7, pad=(16, 10, 15, 10))
        area.addLayout(bar)
        bar.addWidget(mark("trace", 20, PURPLE))
        bar.addWidget(label(t("Execution trace", "执行轨迹"), 15, INK, 600))
        bar.addSpacing(6)
        self.sync = btn(
            "",
            "diff",
            "link",
            t("Cycle linked, Java or Python stepping", "切换联动、Java 或 Python 单步执行"),
            PURPLE,
        )
        self.sync.clicked.connect(self.change_link)
        bar.addWidget(self.sync)
        self.rewind = btn(sym="reset", hint=t("Rewind", "回到开始"))
        self.back = btn(sym="prev", hint=t("Previous step  ·  F9", "上一步  ·  F9"))
        self.go = btn(sym="run", kind="primary", hint=t("Play or pause  ·  F6", "播放或暂停  ·  F6"), c=WHITE)
        self.go.setFixedSize(38, 32)
        self.forward_btn = btn(sym="next", hint=t("Next step  ·  F10", "下一步  ·  F10"))
        self.rewind.clicked.connect(lambda: self.seek(0))
        self.back.clicked.connect(lambda: self.step(-1))
        self.go.clicked.connect(self.play)
        self.forward_btn.clicked.connect(lambda: self.step(1))
        for w in (self.rewind, self.back, self.go, self.forward_btn):
            bar.addWidget(w)
        self.track = QSlider(Qt.Horizontal)
        self.track.setCursor(Qt.PointingHandCursor)
        self.track.valueChanged.connect(self.seek)
        bar.addWidget(self.track, 1)
        self.position = label("", 13, MUTED, 600, True)
        self.position.setAlignment(Qt.AlignCenter)
        self.position.setMinimumWidth(65)
        bar.addWidget(self.position)
        self.compare = btn("", "check", "secondary", c=GREEN)
        self.compare.clicked.connect(self.compare_dialog)
        bar.addWidget(self.compare)
        rule(area)
        row = layout()
        area.addLayout(row)
        for i, lang in enumerate(LANGS):
            if i:
                rule(row, True)
            col = layout(vertical=True, gap=4, pad=(18, 10, 16, 10))
            row.addLayout(col, 1)
            toprow = layout(gap=8)
            col.addLayout(toprow)
            toprow.addWidget(mark(lang, 17))
            toprow.addWidget(
                label(
                    t("Java locals", "Java 局部变量") if not i else t("Python locals", "Python 局部变量"),
                    13,
                    INK,
                    600,
                )
            )
            self.counter[lang] = label("", 12, MUTED, mono=True)
            self.counter[lang].setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            watch = self.watch_buttons[lang] = btn(
                t("Watch", "监视"), kind="link", hint=t("Pin recorded variables", "置顶录制的变量")
            )
            watch.setFixedHeight(24)
            watch.setMinimumWidth(88 if not self.cn else 75)
            watch.clicked.connect(lambda _, k=lang: self.watch_menu(k))
            toprow.addWidget(watch)
            self.counter[lang].setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            toprow.addWidget(self.counter[lang], 1)
            view = self.vars[lang] = theme.Browser()
            view.document().setDocumentMargin(0)
            view.setFont(font(13, mono=True))
            view.setFixedHeight(73)
            view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            view.setToolTip(t("Values immediately before the highlighted line", "高亮行执行前的变量值"))
            col.addWidget(view)

    def advice(self, workspace):
        panel = box(workspace, "tip", False, 12, (14, 10, 14, 10))
        panel.addWidget(mark("bulb", 23, PURPLE))
        text = layout(vertical=True, gap=1)
        panel.addLayout(text, 1)
        self.tip_head = label("", 14, PURPLE, 600)
        self.tip_head.setWordWrap(True)
        self.tip_body = label("", 13, "#49446f")
        self.tip_body.setTextFormat(Qt.PlainText)
        self.tip_body.setWordWrap(True)
        text.addWidget(self.tip_head)
        text.addWidget(self.tip_body)
        self.walk_back = btn(sym="left", kind="secondary", hint=self.t("Previous stop", "上一处"))
        self.walk_next = btn(kind="secondary")
        self.walk_back.clicked.connect(lambda: self.show_stop(self.walk_at - 1))
        self.walk_next.clicked.connect(self.next_stop)
        panel.addWidget(self.walk_back)
        panel.addWidget(self.walk_next)
        self.challenge = btn(kind="link")
        self.challenge.clicked.connect(self.tip_action)
        panel.addWidget(self.challenge)

    def fit(self):
        if hasattr(self, "inside"):
            self.inside.fit()
        compact = self.width() < 1440
        self.brand.setVisible(self.width() >= 1340)
        self.brand.setFont(font(18 if compact else 21, 700))
        self.header.setSpacing(6 if compact else 10)
        self.header.setContentsMargins(12 if compact else 23, 0, 12 if compact else 24, 0)
        if getattr(self, "compact", None) != compact or self.modes[0].property("small") is None:
            self.compact = compact
            for b in self.modes:
                b.setProperty("small", compact)
                b.setStyleSheet("QPushButton#nav{padding:6px 4px;}" if compact else "")
        if hasattr(self, "bank"):
            self.bank.fit()
        narrow = self.width() < 1320
        short = self.height() < 820
        self.side.setFixedWidth(218 if narrow else 252)
        self.workspace.setSpacing(10 if short else 15)
        self.workspace.setContentsMargins(
            15 if narrow else 23, 10 if short else 18, 15 if narrow else 23, 12 if short else 18
        )
        self.title.setFont(font(22 if short else 26, 700))
        for edit in self.edits.values():
            edit.size_font(13 if narrow or short else 15 if self.width() > 1460 else 14)
        for area in self.vars.values():
            area.setFixedHeight(61 if short else 75)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "side") and self.vars:
            self.fit()

    @property
    def lesson(self):
        return (STRETCH if self.advanced else LESSONS)[self.index]

    @property
    def advanced(self):
        return self.tab == 1 and self.stretch

    @property
    def progress_set(self):
        return self.stretch_passed if self.advanced else self.passed

    def set_level(self, advanced):
        if self.stretch == advanced:
            self.level_buttons[int(advanced)].setChecked(True)
            return
        self.cancel()
        self.persist()
        self.stretch = advanced
        self.enter()

    def key(self):
        if self.trace_source and "submission" in self.trace_source:
            return None
        if self.trace_source:
            return f"trace.{self.trace_source['id']}"
        if self.advanced:
            return f"stretch.{self.index}"
        return "sandbox" if self.tab == 2 else f"{self.tab}.{self.index}"

    def default(self):
        if self.trace_source and "submission" in self.trace_source:
            return self.trace_source["programs"]
        if self.trace_source:
            return reference_pair(self.trace_source)
        if self.tab == 2:
            return [DEFAULT_JAVA, DEFAULT_PY, ""]
        return [self.lesson.java, self.lesson.practice if self.tab else self.lesson.python, ""]

    def value(self):
        return [self.edits[k].toPlainText() for k in LANGS] + [self.stdin]

    def persist(self):
        if self.guard:
            return
        key = self.key()
        if key is None:
            self.trace_source["scratch"] = self.value()
        elif self.value() == self.default():
            self.drafts.pop(key, None)
        else:
            self.drafts[key] = self.value()
        data = dict(
            cn=self.cn,
            dark=self.dark,
            splits=self.splits,
            index=self.index,
            passed=sorted(self.passed),
            stretch_passed=sorted(self.stretch_passed),
            solved=sorted(self.solved),
            drafts=self.drafts,
        )
        try:
            tmp = self.file.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.file)
        except OSError:
            self.setWindowTitle(
                self.t("Java2Python Lab · Could not save draft", "Java2Python Lab · 保存草稿失败")
            )

    def update_modes(self):
        tab = (
            6
            if self.coach_open
            else 5
            if self.visual_open
            else 4
            if self.internals_open
            else 3
            if self.in_bank
            else self.tab
        )
        for i, b in enumerate(self.modes):
            b.setChecked(i == tab)
            b.setIcon(
                QIcon(
                    graphic(
                        ["book", "target", "code", "lab", "path", "visual", "bulb"][i],
                        18,
                        PURPLE if i == tab else MUTED,
                    )
                )
            )

    def open_bank(self):
        self.navigate(tab=3)

    def open_internals(self):
        self.navigate(tab=4)

    def open_visual(self):
        self.navigate(tab=5)

    def open_coach(self):
        self.navigate(tab=6)

    def trace_problem(self, p):
        self.navigate(tab=2, trace=p)
        if self.value() == self.default():
            self.run()

    def navigate(self, index=None, tab=None, trace=None):
        if (
            (tab == 3 and self.in_bank)
            or (tab == 4 and self.internals_open)
            or (tab == 5 and self.visual_open)
            or (tab == 6 and self.coach_open)
        ):
            self.update_modes()
            return
        self.cancel()
        self.persist()
        if self.in_bank:
            self.bank.save()
        if self.internals_open:
            self.inside.save()
        if self.visual_open:
            self.visual.save()
        if self.coach_open:
            self.coach.save()
        self.in_bank = tab == 3
        self.internals_open = tab == 4
        self.visual_open = tab == 5
        self.coach_open = tab == 6
        self.classroom.setVisible(tab not in (3, 4, 5, 6))
        self.bank.setVisible(self.in_bank)
        self.inside.setVisible(self.internals_open)
        self.visual.setVisible(self.visual_open)
        self.coach.setVisible(self.coach_open)
        if tab in (3, 4, 5, 6):
            self.update_modes()
            self.set_run()
            return
        self.trace_source = trace
        if index is not None:
            self.index = max(0, min(index, len(LESSONS) - 1))
            self.opened.add(self.index // 4)
        if tab is not None:
            self.tab = tab
            if tab == 0:
                self.stretch = False
        self.enter()

    def translate(self):
        self.cn = not self.cn
        self.rebuild()

    def toggle_theme(self):
        self.dark = not self.dark
        self.rebuild()

    def rebuild(self):
        self.stop()
        was_coach = self.coach_open
        coach_state = self.coach.session()
        self.coach.save()
        self.coach_open = False
        was_visual = self.visual_open
        visual_state = self.visual.session()
        self.visual.save()
        replay_position = self.track.value()
        points = {
            k: [n for n in range(1, edit.blockCount() + 1) if edit.has_breakpoint(n)]
            for k, edit in self.edits.items()
        }
        self.cancel()
        self.bank.save()
        self.inside.save()
        was_inside = self.internals_open
        self.internals_open = False
        memory, custom = self.inside.memory, self.inside.custom
        grain = self.inside.board.grain.currentIndex()
        speed = self.inside.board.speed.currentIndex()
        report = self.inside.result
        recorded, view, pos = self.inside.recorded, self.inside.view, self.inside.track.value()
        was_bank = self.in_bank
        self.in_bank = False
        filters = [w.currentIndex() for w in (self.bank.difficulty, self.bank.status, self.bank.topic)]
        query = self.bank.search.text()
        page = self.bank.page
        result, case = self.bank.result, self.bank.cases.currentIndex()
        self.visual_open = False
        self.persist()
        self.make_ui()
        self.coach.restore(coach_state)
        self.visual.restore(visual_state)
        self.enter(keep=True)
        for k, lines in points.items():
            for line in lines:
                self.edits[k].toggle_breakpoint(self.edits[k].document().findBlockByNumber(line - 1))
        self.seek(replay_position)
        for w, i in zip((self.bank.difficulty, self.bank.status, self.bank.topic), filters):
            w.setCurrentIndex(i)
        self.bank.search.setText(query)
        self.bank.show_page(page)
        if result:
            self.bank.result = result
            self.bank.display_result()
        self.bank.cases.setCurrentIndex(case)
        if was_bank:
            self.open_bank()
        if custom:
            self.inside.open_memory()
        if memory:
            self.inside.board.grain.setCurrentIndex(grain)
            self.inside.board.speed.setCurrentIndex(speed)
            self.inside.show_memory(True)
        if report:
            self.inside.result = report
            self.inside.recorded = recorded
            self.inside.init_trace()
            if memory:
                self.inside.board.set_report(report, pos)
            self.inside.display(view)
            self.inside.track.setValue(pos)
            if memory:
                self.inside.memory_seek(pos)
        if was_inside:
            self.open_internals()
        if was_visual:
            self.open_visual()
        if was_coach:
            self.open_coach()

    def fold(self, i):
        self.opened.symmetric_difference_update({i})
        self.sidebar_state()

    def sidebar_state(self):
        self.quiz_button.setText(
            "  " + self.t("Predict outputs", "预测输出") + f"    {len(self.solved)}/{len(QUIZ)}"
        )
        self.path_title.setText(
            self.t("Stretch goals", "进阶练习") if self.advanced else self.t("Learning path", "学习路径")
        )
        self.progress.setValue(len(self.progress_set))
        self.done_count.setText(f"{len(self.progress_set)} / {len(LESSONS)}")
        for i, b in enumerate(self.chapters):
            b.setIcon(QIcon(graphic("down" if i in self.opened else "right", 16)))
        for i, b in enumerate(self.lessons):
            active = self.index == i and self.tab != 2
            b.setVisible(i // 4 in self.opened)
            b.setChecked(active)
            topic = (STRETCH if self.advanced else LESSONS)[i]
            b.setText("  " + self.text(topic.title).replace("&", "&&"))
            b.setToolTip(self.text(topic.summary))
            b.setIcon(QIcon(number_image(i + 1, i in self.progress_set, active)))

    def enter(self, keep=False):
        self.guard = True
        if not keep:
            self.walk_at = None
            self.link = 0
            self.watches = {lang: [] for lang in LANGS}
        own_java = self.trace_source and self.trace_source.get("submission") == "java"
        self.filenames["java"].setText("Solution.java" if own_java else "Main.java")
        self.sidebar_state()
        self.update_modes()
        play = self.tab == 2
        t = self.t
        self.walk_btn.setVisible(self.tab == 0)
        self.port_btn.setVisible(self.tab == 0 and self.index >= ADVANCED_START)
        self.level_bar.setVisible(self.tab == 1)
        for i, button in enumerate(self.level_buttons):
            button.setChecked(i == int(self.advanced))
        self.kicker.setText(
            t("PLAYGROUND", "自由编程")
            if play
            else t(f"LESSON {self.index + 1:02}   /   ", f"第 {self.index + 1:02} 课   /   ")
            + self.text(CHAPTERS[self.index // 4]).upper()
        )
        self.title.setText(t("Compare your code", "比较你的代码") if play else self.text(self.lesson.title))
        if self.advanced:
            self.kicker.setText(
                t(f"STRETCH {self.index + 1:02}   /   ", f"进阶 {self.index + 1:02}   /   ")
                + self.text(LESSONS[self.index].title).upper()
            )
        self.sub.setText(
            t(
                "Write two programs and compare their output on the same input.",
                "编写两个程序，使用相同输入比较输出。",
            )
            if play
            else self.text(self.lesson.summary)
        )
        if self.trace_source:
            self.kicker.setText(t("SOLUTION TRACE   /   EXAMPLE 1", "题解对比   /   示例 1"))
            name = self.bank.name(self.trace_source)
            self.title.setText(
                self.title.fontMetrics().elidedText(name, Qt.ElideRight, max(430, self.width() - 580))
            )
            self.title.setToolTip(name)
            self.sub.setText(
                t(
                    "Edits here are saved separately. Select Problems to return to your submission.",
                    "此处的修改单独保存。点击「题库」返回答题页面。",
                )
            )
            if "submission" in self.trace_source:
                lang = self.trace_source["submission"].title()
                case = self.bank.case_name(self.trace_source["case_index"])
                self.kicker.setText(
                    t(
                        f"{case}   /   YOUR {lang.upper()} vs REFERENCE",
                        f"{case}   /   你的 {lang} 与参考题解",
                    )
                )
                self.sub.setText(
                    t(
                        "Temporary copy. Return to Problems to edit your submission.",
                        "临时副本。请返回题库修改提交代码。",
                    )
                )
        else:
            self.title.setToolTip("")
        self.prev.setVisible(not play)
        self.next.setVisible(not play)
        self.prev.setEnabled(self.index > 0)
        self.next.setEnabled(self.index < len(LESSONS) - 1)
        texts = self.drafts.get(self.key(), self.default())
        if self.key() is None:
            texts = self.trace_source.get("scratch", texts)
        self.stdin = texts[2]
        self.stdin_label()
        for j, lang in enumerate(LANGS):
            self.edits[lang].setPlainText(texts[j])
        if not keep:
            self.results = {}
            self.codes = {}
        if not play and not self.stdin and not self.advanced:
            entry = PREVIEWS[self.index]
            digest = hashlib.sha256((self.lesson.java + self.lesson.python).encode()).hexdigest()
            for lang, code in zip(LANGS, [self.lesson.java, self.lesson.python]):
                if lang in self.results or digest != entry["hash"]:
                    continue
                if self.edits[lang].toPlainText() == code and (lang == "java" or self.tab == 0):
                    self.results[lang] = entry[lang]
                    self.codes[lang] = code
        self.guard = False
        self.set_run()
        self.refresh(preview=not play)
        if not play:
            QTimer.singleShot(0, lambda: self.scroller.ensureWidgetVisible(self.lessons[self.index], 0, 30))

    def stdin_label(self):
        self.stdin_button.setText(" " + self.t("Input", "输入") + (" •" if self.stdin else ""))
        self.stdin_button.setToolTip(self.stdin[:220] or self.t("Shared standard input", "共享标准输入"))

    def set_run(self):
        busy = (
            bool(self.inside.job)
            if self.internals_open
            else bool(self.bank.job)
            if self.in_bank
            else bool(self.jobs)
        )
        title = (
            self.t("Stop", "停止")
            if busy
            else self.coach.run_label()
            if self.coach_open
            else self.t("Run    F5", "运行    F5")
            if self.visual_open
            else self.t("Run && trace    F5", "运行并追踪    F5")
            if self.internals_open
            else self.t("Check code    F5", "检查代码    F5")
            if self.in_bank
            else self.t("Check answer    F5", "检查答案    F5")
            if self.tab == 1
            else self.t("Run both    F5", "同时运行    F5")
        )
        self.start.setText(" " + title)
        self.start.setIcon(QIcon(graphic("pause" if busy else "run", 18, WHITE)))
        for b in self.single.values():
            b.setEnabled(not busy)

    def edited(self, lang):
        if self.guard:
            return
        self.walk_at = None
        self.autosave.start()
        self.stop()
        if self.results.pop(lang, None) is not None:
            self.codes.pop(lang, None)
            self.refresh()
        elif not self.jobs:
            self.outputs[lang].setText(self.t("Run to update", "运行后更新"))

    def stop(self):
        self.player.stop()
        self.go.setIcon(QIcon(graphic("run", 18, WHITE)))

    def play(self):
        if self.coach_open:
            return
        if self.visual_open:
            self.visual.play()
            return
        if self.internals_open:
            self.inside.play()
            return
        if self.in_bank:
            return
        if self.player.isActive():
            self.stop()
        elif self.path:
            if self.track.value() >= self.track.maximum():
                self.seek(0)
            self.player.start()
            self.go.setIcon(QIcon(graphic("pause", 18, WHITE)))

    def forward(self):
        if self.track.value() >= self.track.maximum():
            self.stop()
        else:
            index = self.track.value() + 1
            self.seek(index, auto=True)
            for lang, previous, current in zip(LANGS, self.path[index - 1], self.path[index]):
                if current >= 0 and current != previous:
                    line = self.results[lang]["steps"][current][0]
                    if self.edits[lang].has_breakpoint(line):
                        self.stop()
                        break

    def step(self, delta):
        if self.coach_open:
            return
        if self.visual_open:
            self.visual.step(delta)
            return
        if self.internals_open:
            self.inside.step(delta)
            return
        if self.in_bank:
            return
        self.seek(self.track.value() + delta)

    def change_link(self):
        self.link = (self.link + 1) % 3
        self.sequence()

    def watch_menu(self, lang):
        self.stop()
        menu = QMenu(self)
        steps = self.results.get(lang, {}).get("steps", [])
        names = {name for _, _, items in steps for name, _, _ in items}
        watched = self.watches[lang]
        for name in [*watched, *sorted(names.difference(watched))]:
            action = menu.addAction(name)
            action.setCheckable(True)
            action.setChecked(name in watched)
            action.triggered.connect(lambda _, key=name: self.toggle_watch(lang, key))
        anchor = self.watch_buttons[lang]
        menu.exec_(anchor.mapToGlobal(anchor.rect().bottomLeft()))
        menu.deleteLater()

    def toggle_watch(self, lang, name):
        watched = self.watches[lang]
        if name in watched:
            watched.remove(name)
        else:
            watched.append(name)
        self.seek(self.track.value())

    def sequence(self, preview=False):
        self.stop()
        js, ps = [self.results.get(k, {}).get("steps", []) for k in LANGS]
        self.path = self.paths.sequence(self.link, self.value(), js, ps)
        self.sync.setText(" " + [self.t("Linked", "联动"), "Java", "Python"][self.link])
        enabled = bool(self.path)
        for w in (self.go, self.back, self.forward_btn, self.track, self.rewind):
            w.setEnabled(enabled)
        self.track.blockSignals(True)
        self.track.setRange(0, max(0, len(self.path) - 1))
        self.track.blockSignals(False)
        at = 0
        if (
            self.path
            and js
            and ps
            and not self.link
            and not (self.trace_source and "submission" in self.trace_source)
        ):
            if self.index == 0 and preview and len(self.path) > 10:
                at = 10
            else:
                best = max(
                    (min(len(js[i][2]), len(ps[j][2])) if i >= 0 and j >= 0 else 0, k)
                    for k, (i, j) in enumerate(self.path)
                )
                at = best[1] if best[0] else 0
        self.seek(at)

    def seek(self, k, auto=False):
        if not auto:
            self.stop()
        k = max(0, min(k, len(self.path) - 1))
        self.track.blockSignals(True)
        self.track.setValue(k)
        self.track.blockSignals(False)
        self.position.setText(f"{k + 1 if self.path else 0} / {len(self.path)}")
        pair = self.path[k] if self.path else (-1, -1)
        for pos, lang in enumerate(LANGS):
            data = self.results.get(lang)
            view = self.vars[lang]
            counter = self.counter[lang]
            ed = self.edits[lang]
            n = pair[pos]
            watched = self.watches[lang]
            button = self.watch_buttons[lang]
            button.setText(self.t("Watch", "监视") + (f" ({len(watched)})" if watched else ""))
            button.setEnabled(bool(data and n >= 0 and (watched or any(s[2] for s in data["steps"]))))
            if not data or n < 0:
                counter.setText("")
                ed.point(data.get("line", 0) if data else 0, True)
                view.setPlainText(
                    (data.get("error") or self.t("No active step", "未选择步骤"))
                    if data
                    else self.t("Run to inspect local variables.", "运行后查看局部变量。")
                )
                continue
            steps = data["steps"]
            line, method, _ = steps[n]
            error = data["error"] and n == len(steps) - 1
            ed.point(data["line"] if error and data["line"] else line, bool(error))
            counter.setText(
                f"{method[:18]}   ·   {self.t('Ln', '行')} {line}"
                + (f"   {LIMIT}+" if data.get("trace_clipped") else "")
            )
            counter.setToolTip(counter.text())
            view.setHtml(locals_html(steps, n, watched, self.t))
        if self.walk_at is not None:
            self.walk_caption()

    def walk_controls(self):
        t = self.t
        ready = (
            self.tab == 0
            and not self.jobs
            and self.value() == self.default()
            and all(self.results.get(lang, {}).get("steps") for lang in LANGS)
        )
        if not ready:
            self.walk_at = None
        active = self.walk_at is not None
        self.walk_btn.setEnabled(bool(ready))
        self.walk_btn.setText("  " + (t("End guide", "退出讲解") if active else t("Walkthrough", "分步讲解")))
        self.walk_btn.setToolTip(
            t("Follow the recorded example", "跟随录制的示例")
            if ready
            else t("Available on the original code and input", "仅适用于原始代码和输入")
        )
        self.walk_back.setVisible(active)
        self.walk_next.setVisible(active)
        if active:
            self.walk_caption()

    def toggle_walk(self):
        if self.walk_at is None:
            self.show_stop(0)
        else:
            self.walk_at = None
            self.walk_controls()
            self.tip_head.setText(self.t("Python insight", "Python 要点"))
            self.tip_body.setText(self.text(self.lesson.insight))

    def show_stop(self, index):
        stop = GUIDES[self.index].stops[index]
        if self.link:
            self.link = 0
            self.sequence()
        steps = self.results["python"]["steps"]
        if stop.event >= len(steps) or steps[stop.event][0] != stop.line:
            self.walk_at = None
            self.walk_controls()
            self.tip_body.setText(
                self.t("This trace differs from the recorded lesson.", "当前轨迹与录制示例不同。")
            )
            return
        self.walk_at = index
        self.seek(next(k for k, (_, py) in enumerate(self.path) if py == stop.event))
        self.walk_controls()

    def walk_caption(self):
        t = self.t
        stops = GUIDES[self.index].stops
        index = self.walk_at
        stop = stops[index]
        self.walk_back.setEnabled(index > 0)
        if not self.path or self.path[self.track.value()][1] != stop.event:
            self.walk_next.setText(t("Return to stop", "返回讲解处"))
            self.tip_head.setText(t("Exploring the trace", "自由查看轨迹"))
            self.tip_body.setText(
                t("Resume the walkthrough to revisit the recorded values.", "返回讲解处可查看对应的变量值。")
            )
            return
        self.walk_next.setText(
            t("Predict output", "预测输出") if index == len(stops) - 1 else t("Next stop", "下一处")
        )
        title = t(
            f"Walkthrough {index + 1}/{len(stops)}   ·   Python line {stop.line}",
            f"分步讲解 {index + 1}/{len(stops)}   ·   Python 第 {stop.line} 行",
        )
        self.tip_head.setText(title)
        self.tip_body.setText(self.text(stop.text))

    def next_stop(self):
        if self.path[self.track.value()][1] != GUIDES[self.index].stops[self.walk_at].event:
            self.show_stop(self.walk_at)
        elif self.walk_at + 1 < len(GUIDES[self.index].stops):
            self.show_stop(self.walk_at + 1)
        else:
            self.quiz(LESSON_OFFSET + self.index)

    def case_tip(self, index):
        tips = CASE_TIPS[self.index] if self.advanced else GUIDES[self.index].tips
        return self.text(tips[index])

    def refresh(self, preview=False):
        t = self.t
        for lang in LANGS:
            out = self.outputs[lang]
            data = self.results.get(lang)
            value = t("Run to update", "运行后更新")
            ink = MUTED
            if data:
                value = data["error"] or data["output"].rstrip("\r\n") or t("(no output)", "（无输出）")
                ink = RED if data["error"] else INK
            if lang in self.jobs:
                value = t("Running…", "运行中…")
            out.setStyleSheet(theme.css(f"color:{ink};background:transparent"))
            out.setToolTip(value[:500])
            short = value.replace("\n", "  ↵  ").replace("\t", "  ")
            out.setText(out.fontMetrics().elidedText(short, Qt.ElideRight, max(160, out.width() - 10)))
        self.sequence(preview)
        if not preview:
            for lang, data in self.results.items():
                if data["error"] and data["line"]:
                    self.edits[lang].point(data["line"], True)
        a, b = (self.results.get(k) for k in LANGS)
        self.tip_head.setText(t("Python insight", "Python 要点"))
        self.tip_body.setToolTip("")
        self.tip_body.setText(self.text(self.lesson.insight))
        self.challenge.setText(t("Try practice  →", "开始练习  →"))
        checks = b.get("checks", []) if b and self.tab == 1 else []
        if self.tab == 2:
            self.tip_head.setText(t("Playground", "自由编程"))
            self.tip_body.setText(
                t(
                    "Use class Main with a main method. Input feeds the same text to both programs.",
                    "Java 代码需要 Main 类和 main 方法。「输入」会把相同的文本传给两个程序。",
                )
            )
            self.challenge.setText(t("Quick reference", "语法速查"))
            if self.trace_source and "submission" in self.trace_source:
                expected = self.trace_source["expected"]
                self.tip_head.setText(t("Expected result", "期望结果"))
                self.tip_body.setText(expected if len(expected) <= 90 else expected[:89] + "…")
                self.tip_body.setToolTip(expected)
                self.challenge.setText(t("Back to Problems", "返回题库"))
        if self.tab == 1:
            self.tip_head.setText(t("Your challenge", "练习任务"))
            self.tip_body.setText(
                t(
                    f"Implement {self.lesson.practice_target}() in Python. Keep its signature and press F5 to test your answer.",
                    f"在 Python 中完成 {self.lesson.practice_target}()，保留函数签名，按 F5 测试答案。",
                )
            )
            self.challenge.setText(t("Show hint", "查看提示"))
        error = next((x for x in [b, a] if x and x["error"]), None)
        badge_text = t("Compare", "对比")
        symbol = "diff"
        ink = MUTED
        bg = "#f2f4f8"
        if self.jobs:
            badge_text = t("Running…", "运行中…")
        elif error:
            badge_text = t("View error", "查看错误")
            ink = RED
            bg = "#fff0f2"
            self.tip_head.setText(t("Run error", "执行出错"))
            self.tip_body.setText(error["error"].splitlines()[0][:115])
            self.challenge.setText(t("Details", "错误详情"))
        elif checks:
            score = sum(row[3] for row in checks)
            ok = score == len(checks)
            badge_text = t(f"{score}/{len(checks)} passed", f"通过 {score}/{len(checks)}")
            ink = GREEN if ok else ORANGE
            bg = "#e4f7f0" if ok else "#fff2e2"
            if ok:
                symbol = "check"
                self.tip_head.setText(t("Lesson mastered", "本课已掌握"))
                self.tip_body.setText(self.text(self.lesson.insight))
                self.challenge.setText(
                    t("Next practice  →", "下一题  →")
                    if self.index < len(LESSONS) - 1
                    else t("View results", "查看结果")
                )
            else:
                bad = next(x for x in checks if not x[3])
                self.tip_head.setText(
                    t("Try again", "再试一次") + "   ·   " + self.case_tip(checks.index(bad))
                )
                self.tip_body.setText(
                    t(
                        f"Input {bad[0]}  ·  Expected {bad[1]}  ·  Got {bad[2]}",
                        f"输入 {bad[0]}  ·  期望 {bad[1]}  ·  实际 {bad[2]}",
                    )[:112]
                )
                self.challenge.setText(t("Review case", "分析用例"))
        elif a and b and (a.get("clipped") or len(b["output"]) >= OUT):
            badge_text = t("Output clipped", "输出已截断")
            ink = ORANGE
        elif a and b:
            diff = first_difference(a["output"], b["output"])
            if diff is None:
                badge_text = t("Outputs match", "输出一致")
                symbol = "check"
                ink = GREEN
                bg = "#e5f7ef"
            else:
                badge_text = t(f"Diff at line {diff}", f"第 {diff} 行不同")
                ink = ORANGE
                bg = "#fff1e4"
        self.compare.setText(" " + badge_text)
        self.walk_controls()
        self.compare.setIcon(QIcon(graphic(symbol, 17, ink)))
        self.compare.setStyleSheet(
            theme.css(
                f"QPushButton#secondary{{background:{bg};color:{ink};border:0;font-size:13px;padding:6px 10px}}"
            )
        )

    def run(self):
        if self.coach_open:
            self.coach.run()
            return
        if self.visual_open:
            self.visual.run()
            return
        if self.internals_open:
            self.inside.run()
            return
        if self.in_bank:
            self.bank.run()
            return
        if self.jobs:
            self.cancel()
        else:
            self.start_jobs(LANGS)

    def run_one(self, lang):
        if not self.jobs:
            self.start_jobs([lang])

    def start_jobs(self, langs, request=None):
        self.stop()
        self.persist()
        for lang in langs:
            code = request["code"] if request else self.edits[lang].toPlainText()
            self.results.pop(lang, None)
            temp = tempfile.TemporaryDirectory(prefix="j2p-")
            d = Path(temp.name)
            req = request or dict(lang=lang, code=code, stdin=self.stdin)
            if lang == "java" and self.trace_source and self.trace_source.get("submission") == "java":
                req["solution"] = True
            if lang == "python" and self.tab == 1:
                req["cases"] = self.lesson.cases
                req["preserve_inputs"] = self.lesson.preserve_inputs
            (d / "in.json").write_text(json.dumps(req), encoding="utf-8")
            proc = QProcess(self)
            proc.setWorkingDirectory(str(d))
            proc.setStandardOutputFile(QProcess.nullDevice())
            proc.setStandardErrorFile(QProcess.nullDevice())
            needs_java = lang == "java" or req.get("coach") == "pattern"
            timeout = 14000 if needs_java else 12000 if req.get("coach") == "compare" else 4500
            timer = QTimer(proc, interval=timeout, singleShot=True)
            self.jobs[lang] = (proc, temp, code, timer)
            timer.timeout.connect(lambda k=lang, p=proc: self.finish(k, p, "timeout"))
            proc.finished.connect(
                lambda code, status, k=lang, p=proc: self.finish(k, p, "" if code == 0 else "error")
            )
            proc.errorOccurred.connect(
                lambda status, k=lang, p=proc: self.finish(k, p, "error")
                if status == QProcess.FailedToStart
                else None
            )
            args = ["--worker", str(d)]
            if not getattr(sys, "frozen", False):
                args = ["-B", str(Path(__file__).resolve().parents[1] / "main.py")] + args
            timer.start()
            proc.start(sys.executable, args)
        self.set_run()
        if request is None:
            self.refresh()

    def finish(self, lang, proc, reason):
        job = self.jobs.get(lang)
        if not job or job[0] is not proc:
            return
        _, temp, code, timer = self.jobs.pop(lang)
        timer.stop()
        if proc.state() != QProcess.NotRunning:
            proc.kill()
            proc.waitForFinished(1300)
        try:
            if reason == "timeout":
                res = failure(
                    self.t(
                        "Time limit reached. Check your loops and input.", "超过运行时限。请检查循环和输入。"
                    )
                )
            elif reason:
                res = failure(self.t("Run stopped.", "已停止运行。"))
            else:
                res = json.loads((Path(temp.name) / "result.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            res = failure(self.t("Runner stopped without a result.", "程序未能返回结果。"))
        finally:
            proc.deleteLater()
            try:
                temp.cleanup()
            except OSError:
                pass
        if lang in ("visual", "coach"):
            workspace = self.visual if lang == "visual" else self.coach
            workspace.finished(None if reason == "cancel" else res)
            self.set_run()
            return
        if code == self.edits[lang].toPlainText():
            self.results[lang] = res
            self.codes[lang] = code
            if lang == "python" and self.tab == 1 and res["checks"] and all(row[3] for row in res["checks"]):
                self.progress_set.add(self.index)
                self.sidebar_state()
                self.persist()
        self.set_run()
        self.refresh()

    def cancel(self):
        if self.visual_open:
            self.visual.pause()
        if self.internals_open:
            self.inside.cancel()
        if self.in_bank:
            self.bank.stop_job()
        self.stop()
        for lang, info in list(self.jobs.items()):
            self.finish(lang, info[0], "cancel")

    def closeEvent(self, event):
        self.cancel()
        self.coach.save()
        self.visual.save()
        self.inside.save()
        self.bank.save()
        self.persist()
        super().closeEvent(event)

    def dialog(self, title, intro):
        self.stop()
        w = QDialog(self)
        w.setWindowTitle(title)
        w.setStyleSheet(theme.css("QDialog{background:white}"))
        outer = layout(w, True, 14, (24, 20, 24, 22))
        outer.addWidget(label(title, 22, INK, 700))
        note = label(intro, 14, MUTED)
        note.setWordWrap(True)
        outer.addWidget(note)
        w.resize(710, 510)
        return w, outer

    def info(self, title, intro, body):
        d, outer = self.dialog(title, intro)
        view = theme.Browser()
        view.setHtml(
            "<style>h3 {color:#6245d8;font-size:16px;} p{font-size:14px}pre {font-family:Consolas;font-size:14px;white-space:pre-wrap}</style>"
            + body
        )
        outer.addWidget(view, 1)
        b = btn(self.t("Close", "关闭"), kind="secondary")
        b.clicked.connect(d.accept)
        outer.addWidget(b, 0, Qt.AlignRight)
        d.exec_()

    def output_dialog(self, lang):
        r = self.results.get(lang, {})
        title = "Java" if lang == "java" else "Python"
        output = escape(r.get("output", ""))
        error = escape(r.get("error", ""))
        self.info(
            title + "  /  " + self.t("Output", "输出"),
            self.t("Final output for this run.", "本次运行的最终输出。"),
            f"<pre>{output}</pre><pre style='color:{RED}'>{error}</pre>",
        )

    def compare_dialog(self):
        t = self.t
        parts = []
        checks = self.results.get("python", {}).get("checks", []) if self.tab == 1 else []
        if checks:
            for i, (args, expected, value, ok) in enumerate(checks, 1):
                state = t("Passed", "通过") if ok else t("Failed", "未通过")
                parts.append(
                    f"<h3 style='color:{GREEN if ok else RED}'>{i}   {state}</h3>"
                    f"<p>{escape(self.case_tip(i - 1))}</p><pre>solve({escape(args[1:-1])})\n"
                    f"{t('Expected', '预期')}  {escape(expected)}\n{t('Actual', '实际')}    {escape(value)}</pre>"
                )
        for lang, name in zip(LANGS, ("Java", "Python")):
            data = self.results.get(lang)
            if not data:
                continue
            parts.append(f"<h3>{name}</h3><pre>{escape(data['output'] or '∅')}</pre>")
            if data["error"]:
                parts.append(f"<pre style='color:{RED}'>{escape(data['error'])}</pre>")
            if data.get("trace_clipped"):
                parts.append(t(f"Trace limited to {LIMIT} steps.", f"执行轨迹最多显示 {LIMIT} 步。"))
        self.info(
            t("Results", "结果"),
            t(
                "The test cases check both the type and the value returned by solve().",
                "测试会检查 solve() 返回值的类型和内容。",
            )
            if checks
            else t(
                "Comparison ignores platform line endings and one final newline.",
                "比较时忽略平台换行符的区别及末尾的一个换行符。",
            ),
            "".join(parts),
        )

    def tip_action(self):
        if any(d["error"] for d in self.results.values()):
            self.compare_dialog()
            return
        if self.tab == 0:
            self.navigate(tab=1)
        elif self.tab == 2:
            if self.trace_source and "submission" in self.trace_source:
                self.open_bank()
            else:
                self.reference()
        else:
            checks = self.results.get("python", {}).get("checks", [])
            if not checks or not all(r[3] for r in checks):
                self.practice_help(checks)
            elif self.index < len(LESSONS) - 1:
                self.navigate(index=self.index + 1)
            else:
                self.compare_dialog()

    def practice_help(self, checks):
        t = self.t
        dialog, outer = self.dialog(self.text(self.lesson.title), self.text(self.lesson.summary))
        dialog.resize(750, 325)
        row = layout(gap=8)
        outer.addLayout(row)
        cases = []
        trace = label("", 15, INK, 600, mono=True)
        trace.setWordWrap(True)
        tip = label("", 15, INK)
        tip.setWordWrap(True)
        approach = label(self.text(self.lesson.insight), 14, PURPLE)
        approach.setWordWrap(True)
        solution = Editor()
        solution.setReadOnly(True)
        solution.setPlainText(self.lesson.python)
        solution.size_font(14)
        solution.hide()
        approach.hide()

        def choose(i):
            for k, button in enumerate(cases):
                button.setChecked(k == i)
            args, expected = self.lesson.cases[i]
            call = ", ".join(map(repr, args))
            text = f"solve({call})   →   {expected!r}"
            if checks:
                text += "\n" + t("Your result", "你的结果") + "   " + checks[i][2]
            trace.setText(text)
            tip.setText(self.case_tip(i))

        for i in range(len(self.lesson.cases)):
            prefix = ("✓  " if checks[i][3] else "×  ") if checks else ""
            button = btn(prefix + t(f"Case {i + 1}", f"用例 {i + 1}"), kind="nav")
            button.setCheckable(True)
            button.clicked.connect(lambda _, k=i: choose(k))
            cases.append(button)
            row.addWidget(button)
        row.addStretch()
        card = box(outer, "shade", True, 10, (14, 14, 14, 14))
        card.addWidget(trace)
        card.addWidget(tip)
        outer.addWidget(approach)
        outer.addWidget(solution, 1)
        controls = layout(gap=8)
        outer.addLayout(controls)
        reveal = btn(t("Show approach", "查看思路"), kind="secondary")

        def more():
            if approach.isHidden():
                approach.show()
                dialog.resize(dialog.width(), 395)
                reveal.setText(t("Study solution", "查看参考解法"))
            else:
                solution.show()
                dialog.resize(dialog.width(), 595)
                reveal.hide()

        reveal.clicked.connect(more)
        controls.addWidget(reveal)
        controls.addStretch()
        close = btn(t("Back to draft", "返回草稿"), kind="primary")
        close.clicked.connect(dialog.accept)
        controls.addWidget(close)
        choose(next((i for i, check in enumerate(checks) if not check[3]), 0))
        dialog.exec_()
        dialog.deleteLater()

    def input_dialog(self):
        d, outer = self.dialog(
            self.t("Program input", "程序输入"),
            self.t(
                "Both programs receive the same text on standard input. Use Scanner or input().",
                "两个程序将收到相同的标准输入。使用 Scanner 或 input() 读取。",
            ),
        )
        area = QPlainTextEdit()
        area.setObjectName("input")
        area.setFont(font(15, mono=True))
        area.setPlainText(self.stdin)
        outer.addWidget(area, 1)
        row = layout(gap=10)
        outer.addLayout(row)
        clear = btn(self.t("Clear", "清空"), kind="secondary")
        clear.clicked.connect(area.clear)
        row.addWidget(clear)
        row.addStretch()
        apply = btn(self.t("Apply", "应用"), kind="primary")
        apply.clicked.connect(d.accept)
        row.addWidget(apply)
        if d.exec_() and self.stdin != area.toPlainText():
            self.cancel()
            self.stdin = area.toPlainText()
            self.stdin_label()
            self.results.clear()
            self.persist()
            self.refresh()

    def quiz(self, focus=None):
        t = self.t
        d, outer = self.dialog(
            t("Predict the outputs", "预测输出"),
            t(
                "Choose the pair you expect each program to print. The Java snippet runs inside main.",
                "选择你认为两个程序会输出的结果。Java 片段在 main 方法内执行。",
            ),
        )
        d.resize(840, 505)
        name = label("", 17, INK, 600)
        outer.addWidget(name)
        row = layout(gap=12)
        outer.addLayout(row, 1)
        editors = []
        for java in (True, False):
            col = box(row, "shade", True, 8, (10, 9, 10, 10), 1)
            col.addWidget(label("Java" if java else "Python", 14, ORANGE if java else PURPLE, 600))
            editor = Editor(java)
            editor.setReadOnly(True)
            editor.size_font(14)
            editors.append(editor)
            col.addWidget(editor)
        answers = []
        options = layout(gap=10)
        outer.addLayout(options)
        info = label("", 14, MUTED)
        info.setWordWrap(True)
        info.setMinimumHeight(58)
        outer.addWidget(info)
        controls = layout(gap=10)
        outer.addLayout(controls)
        prev = btn(t("Previous", "上一题"), kind="secondary")
        nxt = btn(t("Next", "下一题"), kind="primary")
        controls.addWidget(prev)
        controls.addStretch()
        controls.addWidget(nxt)
        idx = focus if focus is not None else next((i for i in range(len(QUIZ)) if i not in self.solved), 0)
        prev.setVisible(focus is None)

        def show(i):
            nonlocal idx
            if i >= len(QUIZ):
                d.accept()
                return
            idx = i
            item = QUIZ[i]
            name.setText(f"{i + 1} / {len(QUIZ)}    {self.text(item.title)}")
            for j, src in enumerate((item.java, item.py)):
                editors[j].setPlainText(src)
            for k, (a, b) in enumerate(item.choices):
                answers[k].setText(f"Java  {a}    ·    Python  {b}")
                answers[k].setEnabled(True)
                answers[k].setStyleSheet(theme.css(""))
            info.setText(t("Select an answer to check your reasoning.", "选择答案，检验你的理解。"))
            prev.setEnabled(idx > 0)
            nxt.setText(
                t("Back to lesson", "返回课程")
                if focus is not None
                else t("Finish", "完成")
                if i == len(QUIZ) - 1
                else t("Next", "下一题")
            )

        def answer(k):
            q = QUIZ[idx]
            if k == q.answer:
                self.solved.add(idx)
                self.sidebar_state()
                self.persist()
                info.setText(t("Correct!  ", "回答正确！  ") + self.text(q.reason))
                for b in answers:
                    b.setEnabled(False)
                answers[k].setStyleSheet(theme.css("color:#087f62;background:#e1f8ef;"))
            else:
                info.setText(t("Try again.  ", "再试一次。  ") + self.text(q.reason))
                answers[k].setStyleSheet(theme.css("color:#bc3350;background:#ffebee;"))

        for i in range(3):
            b = btn(kind="secondary")
            b.clicked.connect(lambda _, k=i: answer(k))
            answers.append(b)
            options.addWidget(b, 1)
        prev.clicked.connect(lambda: show(idx - 1))
        nxt.clicked.connect(lambda: d.accept() if focus is not None else show(idx + 1))
        show(idx)
        d.exec_()

    def guide(self):
        t = self.t
        self.inside.pause()
        self.visual.pause()
        content = [
            (
                t("Learn and Practice", "学习与练习"),
                t(
                    "Walkthrough follows three points in the original trace. Predict output checks the same idea on a new example. Practice has separate Core and Stretch drafts. After F5, choose Review case to inspect the first failure, then reveal an approach and a worked solution.",
                    "分步讲解会定位到原始轨迹的三个关键位置。预测输出用新例子检查同一知识点。基础和进阶练习分别保存草稿。按 F5 后可通过分析用例查看首次失败，再逐步查看思路和参考解法。",
                ),
            ),
            (
                t("Compare styles", "对比写法"),
                t(
                    "In Learn lessons 17–28, Compare styles opens both Python versions in Coach. The picker also pairs either version with Java. Edit the Python drafts independently and press F5 to run the visible pair. Open lesson returns to the guided trace. Only run trusted code.",
                    "在第 17 至 28 课点击「对比写法」可在教练中打开两种 Python 实现，选择器也能将任一版本与 Java 比较。两个 Python 草稿分别保存，按 F5 运行当前两侧代码。「进入课程」可返回分步讲解。只运行可信代码。",
                ),
            ),
            (
                t("Benchmark in Coach", "教练中的性能对比"),
                t(
                    "Edit both solve(nums) functions or copy your Review pair. Select the input distribution and press F5 to compare. Only run trusted functions. Each runs repeatedly on fresh lists. Esc stops the worker. Copy CSV exports the median timings in microseconds.",
                    "编辑两侧的 solve(nums) 或复制审查代码，选择输入分布后按 F5 对比。仅运行可信函数。每个函数都会使用新的整数列表多次执行。按 Esc 停止，点击复制 CSV 导出以微秒为单位的耗时中位数。",
                ),
            ),
            (
                t("Code Coach", "编程教练"),
                t(
                    "Review Python locally or copy a draft from the Python editor menu or the Problems lightbulb. Select a finding to inspect it. F5 runs the draft and any suggested edit. Only run trusted code. Apply an edit with one click and undo with Ctrl+Z. Time demo measures the built-in loop only.",
                    "在本地审查 Python，也可通过 Python 编辑器菜单或题库灯泡按钮复制草稿。选择建议查看详情。F5 运行草稿和建议版本。请只运行可信代码。可一键应用修改，用 Ctrl+Z 撤销。示例测速仅使用内置循环。",
                ),
            ),
            (
                t("Visualize", "算法可视化"),
                t(
                    "Choose an example or send Python from the editor menu. Edit the JSON value available as data and press F5. F6 plays the recording. F8 marks a replay breakpoint. Click a cell to pin it or a call to visit it. Drag a panel divider to resize it, or double-click to reset.",
                    "选择示例或通过编辑器菜单导入 Python 代码。修改 JSON 数据（变量 data），按 F5 运行，F6 回放，F8 设置回放断点。单击元素置顶，单击调用节点跳转。拖动分隔条调整面板宽度，双击重置。",
                ),
            ),
            (
                t("Internals", "底层原理"),
                t(
                    "Memory lab shows your code's call stack and object graph. Choose Live step to pause before executing each line, or F5 to record a replay. F9 and F10 step, F6 plays. Rewinding shows earlier snapshots and cannot undo side effects. Only run trusted code. The four lesson stages illustrate the original example.",
                    "内存实验室展示当前代码的调用栈与对象引用图。选择实时单步在每行执行前暂停，或按 F5 录制回放。F9 / F10 步进，F6 播放。回看快照不会撤销副作用。请只运行可信代码。课程的四步图解始终演示原例。",
                ),
            ),
            (
                t("Problems", "题库"),
                t(
                    "Complete the Solution method. F5 grades all built-in cases. Select Custom to save your own JSON input and expected result. Run case checks one input. Trace case runs a temporary copy of your submission alongside the other language’s solution. Return to Problems to edit the draft. Only run trusted code.",
                    "请补全 Solution 方法。F5 评测全部内置用例。「自定义」可保存 JSON 输入和期望结果。「运行此例」只检查所选用例。「追踪此例」运行当前代码的临时副本和另一种语言的参考题解。请返回题库修改草稿。请只运行可信代码。",
                ),
            ),
            (
                t("Learn", "学习"),
                t(
                    "Edit either side and press F5 to compare both programs. Lessons open with verified, recorded example traces. A changed file is run only on request.",
                    "编辑任意一侧，按 F5 运行并比较。课程默认显示已验证的示例轨迹。修改代码后需要手动运行。",
                ),
            ),
            (
                t("Execution trace", "执行轨迹"),
                t(
                    "Click a line number or press F8 in an editor to toggle a replay breakpoint. F6 plays to the next marked step. Watch pins local variables above the others. Values are from before the highlighted line. The program has already run. Linked aligns similar operations. Click it for independent stepping.",
                    "点击行号或在编辑器中按 F8 切换回放断点。F6 播放到下一个断点。「监视」可置顶局部变量。变量值取自高亮行执行前，程序此时已运行完毕。联动会对齐相似操作，点击可切换为独立步进。",
                ),
            ),
            (
                t("Practice", "练习"),
                t(
                    "Complete solve() on the Python side. Pass every test to earn lesson credit. Try switching back to Learn without losing your draft.",
                    "完成 Python 侧的 solve()，通过全部测试后记为已掌握。切换到学习模式不会丢失练习草稿。",
                ),
            ),
            (
                t("Playground", "自由编程"),
                t(
                    "Use a Java class named Main and a Python script. Each runs in its own local process. Only run trusted code. Both programs have access to your files and network.",
                    "使用名为 Main 的 Java 类和一个 Python 脚本。程序在独立本地进程中运行，可以访问你的文件和网络。仅运行可信代码。",
                ),
            ),
            (
                t("Limits", "运行限制"),
                t(
                    f"Paired traces keep the first {LIMIT} steps and about 32 KB of output per side. Large values are summarized. Java follows Main or the submitted Solution. Python follows main.py.",
                    f"双栏追踪每侧最多保留前 {LIMIT} 步及约 32 KB 输出，大对象将简化显示。Java 跟踪 Main 或提交的 Solution 类，Python 跟踪 main.py。",
                ),
            ),
            (
                t("Keyboard", "快捷键"),
                t(
                    "F5 run · F6 play or pause · F9 / F10 step · Escape stop · Ctrl+S export · F1 guide",
                    "F5 运行 · F6 播放暂停 · F9 / F10 步进 · Esc 停止 · Ctrl+S 导出 · F1 指南",
                ),
            ),
        ]
        self.info(
            t("Lab guide", "实验室指南"),
            t("Drafts and progress are saved on this computer.", "草稿和学习进度保存在本机。"),
            "".join(f"<h3>{a}</h3><p>{b}</p>" for a, b in content),
        )

    def reference(self):
        pairs = [
            ("int x = 3;", "x = 3"),
            ("System.out.println(x);", "print(x)"),
            ("if (x > 0 && ready) {", "if x > 0 and ready:"),
            ("else if (x == 0) {", "elif x == 0:"),
            ("for (int x : nums) {", "for x in nums:"),
            ("int[] a = {2, 3};", "a = [2, 3]"),
            ("a.length", "len(a)"),
            ("items.add(x)", "items.append(x)"),
            ("map.getOrDefault(k, 0)", "counts.get(k, 0)"),
            ("x != null", "x is not None"),
            ("s.equals(t)", "s == t"),
            ("Math.floorDiv(x, y)", "x // y"),
            ("this.name", "self.name"),
            ("throw new IllegalArgumentException()", "raise ValueError()"),
            ("try { ... } catch (Exception e) {", "try: ...  except Exception as e:"),
        ]
        rows = "".join("<tr><td>" + escape(a) + "</td><td>" + escape(b) + "</td></tr>" for a, b in pairs)
        self.info(
            self.t("Quick reference", "语法速查"),
            self.t(
                "Common patterns in Java and their usual Python counterparts.",
                "常用 Java 写法和对应的 Python 表达。",
            ),
            "<table width='100%' style='font-family:Consolas' cellpadding='7'><tr><td><b>Java</b></td><td><b>Python</b></td></tr>"
            + rows
            + "</table>",
        )

    def copy(self, lang):
        QApplication.clipboard().setText(self.edits[lang].toPlainText())
        self.tip_head.setText(self.t("Code copied", "代码已复制"))

    def options(self, lang):
        menu = QMenu(self)
        if lang == "python":
            menu.addAction(
                self.t("Review in Coach…", "用编程教练审查…"),
                lambda: self.coach.import_program(self.edits["python"].toPlainText(), self.stdin),
            )
            menu.addAction(
                self.t("Visualize algorithm…", "算法可视化…"),
                lambda: self.visual.import_program(self.edits["python"].toPlainText(), self.stdin),
            )
            menu.addAction(
                self.t("Inspect in Memory lab…", "在内存实验室查看…"),
                lambda: self.inside.import_program(self.edits["python"].toPlainText()),
            )
        for name, fn in [
            (self.t("Open file…", "打开文件…"), lambda: self.open_file(lang)),
            (self.t("Export file…", "导出文件…"), lambda: self.export(lang)),
            (
                self.t("Restore original", "恢复原始代码"),
                lambda: self.replace(lang, self.default()[LANGS.index(lang)]),
            ),
            (self.t("Undo", "撤销"), self.edits[lang].undo),
        ]:
            menu.addAction(name, fn)
        anchor = self.sender()
        menu.exec_(anchor.mapToGlobal(anchor.rect().bottomLeft()))
        menu.deleteLater()

    def replace(self, lang, code):
        e = self.edits[lang]
        e.selectAll()
        e.insertPlainText(code)
        e.moveCursor(e.textCursor().Start)
        e.setFocus()

    def export_active(self):
        if self.coach_open:
            self.coach.export()
            return
        if self.visual_open:
            self.visual.export()
            return
        if self.internals_open:
            self.inside.export()
            return
        if self.in_bank:
            self.bank.export()
            return
        self.export("java" if self.edits["java"].hasFocus() else "python")

    def export(self, lang):
        path, _ = QFileDialog.getSaveFileName(self, self.t("Export", "导出"), self.filenames[lang].text())
        if path:
            try:
                Path(path).write_text(self.edits[lang].toPlainText(), encoding="utf-8")
            except OSError as err:
                QMessageBox.warning(self, "Java2Python Lab", str(err))

    def open_file(self, lang):
        path, _ = QFileDialog.getOpenFileName(
            self, self.t("Open", "打开"), "", "Java (*.java)" if lang == "java" else "Python (*.py)"
        )
        if path:
            try:
                if Path(path).stat().st_size > 100000:
                    raise ValueError(self.t("Maximum 100 KB.", "最大 100 KB。"))
                source = Path(path).read_text(encoding="utf-8-sig")
            except (OSError, ValueError) as err:
                QMessageBox.warning(self, "Java2Python Lab", str(err))
                return
            if (
                QMessageBox.question(
                    self,
                    "Java2Python Lab",
                    self.t(
                        "Only run trusted code. These programs have your file and network permissions. Open this file?",
                        "仅运行可信代码。程序拥有与你相同的文件及网络权限。要打开该文件吗？",
                    ),
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                == QMessageBox.Yes
            ):
                self.replace(lang, source)


def create_app():
    # The Windows offscreen plugin needs a font directory for reliable text metrics.
    if os.name == "nt" and os.getenv("QT_QPA_PLATFORM") == "offscreen":
        os.environ.setdefault("QT_QPA_FONTDIR", str(Path(os.environ["WINDIR"]) / "Fonts"))
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setApplicationName("Java2Python Lab")
    app.setApplicationVersion(__version__)
    app.setStyle("Fusion")
    app.setFont(font(14))
    app.setStyleSheet(theme.stylesheet())
    app.setWindowIcon(QIcon(graphic("brand", 64)))
    return app


def launch():
    from PyQt5.QtNetwork import QLocalSocket, QLocalServer

    app = create_app()
    profile = QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation)
    name = "j2p-" + hashlib.sha256(profile.encode()).hexdigest()[:16]
    client = QLocalSocket()
    client.connectToServer(name)
    if client.waitForConnected(200):
        if "--coach" in sys.argv:
            client.write(b"coach")
            client.waitForBytesWritten(200)
        elif "--visualize" in sys.argv:
            client.write(b"visual")
            client.waitForBytesWritten(200)
        elif "--memory" in sys.argv:
            client.write(b"memory")
            client.waitForBytesWritten(200)
        client.disconnectFromServer()
        return
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.UserAccessOption)
    if not server.listen(name):
        return
    w = Lab()

    def reveal():
        while server.hasPendingConnections():
            incoming = server.nextPendingConnection()
            if incoming.bytesAvailable() or incoming.waitForReadyRead(100):
                command = bytes(incoming.read(6))
                if not (w.jobs or w.bank.job or w.inside.job):
                    if command == b"coach":
                        w.open_coach()
                    elif command == b"visual":
                        w.open_visual()
                    elif command == b"memory":
                        w.open_internals()
                        if not w.inside.memory:
                            w.inside.open_memory()
            incoming.deleteLater()
        if w.isMinimized():
            w.showNormal()
        w.raise_()
        w.activateWindow()

    server.newConnection.connect(reveal)
    rect = app.primaryScreen().availableGeometry()
    w.resize(min(1530, rect.width() - 40), min(925, rect.height() - 65))
    if "--coach" in sys.argv:
        w.open_coach()
    elif "--visualize" in sys.argv:
        w.open_visual()
    elif "--memory" in sys.argv:
        w.open_internals()
        w.inside.open_memory()
    elif "--internals" in sys.argv:
        w.open_internals()
    elif "--learn" not in sys.argv:
        w.open_bank()
    w.move(rect.center() - w.rect().center())
    w.show()
    sys.exit(app.exec_())
