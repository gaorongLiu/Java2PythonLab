"""Bounded representations of user frames. Never cache a strong reference to a user object."""

import gc
import json
import sys
import time
import types
import weakref
from itertools import islice
from pathlib import Path

LIMIT_FRAMES = 10
LIMIT_OBJECTS = 28
LIMIT_FIELDS = 10
LIMIT_LOCALS = 14
MAX_LOG = 80


def type_name(cls):
    return type.__dict__["__name__"].__get__(cls)[:36]


def namespace(cls):
    return type.__dict__["__dict__"].__get__(cls)


def atomic(value):
    """Only use repr for exact built-in scalar types."""
    kind = type(value)
    if kind is str or kind is bytes:
        return repr(value[:64])[:90] + ("…" if len(value) > 64 else "")
    if kind is int and value.bit_length() > 250:
        return f"<int · {value.bit_length()} bits>"
    if kind is int or kind is bool or kind is float or kind is complex or value is None:
        return repr(value)
    if kind is types.ModuleType:
        return "<module>"
    if kind is types.BuiltinFunctionType:
        return "<builtin>"
    if kind is types.CodeType:
        return "<code>"
    if kind is types.FunctionType and not (value.__closure__ or value.__defaults__):
        return f"def {value.__name__[:28]}()"
    if kind is type and not any(
        type(k) is str and not k.startswith("__") and type(v) is not types.FunctionType
        for k, v in islice(namespace(value).items(), 40)
    ):
        return "class " + type_name(value)
    return None


def fields(value):
    """Inspect storage directly. Do not run properties, custom iterators or __repr__."""
    cls = type(value)
    mro = type.__dict__["__mro__"].__get__(cls)
    if cls is weakref.ReferenceType:
        yield "weak", value(), True
        return
    if cls is types.FunctionType:
        for key, cell in zip(value.__code__.co_freevars, value.__closure__ or ()):
            try:
                item = cell.cell_contents
            except ValueError:
                continue
            yield key, item, False
        if value.__defaults__:
            yield "defaults", value.__defaults__, False
        return
    if cls is types.MethodType:
        yield "__self__", value.__self__, False
        return
    if cls is type:
        for key, item in islice(namespace(value).items(), 80):
            if type(key) is str and not key.startswith("__") and type(item) is not types.FunctionType:
                yield key[:42], item, False
        return
    for base in (list, tuple, set, frozenset):
        if any(x is base for x in mro):
            for i, item in enumerate(base.__iter__(value)):
                yield f"[{i}]" if base in (list, tuple) else "•", item, False
            if cls is base:
                return
            break
    if any(x is dict for x in mro):
        for i, (key, item) in enumerate(dict.items(value)):
            label = atomic(key)
            if label is None:
                yield f"key {i}", key, False
                label = f"value {i}"
            yield label[:40], item, False
        if cls is dict:
            return
    # Access only native storage descriptors even if someone shadows __dict__.
    seen_dict = False
    for owner in mro[:12]:
        attrs = namespace(owner)
        d = attrs.get("__dict__")
        if not seen_dict and type(d) is types.GetSetDescriptorType:
            seen_dict = True
            obj_dict = d.__get__(value, cls)
            if type(obj_dict) is dict:
                for key, item in dict.items(obj_dict):
                    if type(key) is str:
                        yield "." + key[:42], item, False
        if "__slots__" in attrs:
            for key, descriptor in islice(attrs.items(), 80):
                if type(descriptor) is types.MemberDescriptorType:
                    try:
                        item = descriptor.__get__(value, cls)
                    except AttributeError:
                        continue
                    yield "." + key[:42], item, False


def object_title(value):
    kind = type(value)
    if kind is type:
        return "class " + type_name(value)
    if kind is types.FunctionType:
        return value.__name__[:30] + "()"
    if kind is weakref.ReferenceType:
        return "weakref"
    if any(kind is c for c in (dict, list, tuple, set, frozenset)):
        return f"{type_name(kind)} [{len(value)}]"
    return type_name(kind)


