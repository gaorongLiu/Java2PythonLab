"""Create the portable Windows bundle, including editable source, and test its extracted workers."""

from pathlib import Path
import json
import subprocess
import sys
import tempfile
import zipfile

from lab import __version__
from lab.lessons import LESSONS

root = Path(__file__).resolve().parent
bundle = root / "dist" / "Java2Python Lab"
dest = root / f"Java2PythonLab-{__version__}-win64.zip"
source_files = [
    "main.py",
    "prepare.py",
    "build.ps1",
    "release.py",
    "requirements.txt",
    "requirements-build.txt",
    "Lab.ico",
    ".gitignore",
    ".github/workflows/windows.yml",
    "AGENTS.md",
    "lab/previews.json",
    "lab/inside_previews.json",
    "lab/algorithm_previews.json",
    "lab/bank.json",
    "tools/easy.txt",
    "tools/medium.txt",
    "tools/hard.txt",
    "jvm/LabTrace.java",
]
third_party = Path(sys.prefix) / "Lib" / "site-packages"
with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for f in bundle.rglob("*"):
        if f.is_file():
            z.write(f, str(f.relative_to(bundle)))
    docs = [
        "README.md",
        "PROBLEMS.md",
        "walkthrough.png",
        "compare-styles.png",
        "stretch.png",
        "coach.png",
        "benchmark.png",
        "internals.png",
        "memory.png",
        "compare-vms.png",
        "problems.png",
        "trace-case.png",
        "visualize.png",
        "recursion-dark.png",
        "preview.png",
        "zh.png",
        "quiz.png",
    ]
    for f in docs:
        z.write(root / f, f)
    for folder in ["lab", "tests", "tools"]:
        source_files.extend(str(f.relative_to(root)) for f in (root / folder).glob("*.py"))
    for name in source_files + docs:
        z.write(root / name, "source/" + name)
    z.write(Path(sys.base_prefix) / "LICENSE.txt", "notices/Python.txt")
    for directory in third_party.glob("*.dist-info"):
        if not directory.name.lower().startswith(("pyqt5", "pyinstaller-")):
            continue
        for name in ["METADATA", "LICENSE", "COPYING", "COPYING.txt", "LICENSE.txt"]:
            if (directory / name).is_file():
                z.write(directory / name, "notices/" + directory.name + "/" + name)
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    with tempfile.TemporaryDirectory(prefix="lab-release-") as td:
        folder = Path(td) / "Portable Lab"
        z.extractall(folder)
        bank = json.loads((folder / "_internal" / "lab" / "bank.json").read_text(encoding="utf-8"))
        assert len(bank) == 72
        problem = next(p for p in bank if p["id"] == 42)
        for lang in ("java", "python"):
            work = folder / lang
            work.mkdir()
            req = dict(code=getattr(LESSONS[0], lang), lang=lang, stdin="", cases=LESSONS[0].cases)
            (work / "in.json").write_text(json.dumps(req), encoding="utf-8")
            subprocess.run(
                [str(folder / "Java2Python Lab.exe"), "--worker", str(work)], cwd=work, timeout=18, check=True
            )
            result = json.loads((work / "result.json").read_text(encoding="utf-8"))
            assert not result["error"] and result["output"].strip() == "18" and len(result["steps"]) > 10, (
                result
            )
            if lang == "python":
                assert len(result["checks"]) == 5 and all(case[-1] for case in result["checks"])
            print(lang, "output", result["output"].strip(), "steps", len(result["steps"]))
            req = dict(code=problem[lang], lang=lang, problem=problem, cases=problem["cases"])
            (work / "in.json").write_text(json.dumps(req), encoding="utf-8")
            subprocess.run(
                [str(folder / "Java2Python Lab.exe"), "--worker", str(work)], cwd=work, timeout=18, check=True
            )
            result = json.loads((work / "result.json").read_text(encoding="utf-8"))
            assert not result["error"] and len(result["checks"]) == len(problem["cases"]), result
            assert all(case["ok"] for case in result["checks"]), result
            print(lang, problem["name"], len(result["checks"]), "passed")
        from lab.inside_lessons import CHAPTERS

        for c in CHAPTERS:
            req = dict(code=c.code, inspect="run")
            (work / "in.json").write_text(json.dumps(req), encoding="utf-8")
            subprocess.run(
                [str(folder / "Java2Python Lab.exe"), "--worker", str(work)], cwd=work, timeout=12, check=True
            )
            result = json.loads((work / "result.json").read_text(encoding="utf-8"))
            assert not result["error"] and result["output"].strip() == c.output and result["events"], (
                c.key,
                result.get("error"),
                result.get("output"),
            )
        from lab.heaptrace import DEMO

        (work / "in.json").write_text(json.dumps(dict(inspect="run", code=DEMO)), encoding="utf-8")
        subprocess.run(
            [str(folder / "Java2Python Lab.exe"), "--worker", str(work)], cwd=work, timeout=12, check=True
        )
        report = json.loads((work / "result.json").read_text(encoding="utf-8"))
        assert report["output"] == "True\nDone\n" and any(
            s["gc"] and len(s["cleared"]) == 2 for s in report["states"]
        )
        print(len(CHAPTERS), "internals examples and heap demo verified.")
        from lab.algorithms import EXAMPLES

        recordings = json.loads(
            (folder / "_internal/lab/algorithm_previews.json").read_text(encoding="utf-8")
        )
        for sample in EXAMPLES:
            req = dict(code=sample.code, visual=sample.data, stdin="")
            (work / "in.json").write_text(json.dumps(req), encoding="utf-8")
            subprocess.run(
                [str(folder / "Java2Python Lab.exe"), "--worker", str(work)], cwd=work, timeout=12, check=True
            )
            result = json.loads((work / "result.json").read_text(encoding="utf-8"))
            digest, expected, _ = recordings[sample.key]
            assert sample.digest == digest and result == expected, sample.key
        print(len(EXAMPLES), "visualizations verified.")
        from lab.coach_patterns import PATTERNS
        from lab.coach_practice import DEMO as COACH_DEMO
        from lab.coach_rules import analyze

        def run_example(**req):
            (work / "in.json").write_text(json.dumps(req), encoding="utf-8")
            subprocess.run(
                [str(folder / "Java2Python Lab.exe"), "--worker", str(work)], cwd=work, timeout=12, check=True
            )
            return json.loads((work / "result.json").read_text(encoding="utf-8"))

        from lab.stretch import STRETCH

        for lesson in LESSONS + STRETCH:
            result = run_example(
                lang="python",
                stdin="",
                code=lesson.python,
                cases=lesson.cases,
                preserve_inputs=lesson.preserve_inputs,
            )
            assert not result["error"] and len(result["checks"]) == len(lesson.cases), result
            assert all(c[-1] for c in result["checks"]), (lesson.title, result)
        print(len(LESSONS), "Core and", len(STRETCH), "Stretch exercises verified.")

        pair = run_example(coach="review", code=COACH_DEMO, other=analyze(COACH_DEMO)[0].replacement)["pair"]
        assert len(pair) == 2 and all(not r["error"] and r["output"] == "[16, 8, 12]\n" for r in pair), pair
        for pattern in PATTERNS:
            pair = run_example(coach="review", code=pattern.python, other=pattern.direct)["pair"]
            assert len(pair) == 2 and all(
                not r["error"] and r["output"].strip() == pattern.expected for r in pair
            ), (
                pattern.title,
                pair,
            )
        print("Coach demo and", len(PATTERNS), "pairs of Python implementations verified.")
        from lab.coach_practice import CHALLENGES

        demo = CHALLENGES[0]
        timings = run_example(coach="compare", code=demo.script(), other=demo.script(True), shape=0)
        assert timings["checks"] == 6 and len(timings["rows"]) == 3, timings
        print("Benchmark verified.", timings["rows"])
        print(len(z.namelist()), "entries verified.")
print(dest, dest.stat().st_size, "bytes")
