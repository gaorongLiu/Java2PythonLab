"""Runners for trusted local code. Invoked in short-lived worker processes."""

import base64
import contextlib
from copy import deepcopy
import inspect
import io
import json
import os
from pathlib import Path
import re
import reprlib
import shutil
import subprocess
import sys
import traceback

LIMIT = 1200
OUT = 32768
ROOT = Path(__file__).resolve().parents[1]


class Buffer(io.StringIO):
    def write(self, s):
        if self.tell() < OUT:
            super().write(s[: OUT - self.tell()])
        return len(s)


def snapshot(frame):
    items = []
    for k, v in frame.f_locals.items():
        if k.startswith("__") or inspect.isroutine(v) or inspect.ismodule(v) or isinstance(v, type):
            continue
        try:
            if type(v).__module__ == "__main__" and hasattr(v, "__dict__"):
                text = reprlib.repr(vars(v))
            else:
                text = reprlib.repr(v)
                if type(v) in (list, tuple, dict, set) and len(v) <= 12:
                    text = repr(v)[:110]
        except Exception:
            text = "…"
        items.append([k, type(v).__name__, text[:110]])
        if len(items) >= 20:
            break
    return items


def failure(message, line=0, output=""):
    return {"error": message[:1800], "line": max(0, line or 0), "output": output, "steps": [], "checks": []}


def python_run(code, stdin="", cases=None, preserve_inputs=False):
    trace = []
    truncated = False
    output = Buffer()
    checks = []
    g = {"__name__": "__main__", "__file__": "main.py"}

    def record(frame, kind, arg):
        nonlocal truncated
        if frame.f_code.co_filename != "main.py":
            return None
        if kind == "line":
            if len(trace) == LIMIT:
                truncated = True
                sys.settrace(None)
                return None
            name = frame.f_code.co_name
            trace.append([frame.f_lineno, "main" if name == "<module>" else name, snapshot(frame)])
        return record

    previous_in = sys.stdin
    try:
        sys.stdin = io.StringIO(stdin)
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(Buffer()):
            compiled = compile(code, "main.py", "exec")
            sys.settrace(record)
            try:
                exec(compiled, g)
            finally:
                sys.settrace(None)
            for args, expected in cases or []:
                # The same signature is exercised across fresh inputs, including edge cases.
                try:
                    label = repr(args)[:115]
                    inputs = deepcopy(args)
                    with contextlib.redirect_stdout(Buffer()):
                        value = g["solve"](*inputs)
                    changed = preserve_inputs and repr(inputs) != repr(args)
                    checks.append(
                        [
                            label,
                            repr(expected)[:120],
                            reprlib.repr(value)[:120] + (" (input changed)" if changed else ""),
                            bool(not changed and type(value) is type(expected) and value == expected),
                        ]
                    )
                except BaseException as exc:
                    checks.append([label, repr(expected)[:120], f"{type(exc).__name__}: {exc}"[:180], False])
    except BaseException as err:
        sys.settrace(None)
        line = getattr(err, "lineno", 0)
        for f in traceback.extract_tb(err.__traceback__):
            if f.filename == "main.py":
                line = f.lineno
        res = failure(f"{type(err).__name__}: {err}", line, output.getvalue())
        res["steps"] = trace
        res["trace_clipped"] = truncated
        return res
    finally:
        sys.stdin = previous_in
    return dict(
        output=output.getvalue(), steps=trace, trace_clipped=truncated, checks=checks, error="", line=0
    )


def java_run(code, stdin="", directory=".", solution=False):
    folder = Path(directory).resolve()
    java = shutil.which("java")
    if not java or not shutil.which("javac"):
        return failure("JDK 17+ is required. Add java and javac to PATH.")
    if not (ROOT / "jvm" / "LabTrace.class").exists():
        return failure("Missing LabTrace.class. Compile jvm/LabTrace.java before running.")
    source = "Solution.java" if solution else "Main.java"
    (folder / source).write_text(code, encoding="utf-8")
    (folder / "stdin.txt").write_text(stdin, encoding="utf-8")
    args = [
        java,
        "-Xmx160m",
        "-XX:TieredStopAtLevel=1",
        "-Dfile.encoding=UTF-8",
        "--add-modules",
        "jdk.jdi",
        "-cp",
        str(ROOT / "jvm"),
        "LabTrace",
        source,
        str(LIMIT + 1),
    ]
    proc = subprocess.run(
        args,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        cwd=folder,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )

    def read(name):
        p = folder / name
        if p.is_file():
            with p.open(encoding="utf-8", errors="replace") as file:
                return file.read(OUT)
        return ""

    if proc.returncode:
        return failure(proc.stderr.decode("utf-8", errors="replace") or "Java runner stopped.")
    compilation = read("compile.txt")
    if compilation:
        line, msg = compilation.split("\n", 1)
        return failure(msg, int(line))
    steps = []
    with (folder / "trace.tsv").open(encoding="utf-8") as trace:
        for rec in trace:
            row = rec.rstrip("\r\n").split("\t")
            fields = [base64.b64decode(v).decode("utf-8", "replace") for v in row[1:]]
            steps.append([int(row[0]), fields[0], [fields[i : i + 3] for i in range(1, len(fields), 3)]])
            if len(steps) > LIMIT:
                break
    stderr = read("stderr.txt").strip()
    error = ""
    if read("exit.txt").strip() != "0":
        error = stderr or "Java program stopped before completion."
    position = re.search(re.escape(source) + r":(\d+)", error)
    return dict(
        output=read("stdout.txt"),
        clipped=(folder / "stdout.txt").is_file() and (folder / "stdout.txt").stat().st_size >= OUT,
        steps=steps[:LIMIT],
        trace_clipped=len(steps) > LIMIT,
        checks=[],
        error=error[:1500],
        line=int(position[1]) if position else 0,
    )


def worker(directory):
    from lab.lifetime import bind_job

    bind_job()
    d = Path(directory)
    req = json.loads((d / "in.json").read_text(encoding="utf-8"))
    try:
        if "coach" in req:
            from lab.coach_runner import run

            result = run(req, d)
        elif "visual" in req:
            from lab.visual_trace import record

            result = record(req["code"], req["visual"], req["stdin"])
        elif "inspect" in req:
            from lab.microscope import inspect_code

            result = inspect_code(
                req["code"], req["inspect"] in ("run", "live"), d if req["inspect"] == "live" else None
            )
        elif "problem" in req:
            from lab.checker import judge

            result = judge(req, d)
        elif req["lang"] == "java":
            result = java_run(req["code"], req["stdin"], d, req.get("solution", False))
        else:
            result = python_run(
                req["code"], req["stdin"], req.get("cases"), req.get("preserve_inputs", False)
            )
    except BaseException as err:
        result = failure(f"{type(err).__name__}: {err}")
    (d / "result.json").write_text(json.dumps(result, ensure_ascii=True), encoding="utf-8")
