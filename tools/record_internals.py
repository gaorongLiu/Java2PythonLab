"""Build read-only example previews using the Python interpreter shipped with the app."""

import hashlib
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.inside_lessons import CHAPTERS  # noqa: E402
from lab.microscope import inspect_code  # noqa: E402
from lab.heaptrace import DEMO  # noqa: E402
from compare_vms import comparisons  # noqa: E402

if __name__ == "__main__":
    previews = {}
    for chapter in CHAPTERS:
        report = inspect_code(chapter.code, True)
        if report["error"] or report["output"].strip() != chapter.output or not report["events"]:
            raise RuntimeError((chapter.key, report["error"], report["output"]))
        previews[chapter.key] = [hashlib.sha256(chapter.code.encode()).hexdigest(), report]
    version = platform.python_version()
    demo = inspect_code(DEMO, True)
    if demo["output"] != "True\nDone\n" or not any(s["gc"] for s in demo["states"]):
        raise RuntimeError("Memory demo failed")
    previews["demo"] = [hashlib.sha256(DEMO.encode()).hexdigest(), demo]
    (ROOT / "lab" / "inside_previews.json").write_text(
        json.dumps([version, previews, comparisons()], ensure_ascii=False), encoding="utf-8"
    )
    print(f"Verified {len(previews)} internals examples on Python {version}.")
