"""Editable Python benchmark pairs and the per-size timing display in Coach."""

from PyQt5.QtCore import QRectF, Qt
from PyQt5.QtGui import QPainter
from PyQt5.QtWidgets import QApplication, QComboBox, QMessageBox, QSizePolicy, QWidget

from lab import theme
from lab.benchmark import SHAPES, SIZES
from lab.coach_practice import CHALLENGES
from lab.editor import Editor
from lab.paint import GREEN, INK, MUTED, PURPLE, RED, Panels, box, btn, font, label, layout, rule


# Reuse runnable solutions that take a flat list of integers, including the original loop demo.
PRESETS = [CHALLENGES[i] for i in (0, 1, 2, 8)]
COLORS = (PURPLE, "#078276")


def duration(us):
    if us >= 1000:
        return f"{us / 1000:.2f} ms"
    return f"{us:.2f} µs"


def comparison(a, b, t):
    if min(a, b) < 1:
        return t("Too short", "耗时太短")
    ratio = max(a, b) / min(a, b)
    if ratio < 1.05:
        return t("Within 5%", "相差不到 5%")
    faster = "B" if a > b else "A"
    return t(f"{faster} faster  ·  {ratio:.2f}×", f"{faster} 更快  ·  {ratio:.2f}×")


class TimingChart(QWidget):
    """Two bars per input size. Only compare lengths within a row."""

    def __init__(self, t):
        super().__init__()
        self.t = t
        self.rows = []
        self.setFixedHeight(134)

    def show_rows(self, rows):
        self.rows = rows
        self.setAccessibleName(
            "\n".join(
                f"{size}   A {duration(a)}   B {duration(b)}   {comparison(a, b, self.t)}"
                for size, (a, b) in zip(SIZES, rows)
            )
        )
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        width = self.width()
        split = (width - 240) // 2

        def caption(x, y, w, text, color=MUTED, bold=False):
            p.setPen(theme.ink(color))
            p.setFont(font(13, 600 if bold else 400))
            p.drawText(QRectF(x, y, w, 24), Qt.AlignLeft | Qt.AlignVCenter, text)

        caption(0, 0, 90, self.t("Items", "元素个数"))
        caption(90, 0, split, self.t("A   Original", "A   原始版本"), COLORS[0], True)
        caption(90 + split, 0, split, self.t("B   Candidate", "B   对比版本"), COLORS[1], True)
        caption(width - 145, 0, 145, self.t("Comparison", "结果对比"))
        for i, size in enumerate(SIZES):
            y = 29 + i * 35
            row = self.rows[i] if self.rows else None
            caption(0, y, 85, f"{size:,}", INK, True)
            for j in (0, 1):
                x = 90 + j * split
                bar = max(10, split - 110)
                p.setPen(Qt.NoPen)
                p.setBrush(theme.surface("#eff2f8"))
                p.drawRoundedRect(QRectF(x, y + 7, bar, 11), 5, 5)
                if row:
                    fraction = row[j] / max(0.001, *row)
                    p.setBrush(theme.ink(COLORS[j]))
                    p.drawRoundedRect(QRectF(x, y + 7, max(2, bar * fraction), 11), 5, 5)
                caption(x + bar + 10, y, 99, duration(row[j]) if row else "—", INK)
            caption(width - 145, y, 145, comparison(*row, self.t) if row else "—", INK, True)
        p.end()


