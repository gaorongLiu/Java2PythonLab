"""Problem data, comparison rules and end-to-end checks for the desktop."""

import os
import sys
import subprocess
import tempfile
import time
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QDialog, QPlainTextEdit, QPushButton

from lab.window import Lab, create_app
from lab.problems import BANK, BY_ID, TOPICS, reference_pair
from lab.sources import LEETCODE
from lab.checker import equivalent, judge
from lab.execution import python_run
from lab.cases import valid_case


class Catalog(unittest.TestCase):
    def test_case_types(self):
        for problem in BANK:
            for case in problem["cases"]:
                self.assertTrue(valid_case(problem, case), problem["id"])
        two_sum = BY_ID[1]
        for invalid in (
            None,
            [],
            [[], []],
            [[[1, True], 2], [0, 1]],
            [[[1, 1], 2**31], []],
            [[[1, 1], 2], "0"],
            [[[1], 1], [False]],
        ):
            self.assertFalse(valid_case(two_sum, invalid))
        self.assertFalse(valid_case(BY_ID[79], [[[["two"]], "t"], True]))
        self.assertFalse(valid_case(BY_ID[4], [[[1], [2]], float("nan")]))

    def test_coverage(self):
        self.assertEqual(set(BY_ID), set(LEETCODE))
        self.assertEqual(len(BANK), len(BY_ID))
        self.assertEqual(Counter(p["level"] for p in BANK), {"Easy": 16, "Medium": 32, "Hard": 24})
        self.assertEqual(sum(len(p["cases"]) for p in BANK), 563)
        self.assertEqual(set(TOPICS), {p["topic"] for p in BANK})
        for p in BANK:
            name, level, slug = LEETCODE[p["id"]]
            self.assertEqual(
                (p["name"], p["level"], p["url"]),
                (name, level, "https://leetcode.com/problems/" + slug + "/"),
            )
            self.assertGreaterEqual(len(p["cases"]), 6)
            for k in ("hint", "task", "explanation", "bridge"):
                self.assertEqual(len(p[k]), 2)
                self.assertTrue(all(p[k]))
            for lang in ("python", "java"):
                self.assertIn("TODO", p["stub_" + lang])
                self.assertIn(p["method"], p[lang])
            result = judge(dict(lang="python", code=p["python"], problem=p, cases=p["cases"]), None)
            self.assertFalse(result["error"], p["name"])
            self.assertTrue(all(c["ok"] for c in result["checks"]), p["name"])

    def test_unordered_and_types(self):
        self.assertTrue(equivalent(1, [7, 2], [2, 7]))
        self.assertTrue(equivalent(15, [[2, 0, -2], [1, -2, 1]], [[-2, 1, 1], [-2, 0, 2]]))
        self.assertTrue(equivalent(49, [["a"], ["ab", "ba"]], [["ba", "ab"], ["a"]]))
        self.assertFalse(equivalent(49, [["a"], ["ab", "ba"]], [["ba", "ab", "ab"], ["a"]]))
        self.assertFalse(equivalent(49, [["a"], None], [["a"], ["b"]]))
        self.assertFalse(equivalent(34, [5, 3], [3, 5]))
        self.assertFalse(equivalent(9, 1, True))
        self.assertTrue(equivalent(4, 2.500001, 2.5))
        self.assertFalse(equivalent(4, False, 0.0))

    def test_all_example_programs(self):
        # Compile all adapters together so every Trace both command is covered.
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            calls = []
            py = []
            for p in BANK:
                name = "Main" + str(p["id"])
                java, python, _ = reference_pair(p)
                (d / (name + ".java")).write_text(java.replace("Main", name), encoding="utf-8")
                calls.append(name + ".main(args);")
                result = python_run(python)
                self.assertFalse(result["error"], (name, result["error"]))
                py.append(result["output"].rstrip("\n"))
            source = "class Check { public static void main(String[] args) { " + " ".join(calls) + " } }"
            (d / "Check.java").write_text(source, encoding="utf-8")
            subprocess.run(
                ["javac", "-encoding", "UTF-8", *[f.name for f in d.glob("*.java")]],
                cwd=d,
                check=True,
                timeout=50,
            )
            java = subprocess.check_output(["java", "-cp", ".", "Check"], cwd=d, timeout=20, encoding="utf-8")
            self.assertEqual(java.splitlines(), py)


