"""Bounded, typed snapshots for the Python visualization workspace."""

import contextlib
import io
import json
import math
import sys
from itertools import islice

from lab.execution import Buffer, LIMIT, failure

MAX_INPUT = 16000
MAX_CELLS = 320
MAX_CALLS = 180


def parse_input(text):
    if len(text) > MAX_INPUT:
        raise ValueError("Input too long")
    value = json.loads(text)
    # Reject non-finite numbers and unpaired surrogates before sending data to Qt.
    json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
    return value


def scalar(value):
    """Never call a learner's __repr__, __str__, properties or iterators."""
    typ = type(value)
    if typ is int:
        return value if value.bit_length() < 128 else "…"
    if typ is float:
        return value if math.isfinite(value) else str(value)
    if typ is str:
        return value[:48] + ("…" if len(value) > 48 else "")
    if typ is bool or value is None:
        return value
    return "…"


def snapshot(local):
    fields, values = {}, {}
    remaining = MAX_CELLS
    partial = False
    for name, obj in local.items():
        if type(name) is not str or name.startswith("__"):
            continue
        if len(name) > 80:
            partial = True
            continue
        typ = type(obj)
        if typ in (int, float, str, bool) or obj is None:
            if len(fields) < 20:
                fields[name] = scalar(obj)
            else:
                partial = True
        if typ not in (list, tuple, str, dict):
            continue
        if remaining <= 0 or len(values) >= 8:
            partial = True
            continue
        if typ is dict:
            kind = "map"
            cells = [[scalar(k), scalar(v)] for k, v in islice(obj.items(), min(64, remaining))]
            remaining -= len(cells)
        elif typ in (list, tuple) and obj and all(type(r) in (list, tuple) for r in obj[:24]):
            kind = "matrix"
            cells = []
            for row in obj[:24]:
                if remaining <= 0 or type(row) not in (list, tuple):
                    partial = True
                    break
                cells.append([scalar(v) for v in row[: min(24, remaining)]])
                partial |= len(row) > len(cells[-1])
                remaining -= max(1, len(cells[-1]))
        else:
            kind = "array"
            cells = [scalar(v) for v in obj[: min(128, remaining)]]
            remaining -= len(cells)
        partial |= len(cells) < len(obj)
        values[name] = [kind, cells, len(obj)]
    return fields, values, partial


def record(code, text, stdin=""):
    data = parse_input(text)
    if len(code) > 60_000:
        return failure("Maximum 60,000 source characters.")
    output = Buffer()
    events, calls = [], []
    active = {}
    clipped = False
    env = {"__name__": "__main__", "__file__": "main.py", "data": data}
    result = failure("")
    result.update(events=events, calls=calls)

    def trace(frame, event, arg):
        nonlocal clipped
        if frame.f_code.co_filename != "main.py":
            return None
        if event not in ("call", "line", "return"):
            return trace
        if len(events) >= LIMIT or (event == "call" and len(calls) >= MAX_CALLS):
            clipped = True
            sys.settrace(None)
            return None
        if event == "call":
            parent = active.get(frame.f_back)
            name = frame.f_code.co_name
            args = frame.f_code.co_varnames[: frame.f_code.co_argcount]
            preview = ", ".join(str(scalar(frame.f_locals.get(k))) for k in args[:2] if k != "self")
            title = "main" if name == "<module>" else f"{name}({preview})"
            active[frame] = len(calls)
            calls.append(dict(parent=parent, label=title[:60], start=len(events)))
            return trace
        if frame not in active:
            return trace
        node = active[frame]
        local = frame.f_locals
        if frame.f_code.co_name == "<module>" and "data" in local:
            # Prefer working variables. Keep data available when the script uses it directly.
            local = local.copy()
            supplied = local.pop("data")
            if supplied is not None and not any(v is supplied for v in local.values()):
                local["data"] = supplied
        fields, values, partial = snapshot(local)
        events.append(
            dict(
                line=frame.f_lineno,
                node=node,
                fields=fields,
                values=values,
                partial=partial,
                after=event == "return",
                out=output.tell(),
            )
        )
        if event == "return":
            calls[node].update(end=len(events) - 1, result=scalar(arg))
            del active[frame]
        return trace

    original = sys.stdin
    previous_trace = sys.gettrace()
    try:
        sys.stdin = io.StringIO(stdin)
        compiled = compile(code, "main.py", "exec")
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            sys.settrace(trace)
            try:
                exec(compiled, env)
            finally:
                sys.settrace(previous_trace)
    except BaseException as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"[:1000]
        result["line"] = getattr(exc, "lineno", 0) or 0
        tb = exc.__traceback__
        while tb:
            if tb.tb_frame.f_code.co_filename == "main.py":
                result["line"] = tb.tb_lineno
            tb = tb.tb_next
    finally:
        sys.stdin = original
        active.clear()
    result.update(output=output.getvalue(), trace_clipped=clipped)
    return result


def choices(events):
    """Discover available views across the recording, including initially empty lists."""
    found = {}
    for event in events:
        for name, (kind, cells, _) in event["values"].items():
            if cells or name not in found:
                found[name] = kind
    options = [(kind, name) for name, kind in found.items() if name != "data"]
    options.extend(("stack", name) for name, kind in found.items() if kind == "array")
    if "data" in found:
        options.insert(0 if len(found) == 1 else len(options), (found["data"], "data"))
    return options + [("tree", "")]


def pointers(fields):
    return {
        k: v
        for k, v in fields.items()
        if type(v) is int
        and k in ("left", "right", "mid", "lo", "hi", "l", "r", "i", "j", "start", "end", "low", "high")
    }
