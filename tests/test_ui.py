import os
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch
import unittest
from PyQt5.QtCore import QPoint, Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QDialog, QMenu, QPushButton

from lab.window import Lab, create_app
from lab.lessons import LESSONS
from lab.quiz import LESSON_OFFSET, QUIZ
from lab.guides import GUIDES
from lab.stretch import STRETCH, CASE_TIPS
from lab.editor import Editor


def wait_for(w, timeout=18):
    start = time.monotonic()
    while w.jobs:
        if time.monotonic() - start > timeout:
            raise AssertionError("Code worker timed out")
        QTest.qWait(20)
    QApplication.processEvents()


class Desktop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or create_app()
        if os.getenv("LAB_BINARY"):
            cls.bin = patch.object(sys, "executable", str(Path(os.getenv("LAB_BINARY")).resolve()))
            cls.frozen = patch.object(sys, "frozen", True, create=True)
            cls.bin.start()
            cls.frozen.start()

    @classmethod
    def tearDownClass(cls):
        if os.getenv("LAB_BINARY"):
            cls.bin.stop()
            cls.frozen.stop()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.w = Lab(self.tmp.name)
        self.w.setAttribute(Qt.WA_DontShowOnScreen)
        self.w.show()
        self.app.processEvents()

    def tearDown(self):
        self.w.close()
        self.app.processEvents()
        self.tmp.cleanup()

    def test_open_with_real_examples_and_step(self):
        w = self.w
        self.assertEqual(w.track.value(), 10)
        self.assertEqual(w.edits["java"].marker, 6)
        self.assertEqual(w.edits["python"].marker, 5)
        w.forward_btn.click()
        self.assertIn("12", w.vars["python"].toPlainText())
        w.sync.click()
        self.assertEqual(w.track.maximum(), 18)
        self.assertFalse(w.edits["python"].marker)
        w.sync.click()
        self.assertEqual(w.track.maximum(), 17)
        w.rewind.click()
        w.go.click()
        QTest.qWait(670)
        self.assertGreater(w.track.value(), 0)
        w.stop()

    def test_watch_and_pause_at_breakpoint(self):
        w = self.w
        editor = w.edits["python"]
        block = editor.document().findBlockByNumber(4)
        rect = editor.blockBoundingGeometry(block).translated(editor.contentOffset())
        QTest.mouseClick(editor.numbers, Qt.LeftButton, pos=QPoint(10, round(rect.center().y())))
        self.assertTrue(editor.has_breakpoint(5))

        def choose(menu, *args):
            next(action for action in menu.actions() if action.text() == "total").trigger()

        with patch.object(QMenu, "exec_", choose):
            w.watch_buttons["python"].click()
        self.assertEqual(w.watches["python"], ["total"])
        w.seek(0)
        self.assertIn("Out of scope", w.vars["python"].toPlainText())
        w.play()
        stops = []
        for _ in range(len(w.path) - 1):
            w.forward()
            if not w.player.isActive():
                stops.append(w.track.value())
                self.assertEqual(editor.marker, 5)
                self.assertIn("★ total", w.vars["python"].toPlainText())
                w.play()
        w.stop()
        self.assertEqual(len(stops), 3)
        w.seek(stops[1])
        w.translate()
        editor = w.edits["python"]
        self.assertEqual(w.track.value(), stops[1])
        self.assertEqual(editor.marker, 5)
        self.assertTrue(editor.has_breakpoint(5))
        self.assertEqual(w.watches["python"], ["total"])
        cursor = editor.textCursor()
        cursor.setPosition(editor.document().findBlockByNumber(4).position())
        editor.setTextCursor(cursor)
        QTest.keyClick(editor, Qt.Key_F8)
        self.assertFalse(editor.has_breakpoint(5))
        w.navigate(index=1)
        self.assertFalse(w.watches["python"])

    def test_playground_shared_input(self):
        w = self.w
        w.modes[2].click()
        w.replace(
            "java",
            'import java.util.*;\npublic class Main {\n public static void main(String[] args) {\n String text = new Scanner(System.in).nextLine();\n System.out.println(text + "!");\n }\n}',
        )
        w.replace("python", 'text = input()\nprint(text + "!")')
        w.stdin = "你好，Lab\n"
        w.start.click()
        wait_for(w)
        for k in ["java", "python"]:
            self.assertFalse(w.results[k]["error"], w.results[k])
            self.assertEqual(w.results[k]["output"], "你好，Lab!\n")
        self.assertIn("match", w.compare.text())
        w.replace("python", "print(3)")
        w.single["python"].click()
        wait_for(w)
        self.assertIn("Diff", w.compare.text())

    def test_syntax_feedback(self):
        w = self.w
        w.replace("java", "class Main {\n int x = ;\n}")
        w.replace("python", "print('a')\nprint(2/0)")
        w.run()
        wait_for(w)
        self.assertEqual(w.edits["java"].marker, 2)
        self.assertEqual(w.edits["python"].marker, 2)
        self.assertIn("ZeroDivisionError", w.results["python"]["error"])

    def test_practice_and_progress(self):
        w = self.w
        w.challenge.click()
        self.assertIn("pass", w.edits["python"].toPlainText())
        w.run_one("python")
        wait_for(w)
        self.assertEqual(w.passed, set())
        w.replace(
            "python",
            "def solve(nums):\n    return sum(x for x in nums if x%2==0)\n\nprint(solve([3,8,4,7,6]))",
        )
        answer = w.edits["python"].toPlainText()
        w.run_one("python")
        wait_for(w)
        self.assertIn("5/5", w.compare.text())
        self.assertIn(w.index, w.passed)
        w.navigate(tab=0)
        self.assertEqual(w.edits["python"].toPlainText(), LESSONS[0].python)
        w.navigate(tab=1)
        self.assertEqual(w.edits["python"].toPlainText(), answer)
        w.translate()
        self.app.processEvents()
        self.assertIn("检查答案", w.start.text())
        w.persist()
        clone = Lab(self.tmp.name)
        self.assertEqual(clone.passed, {0})
        self.assertTrue(clone.cn)
        clone.navigate(tab=1)
        self.assertEqual(clone.edits["python"].toPlainText(), answer)
        clone.close()

    def test_cancel_and_recover(self):
        w = self.w
        w.replace("python", "while True: pass")
        w.run_one("python")
        QTest.qWait(250)
        self.assertTrue(w.jobs)
        w.cancel()
        self.assertFalse(w.jobs)
        w.replace("python", "print(42)")
        w.run_one("python")
        wait_for(w)
        self.assertEqual(w.results["python"]["output"], "42\n")

    def test_prediction_scoring(self):
        w = self.w

        def choose(d):
            choices = [b for b in d.findChildren(QPushButton) if "Java" in b.text()]
            self.assertEqual(len(choices), 3)
            choices[0].click()
            self.assertEqual(w.solved, set())
            choices[1].click()
            return 0

        with patch.object(QDialog, "exec_", choose):
            w.quiz()
        self.assertEqual(w.solved, {0})
        self.assertIn(f"1/{len(QUIZ)}", w.quiz_button.text())

    def test_walkthroughs_follow_the_recorded_examples(self):
        w = self.w
        w.resize(1090, 690)
        for index, guide in enumerate(GUIDES):
            w.navigate(index=index, tab=0)
            w.walk_btn.click()
            for i, stop in enumerate(guide.stops):
                self.app.processEvents()
                self.assertEqual(w.walk_at, i)
                self.assertEqual(w.path[w.track.value()][1], stop.event)
                self.assertEqual(w.edits["python"].marker, stop.line)
                self.assertEqual(w.tip_body.text(), stop.text[0])
                self.assertLessEqual(w.minimumSizeHint().width(), 1090)
                if i < 2:
                    w.walk_next.click()
            w.walk_back.click()
            self.assertEqual(w.walk_at, 1)
        w.translate()
        self.assertEqual(w.tip_body.text(), GUIDES[-1].stops[1].text[1])
        w.replace("python", "print(1)")
        self.assertFalse(w.walk_btn.isEnabled())
        self.assertTrue(w.walk_next.isHidden())

    def test_contextual_prediction(self):
        w = self.w
        w.navigate(index=11, tab=0)
        w.walk_btn.click()
        w.rewind.click()
        self.assertIn("Return", w.walk_next.text())
        w.walk_next.click()
        self.assertEqual(w.walk_at, 0)
        w.walk_next.click()
        w.walk_next.click()
        index = LESSON_OFFSET + w.index

        def choose(dialog):
            choices = [b for b in dialog.findChildren(QPushButton) if "Java" in b.text()]
            choices[QUIZ[index].answer].click()
            return 0

        with patch.object(QDialog, "exec_", choose):
            w.walk_next.click()
        self.assertEqual(w.solved, {index})
        self.assertFalse(w.passed)
        self.assertFalse(w.jobs)

    def test_stretch_help_progress_and_draft_isolation(self):
        w = self.w
        w.navigate(tab=1)
        w.replace("python", "# original draft")
        w.level_buttons[1].click()
        self.assertEqual(w.edits["python"].toPlainText(), STRETCH[0].practice)
        draft = "def solve(nums): return sum(n % 2 == 0 for n in nums)"
        w.replace("python", draft)
        w.run_one("python")
        wait_for(w)
        self.assertIn("2/5", w.compare.text())
        self.assertIn(CASE_TIPS[0][0][0], w.tip_head.text())

        def review(d):
            buttons = d.findChildren(QPushButton)
            next(b for b in buttons if "Case 4" in b.text()).click()
            reveal = next(b for b in buttons if b.text() == "Show approach")
            solution = d.findChild(Editor)
            self.assertTrue(solution.isHidden())
            reveal.click()
            self.assertTrue(solution.isHidden())
            reveal.click()
            self.assertFalse(solution.isHidden())
            self.assertTrue(solution.isReadOnly())
            self.assertEqual(solution.toPlainText(), STRETCH[0].python)
            return 0

        with patch.object(QDialog, "exec_", review):
            w.tip_action()
        self.assertFalse(w.stretch_passed)
        self.assertEqual(w.edits["python"].toPlainText(), draft)
        w.replace("python", STRETCH[0].python)
        w.run()
        wait_for(w)
        self.assertEqual(w.stretch_passed, {0})
        self.assertFalse(w.passed)
        self.assertEqual(w.results["java"]["output"], "3\n")
        w.translate()
        self.assertEqual(w.lesson.title[1], w.title.text())
        self.assertEqual(w.progress.value(), 1)
        w.level_buttons[0].click()
        self.assertEqual(w.progress.value(), 0)
        self.assertEqual(w.edits["python"].toPlainText(), "# original draft")
        w.persist()
        clone = Lab(self.tmp.name)
        self.addCleanup(clone.close)
        clone.navigate(tab=1)
        clone.level_buttons[1].click()
        self.assertEqual(clone.edits["python"].toPlainText(), STRETCH[0].python)
        self.assertEqual(clone.stretch_passed, {0})
        self.assertFalse(clone.passed)
