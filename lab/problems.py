"""Offline LeetCode practice. The original lab and its drafts have separate storage."""

import json
import random
import sys
import tempfile
from html import escape
from pathlib import Path
from PyQt5.QtCore import Qt, QTimer, QProcess, QUrl, QPointF, QSize, QRectF
from PyQt5.QtGui import QColor, QPainter, QDesktopServices
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QLineEdit,
    QPlainTextEdit,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QStackedWidget,
    QStyledItemDelegate,
    QWidget,
    QFileDialog,
    QMessageBox,
    QAbstractItemView,
)
from lab import theme
from lab.paint import Panels, font, layout, box, rule, btn, label, INK, PURPLE, MUTED, GREEN, RED, graphic
from lab.editor import Editor
from lab.cases import trace_pair, valid_case
from lab.checker import JAVA_TYPES

BANK = json.loads(Path(__file__).with_name("bank.json").read_text(encoding="utf-8"))
BY_ID = {p["id"]: p for p in BANK}
LEVELS = {
    "Easy": ("简单", GREEN, "#e2f7ef"),
    "Medium": ("中等", "#a56100", "#fff1d5"),
    "Hard": ("困难", "#c43258", "#ffe7ee"),
}
TOPICS = {
    "hash": ("Hashing", "哈希表"),
    "math": ("Math", "数学"),
    "strings": ("Strings", "字符串"),
    "stack": ("Stack", "栈"),
    "search": ("Binary search", "二分查找"),
    "dp": ("Dynamic programming", "动态规划"),
    "two": ("Two pointers", "双指针"),
    "window": ("Sliding window", "滑动窗口"),
    "graph": ("Graphs", "图论"),
    "sort": ("Sorting", "排序"),
    "greedy": ("Greedy", "贪心"),
    "prefix": ("Prefix sums", "前缀和"),
    "bits": ("Bit manipulation", "位运算"),
    "backtrack": ("Backtracking", "回溯"),
    "heap": ("Heap", "堆"),
}


def literal(value):
    return json.dumps(value, ensure_ascii=False)


def args_text(p, args):
    return "\n".join(f"{k} = {literal(v)}" for (k, _), v in zip(p["params"], args))


def reference_pair(p):
    """Turn the two reference methods into runnable sample programs."""
    return trace_pair(p, p["cases"][0][0])


class ProblemList(QStyledItemDelegate):
    def __init__(self, bank):
        super().__init__(bank)
        self.bank = bank

    def sizeHint(self, option, index):
        return QSize(170, 57)

    def paint(self, painter, option, index):
        b = self.bank
        q = BY_ID[index.data(Qt.UserRole)]
        no = q["id"]
        selected = b.number == no
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        painter.translate(option.rect.topLeft())
        w = option.rect.width()
        if selected:
            painter.setPen(Qt.NoPen)
            painter.setBrush(theme.surface("#eeebff"))
            painter.drawRoundedRect(QRectF(1, 1, w - 2, 55), 9, 9)
        painter.setFont(font(14, 600 if selected else 500))
        painter.setPen(theme.ink(PURPLE if selected else INK))
        txt = b.name(q)
        painter.drawText(12, 23, painter.fontMetrics().elidedText(txt, Qt.ElideRight, w - 42))
        painter.setFont(font(12, 600))
        painter.setPen(theme.ink(LEVELS[q["level"]][1]))
        painter.drawText(12, 43, b.level(q))
        painter.setPen(theme.ink(MUTED))
        painter.setFont(font(12))
        painter.drawText(73 if not b.lab.cn else 54, 43, b.lab.text(TOPICS[q["topic"]]))
        if no in b.pins:
            painter.setPen(theme.ink("#d08700"))
            painter.setFont(font(15))
            painter.drawText(w - 27, 23, "★")
        if no in b.solved:
            painter.drawPixmap(w - 28, 30, 16, 16, graphic("check", 16, GREEN))
        elif no in b.attempts:
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor("#c68d28"))
            painter.drawEllipse(QPointF(w - 19, 38), 3, 3)
        painter.restore()


def diagram(p):
    if p["id"] not in (11, 42, 84):
        return None
    from PyQt5.QtGui import QPixmap

    values = p["cases"][0][0][0]
    pix = QPixmap(640, 248)
    pix.fill(theme.surface("#f5f6fc"))
    paint = QPainter(pix)
    paint.scale(2, 2)
    paint.setRenderHint(QPainter.Antialiasing)
    paint.setPen(Qt.NoPen)
    step = 292 / len(values)
    unit = 86 / max(values)
    for i, h in enumerate(values):
        x = 14 + i * step
        if p["id"] == 42:
            top = min(max(values[: i + 1]), max(values[i:]))
            paint.setBrush(QColor("#8ad3f6"))
            paint.drawRect(QRectF(x, 100 - top * unit, step, unit * (top - h)))
        paint.setBrush(QColor("#6550cf"))
        if h:
            paint.drawRoundedRect(QRectF(x + 1, 100 - h * unit, step - 2, h * unit), 2, 2)
        paint.setPen(theme.ink("#444663"))
        paint.setFont(font(12, 600, True))
        paint.drawText(QRectF(x, 101, step, 21), Qt.AlignCenter, str(h))
        paint.setPen(Qt.NoPen)
    paint.end()
    return pix


