"""Local challenge judges. User submissions run only in lab worker processes."""

import contextlib
import copy
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import traceback
from lab.execution import Buffer, failure


def equivalent(number, actual, expected):
    """Order is irrelevant for some LeetCode tasks. Do not drop duplicates."""
    if number == 4:
        return type(actual) in (float, int) and math.isclose(actual, expected, rel_tol=0, abs_tol=1e-5)
    if isinstance(expected, list):
        if not isinstance(actual, (list, tuple)) or len(actual) != len(expected):
            return False
        if number in (1, 15, 17, 22, 49, 56):

            def normalize(lst):
                if number in (15, 49):
                    if any(not isinstance(v, (list, tuple)) for v in lst):
                        raise TypeError
                    return sorted(sorted(v) for v in lst)
                return sorted(lst)

            try:
                actual, expected = normalize(actual), normalize(expected)
            except (TypeError, ValueError):
                return False
        return all(equivalent(0, x, y) for x, y in zip(actual, expected))
    return type(actual) is type(expected) and actual == expected


def python_cases(code, method, inputs):
    env = {"__name__": "__main__", "__file__": "solution.py"}
    stream = Buffer()
    answers = []
    with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
        try:
            exec(compile(code, "solution.py", "exec"), env)
            cls = env["Solution"]
            if not callable(getattr(cls, method, None)):
                raise ValueError("Define Solution." + method + " with the supplied parameters.")
        except BaseException as exc:
            line = getattr(exc, "lineno", 0)
            for f in traceback.extract_tb(exc.__traceback__):
                if f.filename == "solution.py":
                    line = f.lineno
            return failure(f"{type(exc).__name__}: {exc}", line)
        for args in inputs:
            try:
                val = getattr(cls(), method)(*copy.deepcopy(args))
                answers.append([copy.deepcopy(val), "", 0])
            except BaseException as exc:
                lines = [
                    f.lineno for f in traceback.extract_tb(exc.__traceback__) if f.filename == "solution.py"
                ]
                answers.append([None, f"{type(exc).__name__}: {exc}"[:300], lines[-1] if lines else 0])
    return answers, stream.getvalue()


JAVA_TYPES = {
    "I": "int",
    "S": "String",
    "B": "boolean",
    "D": "double",
    "A": "int[]",
    "M": "int[][]",
    "C": "char[][]",
    "T": "String[]",
    "L": "List<String>",
    "G": "List<List<String>>",
    "R": "List<List<Integer>>",
}
PY_TYPES = {
    "I": "int",
    "S": "str",
    "B": "bool",
    "D": "float",
    "A": "List[int]",
    "M": "List[List[int]]",
    "C": "List[List[str]]",
    "T": "List[str]",
    "L": "List[str]",
    "G": "List[List[str]]",
    "R": "List[List[int]]",
}


def java_value(v, code):
    if code in ("I", "S"):
        return json.dumps(v, ensure_ascii=False)
    if code == "C":
        return "new char[][]{" + ",".join(json.dumps("".join(row)) + ".toCharArray()" for row in v) + "}"
    if code == "L":
        return (
            "new java.util.ArrayList<String>(java.util.Arrays.asList("
            + ",".join(json.dumps(s) for s in v)
            + "))"
        )
    item = {"A": "I", "M": "A", "T": "S"}[code]
    return "new " + JAVA_TYPES[code] + "{" + ",".join(java_value(x, item) for x in v) + "}"


def invocation(problem, args, cls="Solution"):
    literals = [java_value(v, t) for v, (_, t) in zip(args, problem["params"], strict=True)]
    return "new " + cls + "()." + problem["method"] + "(" + ", ".join(literals) + ")"


DRIVER = r"""
import java.util.*;
import java.lang.reflect.Array;

class LabCheck {
    static String encode(Object obj) {
        if (obj==null) return "null";
        if (obj instanceof String s)
            return "\"" + s.replace("\\","\\\\").replace("\"","\\\"").replace("\n","\\n")
                .replace("\r","\\r").replace("\t","\\t") + "\"";
        if (obj instanceof Number || obj instanceof Boolean) return obj.toString();
        StringJoiner list=new StringJoiner(",", "[", "]");
        if (obj instanceof Iterable<?> seq) {
            for (Object v:seq) list.add(encode(v));
        } else {
            for(int i=0;i<Array.getLength(obj);i++) list.add(encode(Array.get(obj,i)));
        }
        return list.toString();
    }
    static java.io.PrintWriter out;
    static void test(java.util.concurrent.Callable<Object> fn) {
        try {
            out.println("[true,"+encode(fn.call())+",0]");
        } catch(Throwable t) {
            int line=0;
            for(StackTraceElement f:t.getStackTrace())
                if("Solution.java".equals(f.getFileName())) { line=f.getLineNumber(); break; }
            out.println("[false,"+encode(t.toString())+","+line+"]");
        }
    }
    public static void main(String[] args) throws Exception {
        out=new java.io.PrintWriter("cases.jsonl","UTF-8");
        // TESTS
        out.close();
    }
}
"""


def java_cases(code, problem, inputs, path):
    if not shutil.which("java") or not shutil.which("javac"):
        return failure("JDK 17+ with java and javac is required.")
    d = Path(path)
    (d / "Solution.java").write_text(code, encoding="utf-8")
    calls = "\n".join("test(()->" + invocation(problem, args) + ");" for args in inputs)
    (d / "LabCheck.java").write_text(DRIVER.replace("// TESTS", calls), encoding="utf-8")
    opts = dict(
        cwd=d, stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    )
    c = subprocess.run(
        [
            "javac",
            "-J-Dfile.encoding=UTF-8",
            "-J-Duser.language=en",
            "-encoding",
            "UTF-8",
            "-proc:none",
            "Solution.java",
            "LabCheck.java",
        ],
        capture_output=True,
        **opts,
    )
    if c.returncode:
        msg = c.stderr.decode("utf-8", "replace")
        pos = re.search(r"Solution\.java:(\d+)", msg)
        return failure(msg, int(pos[1]) if pos else 0)
    # Keep draining the pipe after the preview limit so print-heavy submissions
    # cannot block the JVM or fill the temporary drive with console output.
    with subprocess.Popen(
        ["java", "-Xmx128m", "-Dfile.encoding=UTF-8", "-cp", ".", "LabCheck"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        **opts,
    ) as j:
        log = j.stdout.read(16384).decode("utf-8", "replace")
        while j.stdout.read(65536):
            pass
    if j.returncode or not (d / "cases.jsonl").is_file():
        return failure(log or "Java exited without returning an answer.")
    answers = []
    with (d / "cases.jsonl").open(encoding="utf-8") as results:
        for _ in inputs:
            row = results.readline(500000)
            if not row:
                return failure("Missing case output.")
            good, v, line = json.loads(row)
            answers.append([v if good else None, "" if good else v, line])
    return answers, log


def judge(req, d):
    p = req["problem"]
    cases = req["cases"]
    args = [case[0] for case in cases]
    result = (
        java_cases(req["code"], p, args, d)
        if req["lang"] == "java"
        else python_cases(req["code"], p["method"], args)
    )
    if isinstance(result, dict):
        return result
    values, log = result
    rows = []
    for (answer, error, line), (_, expected) in zip(values, cases, strict=True):
        passed = not error and equivalent(p["id"], answer, expected)
        try:
            shown = json.dumps(answer, ensure_ascii=False)[:1400]
        except (ValueError, TypeError):
            shown = repr(answer)[:200]
        rows.append({"actual": error or shown, "line": line, "ok": passed})
    return {"error": "", "line": 0, "checks": rows, "output": log[:4000]}
