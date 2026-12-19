"""Typed problem inputs shared by the local checker and the trace workspace."""

import math

from lab.checker import invocation


def matches(value, kind):
    if kind == "I":
        return type(value) is int and -(2**31) <= value < 2**31
    if kind == "D":
        return type(value) in (int, float) and math.isfinite(value)
    if kind == "B":
        return type(value) is bool
    if kind == "S":
        return isinstance(value, str) and not any(0xD800 <= ord(c) <= 0xDFFF for c in value)
    if kind == "char":
        return matches(value, "S") and len(value) == 1 and ord(value) <= 0xFFFF
    inner = {"A": "I", "M": "A", "T": "S", "L": "S", "R": "A", "G": "L", "C": "row", "row": "char"}
    return isinstance(value, list) and all(matches(v, inner[kind]) for v in value)


def valid_case(p, case):
    if not isinstance(case, list) or len(case) != 2:
        return False
    args, expected = case
    try:
        return (
            isinstance(args, list)
            and len(args) == len(p["params"])
            and all(matches(v, kind) for v, (_, kind) in zip(args, p["params"]))
            and matches(expected, p["ret"])
        )
    except OverflowError:
        return False


def trace_pair(p, args, language=None, submission=None):
    """Create independent programs for one input without editing either draft."""
    own_java = language == "java"
    call = invocation(p, args, "Solution" if own_java else "Main")
    if p["ret"] == "A":
        call = "java.util.Arrays.toString(" + call + ")"
    if p["ret"] == "M":
        call = "java.util.Arrays.deepToString(" + call + ")"
    if own_java:
        # Keep the submission verbatim so line numbers and class references survive.
        java = submission + "\nclass Main {\n"
    else:
        java = p["java"].replace("class Solution {", "public class Main {", 1).rstrip()[:-1]
    throws = " throws Exception" if own_java else ""
    java += (
        f"    public static void main(String[] args){throws} {{\n"
        "        System.out.println(" + call + ");\n    }\n}\n"
    )
    python = submission if language == "python" else p["python"]
    python += "\nanswer = Solution()." + p["method"] + "(" + ", ".join(map(repr, args)) + ")\n"
    if p["ret"] == "B":
        python += "print(str(answer).lower())\n"
    elif p["ret"] == "L":
        python += "print('[' + ', '.join(answer) + ']')\n"
    elif p["ret"] == "G":
        python += 'print("[" + ", ".join("[" + ", ".join(group) + "]" for group in answer) + "]")\n'
    else:
        python += "print(answer)\n"
    return [java, python, ""]
