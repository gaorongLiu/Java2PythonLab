import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import tempfile
import unittest
from lab.execution import python_run, java_run, LIMIT
from lab.lessons import LESSONS
from lab.alignment import align, first_difference
from lab.replay import TracePaths
from lab.quiz import QUIZ
from prepare import verify

ROOT = Path(__file__).resolve().parents[1]
RECORDED = json.loads((ROOT / "lab" / "previews.json").read_text(encoding="utf-8"))


class Tests(unittest.TestCase):
    def test_01_lessons(self):
        with ThreadPoolExecutor(3) as pool:
            data = list(pool.map(verify, enumerate(LESSONS)))
        self.assertEqual(len(data), 28)
        for lesson, snap, result in zip(LESSONS, RECORDED, data, strict=True):
            self.assertIsNotNone(result)
            self.assertEqual(result["hash"], snap["hash"])
            self.assertEqual(result["java"]["output"], snap["java"]["output"])
            self.assertTrue(all(c[3] for c in result["python"]["checks"]))
            self.assertTrue(
                all(1 <= step[0] <= len(lesson.java.splitlines()) for step in result["java"]["steps"])
            )

    def test_02_predictions(self):
        def check(item):
            with tempfile.TemporaryDirectory() as d:
                java = java_run(item.source, "", d)
                py = python_run(item.py)
                self.assertFalse(java["error"], java["error"])
                self.assertEqual((java["output"].strip(), py["output"].strip()), item.choices[item.answer])

        with ThreadPoolExecutor(3) as pool:
            list(pool.map(check, QUIZ))

    def test_alignment_keeps_every_step(self):
        for lesson, data in zip(LESSONS, RECORDED, strict=True):
            a, b = data["java"]["steps"], data["python"]["steps"]
            path = align(lesson.java, lesson.python, a, b)
            for side, steps in enumerate([a, b]):
                indices = [p[side] for p in path]
                self.assertEqual(indices, sorted(indices))
                self.assertEqual(set(indices), set(range(len(steps))))
        d = RECORDED[0]
        lesson = LESSONS[0]
        a, b = d["java"]["steps"], d["python"]["steps"]
        i, j = align(lesson.java, lesson.python, a, b)[10]
        self.assertEqual([z[2] for z in a[i][2]], [z[2] for z in b[j][2]])
        self.assertEqual(a[i][2][-1][-1], "4")

    def test_compiler_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            result = java_run("class Main {\n int x = ;\n}", "", folder)
        self.assertEqual(result["line"], 2)
        self.assertTrue(result["error"])
        self.assertEqual(python_run("a = 0\nprint(10/a)")["line"], 2)
        self.assertEqual(python_run("if True\n    pass")["line"], 1)

    def test_reject_unfinished_answers(self):
        for lesson in LESSONS:
            bad = python_run(lesson.practice, "", lesson.cases)
            self.assertFalse(all(c[3] for c in bad["checks"]))
        self.assertFalse(python_run("def solve(x): return True", "", [([3], 1)])["checks"][0][3])

    def test_output_compare(self):
        self.assertIsNone(first_difference("a\r\n", "a"))
        self.assertEqual(first_difference("a\nb\n", "a\nz\n"), 2)
        self.assertEqual(first_difference("", " "), 1)

    def test_bounded_trace(self):
        r = python_run("for i in range(2500):\n    x=i+1\nprint(x)")
        self.assertEqual(len(r["steps"]), LIMIT)
        self.assertTrue(r["trace_clipped"])
        self.assertEqual(r["output"], "2500\n")
        self.assertFalse(python_run("x=1\n" * LIMIT)["trace_clipped"])

    def test_long_trace_navigation(self):
        paths = TracePaths()
        code = ["x = 1;", "x = 1"]
        for n, m in [(LIMIT, LIMIT), (43, LIMIT), (LIMIT, 67), (7, 0), (0, 2), (0, 0)]:
            left, right = [[(1, "solve", [])] * size for size in (n, m)]
            one = paths.sequence(1, code, left, right)
            self.assertIsNone(paths.linked)
            self.assertEqual(one, [(i, -1) for i in range(n)])
            linked = paths.sequence(0, code, left, right)
            for side, count in enumerate((n, m)):
                indices = [pair[side] for pair in linked if pair[side] >= 0]
                self.assertEqual(indices, sorted(indices))
                self.assertEqual(set(indices), set(range(count)))
            self.assertEqual(paths.sequence(2, code, left, right), [(-1, i) for i in range(m)])
            if n and m:
                self.assertIs(paths.sequence(0, code, left, right), linked)
