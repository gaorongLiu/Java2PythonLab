"""Compiler behavior, chapter previews and the desktop experiment workflow."""

import os
import sys
import time
import tempfile
from pathlib import Path
from unittest.mock import patch
import unittest
from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QDialog, QPushButton, QTextBrowser

from lab.inside_lessons import CHAPTERS
from lab.internals import PAIRS, PREVIEWS
from lab.microscope import inspect_code, MAX_EVENTS
from lab.window import Lab, create_app


class Inspector(unittest.TestCase):
    def test_chapters(self):
        self.assertEqual(len(CHAPTERS), 12)
        self.assertEqual({c.key for c in CHAPTERS} | {"demo"}, set(PREVIEWS))
        for chapter in CHAPTERS:
            with self.subTest(chapter=chapter.key):
                self.assertEqual(len(chapter.stages), 4)
                self.assertEqual(len(chapter.choices), 3)
                self.assertTrue(all(chapter.choices[chapter.answer]))
                for title, body in chapter.stages:
                    self.assertTrue(all(title) and all(body))
                res = inspect_code(chapter.code, True)
                self.assertFalse(res["error"], res["error"])
                self.assertEqual(res["output"].strip(), chapter.output)
                self.assertEqual(PREVIEWS[chapter.key][1]["output"], res["output"])
                for k in ("tree", "tokens", "scope", "dis", "events"):
                    self.assertTrue(res[k], k)
                for line, offset, op, *_ in res["events"]:
                    if line == 0:
                        # CPython 3.10 marks the generator prologue as artificial.
                        self.assertEqual((chapter.key, offset, op), ("yield", 0, "GEN_START"))
                    else:
                        self.assertIn(line, range(1, len(chapter.code.splitlines()) + 1))

    def test_compile_only_and_constant_folding(self):
        src = "def price(qty):\n    return qty * (3 + 1)\n\nraise ValueError('boom')"
        r = inspect_code(src, False)
        self.assertFalse(r["executed"] or r["events"] or r["error"])
        self.assertIn("qty", r["scope"])
        self.assertIn("PLUS", r["tokens"])
        self.assertTrue(any(node[3] == "Add" and node[1] == 2 for node in r["tree"]))
        self.assertNotIn("BINARY_ADD", r["dis"])
        self.assertIn("None, 4", r["dis"])
        r = inspect_code(src, True)
        self.assertEqual(r["line"], 4)
        self.assertIn("ValueError", r["error"])

    def test_real_frames_and_limit(self):
        r = inspect_code(CHAPTERS[4].code, True)
        self.assertTrue(
            any(x[4] == ["<module>", "total", "total", "total"] and "n = 1" in x[5] for x in r["events"])
        )
        r = inspect_code("for i in range(4000):\n    x = i\nprint(x)", True)
        self.assertEqual(len(r["events"]), MAX_EVENTS)
        self.assertTrue(r["clipped"])
        self.assertEqual(r["output"], "3999\n")

    def test_regressions_from_experiments(self):
        r = inspect_code(CHAPTERS[1].code.replace("nonlocal n", "pass"), True)
        self.assertIn("UnboundLocalError", r["error"])
        r = inspect_code(CHAPTERS[3].code.replace("7, 5", "'7', '5'"), True)
        self.assertEqual(r["output"], "75\n")
        r = inspect_code(
            CHAPTERS[7].code.replace("super().__new__(cls)", "42").replace("item.seat", "item"), True
        )
        self.assertEqual(r["output"], "new 8\n42\n")
        r = inspect_code(CHAPTERS[9].code.replace("del a, b", "saved = a\ndel a, b"), True)
        self.assertEqual(r["output"], "False\nFalse\n")
        self.assertIn("iadd", PAIRS["add"][2])
        self.assertIn("putstatic", PAIRS["class"][2])
        self.assertIn("invokespecial", PAIRS["new"][2])
        self.assertIn("STORE_NAME", PAIRS["class"][-1])


class InternalsUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or create_app()
        if os.getenv("LAB_BINARY"):
            for name, value in (
                ("executable", str(Path(os.environ["LAB_BINARY"]).resolve())),
                ("frozen", True),
            ):
                p = patch.object(sys, name, value, create=True)
                p.start()
                cls.addClassCleanup(p.stop)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.w = Lab(tmp.name)
        self.addCleanup(self.w.close)
        self.w.setAttribute(Qt.WA_DontShowOnScreen)
        self.w.show()
        self.w.modes[4].click()
        self.app.processEvents()
        self.b = self.w.inside

    def wait(self):
        start = time.monotonic()
        while self.w.inside.job:
            self.assertLess(time.monotonic() - start, 8)
            QTest.qWait(20)
        self.app.processEvents()

    def test_all_diagrams_and_views(self):
        w = self.w
        for language in range(2):
            if language:
                w.resize(1090, 690)
                w.translate()
            self.app.processEvents()
            self.assertTrue(w.internals_open)
            b = w.inside
            for index, c in enumerate(CHAPTERS):
                b.topics[index].click()
                for i in range(4):
                    b.steps[i].click()
                    self.app.processEvents()
                    self.assertEqual(b.diagram.step, i)
                    self.assertEqual(b.diagram.key, c.key)
                    self.assertIn(c.stages[i][1][language], b.notes.toPlainText())
                    self.assertFalse(b.diagram.grab().isNull())
                for tab in b.tabs.values():
                    tab.click()
                self.assertIn(c.output, b.readout.toPlainText())

    def test_edited_code_and_trace(self):
        w, b = self.w, self.b
        self.assertTrue(b.recorded)
        b.edit.setPlainText("def inc(x):\n    return x+2\nprint(inc(5))")
        self.assertFalse(b.result)
        b.compile.click()
        self.wait()
        self.assertEqual(b.view, "dis", b.result.get("error"))
        self.assertFalse(b.result["executed"])
        self.assertIn("inc", b.readout.toPlainText())
        b.tabs["tree"].click()
        items = b.tree.findItems("BinOp", Qt.MatchContains | Qt.MatchRecursive)
        self.assertTrue(items)
        b.tree.setCurrentItem(items[0])
        self.assertEqual(b.edit.marker, 2)
        self.app.setActiveWindow(w)
        QTest.keyClick(b.edit, Qt.Key_F5)
        self.wait()
        self.assertEqual(b.result["output"], "7\n")
        w.step(1)
        self.assertEqual(b.view, "events")
        w.step(1)
        self.assertEqual(b.track.value(), 1)
        w.play()
        self.assertTrue(b.player.isActive())
        w.cancel()
        self.assertFalse(b.player.isActive())
        w.translate()
        self.assertEqual(w.inside.track.value(), 1)
        self.assertIn("调用栈", w.inside.trace.toPlainText())

    def test_generator_prologue(self):
        b = self.b
        b.select(10)
        b.display("events")
        idx = next(i for i, event in enumerate(b.result["events"]) if event[2] == "GEN_START")
        b.track.setValue(idx)
        self.assertIn("No source line", b.trace.toPlainText())
        self.assertEqual(b.edit.marker, 0)
        b.step(1)
        self.assertEqual(b.edit.marker, 4)

    def test_bad_input_and_cancel(self):
        b = self.b
        b.edit.setPlainText("x = 1\nif True\n    pass")
        b.run()
        self.wait()
        self.assertIn("SyntaxError", b.readout.toPlainText())
        self.assertEqual(b.edit.marker, 2)
        b.edit.setPlainText("while True: pass")
        b.run()
        QTest.qWait(100)
        self.w.cancel()
        self.assertFalse(b.job)
        b.run()
        b.job[2].start(130)
        self.wait()
        self.assertIn("Time limit", b.readout.toPlainText())
        b.edit.setPlainText("print(8)")
        b.run()
        self.wait()
        self.assertEqual(b.result["output"], "8\n")

    def test_separate_drafts_and_quiz(self):
        w, b = self.w, self.b
        w.open_bank()
        w.bank.edit.setPlainText("# bank only")
        w.navigate(tab=2)
        w.replace("python", "# playground only")
        w.open_internals()
        b.select(6, 2)
        b.edit.setPlainText("print('draft')")

        def answer(d):
            choices = [
                button
                for button in d.findChildren(QPushButton)
                if button.text().startswith(("A   ", "B   ", "C   "))
            ]
            self.assertEqual(len(choices), 3)
            choices[0].click()
            self.assertFalse(b.mastered)
            choices[1].click()
            return 0

        with patch.object(QDialog, "exec_", answer):
            b.quiz()
        self.assertEqual(b.mastered, {"class"})
        b.save()
        clone = Lab(w.profile)
        self.addCleanup(clone.close)
        clone.open_internals()
        i = clone.inside
        self.assertEqual((i.index, i.stage), (6, 2))
        self.assertEqual(i.mastered, {"class"})
        self.assertEqual(i.edit.toPlainText(), "print('draft')")
        self.assertIsNone(i.result)
        i.reset()
        self.assertTrue(i.recorded)
        i.edit.undo()
        self.assertEqual(i.edit.toPlainText(), "print('draft')")
        w.open_bank()
        self.assertEqual(w.bank.edit.toPlainText(), "# bank only")
        w.navigate(tab=2)
        self.assertEqual(w.edits["python"].toPlainText(), "# playground only")

    def test_vm_dialog(self):
        def inspect(dialog):
            views = dialog.findChildren(QTextBrowser)
            self.assertEqual(len(views), 2)
            self.assertIn("iadd", views[0].toPlainText())
            for b in dialog.findChildren(QPushButton):
                if b.text() == "Instance creation":
                    b.click()
            self.assertIn("invokespecial", views[0].toPlainText())
            self.assertIn("Ticket", views[1].toPlainText())
            return 0

        with patch.object(QDialog, "exec_", inspect):
            self.b.compare()
