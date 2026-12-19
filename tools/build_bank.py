"""Generate offline problems from our bilingual notes and independent reference implementations."""

from pathlib import Path
import sys
import ast
import json
import re
import tempfile
import subprocess
import textwrap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.checker import JAVA_TYPES, PY_TYPES, DRIVER, invocation, python_cases, equivalent  # noqa: E402
from lab.sources import LEETCODE  # noqa: E402
from extra import extras  # noqa: E402
from notes import NOTES  # noqa: E402

EXTENDED = extras()


def build(block):
    header, question, translation, hint, zh_hint, examples, body = block.strip().split("\n", 6)
    idstr, cn, tag, sig, goal = header.split("|")
    i = int(idstr)
    name, level, slug = LEETCODE[i]
    method, *inputs, ret = sig.split()
    params = [x.split(":") for x in inputs]
    javaargs = ", ".join(f"{JAVA_TYPES[t]} {n}" for n, t in params)
    pyargs = ", ".join(f"{n}: {PY_TYPES[t]}" for n, t in params)
    py, j = body.strip().split("\n---\n")
    java, *extra = j.split("\n+++\n")
    jh = (
        "import java.util.*;\n\nclass Solution {\n    public "
        + JAVA_TYPES[ret]
        + " "
        + method
        + "("
        + javaargs
        + ") {\n"
    )
    ph = (
        "from typing import List\n\nclass Solution:\n    def "
        + method
        + "(self, "
        + pyargs
        + ") -> "
        + PY_TYPES[ret]
        + ":\n"
    )
    javaref = jh + textwrap.indent(java, "        ") + "\n    }\n"
    for helper in extra:
        javaref += "\n" + textwrap.indent(helper, "    ") + "\n"
    javaref += "}\n"
    pyref = ph + textwrap.indent(py, "        ") + "\n"
    example_args = ast.literal_eval(examples)
    if i in EXTENDED:
        example_args.append(EXTENDED[i])
    tests = [list(v) if isinstance(v, tuple) else [v] for v in example_args]
    for args in tests:
        if len(args) != len(params):
            raise ValueError((i, args))
    assert len(tests) >= 6 and len({str(a) for a in tests}) == len(tests), i
    result = python_cases(pyref, method, tests)
    if isinstance(result, dict):
        raise ValueError((i, result))
    values, _ = result
    cases = []
    for args, (v, err, line) in zip(tests, values):
        if err:
            raise ValueError((i, args, err, line))
        cases.append([args, v])
    return dict(
        id=i,
        name=name,
        cn=cn,
        topic=tag,
        level=level,
        url=f"https://leetcode.com/problems/{slug}/",
        params=params,
        method=method,
        ret=ret,
        goal=goal,
        task=[question, translation],
        hint=[hint, zh_hint],
        explanation=NOTES[i][:2],
        bridge=NOTES[i][2:],
        cases=cases,
        java=javaref,
        python=pyref,
        stub_java=jh + "        // TODO\n        throw new UnsupportedOperationException();\n    }\n}\n",
        stub_python=ph + "        # TODO\n        raise NotImplementedError\n",
    )


def verify(bank):
    with tempfile.TemporaryDirectory() as wd:
        wd = Path(wd)
        calls = []
        cases = []
        for p in bank:
            name = "Test" + str(p["id"])
            (wd / (name + ".java")).write_text(
                p["java"].replace("class Solution", "class " + name), encoding="utf-8"
            )
            for args, expected in p["cases"]:
                calls.append("test(()->" + invocation(p, args, name) + ");")
                cases.append((p["id"], args, expected))
        (wd / "LabCheck.java").write_text(DRIVER.replace("// TESTS", "\n".join(calls)), encoding="utf-8")
        subprocess.run(
            ["javac", "-encoding", "UTF-8", "-proc:none", *[p.name for p in wd.glob("*.java")]],
            cwd=wd,
            check=True,
            timeout=60,
        )
        subprocess.run(["java", "-cp", ".", "LabCheck"], cwd=wd, check=True, timeout=30)
        lines = (wd / "cases.jsonl").read_text(encoding="utf-8").splitlines()
        for (i, args, expected), line in zip(cases, lines, strict=True):
            ok, v, _ = json.loads(line)
            assert ok and equivalent(i, v, expected), (i, args, v, expected)
        print("Verified", len(bank), "problems and", len(cases), "test cases in Python and Java.")


def main():
    bank = []
    for name in ("easy", "medium", "hard"):
        f = ROOT / "tools" / (name + ".txt")
        if not f.is_file():
            continue
        for block in re.split(r"^@(?=\d+\|)", f.read_text(encoding="utf-8"), flags=re.M):
            if block.strip():
                problem = build(block)
                assert problem["level"].lower() == name
                bank.append(problem)
    assert len(set(p["id"] for p in bank)) == len(bank)
    if len(bank) != len(LEETCODE):
        raise ValueError("Incomplete bank. Check the level files.")
    verify(bank)
    (ROOT / "lab" / "bank.json").write_text(json.dumps(bank, ensure_ascii=False, indent=1), encoding="utf-8")
    index = [
        "# Java2Python Lab • 题库",
        "",
        "Choose a problem by number in **Problems**. Each link below opens the original on LeetCode. The bilingual summaries, hints, examples, checks and solutions are written for this lab.",
        "",
    ]
    for level in ["Easy", "Medium", "Hard"]:
        items = [p for p in bank if p["level"] == level]
        index.extend(
            [
                f"## {level} ({len(items)})",
                "",
                "| # | LeetCode | 中文 | Target | Cases |",
                "|---:|---|---|---|---:|",
            ]
        )
        for p in items:
            index.append(
                f"| {p['id']} | [{p['name']}]({p['url']}) | {p['cn']} | {p['goal']} | {len(p['cases'])} |"
            )
        index.append("")
    (ROOT / "PROBLEMS.md").write_text("\n".join(index), encoding="utf-8")


if __name__ == "__main__":
    main()