class Problems(unittest.TestCase):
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
        self.w.modes[3].click()
        self.app.processEvents()
        self.b = self.w.bank

    def wait(self, window=None):
        window = window or self.w
        start = time.monotonic()
        while window.bank.job or window.jobs:
            self.assertLess(time.monotonic() - start, 18)
            QTest.qWait(20)
        self.app.processEvents()

    def test_filters_navigation_and_language(self):
        w, b = self.w, self.b
        self.assertTrue(w.in_bank)
        self.assertEqual(b.number, 42)
        self.assertEqual(b.page, 0)
        for level, n in enumerate([72, 16, 32, 24]):
            b.difficulty.setCurrentIndex(level)
            self.assertEqual(b.list.count(), n)
        b.topic.setCurrentIndex(b.topic.findData("two"))
        self.assertEqual(b.list.count(), 1)
        b.search.setText("missing query")
        self.assertEqual(b.list.count(), 0)
        self.assertFalse(b.shuffle_btn.isEnabled())
        b.clear_filters()
        b.search.setText("#42")
        self.assertEqual(b.list.count(), 1)
        b.search.setText("气球")
        self.assertEqual(b.list.count(), 1)
        QTest.keyClick(b.search, Qt.Key_Return)
        self.assertEqual(b.number, 312)
        b.star.click()
        b.tabs[1].click()
        w.translate()
        self.app.processEvents()
        b = w.bank
        self.assertTrue(w.in_bank and w.cn)
        self.assertEqual(b.page, 1)
        self.assertIn(b.p["hint"][1], b.hint.toPlainText())
        self.assertIn(b.p["bridge"][1], b.hint.toPlainText())
        self.assertIn(b.p["explanation"][1], b.task.toPlainText())
        self.assertIn("气球", b.title.text())
        b.clear_filters()
        b.status.setCurrentIndex(4)
        self.assertEqual(b.list.count(), 1)
        b.clear_filters()
        b.shuffle_btn.click()
        self.assertNotEqual(b.number, 312)
        self.assertEqual(b.page, 0)

    def test_wrong_answer_and_error(self):
        w, b = self.w, self.b
        b.edit.setPlainText(
            "class Solution:\n    def trap(self,height):\n        print('test')\n        return 11\n"
        )
        w.start.click()
        self.wait()
        self.assertEqual(b.cases.currentIndex(), 1)
        self.assertIn("Returned", b.feedback.toPlainText())
        w.translate()
        b = w.bank
        self.assertIn("实际结果", b.feedback.toPlainText())
        self.assertEqual(b.cases.currentIndex(), 1)
        self.assertFalse(b.solved)
        b.change_case(-1)
        self.assertEqual(b.cases.currentIndex(), 0)
        b.change_case(-1)
        self.assertIn("test", b.feedback.toPlainText())
        b.edit.setPlainText("class Solution:\n    def trap(self,height):\n        return 1/0")
        self.assertIsNone(b.result)
        w.run()
        self.wait()
        self.assertEqual(b.edit.marker, 3)
        self.assertIn("ZeroDivisionError", b.feedback.toPlainText())
        b.status.setCurrentIndex(2)
        self.assertEqual(b.list.count(), 1)
        b.switch("java")
        b.edit.setPlainText("class Solution {\n    int trap(int[] a) { return ; }\n}")
        w.run()
        self.wait()
        self.assertEqual(b.edit.marker, 2)
        self.assertIn("Solution.java", b.feedback.toPlainText())

    def test_credit_and_drafts(self):
        w, b = self.w, self.b
        b.edit.setPlainText(b.p["python"])
        b.try_btn.click()
        self.wait()
        self.assertEqual(len(b.result["checks"]), 2)
        self.assertFalse(b.solved)
        self.app.setActiveWindow(w)
        QTest.keyClick(b.edit, Qt.Key_F5)
        self.wait()
        self.assertEqual(b.solved, {42})
        self.assertEqual(b.passed["java"], set())
        b.switch("java")
        self.assertEqual(b.edit.toPlainText(), b.p["stub_java"])
        b.edit.setPlainText(b.p["java"])
        w.run()
        self.wait()
        self.assertEqual(b.passed["java"], {42}, b.result)
        self.assertEqual(b.total.text(), "1 / 72")
        b.reset()
        b.edit.undo()
        self.assertEqual(b.edit.toPlainText(), b.p["java"])
        b.advance(1)
        b.advance(-1)
        w.close()
        clone = Lab(w.profile)
        self.addCleanup(clone.close)
        clone.open_bank()
        b = clone.bank
        self.assertEqual(b.lang, "java")
        self.assertEqual(b.edit.toPlainText(), b.p["java"])
        b.switch("python")
        self.assertEqual(b.edit.toPlainText(), b.p["python"])
        self.assertEqual(b.passed, {"java": {42}, "python": {42}})
        b.status.setCurrentIndex(3)
        self.assertEqual(b.list.count(), 1)
        b.status.setCurrentIndex(1)
        self.assertEqual(b.list.count(), 71)

    def test_cancel_and_timeout(self):
        w, b = self.w, self.b
        b.edit.setPlainText("while True: pass")
        w.run()
        QTest.qWait(120)
        self.assertTrue(b.job)
        w.cancel()
        self.assertFalse(b.job)
        self.assertFalse(b.result)
        w.run()
        b.job[2].start(180)
        self.wait()
        self.assertIn("Time limit", b.feedback.toPlainText())
        w.run()
        b.advance(-1)
        self.assertFalse(b.job)
        self.assertFalse(b.result)
        self.assertTrue(b.try_btn.isEnabled())

    def test_trace_failed_submission(self):
        w, b = self.w, self.b
        b.search.setText("#1")
        b.open_match()
        draft = b.p["python"].replace("if target - x in seen:", "if seen.get(target - x):")
        b.edit.setPlainText(draft)
        b.try_btn.click()
        self.wait()
        self.assertEqual(b.cases.currentIndex(), 1)
        b.trace_btn.click()
        self.wait()
        self.assertEqual(w.results["python"]["output"].strip(), "[]")
        self.assertEqual(w.results["java"]["output"].strip(), "[0, 1]")
        self.assertEqual(w.track.value(), 0)
        self.assertIn("Example 2", w.kicker.text())
        self.assertIn("seen.get", w.edits["python"].toPlainText())
        w.replace("python", "print('temporary')")
        w.translate()
        self.assertEqual(w.edits["python"].toPlainText(), "print('temporary')")
        w.challenge.click()
        self.assertTrue(w.in_bank)
        self.assertEqual(w.bank.edit.toPlainText(), draft)
        self.assertEqual(w.bank.cases.currentIndex(), 1)
        self.assertNotIn("trace.1", w.drafts)
        self.assertNotIn(None, w.drafts)

    def test_java_trace_preserves_lines(self):
        w, b = self.w, self.b
        b.switch("java")
        code = "public class Solution {\n    int trap(int[] h) {\n        return h[0] + 1;\n    }\n}"
        b.edit.setPlainText(code)
        b.cases.setCurrentIndex(1)
        b.trace_btn.click()
        self.wait()
        result = w.results["java"]
        self.assertFalse(result["error"], result)
        self.assertEqual(result["output"].strip(), "3")
        self.assertIn((3, "trap"), [(line, method) for line, method, _ in result["steps"]])
        self.assertEqual(w.results["python"]["output"].strip(), "2")
        w.open_bank()
        self.assertEqual(b.edit.toPlainText(), code)

    def test_custom_case_lifecycle(self):
        w, b = self.w, self.b

        def configure(dialog):
            fields = dialog.findChildren(QPlainTextEdit)
            buttons = {button.text(): button for button in dialog.findChildren(QPushButton)}
            fields[0].setPlainText("[[2, false, 2]]")
            fields[1].setPlainText("2")
            buttons["Add case"].click()
            self.assertFalse(b.custom.get("42"))
            fields[0].setPlainText("[[2, 0, 2]]")
            buttons["Add case"].click()
            return dialog.result()

        with patch.object(QDialog, "exec_", configure):
            b.custom_btn.click()
        self.assertEqual(b.cases.currentText(), "Custom 1")
        b.edit.setPlainText(b.p["python"])
        b.run_case_btn.click()
        self.wait()
        self.assertFalse(b.solved)
        self.assertIn("Pass", b.cases.currentText())
        self.assertEqual(len(b.result["checks"]), 1)
        b.switch("java")
        b.edit.setPlainText(b.p["java"])
        self.assertEqual(b.cases.currentText(), "Custom 1")
        b.run_case_btn.click()
        self.wait()
        self.assertIn("Pass", b.cases.currentText())
        self.assertFalse(b.solved)

        def edit(dialog):
            dialog.findChildren(QPlainTextEdit)[1].setPlainText("999")
            next(b for b in dialog.findChildren(QPushButton) if b.text() == "Save changes").click()
            return dialog.result()

        with patch.object(QDialog, "exec_", edit):
            b.custom_btn.click()
        b.switch("python")
        w.run()
        self.wait()
        self.assertEqual(b.solved, {42})
        self.assertEqual(len(b.result["checks"]), len(b.p["cases"]))
        w.close()
        clone = Lab(w.profile)
        self.addCleanup(clone.close)
        clone.open_bank()
        b = clone.bank
        self.assertEqual(b.custom["42"], [[[[2, 0, 2]], 999]])
        b.cases.setCurrentIndex(len(b.p["cases"]))
        b.run_case_btn.click()
        self.wait(clone)
        self.assertIn("Fail", b.cases.currentText())

        def remove(dialog):
            next(b for b in dialog.findChildren(QPushButton) if b.text() == "Delete case").click()
            return dialog.result()

        with patch.object(QDialog, "exec_", remove):
            b.custom_btn.click()
        self.assertEqual(b.all_cases(), b.p["cases"])

    def test_trace_preserves_playground(self):
        w, b = self.w, self.b
        b.edit.setPlainText("# unfinished")
        w.navigate(tab=2)
        w.replace("python", "print(1234)")
        w.stdin = "scratch"
        w.open_bank()
        w.trace_problem(b.p)
        self.wait()
        self.assertEqual(w.tab, 2)
        self.assertIn("match", w.compare.text())
        for k in ("java", "python"):
            self.assertEqual(w.results[k]["output"].strip(), "11")
            self.assertTrue(w.results[k]["steps"])
        w.open_bank()
        self.assertEqual(b.edit.toPlainText(), "# unfinished")
        w.navigate(tab=2)
        self.assertEqual(w.edits["python"].toPlainText(), "print(1234)")
        self.assertEqual(w.stdin, "scratch")
