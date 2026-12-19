"""Input shapes, measurement gates and repeatability for Code Coach."""

from pathlib import Path
import tempfile
import unittest

from lab.benchmark import compare, dataset, ROUNDS, SIZES
from lab.bench_view import PRESETS, comparison


class Benchmark(unittest.TestCase):
    def test_inputs(self):
        for n in (17, *SIZES):
            mixed, ascending, descending, repeated = [dataset(n, i) for i in range(4)]
            self.assertEqual(mixed, dataset(n, 0))
            self.assertEqual(len(mixed), n)
            self.assertEqual(sorted(mixed), ascending)
            self.assertEqual(ascending[::-1], descending)
            self.assertLessEqual(len(set(repeated)), 9)

    def test_presets(self):
        for i, item in enumerate(PRESETS):
            with self.subTest(item=item.title):
                report = compare(item.script(), item.script(True), i)
                self.assertEqual(report.get("checks"), 6, report)
                self.assertEqual(report["rounds"], ROUNDS)
                self.assertEqual(len(report["rows"]), 3)
                for a, b in report["rows"]:
                    self.assertGreaterEqual(min(a, b), 0)

    def test_skip_timings_on_difference_or_mutation(self):
        code = "def solve(nums):\n    return nums"
        for replacement, issue in (
            ("return [float(x) for x in nums]", "mismatch"),
            ("nums.append(0)\n    return nums", "mutation"),
            ("print(nums)", "output"),
            ("raise RuntimeError('oops')", "error"),
        ):
            with self.subTest(replacement=replacement):
                report = compare(code, code.replace("return nums", replacement), 0)
                self.assertEqual(report["issue"], issue)
                self.assertNotIn("rows", report)
                self.assertEqual(report["slot"], 1)
        report = compare(
            code, "def solve(nums):\n    return nums if len(nums)<1000 else nums[:-1]+[99999]", 1
        )
        self.assertEqual(report["size"], 1000)
        self.assertIn("[999] = 99999", report["actual"])

    def test_recheck_after_warmup(self):
        code = "def solve(nums, bag=[]):\n    bag.append(1)\n    return bag"
        report = compare(code, code, 0)
        self.assertEqual(report["issue"], "unstable")
        self.assertNotIn("rows", report)

    def test_source_errors_and_top_level_statements(self):
        other = PRESETS[0].script(True)
        with tempfile.TemporaryDirectory() as td:
            marker = Path(td) / "marker"
            source = f"from pathlib import Path\nPath({str(marker)!r}).touch()\n" + other
            report = compare(source, other, 0)
            self.assertFalse(marker.exists())
            self.assertEqual(report["line"], 2)
        for source in ("def f(nums): pass", "def solve(nums):\n  return (", "def solve(): return 1"):
            report = compare(source, other, 1)
            self.assertEqual(report["issue"], "error")
            self.assertEqual(report["slot"], 0)

    def test_small_time_labels(self):
        def en(a, b):
            return a

        self.assertEqual(comparison(0, 20, en), "Too short")
        self.assertEqual(comparison(1.01, 1.02, en), "Within 5%")
        self.assertIn("B faster", comparison(4.0, 2.0, en))
        self.assertIn("A faster", comparison(2.0, 4.0, en))
