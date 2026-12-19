"""Align executed statements without dropping steps from either interpreter."""

import re


def classify(line):
    s = line.strip()
    if re.match(r"(for|while)\b", s):
        return "loop"
    if re.match(r"(if|else|elif|switch)\b", s):
        return "if"
    if s.startswith("return"):
        return "return"
    if s.startswith(("print(", "System.out.")):
        return "out"
    if s in ("{", "}", "") or s.startswith(("class ", "def ", "public ", "import ")):
        return "setup"
    if re.search(r"(?<![<>=!])=(?!=)", s):
        return "assign"
    return "other"


def features(code, steps):
    src = code.splitlines()
    return [
        (
            name,
            classify(src[n - 1]) if 0 < n <= len(src) else "other",
            {key: v.strip("'\"") for key, _, v in values},
        )
        for n, name, values in steps
    ]


def align(java, py, js, ps):
    """Use the full grid for lessons and a diagonal band for long recordings.

    Orient the band along the longer axis so consecutive rows always overlap,
    even when one interpreter recorded far fewer steps. A gap holds one side.
    """
    banded = len(js) * len(ps) > 16000
    if banded and len(js) < len(ps):
        return [(j, i) for i, j in align(py, java, ps, js)]
    left, right = features(java, js), features(py, ps)
    n, m = len(left), len(right)
    if not n or not m:
        return [(i if n else -1, i if m else -1) for i in range(max(n, m))]
    radius = 20 if banded else m
    moves = [(0, b"")]
    unreachable = -10**9
    row = [-3 * j if j <= radius else unreachable for j in range(m + 1)]
    for i, (fn, op, local) in enumerate(left, 1):
        center = i * m // n
        lo, hi = max(1, center - radius), min(m, center + radius)
        prev, row = row, [unreachable] * (m + 1)
        if center <= radius:
            row[0] = -3 * i
        directions = bytearray(hi - lo + 1)
        moves.append((lo, directions))
        for j in range(lo, hi + 1):
            gn, kind, other = right[j - 1]
            similarity = (3 if fn == gn else -3) + (4 if op == kind else -1)
            if local and other:
                equal = diff = 0
                for name, val in local.items():
                    if name in other:
                        if val == other[name]:
                            equal += 1
                        else:
                            diff += 1
                similarity += min(equal, 3) - min(diff * 2, 6)
            diag = prev[j - 1] + similarity
            up, back = prev[j] - 3, row[j - 1] - 3
            best = max(diag, up, back)
            directions[j - lo] = 0 if diag == best else 1 if up == best else 2
            row[j] = best
    path = []
    while n or m:
        path.append((max(0, n - 1), max(0, m - 1)))
        lo, directions = moves[n]
        how = directions[m - lo] if n and m else 1 if n else 2
        if how != 2:
            n -= 1
        if how != 1:
            m -= 1
    return path[::-1]


def first_difference(a, b):
    # Ignore platform line endings and one conventional trailing newline.
    a = a.replace("\r\n", "\n").removesuffix("\n")
    b = b.replace("\r\n", "\n").removesuffix("\n")
    if a == b:
        return None
    one, two = a.split("\n"), b.split("\n")
    for i in range(max(len(one), len(two))):
        if i >= len(one) or i >= len(two) or one[i] != two[i]:
            return i + 1
