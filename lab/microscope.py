"""Compiler artifacts and bounded main-thread opcode observations in a disposable worker."""

import ast
import contextlib
import dis
import gc
import io
import reprlib
import sys
import symtable
import tokenize
import traceback
from types import CodeType

from lab.execution import Buffer
from lab.heaptrace import HeapRecorder, LiveSteps

FILENAME = "experiment.py"
MAX_EVENTS = 600
MAX_ROWS = 1200
MAX_SOURCE = 60000


def short(value):
    # Rendering an arbitrary __repr__ could change the program while tracing.
    if type(value) in (int, float, complex, str, bool, bytes, type(None)):
        return reprlib.repr(value)
    if type(value) in (list, dict, set, tuple):
        return f"<{type(value).__name__} len={len(value)}>"
    return "<" + type(value).__name__[:32] + ">"


def tree_rows(root):
    """Parents precede their children. Operators inherit their expression's line."""
    rows = []

    def walk(node, parent=-1, field="", line=0, depth=0):
        if len(rows) >= MAX_ROWS:
            return
        line = getattr(node, "lineno", line)
        fields = list(ast.iter_fields(node))
        details = "  ".join(
            f"{k}={short(v)}" for k, v in fields if not isinstance(v, (ast.AST, list)) and v is not None
        )
        index = len(rows)
        rows.append([parent, line, field, type(node).__name__, details[:240]])
        if depth >= 50:
            rows.append([index, line, "", "…", ""])
            return
        for key, value in fields:
            if isinstance(value, ast.AST):
                walk(value, index, key, line, depth + 1)
            elif isinstance(value, list):
                for child in value:
                    if isinstance(child, ast.AST):
                        walk(child, index, key, line, depth + 1)

    walk(root)
    if len(rows) >= MAX_ROWS:
        rows.append([0, 0, "", "…", ""])
    return rows


def scopes(table):
    yield f"{table.get_type()}   {table.get_name()}    L{table.get_lineno()}"
    for sym in table.get_symbols():
        attrs = (
            "parameter",
            "nonlocal",
            "free",
            "declared_global",
            "global",
            "local",
            "imported",
            "assigned",
            "referenced",
        )
        flags = "  ".join(attr for attr in attrs if getattr(sym, "is_" + attr)())
        yield f"  {sym.get_name():<14} {flags}"
    for child in table.get_children():
        yield ""
        yield from scopes(child)


def instructions(block):
    yield f"{block.co_name}   ·   L{block.co_firstlineno}    co_stacksize = {block.co_stacksize}"
    for key in ("co_varnames", "co_names", "co_cellvars", "co_freevars"):
        if getattr(block, key):
            yield f"{key} = {reprlib.repr(getattr(block, key))}"
    yield (
        "co_consts = "
        + ", ".join(
            "<code " + v.co_name + ">" if isinstance(v, CodeType) else short(v) for v in block.co_consts
        )[:400]
    )
    yield ""
    for op in dis.get_instructions(block):
        line = f"L{op.starts_line}" if op.starts_line is not None else ""
        arg = (
            "<code " + op.argval.co_name + ">"
            if isinstance(op.argval, CodeType)
            else op.argrepr or (str(op.arg) if op.arg is not None else "")
        )
        yield f"{line:<5}{op.offset:>4}   {op.opname:<21} {arg}".rstrip()
    for child in block.co_consts:
        if isinstance(child, CodeType):
            yield ""
            yield from instructions(child)


def limited(rows):
    data = []
    for i, row in enumerate(rows):
        if i >= MAX_ROWS:
            data.append("…")
            break
        data.append(row[:480])
    return "\n".join(data)


def inspect_code(source, run, live_folder=None):
    report = dict(
        tokens="",
        tree=[],
        scope="",
        dis="",
        events=[],
        states=[],
        error="",
        line=0,
        output="",
        executed=False,
        clipped=False,
    )
    stream = Buffer()
    previous = sys.stdin
    old_trace = sys.gettrace()
    events = report["events"]
    heap = HeapRecorder(FILENAME)
    live = LiveSteps(live_folder) if live_folder else None
    cache = {}

    def record(frame, event, arg):
        if frame.f_code.co_filename != FILENAME or report["clipped"]:
            return None
        if event == "call":
            frame.f_trace_opcodes = True
            frame.f_trace_lines = True
            heap.line = True
        if event == "line":
            heap.line = True
        if event == "opcode":
            if len(events) >= MAX_EVENTS:
                report["clipped"] = True
                sys.settrace(None)
                return None
            heap.active = False
            code = frame.f_code
            if code not in cache:
                cache[code] = {i.offset: i for i in dis.get_instructions(code)}
            op = cache[code].get(frame.f_lasti)
            if op is None:
                heap.active = True
                return record
            names = []
            cur = frame
            while cur and len(names) < 8:
                if cur.f_code.co_filename == FILENAME:
                    names.append(cur.f_code.co_name[:40])
                cur = cur.f_back
            values = []
            for key, v in frame.f_locals.items():
                if type(key) is str and not key.startswith("__"):
                    values.append(f"{key[:30]} = {short(v)}")
                if len(values) == 8:
                    break
            detail = (
                "<code " + op.argval.co_name + ">" if isinstance(op.argval, CodeType) else op.argrepr[:100]
            )
            events.append([frame.f_lineno or 0, frame.f_lasti, op.opname, detail, names[::-1], values])
            try:
                state = heap.snapshot(frame)
            except Exception as exc:
                state = dict(
                    frames=[],
                    objects=[],
                    gc=[],
                    cleared=[],
                    limited=True,
                    newline=True,
                    error=type(exc).__name__,
                )
            state["out"] = stream.tell()
            report["states"].append(state)
            if live:
                live.checkpoint(report, stream, len(events) >= MAX_EVENTS)
            heap.active = True
        return record

    try:
        if len(source) > MAX_SOURCE:
            raise ValueError(f"Source limit is {MAX_SOURCE} characters.")
        with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            tokens = tokenize.generate_tokens(io.StringIO(source).readline)
            report["tokens"] = limited(
                f"{t.start[0]:>3} · {t.start[1]:<4} {tokenize.tok_name[t.exact_type]:<16} {t.string!r}"
                for t in tokens
            )
            tree = ast.parse(source, FILENAME)
            report["tree"] = tree_rows(tree)
            report["scope"] = limited(scopes(symtable.symtable(source, FILENAME, "exec")))
            program = compile(source, FILENAME, "exec", dont_inherit=True)
            report["dis"] = limited(instructions(program))
            if run:
                # Collect build and import leftovers before observing the experiment.
                if gc.isenabled():
                    gc.collect()
                report["executed"] = True
                sys.stdin = io.StringIO("")
                env = {"__file__": FILENAME, "__name__": "__main__"}
                heap.start()
                sys.settrace(record)
                try:
                    exec(program, env)
                finally:
                    sys.settrace(old_trace)
                    heap.stop()
    except BaseException as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"[:1000]
        line = getattr(exc, "lineno", 0)
        if isinstance(exc, tokenize.TokenError) and len(exc.args) > 1:
            line = exc.args[1][0]
        for frame in traceback.extract_tb(exc.__traceback__):
            if frame.filename == FILENAME:
                line = frame.lineno
        report["line"] = line or 0
    finally:
        sys.stdin = previous
    report["output"] = stream.getvalue()
    return report