def shallow_size(value):
    # Never invoke a program-defined __sizeof__ while inspecting a paused frame.
    for base in type.__dict__["__mro__"].__get__(type(value)):
        handler = namespace(base).get("__sizeof__")
        if handler is not None:
            if type(handler) is types.MethodDescriptorType:
                return sys.getsizeof(value, 0)
            break
    return None


def cycle_edges(nodes):
    """Keep only strong edges that participate in an observed cycle."""
    links = {n: {r[2] for r in obj["rows"] if r[2] and not r[3]} for n, obj in nodes.items()}

    def reaches(start, goal):
        todo = [start]
        visited = set()
        while todo:
            n = todo.pop()
            if n == goal:
                return True
            if n not in visited:
                visited.add(n)
                todo.extend(links.get(n, ()))
        return False

    return {n: {dest for dest in neighbors if reaches(dest, n)} for n, neighbors in links.items()}


class HeapRecorder:
    def __init__(self, filename):
        self.filename = filename
        self.counter = 0
        self.frame_counter = 0
        self.frame_ids = {}
        self.by_address = {}
        self.watch = {}
        self.last = {}
        self.pending = []
        self.active = False
        self.line = False
        self.collecting = 0
        self._callback = self.collection

    def collection(self, phase, info):
        if phase == "start":
            self.collecting += 1
        elif phase == "stop":
            self.collecting = max(0, self.collecting - 1)
            if self.active and len(self.pending) < MAX_LOG:
                self.pending.append([info["generation"], info["collected"], info["uncollectable"]])

    def start(self):
        gc.callbacks.append(self._callback)
        self.active = True

    def stop(self):
        self.active = False
        if self._callback in gc.callbacks:
            gc.callbacks.remove(self._callback)

    def snapshot(self, frame):
        nodes = {}
        queued = []
        current = {}
        frames = []
        clipped = False
        active_frame_ids = {}
        pending = self.pending
        self.pending = []

        def row(label, value, weak=False):
            nonlocal clipped
            scalar = atomic(value)
            if scalar is not None:
                return [label, scalar, 0, weak]
            address = id(value)
            tag = type_name(type(value))
            if address not in current:
                if len(current) >= LIMIT_OBJECTS:
                    clipped = True
                    return [label, "<" + tag + " …>", 0, weak]
                old = self.by_address.get(address)
                if old and (old[1] != tag or (old[0] in self.watch and self.watch[old[0]]() is not value)):
                    old = None
                if old:
                    token = old[0]
                else:
                    self.counter += 1
                    token = self.counter
                    try:
                        self.watch[token] = weakref.ref(value)
                    except TypeError:
                        pass
                current[address] = (token, tag)
                nodes[token] = dict(
                    id=token,
                    title=object_title(value),
                    rows=[],
                    tracked=gc.is_tracked(value),
                    size=shallow_size(value),
                )
                queued.append((value, token))
            return [label, "", current[address][0], weak]

        cur = frame
        while cur:
            if cur.f_code.co_filename == self.filename:
                if len(frames) >= LIMIT_FRAMES:
                    clipped = True
                    break
                addr = id(cur)
                if addr not in self.frame_ids:
                    self.frame_counter += 1
                fid = self.frame_ids.get(addr, self.frame_counter)
                active_frame_ids[addr] = fid
                values = []
                for key, value in islice(cur.f_locals.items(), 96):
                    if type(key) is not str or key.startswith("__"):
                        continue
                    if type(value) is types.ModuleType:
                        continue
                    if (type(value) is types.FunctionType or type(value) is type) and atomic(
                        value
                    ) is not None:
                        continue
                    if len(values) >= LIMIT_LOCALS:
                        clipped = True
                        break
                    values.append(row(key[:40], value))
                frames.append(dict(id=fid, name=cur.f_code.co_name[:38], line=cur.f_lineno or 0, rows=values))
            cur = cur.f_back
        self.frame_ids = active_frame_ids

        def expand():
            nonlocal clipped
            while queued:
                obj, token = queued.pop(0)
                node = nodes[token]
                try:
                    for name, child, weak in fields(obj):
                        if len(node["rows"]) == LIMIT_FIELDS:
                            node["more"] = True
                            clipped = True
                            break
                        node["rows"].append(row(name, child, weak))
                except (AttributeError, ValueError, TypeError, RuntimeError, ReferenceError):
                    node["more"] = True
                    clipped = True

        expand()
        # Distinguish paths through weak references from strong roots.
        reachable = set()
        todo = [r[2] for f in frames for r in f["rows"] if r[2]]
        while todo:
            token = todo.pop()
            if token in reachable:
                continue
            reachable.add(token)
            todo.extend(r[2] for r in nodes[token]["rows"] if r[2] and not r[3])

        cleared = []
        missing = {}
        for address, (token, tag) in self.by_address.items():
            if token in nodes:
                continue
            if token in self.watch:
                target = self.watch[token]()
                if target is None:
                    cleared.append(token)
                else:
                    row("", target)
            elif self.last[token]["tracked"]:
                missing[address] = tag
        # A freed list's address may already be in use by the tracer. Never
        # identify an unrooted container by address alone. Require an intact
        # previously observed cycle edge at that address.
        if missing:
            links = cycle_edges(self.last)
            addresses = {token: addr for addr, (token, _) in self.by_address.items()}
            missing = {
                addr: (tag, {addresses[n] for n in links[token]})
                for addr, tag in missing.items()
                for token, _ in [self.by_address[addr]]
                if links[token]
            }
        if missing and not self.collecting:
            try:
                for candidate in gc.get_objects():
                    addr = id(candidate)
                    if (
                        addr in missing
                        and type_name(type(candidate)) == missing[addr][0]
                        and any(
                            not weak and id(child) in missing[addr][1]
                            for _, child, weak in islice(fields(candidate), LIMIT_FIELDS)
                        )
                    ):
                        row("", candidate)
                        del missing[addr]
                        if not missing:
                            break
            except (RuntimeError, PermissionError):
                clipped = True
        expand()
        for token, node in nodes.items():
            if token not in reachable:
                node["unrooted"] = True
        self.watch = {k: v for k, v in self.watch.items() if k in nodes}
        self.by_address = current
        self.last = nodes
        state = dict(
            frames=frames,
            objects=sorted(nodes.values(), key=lambda n: n["id"]),
            gc=pending,
            cleared=sorted(cleared),
            limited=clipped,
            newline=self.line,
        )
        self.line = False
        return state