STYLE = """
QLineEdit, QComboBox{background:#f7f9fd;border:1px solid #dce3ef;border-radius:7px;padding:6px 8px;color:#34405a;font-size:13px;}
QComboBox{padding:5px 7px;min-height:21px;}
QLineEdit:focus,QComboBox:hover{border:1px solid #9685ec;}
QComboBox::drop-down{border:none;width:18px;}
QComboBox QAbstractItemView{background:white;selection-background-color:#ece8ff;selection-color:#5136be;outline:0;border:1px solid #dbe2ef;}
QListWidget{border:0;background:white;outline:none;}
QPushButton#pnav {color:#737c93;background:transparent;border:0;border-radius:7px;padding:6px 11px;font-size:13px;}
QPushButton#pnav:hover{background:#f4f6fc;}
QPushButton#pnav:checked {background:#ede9ff;color:#5c41cc;}
QPushButton#test {padding:4px 9px;color:#58617c;border:1px solid #e4e7f0;font-size:12px;}
QPushButton#test:checked {background:#eae5ff;color:#563bac;border:1px solid #bdb1f9;}
QPushButton#sourceLink{color:#555e77;font-size:13px;padding:5px;}
QPushButton#sourceLink:hover{color:#5b40cf;background:#f2effe;}
"""


class Combo(QComboBox):
    def __init__(self):
        super().__init__()
        self.setItemDelegate(QStyledItemDelegate(self))
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.drawPixmap(self.width() - 22, (self.height() - 16) // 2, 16, 16, graphic("down", 16, MUTED))
        p.end()


class ProblemBank(QWidget):
    def __init__(self, lab):
        super().__init__()
        self.lab = lab
        self.t = lab.t
        self.setStyleSheet(theme.css(STYLE))
        self.file = lab.profile / "problems.json"
        self.guard = True
        self.job = None
        self.result = None
        self.page = 0
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                data = {}
        except (OSError, ValueError):
            data = {}

        def ids(k):
            return (
                {i for i in data[k] if type(i) is int and i in BY_ID}
                if isinstance(data.get(k), list)
                else set()
            )

        self.pins = ids("pins")
        self.attempts = ids("attempts")
        self.custom = {}
        if isinstance(data.get("custom"), dict):
            for p in BANK:
                key = str(p["id"])
                cases = data["custom"].get(key)
                if isinstance(cases, list):
                    self.custom[key] = [case for case in cases if valid_case(p, case)]
        self.passed = {k: ids(k) for k in ("python", "java")}
        self.number = data.get("id") if type(data.get("id")) is int and data["id"] in BY_ID else 42
        self.lang = "java" if data.get("lang") == "java" else "python"
        self.drafts = (
            {k: v for k, v in data.get("drafts", {}).items() if isinstance(v, str)}
            if isinstance(data.get("drafts"), dict)
            else {}
        )
        self.timer = QTimer(self, interval=450, singleShot=True)
        self.timer.timeout.connect(self.save)
        body = layout(self)
        self.make_list(body)
        main = layout(vertical=True, gap=14, pad=(19, 19, 19, 18))
        body.addLayout(main, 1)
        self.make_head(main)
        self.split = split = Panels(lab, "problems")
        main.addWidget(split, 1)
        self.description_panel(split)
        self.editor_panel(split)
        self.guard = False
        self.show_problem()
        self.refresh_list()

    @property
    def solved(self):
        return self.passed["python"] | self.passed["java"]

    @property
    def p(self):
        return BY_ID[self.number]

    def name(self, p):
        return f"{p['id']}. {self.t(p['name'], p['cn'])}"

    def level(self, p):
        return self.t(p["level"], LEVELS[p["level"]][0])

    @property
    def key(self):
        return f"{self.number}.{self.lang}"

    def make_list(self, body):
        t = self.t
        panel = box(body, "side", True, 10, (13, 19, 13, 10))
        self.side = panel.parentWidget()
        self.side.setFixedWidth(305)
        title = layout(gap=8)
        panel.addLayout(title)
        title.addWidget(label(t("Problem bank", "力扣题库"), 18, INK, 700))
        title.addStretch()
        self.total = label("", 14, PURPLE, 700)
        title.addWidget(self.total)
        self.search = QLineEdit()
        self.search.setPlaceholderText(t("Search title or number", "搜索题号或题名"))
        self.search.setClearButtonEnabled(True)
        self.search.setFixedHeight(36)
        panel.addWidget(self.search)
        levels = layout(gap=7)
        panel.addLayout(levels)
        self.difficulty = Combo()
        self.difficulty.addItem(t("All levels", "全部难度"), "")
        for k, (cn, *_) in LEVELS.items():
            self.difficulty.addItem(f"{t(k, cn)}   {sum(p['level'] == k for p in BANK)}", k)
        levels.addWidget(self.difficulty, 1)
        self.status = Combo()
        for entry in [
            ("All statuses", "全部状态"),
            ("Unsolved", "未解决"),
            ("Attempted", "尝试过"),
            ("Solved", "已通过"),
            ("Starred", "已收藏"),
        ]:
            self.status.addItem(self.lab.text(entry))
        levels.addWidget(self.status, 1)
        self.topic = Combo()
        self.topic.addItem(t("All topics", "所有考点"), "")
        for key in sorted(TOPICS, key=lambda i: TOPICS[i][0]):
            self.topic.addItem(self.lab.text(TOPICS[key]), key)
        panel.addWidget(self.topic)
        filters = layout()
        panel.addLayout(filters)
        self.count = label("", 12, MUTED, 600)
        filters.addWidget(self.count)
        filters.addStretch()
        clear = btn(t("Clear", "清空"), kind="link")
        clear.clicked.connect(self.clear_filters)
        filters.addWidget(clear)
        self.list = QListWidget()
        self.list.setItemDelegate(ProblemList(self))
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.setCursor(Qt.PointingHandCursor)
        panel.addWidget(self.list, 1)
        self.list.currentItemChanged.connect(self.select_item)
        self.search.textChanged.connect(self.refresh_list)
        self.search.returnPressed.connect(self.open_match)
        for q in [self.status, self.difficulty, self.topic]:
            q.currentIndexChanged.connect(self.refresh_list)
        shuffle = btn(t("Random from results", "随机选择一道题"), "diff", "secondary", c=PURPLE)
        shuffle.clicked.connect(self.shuffle)
        self.shuffle_btn = shuffle
        panel.addWidget(shuffle)

    def make_head(self, main):
        t = self.t
        row = layout(gap=9)
        main.addLayout(row)
        heading = layout(vertical=True, gap=6)
        row.addLayout(heading, 1)
        meta = layout(gap=10)
        heading.addLayout(meta)
        self.badge = label("", 12, INK, 600)
        self.category = label("", 13, MUTED, 600)
        meta.addWidget(self.badge)
        meta.addWidget(self.category)
        meta.addStretch()
        self.title = label("", 24, INK, 700)
        self.title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        heading.addWidget(self.title)
        self.star = btn(hint=t("Star this problem", "收藏本题"))
        self.star.clicked.connect(self.pin)
        row.addWidget(self.star)
        source = btn("LeetCode ↗", kind="sourceLink", hint=t("Open the official problem", "打开原题"))
        source.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(self.p["url"])))
        row.addWidget(source)
        rule(row, True)
        self.arrows = []
        for direction, name, title in [
            (-1, "left", t("Previous problem", "上一题")),
            (1, "right", t("Next problem", "下一题")),
        ]:
            b = btn(sym=name, hint=title)
            b.clicked.connect(lambda _, d=direction: self.advance(d))
            row.addWidget(b)
            self.arrows.append(b)

    def description_panel(self, split):
        t = self.t
        left = box(split, stretch=4)
        tabs = layout(gap=4, pad=(12, 11, 10, 10))
        left.addLayout(tabs)
        self.tabs = []
        for i, name in enumerate([t("Problem", "题目"), t("Hint", "提示"), t("Solution", "题解")]):
            b = btn(name, kind="pnav")
            b.setCheckable(True)
            b.clicked.connect(lambda _, page=i: self.show_page(page))
            tabs.addWidget(b)
            self.tabs.append(b)
        tabs.addStretch()
        rule(left)
        self.desc = QStackedWidget()
        left.addWidget(self.desc, 1)
        self.task = theme.Browser()
        self.hint = theme.Browser()
        for view in [self.task, self.hint]:
            view.setFont(font(15))
            view.setMinimumWidth(100)
            view.document().setDocumentMargin(19)
            self.desc.addWidget(view)
        solution = QWidget()
        self.desc.addWidget(solution)
        col = layout(solution, True, 9, (6, 10, 9, 8))
        bar = layout(gap=5, pad=(7, 0, 0, 0))
        col.addLayout(bar)
        self.reference_name = label("", 14, INK, 600)
        bar.addWidget(self.reference_name)
        bar.addStretch()
        trace = btn(
            t(" Trace both", " 对比执行"),
            "trace",
            "link",
            t("Step through both solutions on example 1", "逐步对比两种题解的示例 1"),
            PURPLE,
        )
        trace.clicked.connect(lambda: self.lab.trace_problem(self.p))
        bar.addWidget(trace)
        copy = btn(sym="copy", hint=t("Copy solution", "复制题解"))
        copy.clicked.connect(lambda: QApplication.clipboard().setText(self.p[self.lang]))
        bar.addWidget(copy)
        self.refs = QStackedWidget()
        col.addWidget(self.refs, 1)
        for lang in ["python", "java"]:
            edit = Editor(lang == "java")
            edit.setReadOnly(True)
            self.refs.addWidget(edit)

    def editor_panel(self, split):
        t = self.t
        col = layout(vertical=True, gap=14)
        split.addLayout(col, 5)
        code = box(col, stretch=5)
        bar = layout(gap=5, pad=(12, 10, 12, 9))
        code.addLayout(bar)
        self.languages = {}
        for lang in ["python", "java"]:
            b = btn(" " + lang.title(), lang, "pnav")
            b.setCheckable(True)
            b.clicked.connect(lambda _, k=lang: self.switch(k))
            self.languages[lang] = b
            bar.addWidget(b)
        bar.addStretch()
        self.visual_btn = btn(
            sym="visual",
            hint=t("Visualize Python on the selected case", "用所选用例可视化 Python 代码"),
            c=PURPLE,
        )
        self.visual_btn.clicked.connect(self.visualize_case)
        bar.addWidget(self.visual_btn)
        self.coach_btn = btn(sym="bulb", hint=t("Review Python in Coach", "用编程教练审查 Python"), c=PURPLE)
        self.coach_btn.clicked.connect(self.review_case)
        bar.addWidget(self.coach_btn)
        for sym, hint, fn in [
            ("reset", t("Reset starter code · Ctrl+Z to undo", "重置代码 · Ctrl+Z 撤销"), self.reset),
            (
                "copy",
                t("Copy your code", "复制代码"),
                lambda: QApplication.clipboard().setText(self.edit.toPlainText()),
            ),
        ]:
            b = btn(sym=sym, hint=hint)
            b.clicked.connect(fn)
            bar.addWidget(b)
        rule(code)
        self.editors = QStackedWidget()
        code.addSpacing(10)
        code.addWidget(self.editors, 1)
        for lang in self.languages:
            edit = Editor(lang == "java")
            edit.textChanged.connect(self.edited)
            self.editors.addWidget(edit)
        code.addSpacing(10)
        tests = box(col, stretch=3)
        bar = layout(gap=6, pad=(15, 10, 11, 9))
        tests.addLayout(bar)
        self.summary = label("", 14, INK, 600)
        self.summary.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        bar.addWidget(self.summary, 1)
        self.custom_btn = btn(
            t("Custom", "自定义"), kind="link", hint=t("Add or edit a case", "添加或修改用例")
        )
        self.custom_btn.clicked.connect(self.custom_dialog)
        bar.addWidget(self.custom_btn)
        self.try_btn = btn(t(" Run examples", " 运行示例"), "run", "link", c=PURPLE)
        self.try_btn.clicked.connect(lambda: self.run(True))
        bar.addWidget(self.try_btn)
        rule(tests)
        row = layout(gap=3, pad=(14, 9, 10, 4))
        tests.addLayout(row)
        self.cases = Combo()
        self.cases.setMinimumWidth(118)
        self.cases.currentIndexChanged.connect(self.show_case)
        row.addWidget(self.cases, 1)
        for step, sym in [(-1, "left"), (1, "right")]:
            b = btn(sym=sym, hint=t("Change test case", "切换测试用例"))
            b.clicked.connect(lambda _, d=step: self.change_case(d))
            row.addWidget(b)
        self.run_case_btn = btn(t("Run case", "运行此例"), kind="link")
        self.run_case_btn.clicked.connect(lambda: self.run(selected=True))
        row.addWidget(self.run_case_btn)
        self.trace_btn = btn(
            t("Trace case", "追踪此例"),
            kind="link",
            hint=t(
                "Run your code and the other language's solution on this input",
                "对比运行你的代码和另一种语言的题解",
            ),
        )
        self.trace_btn.clicked.connect(self.trace_case)
        row.addWidget(self.trace_btn)
        self.feedback = theme.Browser()
        self.feedback.setMinimumHeight(45)
        self.feedback.setFont(font(14))
        self.feedback.document().setDocumentMargin(1)
        sub = layout(pad=(16, 1, 12, 10))
        sub.addWidget(self.feedback)
        tests.addLayout(sub, 1)

    @property
    def edit(self):
        return self.editors.currentWidget()

    def fit(self):
        small = self.lab.width() < 1320
        self.side.setFixedWidth(264 if small else 305)
        self.title.setFont(font(21 if small else 25, 700))
        for i in range(2):
            self.editors.widget(i).size_font(13 if small else 15)
            self.refs.widget(i).size_font(13 if small else 14)
        self.elide_title()

    def elide_title(self):
        name = self.name(self.p)
        self.title.setToolTip(name)
        self.title.setText(
            self.title.fontMetrics().elidedText(name, Qt.ElideRight, max(100, self.title.width()))
        )

    def showEvent(self, event):
        super().showEvent(event)
        self.elide_title()
        item = self.list.currentItem()
        if item:
            self.list.scrollToItem(item, QAbstractItemView.PositionAtCenter)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.elide_title()

    def clear_filters(self):
        for widget in [self.difficulty, self.status, self.topic]:
            widget.setCurrentIndex(0)
        self.search.clear()

    def open_match(self):
        query = self.search.text().strip().lstrip("#")
        if not self.list.count():
            return
        row = next(
            (i for i in range(self.list.count()) if str(self.list.item(i).data(Qt.UserRole)) == query), 0
        )
        self.list.setCurrentRow(row)
        self.edit.setFocus()

    def refresh_list(self, *_):
        query = self.search.text().strip().lower()
        level = self.difficulty.currentData()
        status = self.status.currentIndex()
        topic = self.topic.currentData()
        solved = self.solved
        self.total.setText(f"{len(solved)} / {len(BANK)}")
        self.total.setToolTip(self.t("Solved in either language", "任意语言通过的题数"))
        self.list.blockSignals(True)
        self.list.clear()
        for p in BANK:
            n = p["id"]
            if level and p["level"] != level or topic and p["topic"] != topic:
                continue
            if not [
                True,
                n not in solved,
                n in self.attempts and n not in solved,
                n in solved,
                n in self.pins,
            ][status]:
                continue
            if query.startswith("#"):
                if str(n) != query[1:]:
                    continue
            elif (
                query
                and query
                not in " ".join([str(n), p["name"], p["cn"], p["method"], *TOPICS[p["topic"]]]).lower()
            ):
                continue
            item = QListWidgetItem(self.name(p))
            item.setData(Qt.UserRole, n)
            item.setToolTip(self.name(p))
            self.list.addItem(item)
            if n == self.number:
                self.list.setCurrentItem(item)
        self.list.blockSignals(False)
        n = self.list.count()
        self.count.setText(
            self.t(f"{n} results", f"共 {n} 题") if n else self.t("No matches", "未找到匹配题目")
        )
        for b in self.arrows:
            b.setEnabled(n > 1 or n == 1 and not self.list.currentItem())
        self.shuffle_btn.setEnabled(n > 1 or n == 1 and not self.list.currentItem())

    def shuffle(self):
        choices = [i for i in range(self.list.count()) if i != self.list.currentRow()]
        if choices:
            self.list.setCurrentRow(random.choice(choices))

    def advance(self, d):
        n = self.list.count()
        if not n:
            return
        i = self.list.currentRow()
        self.list.setCurrentRow((i + d) % n if i >= 0 else 0 if d > 0 else n - 1)

    def select_item(self, item, old=None):
        if not item or item.data(Qt.UserRole) == self.number:
            return
        self.stop_job()
        self.number = item.data(Qt.UserRole)
        self.show_problem()
        self.timer.start()
        self.list.viewport().update()

    def pin(self):
        self.pins.symmetric_difference_update({self.number})
        self.update_star()
        self.refresh_list()
        self.timer.start()

    def update_star(self):
        on = self.number in self.pins
        self.star.setText("★" if on else "☆")
        self.star.setStyleSheet(theme.css("font-size:22px;color:" + ("#cc8300" if on else MUTED) + ";"))

    def show_page(self, i):
        self.page = i
        for k, b in enumerate(self.tabs):
            b.setChecked(k == i)
        self.desc.setCurrentIndex(i)

    def show_problem(self):
        t = self.t
        p = self.p
        self.elide_title()
        self.update_star()
        _, fg, bg = LEVELS[p["level"]]
        self.badge.setText(self.level(p))
        self.badge.setStyleSheet(theme.css(f"background:{bg};color:{fg};border-radius:6px;padding:3px 9px;"))
        self.category.setText(self.lab.text(TOPICS[p["topic"]]))
        style = """<style>p{line-height:140%;margin-top:0px;margin-bottom:12px;}
            h3{font-size:15px;color:#6148c7;margin-top:18px;margin-bottom:6px;}
            td{font-size:14px;color:#374767;}
            code{font-family:Consolas;color:#182c52;font-size:14px;}</style>"""
        html = style + "<p>" + escape(self.lab.text(p["task"])) + "</p>"
        pix = diagram(p)
        if pix:
            from PyQt5.QtGui import QTextDocument

            self.task.document().addResource(QTextDocument.ImageResource, QUrl("bars"), pix.toImage())
            html += '<p style="line-height:100%;background-color:#f5f6fc;" align="center"><img src="bars" width="286" height="111"></p>'
        for k, (args, expected) in enumerate(p["cases"][:2], 1):
            data = escape(args_text(p, args)).replace("\n", "<br>")
            html += f"""<h3>{t("Example", "示例")} {k}</h3>
            <table width="100%" cellpadding="9" cellspacing="0" bgcolor="#f5f7fc"><tr>
            <td><code>{data}</code><br>{t("Returns", "返回")} &nbsp;<code><b>{escape(literal(expected))}</b></code></td>
            </tr></table>"""
            if k == 1:
                html += (
                    '<p style="margin-top:8px;font-size:14px;color:#475671">'
                    + escape(self.lab.text(p["explanation"]))
                    + "</p>"
                )
        goal = p["goal"]
        if self.lab.cn:
            for a, b in [
                ("space", "空间"),
                ("total characters", "字符总数"),
                ("typical", "一般"),
                ("worst", "最坏"),
                ("average", "平均"),
            ]:
                goal = goal.replace(a, b)
        target = f"<h3>{t('Complexity target', '复杂度目标')}</h3><p>{escape(goal)}</p>"
        self.task.setHtml(html + target)
        self.hint.setHtml(
            style
            + f"<h3>{t('A starting point', '解题思路')}</h3><p>{escape(self.lab.text(p['hint']))}</p>"
            + f"<h3>Java → Python</h3><p>{escape(self.lab.text(p['bridge']))}</p>"
            + target
            + "<p>"
            + t(
                "Open Solution to compare the Java and Python code one step at a time.",
                "打开题解，逐步对比 Java 和 Python 的执行过程。",
            )
            + "</p>"
        )
        self.show_page(0)
        self.guard = True
        for i, k in enumerate(self.languages):
            self.editors.widget(i).setPlainText(self.drafts.get(f"{self.number}.{k}", p["stub_" + k]))
            self.refs.widget(i).setPlainText(p[k])
        self.guard = False
        self.switch(self.lang, reset_case=True)

    def switch(self, k, reset_case=False):
        selected = 0 if reset_case else self.cases.currentIndex()
        self.stop_job()
        self.lang = k
        idx = list(self.languages).index(k)
        self.editors.setCurrentIndex(idx)
        self.refs.setCurrentIndex(idx)
        self.reference_name.setText(k.title())
        self.update_languages()
        self.clear_results(selected)
        self.timer.start()

    def update_languages(self):
        for lang, button in self.languages.items():
            button.setChecked(lang == self.lang)
            button.setText(" " + lang.title() + ("  ✓" if self.number in self.passed[lang] else ""))

    def reset(self):
        self.edit.selectAll()
        self.edit.insertPlainText(self.p["stub_" + self.lang])
        self.edit.setFocus()

    def edited(self):
        if self.guard:
            return
        self.stop_job()
        text = self.edit.toPlainText()
        if text == self.p["stub_" + self.lang]:
            self.drafts.pop(self.key, None)
        else:
            self.drafts[self.key] = text
        self.timer.start()
        if self.result is not None:
            self.clear_results(self.cases.currentIndex())

    def save(self):
        self.timer.stop()
        state = {
            "id": self.number,
            "lang": self.lang,
            "drafts": self.drafts,
            "custom": self.custom,
            "pins": sorted(self.pins),
            "attempts": sorted(self.attempts),
            **{k: sorted(s) for k, s in self.passed.items()},
        }
        try:
            tmp = self.file.with_suffix(".tmp")
            tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.file)
        except OSError:
            self.lab.setWindowTitle(
                self.t("Java2Python Lab · Could not save draft", "Java2Python Lab · 保存草稿失败")
            )

    def export(self):
        name = "Solution.java" if self.lang == "java" else f"problem_{self.number}.py"
        path, _ = QFileDialog.getSaveFileName(self, self.t("Export", "导出"), name)
        if path:
            try:
                Path(path).write_text(self.edit.toPlainText(), encoding="utf-8")
            except OSError as err:
                QMessageBox.warning(self, "Java2Python Lab", str(err))

    def set_summary(self, text, color=INK):
        self.summary.setText(text)
        self.summary.setToolTip(text)
        self.summary.setStyleSheet(theme.css("color:" + color + ";background:transparent;"))

    def all_cases(self):
        return self.p["cases"] + self.custom.get(str(self.number), [])

    def case_name(self, index):
        base = len(self.p["cases"])
        if index >= base:
            return self.t("Custom", "自定义") + f" {index - base + 1}"
        title = self.t("Example", "示例") if index < 2 else self.t("Case", "用例")
        return f"{title} {index + 1}"

    def custom_dialog(self):
        t = self.t
        key = str(self.number)
        index = self.cases.currentIndex()
        base = len(self.p["cases"])
        cases = self.all_cases()
        editing = base <= index < len(cases)
        args, expected = cases[index] if 0 <= index < len(cases) else cases[0]
        d, col = self.lab.dialog(
            t("Custom case", "自定义用例"),
            t(
                "Enter arguments in order as a JSON array. Run case checks this input only. F5 grades built-in cases.",
                "请按顺序填写 JSON 参数数组。「运行此例」只检查当前输入，F5 仅评测内置用例。",
            ),
        )
        fields = []
        signature = ", ".join(f"{name} ({JAVA_TYPES[k]})" for name, k in self.p["params"])
        for name, value in [
            (t("Arguments", "参数") + "  ·  " + signature, args),
            (t("Expected result", "期望结果") + "  ·  " + JAVA_TYPES[self.p["ret"]], expected),
        ]:
            col.addWidget(label(name, 14, INK, 600))
            field = QPlainTextEdit(literal(value))
            field.setObjectName("input")
            field.setFont(font(14, mono=True))
            col.addWidget(field, 1)
            fields.append(field)
        error = label("", 13, RED)
        error.setWordWrap(True)
        col.addWidget(error)
        buttons = layout(gap=8)
        col.addLayout(buttons)

        def commit(action):
            custom = self.custom.setdefault(key, [])
            if action == "delete":
                del custom[index - base]
                target = min(index, base + len(custom) - 1)
            else:
                try:
                    case = [json.loads(field.toPlainText()) for field in fields]
                except (ValueError, RecursionError):
                    error.setText(
                        t(
                            "Use valid JSON in both fields. Quote strings with double quotes.",
                            "请填写有效的 JSON，字符串使用双引号。",
                        )
                    )
                    return
                if not valid_case(self.p, case):
                    error.setText(
                        t(
                            "Check the argument count, types and expected result against the labels above.",
                            "请按上方提示检查参数数量、类型和期望结果。",
                        )
                    )
                    return
                if action == "edit":
                    custom[index - base] = case
                    target = index
                else:
                    custom.append(case)
                    target = base + len(custom) - 1
            self.save()
            self.clear_results(target)
            d.accept()

        if editing:
            delete = btn(t("Delete case", "删除用例"), kind="secondary")
            delete.clicked.connect(lambda: commit("delete"))
            buttons.addWidget(delete)
        buttons.addStretch()
        cancel = btn(t("Cancel", "取消"), kind="secondary")
        cancel.clicked.connect(d.reject)
        buttons.addWidget(cancel)
        add = btn(
            t("Save as new", "另存为新用例") if editing else t("Add case", "添加用例"),
            kind="secondary" if editing else "primary",
        )
        add.clicked.connect(lambda: commit("add"))
        buttons.addWidget(add)
        if editing:
            update = btn(t("Save changes", "保存修改"), kind="primary")
            update.clicked.connect(lambda: commit("edit"))
            buttons.addWidget(update)
        d.exec_()
        d.deleteLater()

    def review_case(self):
        index = self.cases.currentIndex()
        cases = self.all_cases()
        if self.job or self.lang != "python" or not 0 <= index < len(cases):
            return
        args = ", ".join(map(repr, cases[index][0]))
        code = self.edit.toPlainText() + f"\nprint(Solution().{self.p['method']}({args}))\n"
        self.lab.coach.import_program(code, "")

    def visualize_case(self):
        index = self.cases.currentIndex()
        cases = self.all_cases()
        if self.job or self.lang != "python" or not 0 <= index < len(cases):
            return
        code = self.edit.toPlainText() + f"\nprint(Solution().{self.p['method']}(*data))\n"
        self.lab.visual.import_program(code, "", literal(cases[index][0]))

    def trace_case(self):
        index = self.cases.currentIndex()
        cases = self.all_cases()
        if self.job or not 0 <= index < len(cases):
            return
        args, expected = cases[index]
        programs = trace_pair(self.p, args, self.lang, self.edit.toPlainText())
        self.lab.trace_problem(
            dict(
                self.p, submission=self.lang, case_index=index, programs=programs, expected=literal(expected)
            )
        )

    def clear_results(self, selected=0):
        self.result = None
        self.edit.point(0)
        n = len(self.p["cases"])
        self.set_summary(self.t(f"Local tests   ·   {n} cases", f"本地测试   ·   {n} 个用例"))
        self.populate_cases(selected)

    def populate_cases(self, selected=0):
        t = self.t
        self.cases.blockSignals(True)
        self.cases.clear()
        rows = self.result["checks"] if self.result else []
        start = self.result.get("start", 0) if self.result else 0
        for i in range(len(self.all_cases())):
            name = self.case_name(i)
            checked = 0 <= i - start < len(rows)
            if checked:
                ok = rows[i - start]["ok"]
                name += "   " + (t("Pass", "通过") if ok else t("Fail", "失败"))
            self.cases.addItem(name)
            if checked:
                self.cases.setItemData(i, theme.ink(GREEN if ok else RED), Qt.ForegroundRole)
        if self.result and self.result["output"]:
            self.cases.addItem(t("Console", "控制台"))
        first = next((start + i for i, r in enumerate(rows) if not r["ok"]), selected)
        first = max(0, min(first, self.cases.count() - 1))
        self.cases.setCurrentIndex(first)
        self.cases.blockSignals(False)
        self.show_case(first)

    def change_case(self, d):
        self.cases.setCurrentIndex((self.cases.currentIndex() + d) % self.cases.count())

    def show_case(self, i):
        t = self.t
        res = self.result
        cases = self.all_cases()
        for button in (self.trace_btn, self.run_case_btn):
            button.setEnabled(not self.job and 0 <= i < len(cases))
        self.visual_btn.setVisible(self.lang == "python")
        self.visual_btn.setEnabled(self.trace_btn.isEnabled())
        self.coach_btn.setVisible(self.lang == "python")
        self.coach_btn.setEnabled(self.trace_btn.isEnabled())
        self.custom_btn.setEnabled(not self.job)
        if i < 0:
            return
        self.edit.point(0)
        if res and res["error"]:
            self.feedback.setPlainText(res["error"])
            self.edit.point(res["line"], True)
            return
        if i >= len(cases):
            self.feedback.setPlainText(res["output"] if res else "")
            return
        args, expected = cases[i]

        def row(title, value, color=INK):
            return f'<tr><td valign="top" style="color:{MUTED}">{title} &nbsp;</td><td style="color:{color};font-family:Consolas">{escape(value).replace(chr(10), "<br>")}</td></tr>'

        html = row(t("Input", "输入"), args_text(self.p, args))
        html += row(t("Expected", "预期结果"), literal(expected))
        if res and 0 <= i - res.get("start", 0) < len(res["checks"]):
            check = res["checks"][i - res.get("start", 0)]
            self.edit.point(check["line"], True)
            html += row(t("Returned", "实际结果"), check["actual"], GREEN if check["ok"] else RED)
        self.feedback.setHtml('<table cellspacing="0" cellpadding="3">' + html + "</table>")

    def run(self, examples=False, selected=False):
        if self.job:
            self.stop_job()
            return
        from lab.execution import failure

        p = self.p
        start = self.cases.currentIndex() if selected else 0
        if selected and not 0 <= start < len(self.all_cases()):
            return
        cases = [self.all_cases()[start]] if selected else p["cases"][:2] if examples else p["cases"]
        req = {
            "problem": {key: p[key] for key in ("id", "method", "params")},
            "lang": self.lang,
            "code": self.edit.toPlainText(),
            "cases": cases,
        }
        try:
            tmp = tempfile.TemporaryDirectory(prefix="j2p-check-")
            d = Path(tmp.name)
            (d / "in.json").write_text(json.dumps(req), encoding="utf-8")
        except OSError as err:
            self.result = failure(str(err))
            self.set_summary(self.t("Could not start", "启动失败"), RED)
            self.populate_cases(start)
            return
        self.clear_results(start)
        self.set_summary(self.t("Running…", "运行中…"), PURPLE)
        self.try_btn.setEnabled(False)
        self.attempts.add(self.number)
        self.save()
        self.refresh_list()
        proc = QProcess(self)
        proc.setWorkingDirectory(str(d))
        proc.setStandardOutputFile(QProcess.nullDevice())
        proc.setStandardErrorFile(QProcess.nullDevice())
        timer = QTimer(proc, interval=14000 if self.lang == "java" else 4500, singleShot=True)
        self.job = (proc, tmp, timer, not (selected or examples), start)
        self.show_case(start)
        timer.timeout.connect(lambda: self.finish(proc, "timeout"))
        proc.finished.connect(lambda status, _: self.finish(proc, "" if not status else "error"))
        proc.errorOccurred.connect(
            lambda err: self.finish(proc, "error") if err == QProcess.FailedToStart else None
        )
        args = ["--worker", str(d)]
        if not getattr(sys, "frozen", False):
            args = ["-B", str(Path(__file__).resolve().parents[1] / "main.py")] + args
        self.lab.set_run()
        timer.start()
        proc.start(sys.executable, args)

    def stop_job(self):
        if self.job:
            self.finish(self.job[0], "cancel")

    def finish(self, proc, reason):
        from lab.execution import failure

        if not self.job or proc is not self.job[0]:
            return
        _, tmp, timer, graded, start = self.job
        self.job = None
        timer.stop()
        if proc.state() != QProcess.NotRunning:
            proc.kill()
            proc.waitForFinished(1300)
        t = self.t
        try:
            if reason == "cancel":
                self.clear_results()
                return
            if reason == "timeout":
                self.result = failure(
                    t(
                        "Time limit reached. Check for infinite loops or repeated work.",
                        "超过时间限制，请检查死循环或重复计算。",
                    )
                )
            elif reason:
                raise ValueError
            else:
                self.result = json.loads((Path(tmp.name) / "result.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.result = failure(t("The checker stopped without a result.", "运行器未能返回结果。"))
        finally:
            proc.deleteLater()
            try:
                tmp.cleanup()
            except OSError:
                pass
            self.try_btn.setEnabled(True)
            self.lab.set_run()
        self.result["start"] = start
        self.display_result()
        if (
            graded
            and len(self.result["checks"]) == len(self.p["cases"])
            and all(r["ok"] for r in self.result["checks"])
        ):
            self.passed[self.lang].add(self.number)
            self.update_languages()
            self.refresh_list()
            self.save()

    def display_result(self):
        t = self.t
        rows = self.result["checks"]
        examples = len(rows) == 2
        passed = sum(row["ok"] for row in rows)
        if self.result["error"]:
            self.set_summary(t("Execution error", "运行出错"), RED)
        else:
            ok = passed == len(rows)
            label = t("Examples", "示例") if examples else t("Local tests", "本地测试")
            if len(rows) == 1:
                label = self.case_name(self.result["start"])
            self.set_summary(
                f"{label}   ·   {passed} / {len(rows)} " + t("passed", "通过"), GREEN if ok else RED
            )
        self.populate_cases(self.result.get("start", 0))
