"""Navigation and watches over immutable, already-recorded snapshots."""

from html import escape
from lab.alignment import align
from lab.paint import INK, MUTED, PURPLE


class TracePaths:
    def __init__(self):
        self.java = self.python = None
        self.linked = None

    def sequence(self, mode, code, java, python):
        # Results replace whole lists on every run. Retain one pair only.
        if java is not self.java or python is not self.python:
            self.java, self.python = java, python
            self.linked = None
        if mode == 1 or (mode == 0 and not python):
            return [(i, -1) for i in range(len(java))]
        if mode == 2 or not java:
            return [(-1, j) for j in range(len(python))]
        if self.linked is None:
            self.linked = align(code[0], code[1], java, python)
        return self.linked


def locals_html(steps, index, watched, t):
    """Pin recorded values without evaluating expressions in the worker or UI."""
    _, frame, items = steps[index]
    previous = steps[index - 1] if index else None
    old = {k: v for k, _, v in previous[2]} if previous and previous[1] == frame else {}
    current = {name: (typ, value) for name, typ, value in items}
    rows = []
    for name in [*watched, *(key for key in current if key not in watched)]:
        typ, val = current.get(name, ("", t("Out of scope", "不在当前作用域")))
        color = MUTED if name not in current else PURPLE if old.get(name) != val else INK
        prefix = "★ " if name in watched else ""
        rows.append(
            f"<tr><td width='28%'><b>{prefix}{escape(name)}</b></td>"
            f"<td width='20%' style='color:{MUTED}'>{escape(typ)}</td>"
            f"<td style='color:{color}'>{escape(val)}</td></tr>"
        )
    if not rows:
        return (
            f"<span style='color:{MUTED}'>" + t("No locals in this frame.", "当前帧暂无局部变量") + "</span>"
        )
    return "<table cellspacing='1' cellpadding='1' width='100%'>" + "".join(rows) + "</table>"