class BenchView(QWidget):
    def __init__(self, coach, shape):
        super().__init__()
        self.coach = coach
        self.lab, self.t = coach.lab, coach.t
        t = self.t
        self.report = None
        self.loading = False
        main = layout(self, True, 11, (18, 16, 18, 17))
        head = layout(gap=9)
        main.addLayout(head)
        self.title = label("", 22, INK, 700)
        self.title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        head.addWidget(self.title, 1)
        self.from_review = btn(
            t("Copy review pair", "复制审查代码"),
            kind="secondary",
            hint=t("Copy the two Review versions into this pair", "将代码审查的两个版本复制到此处"),
        )
        self.from_review.clicked.connect(self.copy_review)
        head.addWidget(self.from_review)
        head.addWidget(label(t("Input", "输入"), 13, MUTED))
        self.shape = QComboBox()
        self.shape.setObjectName("visualPicker")
        self.shape.setAccessibleName(t("Integer distribution", "整数分布"))
        self.shape.addItems([t(*entry) for entry in SHAPES])
        if type(shape) is int and 0 <= shape < len(SHAPES):
            self.shape.setCurrentIndex(shape)
        self.shape.currentIndexChanged.connect(self.changed)
        head.addWidget(self.shape)
        info = label(
            t(
                "Edit both solve(nums) functions. F5 calls each repeatedly on fresh integer lists. Only benchmark trusted code.",
                "编辑两侧的 solve(nums)。按 F5 将用新的整数列表多次调用两个函数。请只测试可信代码。",
            ),
            14,
            MUTED,
        )
        info.setWordWrap(True)
        main.addWidget(info)
        panels = Panels(self.lab, "benchmark")
        main.addWidget(panels, 1)
        self.editors = []
        for i, name in enumerate((t("A   Original", "A   原始版本"), t("B   Candidate", "B   对比版本"))):
            pane = box(panels, stretch=1)
            row = layout(gap=6, pad=(14, 7, 10, 7))
            pane.addLayout(row)
            row.addWidget(label(name, 15, COLORS[i], 600), 1)
            if i == 1:
                copy = btn(
                    t("Copy A → B", "复制 A 到 B"),
                    kind="link",
                    hint=t("Undo with Ctrl+Z", "可用 Ctrl+Z 撤销"),
                )
                copy.clicked.connect(lambda: self.replace(1, self.editors[0].toPlainText()))
                row.addWidget(copy)
            reset = btn(
                sym="reset", hint=t("Reset this version · Ctrl+Z to undo", "重置此版本 · Ctrl+Z 撤销")
            )
            reset.clicked.connect(lambda _, index=i: self.replace(index, self.original(index)))
            row.addWidget(reset)
            rule(pane)
            pane.addSpacing(8)
            editor = Editor()
            editor.setAccessibleName(name)
            editor.textChanged.connect(self.changed)
            self.editors.append(editor)
            pane.addWidget(editor, 1)
            pane.addSpacing(8)
        area = box(main, "card", True, 4, (16, 10, 16, 11))
        row = layout(gap=8)
        area.addLayout(row)
        row.addWidget(label(t("Median time per call", "单次耗时中位数"), 16, INK, 700))
        row.addStretch()
        row.addWidget(label(t("Bars scaled within each row", "每行独立缩放"), 13, MUTED))
        self.copy_btn = btn(t("Copy CSV", "复制 CSV"), kind="link")
        self.copy_btn.clicked.connect(self.copy_csv)
        row.addWidget(self.copy_btn)
        self.chart = TimingChart(t)
        area.addWidget(self.chart)
        rule(area)
        self.status = theme.Browser()
        self.status.setFixedHeight(45)
        self.status.document().setDocumentMargin(1)
        area.addWidget(self.status)

    def original(self, slot):
        return self.coach.lesson.script(bool(slot))

    def load(self):
        self.loading = True
        for slot, editor in enumerate(self.editors):
            editor.setPlainText(self.coach.drafts.get(f"{self.coach.key}.{slot}", self.original(slot)))
        self.loading = False
        self.reset_result()

    def reset_result(self):
        modified = any(f"{self.coach.key}.{i}" in self.coach.drafts for i in range(2))
        self.title.setText(
            self.t("Custom comparison", "自定义对比") if modified else self.t(*self.coach.lesson.title)
        )
        self.report = None
        for editor in self.editors:
            editor.point(0)
        self.chart.show_rows([])
        self.copy_btn.setEnabled(False)
        self.message(
            self.t(
                "F5 checks results and input changes before timing. Return values from solve without printing. Use only imports and function definitions at the top level.",
                "F5 先核对结果和输入是否改变，再测速。请用 solve 返回结果，不要打印。顶层只保留导入和函数定义。",
            )
        )

    def changed(self):
        if self.loading:
            return
        if "coach" in self.lab.jobs:
            self.lab.cancel()
        for i, editor in enumerate(self.editors):
            key = f"{self.coach.key}.{i}"
            if editor.toPlainText() == self.original(i):
                self.coach.drafts.pop(key, None)
            else:
                self.coach.drafts[key] = editor.toPlainText()
        self.coach.save_timer.start()
        self.reset_result()

    def replace(self, slot, source):
        editor = self.editors[slot]
        editor.selectAll()
        editor.insertPlainText(source)
        editor.moveCursor(editor.textCursor().Start)
        editor.setFocus()

    def copy_review(self):
        t = self.t
        if any(editor.toPlainText() != self.original(i) for i, editor in enumerate(self.editors)):
            if (
                QMessageBox.question(
                    self,
                    t("Replace both drafts?", "替换两个草稿？"),
                    t(
                        "Copy the Review pair here? Ctrl+Z restores each editor separately.",
                        "复制审查代码到这里？可在两侧分别按 Ctrl+Z 撤销。",
                    ),
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                != QMessageBox.Yes
            ):
                return
        for i, source in enumerate(self.coach.review_pair()):
            self.replace(i, source)

    def message(self, text, color=MUTED):
        self.status.setStyleSheet(theme.css(f"color:{color};background:transparent;border:0"))
        self.status.setPlainText(text)

    def run(self):
        self.reset_result()
        self.message(
            self.t(
                "Checking both versions and measuring…   Esc stops the run.",
                "正在核对两个版本并测速…   按 Esc 停止。",
            ),
            PURPLE,
        )
        self.coach.save()
        a, b = [e.toPlainText() for e in self.editors]
        self.lab.start_jobs(
            ["coach"], dict(coach="compare", code=a, other=b, shape=self.shape.currentIndex())
        )

    def finished(self, report):
        t = self.t
        if report is None:
            self.message(t("Stopped", "已停止"))
            return
        if report.get("error"):
            self.message(report["error"], RED)
            return
        self.report = report
        if "rows" in report:
            self.chart.show_rows(report["rows"])
            self.copy_btn.setEnabled(True)
            n, r = report["checks"], report["rounds"]
            self.message(
                t(
                    f"Matched on {n} inputs  ·  {r} timed runs per size  ·  Execution order alternates. Small differences can be noise.",
                    f"{n} 组输入结果一致  ·  每种规模计时 {r} 次  ·  交替执行两个版本。细微差异可能来自测量波动。",
                ),
                GREEN,
            )
            return
        slot = report["slot"]
        version = "AB"[slot]
        self.editors[slot].point(report.get("line", 0) or 0, True)
        issue = report["issue"]
        if issue == "error":
            text = version + "   ·   " + report["detail"]
        elif issue == "output":
            text = t(
                f"{version} printed output. Return the result instead.",
                f"{version} 打印了输出。请改为返回结果。",
            )
        elif issue == "mutation":
            text = t(f"{version} changed the input.", f"{version} 修改了输入。") + "  " + report["sample"]
        else:
            text = (
                t("Results differ", "结果不同")
                if issue == "mismatch"
                else t(f"{version} changed its result", f"{version} 返回值不稳定")
            )
            first = "A" if issue == "mismatch" else t("First result", "首次结果")
            text += f"   ·   n = {report['size']}   {report['sample']}\n{first}   {report['expected']}      {version}   {report['actual']}"
        self.message(text, RED)

    def copy_csv(self):
        shape = SHAPES[self.shape.currentIndex()][0]
        rows = ["input,items,A_us,B_us,rounds"]
        for size, (a, b) in zip(SIZES, self.report["rows"]):
            rows.append(f"{shape},{size},{a:.3f},{b:.3f},{self.report['rounds']}")
        QApplication.clipboard().setText("\n".join(rows))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        for editor in self.editors:
            editor.size_font(13 if self.width() < 1010 or self.height() < 770 else 15)
