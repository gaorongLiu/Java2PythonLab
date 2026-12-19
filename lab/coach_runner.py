"""Worker-side evaluation and a reproducible, untraced benchmark of the built-in demo."""

import ast
import contextlib
import io
import sys
import time
from copy import deepcopy
from statistics import median
from traceback import extract_tb

from lab.coach_practice import CHALLENGES
from lab.execution import OUT, Buffer, java_run


def same_value(actual, expected):
    """Keep booleans distinct from integers, including inside containers."""
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, (list, tuple)):
        return len(actual) == len(expected) and all(same_value(a, b) for a, b in zip(actual, expected))
    if isinstance(expected, dict):
        keys = {(type(key), key) for key in actual}
        return keys == {(type(key), key) for key in expected} and all(
            same_value(actual[key], expected[key]) for key in expected
        )
    return actual == expected


def evaluate(source, stdin="", task=None):
    out = Buffer()
    env = {"__name__": "__main__", "__file__": "coach.py"}
    previous = sys.stdin
    result = dict(output="", error="", line=0, checks=[])
    try:
        sys.stdin = io.StringIO(stdin)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            exec(compile(source, "coach.py", "exec"), env)
            if task:
                tree = ast.parse(source)
                fn = next(
                    (
                        node
                        for node in reversed(tree.body)
                        if isinstance(node, ast.FunctionDef) and node.name == "solve"
                    ),
                    None,
                )
                if fn is None or not callable(env.get("solve")):
                    raise ValueError("Define solve(nums)")
                result["goal"] = any(
                    type(node).__name__ == task.goal
                    or (
                        isinstance(node, ast.Call)
                        and (
                            isinstance(node.func, ast.Name)
                            and node.func.id == task.goal
                            or isinstance(node.func, ast.Attribute)
                            and node.func.attr == task.goal
                        )
                    )
                    for node in ast.walk(fn)
                )
                for nums, expected in task.cases:
                    given = deepcopy(nums)
                    actual = env["solve"](given)
                    mutated = not same_value(given, nums)
                    result["checks"].append(
                        dict(
                            ok=not mutated and same_value(actual, expected),
                            args=repr(nums),
                            expected=repr(expected),
                            actual=repr(actual)[:180],
                            mutated=mutated,
                        )
                    )
    except BaseException as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"[:900]
        lines = [f.lineno for f in extract_tb(exc.__traceback__) if f.filename == "coach.py"]
        result["line"] = lines[-1] if lines else getattr(exc, "lineno", 0) or 0
    finally:
        sys.stdin = previous
    result["output"] = out.getvalue()
    result["clipped"] = len(result["output"]) >= OUT
    return result


def benchmark():
    # Repeated execution is limited to these two shipped functions, never an edited draft.
    sample = CHALLENGES[0]
    functions = []
    for source in (sample.script(), sample.script(True)):
        namespace = {}
        exec(source, namespace)
        functions.append(namespace["solve"])
    nums = list(range(-5000, 5000))
    if functions[0](nums) != functions[1](nums):
        raise ValueError("Demo outputs differ")
    rounds = 9
    times = [[], []]
    for i in range(rounds):
        for slot in [0, 1] if i % 2 == 0 else [1, 0]:
            fn = functions[slot]
            start = time.perf_counter_ns()
            for _ in range(10):
                fn(nums)
            times[slot].append((time.perf_counter_ns() - start) / 10000)
    return dict(original=median(times[0]), revised=median(times[1]), size=len(nums), rounds=rounds)


def run(req, folder):
    action = req["coach"]
    if action == "compare":
        from lab.benchmark import compare

        return compare(req["code"], req["other"], req["shape"])
    if action == "benchmark":
        return {"timings": benchmark()}
    if action == "challenge":
        return evaluate(req["code"], task=CHALLENGES[req["index"]])
    pair = [evaluate(req["code"], req.get("stdin", ""))]
    if action == "pattern":
        java = java_run(req["other"], "", folder)
        pair.append({key: java.get(key, False) for key in ("output", "error", "line", "clipped")})
    elif req.get("other") is not None:
        pair.append(evaluate(req["other"], req.get("stdin", "")))
    return dict(pair=pair)
