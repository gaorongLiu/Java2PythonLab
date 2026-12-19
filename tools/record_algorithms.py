"""Record the shipped examples so opening a lesson never executes a draft."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.algorithms import EXAMPLES  # noqa: E402
from lab.visual_trace import record, choices  # noqa: E402

EXPECTED = {
    "binary": "5",
    "pairs": "49",
    "window": "12",
    "stack": "True",
    "hash": "[1, 3]",
    "matrix": "3",
    "calls": "3",
    "scratch": "[1, 2, 4, 6, 7, 9]",
}


def main():
    recordings = {}
    for sample in EXAMPLES:
        result = record(sample.code, sample.data)
        assert not result["error"] and not result["trace_clipped"], sample.key
        assert result["output"].strip() == EXPECTED[sample.key], (sample.key, result["output"])
        assert (sample.view, sample.variable) in choices(result["events"]), sample.key
        lines = sample.code.splitlines()
        stops = [i for i, e in enumerate(result["events"]) if sample.focus in lines[e["line"] - 1]]
        recordings[sample.key] = [sample.digest, result, stops[len(stops) // 2]]
    (ROOT / "lab" / "algorithm_previews.json").write_text(
        json.dumps(recordings, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    print(f"Verified {len(recordings)} Python visualizations.")


if __name__ == "__main__":
    main()