class LiveSteps:
    """Stop before the next selected operation. Only inert snapshots cross the process boundary."""

    def __init__(self, folder):
        self.path = Path(folder)
        self.mode = "line"
        self.sent = 0
        self.out_at = 0

    def checkpoint(self, report, stream, limit=False):
        if self.mode == "finish":
            return
        state = report["states"][-1]
        if (
            self.sent
            and self.mode == "line"
            and not (limit or state["newline"] or state["gc"] or state["cleared"])
        ):
            return
        packet = {k: report[k][self.sent :] for k in ("events", "states")}
        packet["at"] = self.sent
        packet["clipped"] = limit
        packet["output"] = stream.getvalue()[self.out_at :]
        self.out_at = stream.tell()
        self.sent = len(report["events"])
        tmp = self.path / "packet.tmp"
        tmp.write_text(json.dumps(packet), encoding="utf-8")
        tmp.replace(self.path / "packet.json")
        gate = self.path / "resume"
        deadline = time.monotonic() + 600
        while True:
            if gate.is_file():
                self.mode = gate.read_text(encoding="ascii")
                gate.unlink()
                return
            if time.monotonic() > deadline:
                raise TimeoutError("Live session expired.")
            time.sleep(0.012)


DEMO = """import gc

class Node:
    pass

def connect(left):
    right = Node()
    right.name = "B"
    left.peer = right
    right.peer = left
    return right

gc.disable()
root = Node()
root.name = "A"
alias = connect(root)
print(alias.peer is root)
del root
del alias
gc.collect()
print("Done")
gc.enable()
"""


def line_stops(states):
    """Stops are pre-instruction snapshots. Keep GC and weak-reference changes visible."""
    return [
        i
        for i, s in enumerate(states)
        if i == 0 or i == len(states) - 1 or s["newline"] or s["gc"] or s["cleared"]
    ]
