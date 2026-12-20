"""Static review, bilingual exercises, and integration with both desktop workers."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication

from lab.coach_patterns import PATTERNS, PATTERN_START
from lab.lessons import LESSONS, ADVANCED_START
from lab.execution import python_run
from lab.coach_practice import CHALLENGES, DEMO, PITFALLS
from lab.coach_rules import analyze
from lab.coach_runner import evaluate
from lab.window import Lab, create_app


class Review(unittest.TestCase):
    def test_demo(self):
        (note,) = analyze(DEMO)
        self.assertEqual((note.rule, note.line), ("filter", 2))
        revised = DEMO.replace(CHALLENGES[0].script(), CHALLENGES[0].script(True))
        self.assertEqual(note.replacement, revised)
        for code in (DEMO, revised):
            self.assertEqual(evaluate(code)["output"], "[16, 8, 12]\n")
        self.assertEqual(analyze(revised), [])

    def test_conservative_edits(self):
        for source in (
            "range = custom\n" + DEMO,
            DEMO.replace("nums[i] * 2", "i * 2"),
            DEMO.replace("nums[i] * 2", "nums[i+1] * 2"),
            DEMO.replace("nums[i] * 2", "nums[i] * 1e999"),
            DEMO.replace("result = []", "result = []  # keep"),
            DEMO.replace("return result", "else:\n        print('done')\n    return result"),
            DEMO.replace("return result", "print(i)\n    return result"),
            "def f():\n    return None  # keep",
            "def f(): return None",
        ):
            with self.subTest(source=source):
                self.assertFalse(any(n.replacement for n in analyze(source)))
        source = "def f(x):\n    if x:\n        return False\n    else:\n        return True"
        self.assertEqual(analyze(source)[0].replacement, "def f(x):\n    return not x")
        self.assertEqual(analyze("def f():\n    return None")[0].replacement, "def f():\n    return")

    def test_advisories(self):
        examples = {
            "default": "def f(xs=[]): pass",
            "get": "if seen.get(6): pass",
            "length": "if len(xs): pass",
            "bool": "if bool(x): pass",
            "index": "for i in range(len(xs)): pass",
            "mutation": "for x in xs: xs.remove(x)",
            "keyloop": "for x in d.keys(): pass",
            "values": "for _, v in d.items(): pass",
            "none": "x == None",
            "identity": "x is 12",
            "boolean": "x != True",
            "type": "type(x) == int",
            "keys": "1 in d.keys()",
            "membership": "1 in list(it)",
            "empty": "len(xs) == 0",
            "negation": "not x in xs",
            "aliases": "a = [[0]*2]*3",
            "format": "'Hi ' + str(n)",
            "bare": "try: f()\nexcept: pass",
            "silent": "try: f()\nexcept ValueError: pass",
            "inplace": "x = xs.sort()",
            "file": "x = open('a')",
            "division": "int(x / 2)",
            "step": "range(1, 10, 0)",
            "start": "range(0, 10)",
            "queue": "xs.pop(0)",
            "generator": "sum([x for x in xs])",
            "listcopy": "list([x for x in xs])",
            "sortcopy": "sorted(list(xs))",
            "dict": "dict()",
            "list": "list()",
            "split": "s.split(' ')",
            "strip": "s.strip('.py')",
            "eager": "d.get(x, f())",
            "size": "len(list(xs))",
            "wildcard": "from math import *",
            "assert": "assert (ok, 'msg')",
        }
        for rule, source in examples.items():
            with self.subTest(rule=rule):
                notes = {note.rule: note for note in analyze(source)}
                self.assertIn(rule, notes)
                self.assertFalse(notes[rule].replacement)
                self.assertTrue(all(notes[rule].title + notes[rule].tip))

    def test_incomplete_and_large_drafts(self):
        self.assertEqual(analyze("x = 1\nif x")[0].line, 2)
        self.assertEqual(analyze("return 1")[0].rule, "syntax")
        self.assertEqual(analyze("\x00")[0].rule, "syntax")
        self.assertFalse(analyze(" " * 60001)[0].replacement)
        self.assertLessEqual(len(analyze("list()\n" * 1000)), 80)
        self.assertTrue(evaluate("print('x'*40000)")["clipped"])
        self.assertEqual(evaluate("print(1)\n1/0")["line"], 2)


class Exercises(unittest.TestCase):
    def test_direct_ports_on_advanced_cases(self):
        for i, pattern in enumerate(PATTERNS[PATTERN_START:], ADVANCED_START):
            with self.subTest(title=pattern.title):
                self.assertEqual(pattern.lesson_index, i)
                lesson = LESSONS[i]
                self.assertEqual(pattern.java, lesson.java)
                report = python_run(pattern.direct, "", lesson.cases, preserve_inputs=True)
                self.assertFalse(report["error"], report)
                self.assertEqual(len(report["checks"]), 5)
                self.assertTrue(all(c[3] for c in report["checks"]), report)

    def test_patterns_in_both_languages(self):
        self.assertEqual(len(PATTERNS), 32)
        classes, calls = [], []
        for i, item in enumerate(PATTERNS):
            direct = evaluate(item.direct)
            self.assertFalse(direct["error"], (item.title, direct))
            self.assertEqual(direct["output"].strip(), item.expected, item.title)
            self.assertTrue(all(item.port.tradeoff + item.port.experiment))
            report = evaluate(item.python)
            self.assertFalse(report["error"], report)
            self.assertEqual(report["output"].strip(), item.expected)
            classes.append(
                item.java.replace("import java.util.*;", "").replace("public class Main", f"class Pair{i}")
            )
            calls.append(f"Pair{i}.main(args);")
        source = "import java.util.*;\n" + "\n".join(classes)
        source += (
            "\nclass Check { public static void main(String[] args) throws Exception {\n"
            + "\n".join(calls)
            + "\n}}"
        )
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "Check.java").write_text(source, encoding="utf-8")
            subprocess.run(
                ["javac", "--release", "17", "-proc:none", "-encoding", "UTF-8", "Check.java"],
                cwd=td,
                timeout=25,
                check=True,
            )
            output = subprocess.check_output(
                ["java", "-cp", ".", "Check"], cwd=td, timeout=15, encoding="utf-8"
            )
            self.assertEqual(output.strip(), "\n".join(item.expected for item in PATTERNS))

    def test_pitfalls(self):
        self.assertEqual(len(PITFALLS), 15)
        for item in PITFALLS:
            with self.subTest(item=item.title):
                self.assertNotEqual(item.before, item.after)
                for code, expected in ((item.original, item.before), (item.revised, item.after)):
                    report = evaluate(code)
                    self.assertFalse(report["error"], report)
                    self.assertEqual(report["output"].strip(), expected)

    def test_challenges(self):
        self.assertEqual(len(CHALLENGES), 20)
        for item in CHALLENGES:
            for answer in (False, True):
                with self.subTest(item=item.title, answer=answer):
                    result = evaluate(item.script(answer), task=item)
                    self.assertFalse(result["error"], result)
                    self.assertEqual(result["goal"], answer)
                    self.assertEqual(len(result["checks"]), 4)
                    self.assertTrue(all(check["ok"] for check in result["checks"]), result)

    def test_reject_mutation_and_wrong_types(self):
        task = CHALLENGES[0]
        script = task.script(True).replace("return [", "nums.append(1)\n    return [")
        result = evaluate(script, task=task)
        self.assertTrue(all(c["mutated"] and not c["ok"] for c in result["checks"]))
        result = evaluate(task.script(True).replace("n * 2", "float(n * 2)"), task=task)
        self.assertFalse(result["checks"][0]["ok"])
        self.assertIn("solve", evaluate("pass", task=task)["error"])


class CoachUI(unittest.TestCase):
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
        self.w.modes[6].click()
        self.app.processEvents()
        self.c = self.w.coach

    def wait(self):
        start = time.monotonic()
        while self.w.jobs:
            self.assertLess(time.monotonic() - start, 18)
            QTest.qWait(20)
        return self.w.coach.result.toPlainText()

    def test_review_apply_undo_and_selective_comparison(self):
        w, c = self.w, self.c
        self.assertLessEqual(w.minimumSizeHint().width(), 1090)
        self.assertTrue(c.apply_btn.isVisible())
        w.run()
        self.assertIn("Outputs match", self.wait())
        c.apply_btn.click()
        self.assertEqual(c.edit.toPlainText(), analyze(DEMO)[0].replacement)
        self.assertTrue(c.compare.isVisible())
        self.assertFalse(c.run_both())
        c.compare.click()
        self.assertTrue(c.run_both())
        c.undo_btn.click()
        QTest.qWait(250)
        self.assertEqual(c.edit.toPlainText(), DEMO)
        self.assertTrue(c.apply_btn.isVisible())
        c.edit.setPlainText("print('x' * 40000)")
        c.review()
        c.compare.click()
        w.run()
        self.assertIn("Output limit", self.wait())

    def test_edit_and_time_demo_never_execute_draft(self):
        w, c = self.w, self.c
        marker = w.profile / "ran"
        c.edit.setPlainText(f"from pathlib import Path\nPath({str(marker)!r}).touch()")
        QTest.qWait(250)
        self.assertFalse(c.apply_btn.isVisible())
        c.time_btn.click()
        self.assertIn("10,000", self.wait())
        self.assertFalse(marker.exists())
        w.run()
        self.wait()
        self.assertTrue(marker.exists())

    def test_problem_copy_and_memory(self):
        w, c = self.w, self.c
        w.open_bank()
        b = w.bank
        b.search.setText("#1")
        b.open_match()
        code = b.p["python"]
        b.edit.setPlainText(code)
        b.cases.setCurrentIndex(1)
        b.coach_btn.click()
        self.assertTrue(w.coach_open)
        self.assertIn("print(Solution().", c.edit.toPlainText())
        self.assertFalse(w.jobs)
        w.run()
        self.assertIn("[0, 1]", self.wait())
        c.edit.setPlainText("print(42)")
        c.memory_btn.click()
        self.assertTrue(w.inside.memory)
        self.assertEqual(w.inside.edit.toPlainText(), "print(42)")
        self.assertFalse(w.inside.job)
        w.open_bank()
        self.assertEqual(b.edit.toPlainText(), code)
        self.assertEqual(b.cases.currentIndex(), 1)
        self.assertFalse(b.result)

    def test_compare_styles_and_independent_drafts(self):
        w, c = self.w, self.c
        w.navigate(index=18, tab=0)
        w.port_btn.click()
        self.assertTrue(w.coach_open)
        self.assertEqual(c.lesson.lesson_index, 18)
        self.assertEqual(c.pair_style.currentIndex(), 2)
        self.assertFalse(c.port_edit.isReadOnly())
        self.assertIn("nonlocal", c.edit.toPlainText())
        self.assertIn("class Account", c.port_edit.toPlainText())
        self.assertFalse(w.jobs)
        w.run()
        self.assertIn("Outputs match", self.wait())
        c.port_edit.setPlainText("print(9)")
        c.edit.setPlainText("print(3)")
        self.assertNotIn("Outputs match", c.result.toPlainText())
        c.pair_style.setCurrentIndex(1)
        self.assertEqual(c.edit.toPlainText(), "print(9)")
        self.assertEqual(c.java.toPlainText(), LESSONS[18].java)
        c.pair_style.setCurrentIndex(0)
        self.assertEqual(c.edit.toPlainText(), "print(3)")
        c.pair_style.setCurrentIndex(2)
        w.run()
        self.assertIn("Outputs differ", self.wait())
        w.translate()
        c = w.coach
        self.assertEqual(c.port_edit.toPlainText(), "print(9)")
        self.assertEqual(c.edit.toPlainText(), "print(3)")
        c.port_reset.click()
        self.assertIn("class Account", c.port_edit.toPlainText())
        c.port_edit.undo()
        self.assertEqual(c.port_edit.toPlainText(), "print(9)")
        c.lesson_btn.click()
        self.assertFalse(w.coach_open)
        self.assertEqual(w.index, 18)
        self.assertEqual(w.edits["python"].toPlainText(), LESSONS[18].python)
        self.assertFalse(w.passed)

    def test_patterns_prediction_and_theme(self):
        w, c = self.w, self.c
        c.tabs[1].click()
        c.list.setCurrentRow(10)
        w.run()
        self.assertIn("Outputs match", self.wait())
        c.tabs[2].click()
        c.predict.setCurrentText(c.lesson.before)
        self.assertIn("Correct", c.reason.text())
        self.assertEqual(c.python.toPlainText(), c.lesson.revised)
        w.run()
        self.assertIn("Outputs differ", self.wait())
        w.toggle_theme()
        self.assertTrue(w.coach_open)
        self.assertEqual(w.coach.predict.currentText(), PITFALLS[0].before)

    def test_refactoring_and_persistence(self):
        w, c = self.w, self.c
        c.tabs[3].click()
        w.run()
        self.assertIn("still missing", self.wait())
        self.assertFalse(c.completed)
        c.reveal_btn.click()
        self.assertFalse(c.completed)
        c.edit.setPlainText(c.python.toPlainText())
        w.run()
        self.assertIn("4/4", self.wait())
        w.translate()
        self.assertTrue(w.coach_open)
        self.assertEqual(w.coach.completed, {0})
        self.assertEqual(w.coach.edit.toPlainText(), CHALLENGES[0].script(True))
        self.assertIn("列表推导式", w.coach.reason.text())
        self.assertFalse(w.coach.reveal_btn.isVisible())

    def test_input_error_and_cancel(self):
        w, c = self.w, self.c
        c.import_program("print(input())", "hello")
        w.run()
        self.assertIn("hello", self.wait())
        c.edit.setPlainText("1 / 0")
        w.run()
        self.assertIn("ZeroDivisionError", self.wait())
        c.edit.setPlainText("while True: pass")
        w.run()
        self.assertIn("coach", w.jobs)
        w.cancel()
        self.assertIn("Stopped", self.wait())

    def test_compare_edits_results_and_language(self):
        w, c = self.w, self.c
        c.tabs[4].click()
        bench = c.bench
        self.app.processEvents()
        self.assertLessEqual(w.minimumSizeHint().width(), 1090)
        self.assertFalse(w.jobs)
        w.run()
        self.wait()
        self.assertEqual(len(bench.chart.rows), 3, bench.status.toPlainText())
        self.assertTrue(bench.copy_btn.isEnabled())
        with patch("lab.bench_view.QApplication") as app:
            bench.copy_btn.click()
            csv = app.clipboard.return_value.setText.call_args.args[0]
            self.assertEqual(len(csv.splitlines()), 4)
            self.assertIn(",10000,", csv)
        w.toggle_theme()
        bench = w.coach.bench
        self.assertEqual(len(bench.chart.rows), 3)
        bench.shape.setCurrentIndex(3)
        self.assertFalse(bench.chart.rows)
        self.assertFalse(bench.copy_btn.isEnabled())
        bench.editors[1].setPlainText("def solve(nums): return 0")
        w.run()
        self.wait()
        self.assertIn("Results differ", bench.status.toPlainText())
        self.assertFalse(bench.chart.rows)
        w.translate()
        bench = w.coach.bench
        self.assertEqual(bench.shape.currentIndex(), 3)
        self.assertIn("结果不同", bench.status.toPlainText())
        self.assertIn("return 0", bench.editors[1].toPlainText())

    def test_compare_review_pair_and_stop(self):
        w, c = self.w, self.c
        source = DEMO.replace("* 2", "* 3")
        c.edit.setPlainText(source)
        c.tabs[4].click()
        bench = c.bench
        bench.from_review.click()
        left, right = bench.editors
        self.assertIn("nums[i] * 3", left.toPlainText())
        self.assertIn("n * 3", right.toPlainText())
        self.assertNotIn("print(", right.toPlainText())
        self.assertFalse(w.jobs)
        w.run()
        self.wait()
        self.assertEqual(len(bench.chart.rows), 3)
        right.setPlainText("def solve(nums):\n    while True: pass")
        w.run()
        self.assertIn("coach", w.jobs)
        right.setPlainText("def solve(nums):\n    return 1/0")
        self.assertFalse(w.jobs)
        w.run()
        self.wait()
        self.assertEqual(right.marker, 2)
        self.assertIn("ZeroDivisionError", bench.status.toPlainText())
        c.list.setCurrentRow(1)
        self.assertFalse(bench.chart.rows)
        c.list.setCurrentRow(0)
        self.assertIn("return 1/0", right.toPlainText())
        c.tabs[0].click()
        self.assertEqual(c.edit.toPlainText(), source)
