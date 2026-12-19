"""Verify both sides and capture original lesson traces for instant offline preview."""

import concurrent.futures
import hashlib
import json
from pathlib import Path
import tempfile
from lab.lessons import LESSONS
from lab.execution import java_run, python_run


def verify(task):
    i, lesson = task
    with tempfile.TemporaryDirectory() as tmp:
        j = java_run(lesson.java, "", tmp)
    p = python_run(lesson.python, "", lesson.cases)
    success = (
        not j["error"]
        and not p["error"]
        and j["output"] == p["output"]
        and all(c[-1] for c in p["checks"])
        and p["steps"]
        and j["steps"]
    )
    if not success:
        print(i, lesson.title[0], j["error"], p["error"], j["output"], p["output"], p["checks"])
        return None
    print(i + 1, lesson.title[0], j["output"].strip(), len(j["steps"]), len(p["steps"]), flush=True)
    return {
        "hash": hashlib.sha256((lesson.java + lesson.python).encode()).hexdigest(),
        "java": j,
        "python": p,
    }


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        data = list(pool.map(verify, enumerate(LESSONS)))
    if not all(data):
        raise SystemExit(1)
    Path("lab/previews.json").write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
