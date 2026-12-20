"""Keep all paired exercises, recorded stops and case explanations aligned."""

import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from lab.execution import python_run
from lab.guides import GUIDES
from lab.lessons import LESSONS
from lab.quiz import QUIZ, LESSON_OFFSET
from lab.stretch import STRETCH, CASE_TIPS
from lab.window import PREVIEWS


class StudyContent(unittest.TestCase):
    def test_helper_practice_keeps_the_caller(self):
        for index, name in ((21, "pick"), (23, "checkout"), (25, "quote")):
            lesson = LESSONS[index]
            self.assertEqual(lesson.practice_target, name)
            self.assertIn(f"def {name}(", lesson.practice)
            self.assertEqual(lesson.practice.split("def solve(")[1], lesson.python.split("def solve(")[1])
            self.assertEqual(lesson.practice.count("# TODO"), 1)

    def test_lesson_links(self):
        self.assertEqual(len(QUIZ) - LESSON_OFFSET, len(LESSONS))
        self.assertEqual(LESSON_OFFSET, 6)
        for lesson, extension, guide, tips, preview in zip(
            LESSONS, STRETCH, GUIDES, CASE_TIPS, PREVIEWS, strict=True
        ):
            with self.subTest(lesson=lesson.title):
                self.assertEqual(len(guide.stops), 3)
                self.assertEqual(len(guide.tips), len(lesson.cases))
                self.assertEqual(len(tips), len(extension.cases))
                self.assertEqual(len(tips), 5)
                previous = -1
                for stop in guide.stops:
                    self.assertGreater(stop.event, previous)
                    self.assertEqual(preview["python"]["steps"][stop.event][0], stop.line)
                    self.assertTrue(all(stop.text))
                    previous = stop.event
                for pair in (*tips, *guide.tips, extension.insight, extension.summary, extension.title):
                    self.assertEqual(len(pair), 2)
                    self.assertTrue(all(pair))

    def test_all_python_cases_and_starters(self):
        for lesson in LESSONS + STRETCH:
            with self.subTest(lesson=lesson.title):
                report = python_run(lesson.python, "", lesson.cases, preserve_inputs=True)
                self.assertFalse(report["error"], report)
                self.assertEqual(len(report["checks"]), len(lesson.cases))
                self.assertTrue(all(c[3] for c in report["checks"]), report)
                starter = python_run(lesson.practice, "", lesson.cases)
                self.assertFalse(starter["error"], starter["error"])
                self.assertTrue(any(not c[3] for c in starter["checks"]))

    def test_check_does_not_change_cases(self):
        cases = [([[1, 2]], 2)]
        code = "def solve(nums):\n    nums.reverse()\n    return len(nums)"
        check = python_run(code, "", cases, preserve_inputs=True)["checks"][0]
        self.assertFalse(check[-1])
        self.assertIn("input changed", check[2])
        self.assertEqual(cases, [([[1, 2]], 2)])

    def test_java_references_on_every_case(self):
        def literal(value):
            if isinstance(value, list):
                return "new int[]{" + ",".join(map(str, value)) + "}"
            return json.dumps(value, ensure_ascii=False)

        classes = []
        calls = []
        expected = []
        for i, lesson in enumerate(LESSONS + STRETCH):
            clazz = "Lesson" + str(i)
            _, body = lesson.java.split("public class Main", 1)
            classes.append("class " + clazz + body)
            for args, result in lesson.cases:
                values = ", ".join(map(literal, args))
                calls.append(f"System.out.println({clazz}.solve({values}));")
                expected.append(str(result))
        code = "import java.util.*;\n" + "\n".join(classes)
        code += "\nclass TestCases { public static void main(String[] args) {\n" + "\n".join(calls) + "\n}}"
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "TestCases.java").write_text(code, encoding="utf-8")
            subprocess.run(
                ["javac", "-encoding", "UTF-8", "--release", "17", "-proc:none", "TestCases.java"],
                cwd=td,
                check=True,
                timeout=25,
            )
            output = subprocess.check_output(
                ["java", "-Dfile.encoding=UTF-8", "-cp", ".", "TestCases"],
                cwd=td,
                timeout=15,
                encoding="utf8",
            )
        self.assertEqual(output.splitlines(), expected)
