"""Repeatable Python comparisons. Only the worker loads or calls learner functions."""

import ast
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from random import Random
from reprlib import repr as brief
from statistics import median
from time import perf_counter_ns
from traceback import extract_tb

from lab.coach_runner import same_value
from lab.execution import Buffer

SIZES = (100, 1000, 10000)
ROUNDS = 9
SHAPES = (
    ("Mixed integers", "随机整数"),
    ("Ascending", "升序"),
    ("Descending", "降序"),
    ("Many duplicates", "大量重复值"),
)


def dataset(size, shape):
    rng = Random(42)
    if shape == 3:
        return [rng.randrange(-4, 5) for _ in range(size)]
    start = -(size // 2)
    values = list(range(start, start + size))
    if shape == 0:
        rng.shuffle(values)
    elif shape == 2:
        values.reverse()
    return values


def load_function(source, filename):
    tree = ast.parse(source, filename)
    for node in tree.body:
        if (
            isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        ):
            continue
        if not isinstance(node, (ast.FunctionDef, ast.Import, ast.ImportFrom)):
            raise SyntaxError("Keep only imports and function definitions", (filename, node.lineno, 1, ""))
    namespace = {"__name__": "__benchmark__"}
    exec(compile(tree, filename, "exec"), namespace)
    if not callable(namespace.get("solve")):
        raise ValueError("Define solve(nums)")
    return namespace["solve"]


def differences(expected, actual):
    """Give the first differing element even when both long previews would look identical."""
    if type(expected) is list and type(actual) is list:
        for index, (a, b) in enumerate(zip(expected, actual)):
            if not same_value(a, b):
                return f"[{index}] = {brief(a)}", f"[{index}] = {brief(b)}"
        if len(expected) != len(actual):
            return f"len = {len(expected)}", f"len = {len(actual)}"
    return brief(expected), brief(actual)


def compare(left, right, shape):
    """Check all inputs before timing. Exclude input setup and result checks from each measurement."""
    slot = 0
    size = None
    output = Buffer()
    try:
        with redirect_stdout(output), redirect_stderr(output):
            functions = []
            for slot, source in enumerate((left, right)):
                functions.append(load_function(source, "AB"[slot] + ".py"))
                if output.tell():
                    return dict(issue="output", slot=slot, size=None)
            edges = [[], [0], [3, -2, 3, 0, -1]]
            samples = [dataset(n, shape) for n in SIZES]
            expected = {}
            rows = {n: [[], []] for n in SIZES}
            for round_index in range(ROUNDS + 1):
                warmup = round_index == 0
                for nums in edges + samples if warmup else samples:
                    size = len(nums)
                    for slot in (1, 0) if round_index % 2 else (0, 1):
                        given = nums.copy()
                        fn = functions[slot]
                        start = perf_counter_ns()
                        value = fn(given)
                        elapsed = perf_counter_ns() - start
                        if output.tell():
                            return dict(issue="output", slot=slot, size=size)
                        if not same_value(given, nums):
                            return dict(issue="mutation", slot=slot, size=size, sample=brief(nums))
                        if warmup and slot == 0:
                            expected[size] = deepcopy(value)
                        elif not same_value(value, expected[size]):
                            a, b = differences(expected[size], value)
                            return dict(
                                issue="mismatch" if warmup else "unstable",
                                slot=slot,
                                size=size,
                                sample=brief(nums),
                                expected=a,
                                actual=b,
                            )
                        if not warmup:
                            rows[size][slot].append(elapsed)
                        del value
            return dict(
                rows=[[median(times) / 1000 for times in rows[size]] for size in SIZES],
                checks=len(edges) + len(samples),
                rounds=ROUNDS,
            )
    except BaseException as exc:
        frames = [f for f in extract_tb(exc.__traceback__) if f.filename == "AB"[slot] + ".py"]
        line = frames[-1].lineno if frames else getattr(exc, "lineno", 0)
        return dict(
            issue="error", slot=slot, size=size, line=line, detail=f"{type(exc).__name__}: {exc}"[:500]
        )
