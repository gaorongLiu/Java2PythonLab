"""Algorithm recordings and playback, including the packaged worker."""

import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QFileDialog

from lab.algorithms import EXAMPLES, BY_KEY
from lab.visual_trace import MAX_CALLS, MAX_CELLS, choices, parse_input, record
from lab.visuals import RECORDINGS
from lab.window import Lab, create_app


class Recording(unittest.TestCase):
    def test_shipped_examples(self):
        self.assertEqual(set(RECORDINGS), set(BY_KEY))
        for sample in EXAMPLES:
            with self.subTest(sample=sample.key):
                digest, preview, focus = RECORDINGS[sample.key]
                self.assertEqual(sample.digest, digest)
                self.assertEqual(preview, record(sample.code, sample.data))
                self.assertFalse(preview["error"])
                self.assertIn((sample.view, sample.variable), choices(preview["events"]))
                self.assertIn(sample.focus, sample.code.splitlines()[preview["events"][focus]["line"] - 1])

    def test_immutable_before_line_and_return(self):
        code = "a = data\nleft = 1\na.append(7)\nprint(a)"
        r = record(code, "[3]")
        self.assertEqual(r["events"][2]["values"]["a"][1], [3])
        self.assertEqual(r["events"][3]["values"]["a"][1], [3, 7])
        self.assertTrue(r["events"][-1]["after"])
        self.assertEqual(r["output"], "[3, 7]\n")
        self.assertIn(("array", "data"), choices(record("data.append(8)", "[7]")["events"]))

    def test_recursion_and_matrix(self):
        r = record(BY_KEY["calls"].code, "5")
        self.assertEqual(len(r["calls"]), 16)
        self.assertEqual(r["calls"][1]["result"], 5)
        for i, node in enumerate(r["calls"][1:], 1):
            parent = r["calls"][node["parent"]]
            self.assertLess(parent["start"], node["start"])
            self.assertLess(node["end"], parent["end"])
            self.assertEqual(r["events"][node["start"]]["node"], i)
        r = record(BY_KEY["matrix"].code, '["a","b"]')
        self.assertEqual(r["events"][-1]["values"]["dp"][1], [[0, 1], [1, 1]])

    def test_bounds_and_errors(self):
        for bad in ("NaN", "[1,]", "[" * 17000, "1e999", '"\\ud800"'):
            with self.assertRaises(ValueError):
                parse_input(bad)
        self.assertIn("SyntaxError", record("if bad", "null")["error"])
        result = record("a = 1\nprint(1/0)", "null")
        self.assertEqual(result["line"], 2)
        r = record("a = [[1]*500]*500\nprint(len(a))", "null")
        last = r["events"][-1]
        self.assertTrue(last["partial"])
        self.assertLessEqual(sum(map(len, last["values"]["a"][1])), MAX_CELLS)
        r = record("def f(): return 1\nprint(sum(f() for i in range(500)))", "null")
        self.assertTrue(r["trace_clipped"])
        self.assertLessEqual(len(r["calls"]), MAX_CALLS)
        self.assertEqual(r["output"], "500\n")
        r = record("class A:\n def __repr__(self): raise RuntimeError()\na = [A()]\nprint('ok')", "null")
        self.assertFalse(r["error"])


class VisualUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or create_app()
        if os.getenv("LAB_BINARY"):
            for key, value in (
                ("frozen", True),
                ("executable", str(Path(os.environ["LAB_BINARY"]).resolve())),
            ):
                p = patch.object(sys, key, value, create=True)
                p.start()
                cls.addClassCleanup(p.stop)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.w = Lab(tmp.name)
        self.addCleanup(self.w.close)
        self.w.setAttribute(Qt.WA_DontShowOnScreen)
        self.w.resize(1090, 690)
        self.w.show()
        self.w.modes[5].click()
        self.app.processEvents()

    def wait(self):
        start = time.monotonic()
        while self.w.jobs:
            self.assertLess(time.monotonic() - start, 10)
            QTest.qWait(20)

    def test_all_canvases_and_pins(self):
        for sample in EXAMPLES:
            v = self.w.visual
            v.buttons[sample.key].click()
            self.app.processEvents()
            v.canvas.grab()
            self.assertEqual(v.canvas.kind, sample.view)
            self.assertTrue(v.canvas.hits, sample.key)
            rect, key = v.canvas.hits[0]
            QTest.mouseClick(v.canvas, Qt.LeftButton, pos=rect.center().toPoint())
            if sample.view == "tree":
                self.assertEqual(v.index, v.report["calls"][key]["start"])
            else:
                self.assertEqual(v.canvas.selected, key)
                self.assertIn(sample.variable, v.detail.text())
            for j in range(v.view.count()):
                v.view.setCurrentIndex(j)
                v.seek(0)
                v.canvas.grab()
                v.seek(v.track.maximum())
                v.canvas.grab()
            self.assertLessEqual(self.w.minimumSizeHint().width(), 1090)

    def test_input_playback_and_language(self):
        w, v = self.w, self.w.visual
        v.input.setText("broken")
        w.run()
        self.assertFalse(w.jobs)
        self.assertIn("JSON", v.console.text())
        v.input.setText("[[1,5,9],9]")
        self.assertIsNone(v.report)
        w.run()
        self.wait()
        self.assertEqual(v.report["output"], "2\n")
        self.assertEqual(v.canvas.cells, [1, 5, 9])
        v.next_change()
        self.assertIn("left", v.canvas.fields)
        v.edit.toggle_breakpoint(v.edit.document().findBlockByNumber(6))
        v.speed.setCurrentIndex(3)
        w.play()
        for _ in range(20):
            if not v.player.isActive():
                break
            v.advance()
        self.assertEqual(v.edit.marker, 7)
        self.assertFalse(v.player.isActive())
        index = v.index
        w.step(-1)
        self.assertEqual(v.index, index - 1)
        w.step(1)
        w.theme_btn.click()
        w.translate()
        v = w.visual
        self.assertTrue(w.visual_open and w.cn and w.dark)
        self.assertEqual(v.index, index)
        self.assertEqual(v.speed.currentIndex(), 3)
        self.assertTrue(v.edit.has_breakpoint(7))
        self.assertIn("二分", v.title.text())
        self.assertFalse(w.jobs)
        v.edit.insertPlainText("# edited\n")
        self.assertIsNone(v.report)
        w.close()
        clone = Lab(w.profile)
        self.addCleanup(clone.close)
        self.assertTrue(clone.dark)
        self.assertIsNone(clone.visual.report)
        self.assertEqual(clone.visual.input.text(), "[[1,5,9],9]")
        self.assertIn("# edited", clone.visual.edit.toPlainText())

    def test_isolated_problem_draft_and_export(self):
        w = self.w
        w.open_bank()
        b = w.bank
        b.search.setText("#1")
        b.open_match()
        b.edit.setPlainText(b.p["python"])
        b.cases.setCurrentIndex(1)
        b.visual_btn.click()
        v = w.visual
        self.assertTrue(w.visual_open)
        self.assertFalse(w.jobs or v.report)
        self.assertEqual(json.loads(v.input.text()), [[6, 6], 12])
        w.run()
        self.wait()
        self.assertEqual(v.report["output"], "[0, 1]\n")
        self.assertEqual(v.view.currentData(), ("map", "seen"))
        target = w.profile / "demo.py"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(target), "")):
            w.export_active()
        self.assertIn("data = [[6, 6], 12]", target.read_text(encoding="utf-8"))
        w.open_bank()
        self.assertEqual(b.cases.currentIndex(), 1)
        self.assertEqual(b.edit.toPlainText(), b.p["python"])
        self.assertFalse(b.solved)

    def test_playground_and_cancellation(self):
        w = self.w
        w.navigate(tab=2)
        w.replace("python", "nums = [int(input())]\nprint(nums[0])")
        w.stdin = "9\n"
        w.open_visual()
        v = w.visual
        v.copy_playground.click()
        self.assertFalse(w.jobs)
        w.run()
        self.wait()
        self.assertEqual(v.report["output"], "9\n")
        v.edit.setPlainText("while True: pass")
        w.run()
        self.assertIn("visual", w.jobs)
        w.open_bank()
        self.assertFalse(w.jobs or v.player.isActive())
        w.open_visual()
        v.edit.setPlainText("a = 0\nprint(1/a)")
        w.run()
        self.wait()
        self.assertIn("ZeroDivisionError", v.console.text())
        self.assertEqual(v.edit.marker, 2)
        v.reset()
        self.assertTrue(v.report)
        w.navigate(tab=2)
        self.assertIn("int(input())", w.edits["python"].toPlainText())

    def test_panel_sizes_and_workspace_switches(self):
        w = self.w
        w.resize(1500, 900)
        self.app.processEvents()
        panel = w.visual.panels
        panel.moveSplitter(660, 1)
        self.assertIn("visual", w.splits)
        self.assertGreater(panel.sizes()[0], panel.sizes()[1])
        w.toggle_theme()
        self.app.processEvents()
        panel = w.visual.panels
        self.assertGreater(panel.sizes()[0], panel.sizes()[1])
        QTest.mouseDClick(panel.handle(1), Qt.LeftButton)
        self.assertNotIn("visual", w.splits)
        for mode in (0, 1, 2, 3, 4, 5):
            w.modes[mode].click()
            self.app.processEvents()
            self.assertTrue(w.modes[mode].isChecked())
            w.grab()
