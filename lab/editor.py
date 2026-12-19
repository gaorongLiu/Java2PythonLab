"""Two language-aware text editors, with line markers separate from the caret."""

import re
from PyQt5.QtCore import Qt
from PyQt5.QtGui import (
    QPainter,
    QColor,
    QTextCursor,
    QTextFormat,
    QSyntaxHighlighter,
    QPolygon,
    QTextBlockUserData,
)
from PyQt5.QtCore import QPoint
from PyQt5.QtWidgets import QPlainTextEdit, QWidget, QTextEdit
from lab import theme
from lab.paint import font, PURPLE, RED

JKEY = "static class void return if else for while do int char float boolean double long byte short public protected private import package new try catch finally throw throws final var this extends implements interface break continue default switch case"
PKEY = "import from as def if elif else for in class return lambda and or not is while try except finally with continue break pass yield raise global assert async await"


class Highlighter(QSyntaxHighlighter):
    colors = {
        "string": "#107855",
        "comment": "#7d8c9f",
        "number": "#b85816",
        "keyword": "#9143b7",
        "type": "#047d90",
        "method": "#1959ae",
        "op": "#8a4cc0",
        "builtin": "#1168b9",
    }

    def __init__(self, document, java):
        super().__init__(document)
        words = JKEY if java else PKEY
        self.java = java
        self.rx = re.compile(
            (r"(?P<comment>//.*|/\*.*?\*/)" if java else r"(?P<comment>#.*)")
            + r"""|(?P<string>[furb]?"(?:\\.|[^"\\])*"|[furb]?'(?:\\.|[^'\\])*')"""
            + r"|(?P<keyword>\b(?:"
            + words.replace(" ", "|")
            + r")\b)"
            + r"|(?P<number>\b(?:true|false|null|None|True|False|[0-9]+(?:\.[0-9]+)?)\b)"
            + r"|(?P<type>\b[A-Z]\w*)|(?P<builtin>\b(?:list|str|dict|int|bool|float|set|tuple)\b)"
            + r"|(?P<method>\b\w+(?=\())|(?P<op>==|[-*+=/%<>])"
        )

    def highlightBlock(self, text):
        for m in self.rx.finditer(text):
            self.setFormat(m.start(), len(m[0]), theme.ink(self.colors[m.lastgroup]))


class Numbers(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.e = editor

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.e.replay:
            block = self.e.cursorForPosition(QPoint(0, event.y())).block()
            rect = self.e.blockBoundingGeometry(block).translated(self.e.contentOffset())
            if rect.top() <= event.y() < rect.bottom():
                self.e.toggle_breakpoint(block)

    def paintEvent(self, e):
        p = QPainter(self)
        editor = self.e
        p.setFont(editor.font())
        block = editor.firstVisibleBlock()
        while block.isValid():
            rect = editor.blockBoundingGeometry(block).translated(editor.contentOffset())
            if rect.top() > e.rect().bottom():
                break
            line = block.blockNumber() + 1
            hue = RED if editor.error else PURPLE
            hit = line == editor.marker
            if block.userData() is not None:
                p.setPen(QColor(PURPLE) if hit else Qt.NoPen)
                p.setBrush(QColor(RED))
                p.drawEllipse(QPoint(10, round(rect.center().y())), 5, 5)
            elif hit:
                y = round(rect.center().y())
                p.setPen(Qt.NoPen)
                p.setBrush(theme.ink(hue))
                p.drawPolygon(QPolygon([QPoint(7, y - 5), QPoint(14, y), QPoint(7, y + 5)]))
            p.setPen(QColor(hue if hit else "#9ca7b9"))
            p.drawText(
                12,
                round(rect.top()),
                self.width() - 23,
                round(rect.height()),
                Qt.AlignRight | Qt.AlignVCenter,
                str(line),
            )
            block = block.next()
        p.end()


class Editor(QPlainTextEdit):
    def __init__(self, java=False, replay=False):
        super().__init__()
        self.java = java
        self.replay = replay
        self.setObjectName("source")
        self.setLineWrapMode(self.NoWrap)
        self.setMinimumSize(120, 80)
        self.setViewportMargins(50, 0, 0, 0)
        self.marker = 0
        self.error = False
        self.numbers = Numbers(self)
        self.highlighter = Highlighter(self.document(), java)
        self.size_font(15)
        self.updateRequest.connect(lambda *_: self.numbers.update())
        self.textChanged.connect(lambda: self.point(0))

    def toggle_breakpoint(self, block):
        if self.replay and block.isValid():
            block.setUserData(QTextBlockUserData() if block.userData() is None else None)
            self.numbers.update()

    def has_breakpoint(self, line):
        block = self.document().findBlockByNumber(line - 1)
        return block.isValid() and block.userData() is not None

    def size_font(self, size):
        self.setFont(font(size, mono=True))
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * 4)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.numbers.setGeometry(0, 0, 50, self.height())

    def point(self, n, error=False, reveal=True):
        self.marker = n
        self.error = error
        marks = []
        block = self.document().findBlockByNumber(n - 1) if n else None
        if block is not None and block.isValid():
            sel = QTextEdit.ExtraSelection()
            sel.cursor = QTextCursor(block)
            sel.format.setBackground(theme.surface("#ffe6ea" if error else "#eeeaff"))
            sel.format.setProperty(QTextFormat.FullWidthSelection, True)
            marks.append(sel)
            if reveal:
                r = self.blockBoundingGeometry(block).translated(self.contentOffset())
                if r.top() < 0 or r.bottom() > self.viewport().height():
                    self.verticalScrollBar().setValue(
                        max(0, n - 1 - self.viewport().height() // (2 * self.fontMetrics().height()))
                    )
        self.setExtraSelections(marks)
        self.numbers.update()

    def keyPressEvent(self, event):
        c = self.textCursor()
        before = c.block().text()[: c.positionInBlock()]
        k = event.key()
        if k == Qt.Key_F8 and self.replay:
            self.toggle_breakpoint(c.block())
            return
        if k in (Qt.Key_Tab, Qt.Key_Backtab):
            if not c.hasSelection() and k == Qt.Key_Tab:
                self.insertPlainText(" " * (4 - len(before) % 4))
                return
            begin, end = c.selectionStart(), c.selectionEnd()
            c.setPosition(begin)
            c.movePosition(c.StartOfBlock)
            start = c.position()
            c.setPosition(max(begin, end - 1), c.KeepAnchor)
            c.movePosition(c.EndOfBlock, c.KeepAnchor)
            lines = c.selectedText().split("\u2029")
            c.insertText(
                "\n".join(("    " + s) if k == Qt.Key_Tab else re.sub(r"^ {1,4}", "", s) for s in lines)
            )
            c.setPosition(start, c.KeepAnchor)
            self.setTextCursor(c)
            return
        if k in (Qt.Key_Return, Qt.Key_Enter):
            indent = re.match(r"\s*", before)[0]
            if before.rstrip().endswith("{" if self.java else ":"):
                indent += "    "
            self.insertPlainText("\n" + indent)
            return
        if k == Qt.Key_Backspace and before and not before.strip() and not c.hasSelection():
            c.movePosition(c.Left, c.KeepAnchor, (len(before) - 1) % 4 + 1)
            c.removeSelectedText()
            return
        super().keyPressEvent(event)
