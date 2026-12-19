"""Record real instruction sequences from javap and dis at build time."""

import dis
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from types import CodeType

PAIRS = [
    (
        "add",
        "add",
        "add",
        """class MathLab {
    static int add(int a, int b) {
        return a + b;
    }
}""",
        """def add(a, b):
    return a + b""",
    ),
    (
        "branch",
        "choose",
        "choose",
        """class Branch {
    static int choose(int n) {
        return n > 0 ? n : 0;
    }
}""",
        """def choose(n):
    return n if n > 0 else 0""",
    ),
    (
        "class",
        "<clinit>",
        "Ticket",
        """class Ticket {
    static int count = 1;
}""",
        """class Ticket:
    count = 1""",
    ),
    (
        "new",
        "make",
        "make",
        """class Ticket {
    static Ticket make() {
        return new Ticket();
    }
}""",
        """class Ticket:
    pass

def make():
    return Ticket()""",
    ),
]


def javap():
    tool = shutil.which("javap")
    if tool:
        return tool
    # On Windows javac can be an Oracle PATH shim. Ask the runtime for the actual JDK.
    details = subprocess.check_output(
        ["java", "-XshowSettings:properties", "-version"],
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        timeout=10,
    )
    home = re.search(r"java\.home\s*=\s*(.+)", details)
    return str(Path(home.group(1).strip()) / "bin" / "javap.exe")


def comparisons():
    records = {}
    tool = javap()
    with tempfile.TemporaryDirectory(prefix="j2p-dis-") as td:
        for key, method, name, java, python in PAIRS:
            cls = java.split()[1]
            (Path(td) / (cls + ".java")).write_text(java, encoding="utf-8")
            subprocess.run(
                ["javac", "--release", "17", "-g:none", cls + ".java"], cwd=td, timeout=20, check=True
            )
            raw = subprocess.check_output(
                [tool, "-J-Duser.language=en", "-c", "-p", cls + ".class"], cwd=td, timeout=12, text=True
            )
            header = "static {};" if method == "<clinit>" else " " + method + "("
            segment = raw.split(header, 1)[1].split("\n\n", 1)[0]
            rows = [line.strip() for line in segment.splitlines() if re.match(r"\s*\d+:", line)]
            assert rows, (key, raw)
            code = compile(python, "experiment.py", "exec", dont_inherit=True)
            target = next(c for c in code.co_consts if isinstance(c, CodeType) and c.co_name == name)
            ops = []
            for op in dis.get_instructions(target):
                detail = op.argrepr or (str(op.arg) if op.arg is not None else "")
                ops.append(f"{op.offset:>3}   {op.opname:<21} {detail}".rstrip())
            records[key] = [java, method, "\n".join(rows), python, name, "\n".join(ops)]
    return records
