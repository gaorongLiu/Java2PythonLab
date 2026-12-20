"""Paired programs. Each reference implements solve() and prints one sample result."""

import ast
from dataclasses import dataclass
from textwrap import indent
import json

from lab import advanced

CHAPTERS = [
    ("First steps", "基础入门"),
    ("Collections", "集合类型"),
    ("Functions & objects", "函数与对象"),
    ("Python patterns", "Python 惯用法"),
    *advanced.CHAPTERS,
]


@dataclass
class Lesson:
    title: tuple
    summary: tuple
    insight: tuple
    java: str
    python: str
    practice: str
    cases: list
    preserve_inputs: bool = False
    practice_target: str = "solve"


LESSONS = []


def make_lesson(
    title,
    summary,
    insight,
    java,
    python,
    cases,
    *,
    imports="",
    helpers="",
    before="",
    preserve_inputs=False,
    practice_target="solve",
):
    head, body = java.split("\n", 1)
    call = cases[0][0]
    argtypes = head.split("solve(")[1].split(")")[0].split(", ")

    def literal(value, t):
        if isinstance(value, list):
            return "new " + t.split()[0] + "{" + ", ".join(str(x) for x in value) + "}"
        return json.dumps(value, ensure_ascii=False)

    a = ", ".join(literal(v, t) for v, t in zip(call, argtypes, strict=True))
    b = ", ".join(repr(v) for v in call)
    prog = (imports + "\n\n" if imports else "") + "public class Main {\n"
    if helpers:
        prog += indent(helpers.strip(), "    ") + "\n\n"
    prog += indent(java.strip(), "    ") + "\n\n"
    prog += (
        "    public static void main(String[] args) {\n"
        + "        System.out.println(solve("
        + a
        + "));\n    }\n}\n"
    )
    example = (before.strip() + "\n\n" if before else "") + python.strip()
    footer = "\n\nprint(solve(" + b + "))\n"
    # Some exercises ask for a reusable helper and leave the supplied solve adapter intact.
    target = next(
        fn for fn in ast.parse(example).body if isinstance(fn, ast.FunctionDef) and fn.name == practice_target
    )
    lines = example.splitlines()
    first = target.body[0]
    start = min([first.lineno, *(node.lineno for node in getattr(first, "decorator_list", []))])
    lines[start - 1 : target.end_lineno] = ["    # TODO", "    pass"]
    starter = "\n".join(lines)
    return Lesson(
        title,
        summary,
        insight,
        prog,
        example + footer,
        starter + footer,
        cases,
        preserve_inputs,
        practice_target,
    )


def lesson(*args, **kwargs):
    LESSONS.append(make_lesson(*args, **kwargs))


lesson(
    ("Sum the evens", "偶数求和"),
    ("Add only the even numbers in a list.", "计算列表里所有偶数的和。"),
    (
        "A Python for loop takes each value directly. Indentation replaces Java’s braces.",
        "Python 的 for 循环直接取出每个值。代码块用缩进代替 Java 的大括号。",
    ),
    """static int solve(int[] nums) {
    int total = 0;
    for (int n : nums) {
        if (n % 2 == 0) {
            total += n;
        }
    }
    return total;
}""",
    """def solve(nums):
    total = 0
    for n in nums:
        if n % 2 == 0:
            total += n
    return total""",
    [([[3, 8, 4, 7, 6]], 18), ([[]], 0), ([[-6, 1, 4]], -2), ([[1, 5, 7]], 0), ([[0, 2, 2]], 4)],
)

lesson(
    ("Integer division", "整数除法"),
    (
        "Divide two integers and round down, even when the result is negative.",
        "两个整数相除并向下取整，注意负数的情况。",
    ),
    (
        "Java integer / truncates toward zero. Python // rounds down, like Math.floorDiv.",
        "Java 整数除法 / 向零截断。Python 的 // 向下取整，对应 Math.floorDiv。",
    ),
    """static int solve(int a, int b) {
    return Math.floorDiv(a, b);
}""",
    """def solve(a, b):
    return a // b""",
    [([-7, 3], -3), ([7, 3], 2), ([0, 4], 0), ([8, -3], -3), ([-3, -2], 1)],
)

lesson(
    ("String comparison", "字符串比较"),
    (
        "Return 1 for a match after trimming spaces and ignoring case, otherwise 0.",
        "忽略大小写并去除两端空格，相同返回 1，否则返回 0。",
    ),
    (
        "Use == for value equality in Python. The is operator checks object identity.",
        "在 Python 中用 == 比较值，用 is 判断对象身份。",
    ),
    """static int solve(String a, String b) {
    String left = a.strip().toLowerCase();
    String right = b.strip().toLowerCase();
    return left.equals(right) ? 1 : 0;
}""",
    """def solve(a, b):
    left = a.strip().lower()
    right = b.strip().lower()
    return 1 if left == right else 0""",
    [
        (["  Hello", "hello "], 1),
        (["foo", "bar"], 0),
        (["  ", ""], 1),
        (["a b", "ab"], 0),
        (["Java", "JAVA"], 1),
    ],
)

lesson(
    ("Ranges & steps", "区间与步长"),
    (
        "Sum every third integer starting at 1, strictly below the limit.",
        "从 1 开始，每次加 3，求所有小于上限的数的和。",
    ),
    (
        "range(start, stop, step) excludes stop. Wrap it with list() to inspect the values.",
        "range(start, stop, step) 不包含 stop。用 list() 可以查看生成的值。",
    ),
    """static int solve(int limit) {
    int sum = 0;
    for (int i = 1; i < limit; i += 3) {
        sum += i;
    }
    return sum;
}""",
    """def solve(limit):
    total = 0
    for i in range(1, limit, 3):
        total += i
    return total""",
    [([12], 22), ([1], 0), ([4], 1), ([8], 12), ([-1], 0)],
)

lesson(
    ("Lists & copies", "列表与复制"),
    (
        "Append a number to a copy and return the new list followed by the original length.",
        "在列表副本末尾追加一个数，返回新列表的字符串和原列表长度，用空格分隔。",
    ),
    (
        "Assignment shares a list. list.copy() creates a new outer list, like a new ArrayList.",
        "直接赋值会共享列表。list.copy() 会创建新的外层列表，类似构造一个新的 ArrayList。",
    ),
    """static String solve(int[] nums, int extra) {
    var copy = new ArrayList<Integer>();
    for (int n : nums) {
        copy.add(n);
    }
    copy.add(extra);
    return copy + " " + nums.length;
}""",
    """def solve(nums, extra):
    copy = nums.copy()
    copy.append(extra)
    return f"{copy} {len(nums)}" """,
    [
        ([[2, 4], 8], "[2, 4, 8] 2"),
        ([[], 3], "[3] 0"),
        ([[1], 1], "[1, 1] 1"),
        ([[-3, 0], 7], "[-3, 0, 7] 2"),
    ],
    imports="import java.util.ArrayList;",
    preserve_inputs=True,
)

lesson(
    ("Counting with maps", "字典计数"),
    (
        "Count how often the most frequent character occurs. Empty text returns 0.",
        "统计出现最多的字符的次数。空字符串返回 0。",
    ),
    (
        "dict.get(key, 0) supplies a default for missing keys, just like getOrDefault.",
        "dict.get(key, 0) 为缺失的键提供默认值，类似 getOrDefault。",
    ),
    """static int solve(String text) {
    var counts = new HashMap<Character, Integer>();
    int best = 0;
    for (char c : text.toCharArray()) {
        int n = counts.getOrDefault(c, 0) + 1;
        counts.put(c, n);
        best = Math.max(best, n);
    }
    return best;
}""",
    """def solve(text):
    counts = {}
    for c in text:
        counts[c] = counts.get(c, 0) + 1
    return max(counts.values(), default=0)""",
    [(["banana"], 3), ([""], 0), (["ABC"], 1), (["a  a  "], 4), (["大大小"], 2)],
    imports="import java.util.HashMap;",
)

lesson(
    ("Unique values", "集合去重"),
    ("Count distinct integers without changing the input list.", "统计不同整数的个数，不修改输入列表。"),
    (
        "set(nums) keeps one copy of each distinct value. Its iteration order is unspecified.",
        "set(nums) 保留各个不同的值，不保证迭代顺序。",
    ),
    """static int solve(int[] nums) {
    var seen = new HashSet<Integer>();
    for (int x : nums) {
        seen.add(x);
    }
    return seen.size();
}""",
    """def solve(nums):
    seen = set(nums)
    return len(seen)""",
    [([[2, 2, 7, 4, 7]], 3), ([[]], 0), ([[0, -1, 0]], 2), ([[5, 5, 5]], 1)],
    imports="import java.util.HashSet;",
    preserve_inputs=True,
)

lesson(
    ("String slicing", "字符串切片"),
    ("Reverse a string, preserving spaces and punctuation.", "反转字符串，保留空格和标点。"),
    (
        "A slice has a start, stop and step. A step of −1 traverses the string backwards.",
        "切片由起点、终点和步长组成。步长为 −1 时从后向前遍历。",
    ),
    """static String solve(String word) {
    var out = new StringBuilder(word);
    return out.reverse().toString();
}""",
    """def solve(word):
    return word[::-1]""",
    [(["orbit"], "tibro"), ([""], ""), (["a b!"], "!b a"), (["编程"], "程编")],
)

lesson(
    ("Parameters & returns", "参数与返回值"),
    ("Clamp an integer between two inclusive bounds.", "把整数限制在指定闭区间内。"),
    (
        "Python function parameters have no required type declarations. Annotations can document them.",
        "Python 参数不必声明类型。使用类型注解可以说明预期类型。",
    ),
    """static int solve(int x, int lo, int hi) {
    int capped = Math.min(x, hi);
    return Math.max(lo, capped);
}""",
    """def solve(x: int, lo: int, hi: int) -> int:
    capped = min(x, hi)
    return max(lo, capped)""",
    [([42, 1, 10], 10), ([-8, 0, 2], 0), ([6, 4, 9], 6), ([1, 1, 1], 1)],
)

lesson(
    ("Handling exceptions", "异常处理"),
    ("Parse an integer. For invalid input, return the fallback value.", "解析整数，输入无效时返回备用值。"),
    (
        "Catch the narrowest exception you expect. Python int() raises ValueError for malformed text.",
        "只捕获预期的异常。Python 的 int() 遇到格式错误的文本会抛出 ValueError。",
    ),
    """static int solve(String text, int fallback) {
    try {
        return Integer.parseInt(text.strip());
    } catch (NumberFormatException e) {
        return fallback;
    }
}""",
    """def solve(text, fallback):
    try:
        return int(text)
    except ValueError:
        return fallback""",
    [(["oops", 7], 7), (["  -12 ", 0], -12), (["3.5", -1], -1), (["0", 2], 0)],
)

lesson(
    ("Classes & self", "类与 self"),
    (
        "Create a counter at start, add delta and return its updated value.",
        "用 start 初始化计数器，增加 delta，返回更新后的值。",
    ),
    (
        "self is the explicit receiver in Python. __init__ initializes the instance, like a Java constructor.",
        "Python 方法显式接收 self。__init__ 负责初始化实例，作用类似 Java 构造器。",
    ),
    """static int solve(int start, int delta) {
    Counter c = new Counter(start);
    c.value += delta;
    return c.value;
}""",
    """def solve(start, delta):
    c = Counter(start)
    c.value += delta
    return c.value""",
    [([3, 4], 7), ([0, -2], -2), ([-4, 4], 0), ([11, 10], 21)],
    helpers="""static class Counter {
    int value;
    Counter(int start) { value = start; }
}""",
    before="""class Counter:
    def __init__(self, start):
        self.value = start""",
)

lesson(
    ("Recursion", "递归调用"),
    ("Calculate the factorial of a nonnegative integer, including zero.", "计算非负整数的阶乘，包括零。"),
    (
        "Each call has its own locals. The base case stops the recursion before the stack grows further.",
        "每次调用都有独立的局部变量。基准条件可以终止递归，避免调用栈无限增长。",
    ),
    """static int solve(int n) {
    if (n <= 1) {
        return 1;
    }
    int smaller = solve(n - 1);
    return n * smaller;
}""",
    """def solve(n):
    if n <= 1:
        return 1
    smaller = solve(n - 1)
    return n * smaller""",
    [([5], 120), ([0], 1), ([1], 1), ([7], 5040)],
)

lesson(
    ("List comprehensions", "列表推导式"),
    (
        "Return a string showing the squares of positive numbers in order.",
        "按原顺序返回所有正数的平方，以列表字符串表示。",
    ),
    (
        "A comprehension puts the mapped expression first, followed by the loop and optional filter.",
        "推导式先写结果表达式，再写循环和可选的筛选条件。",
    ),
    """static String solve(int[] nums) {
    var squares = new ArrayList<Integer>();
    for (int n : nums) {
        if (n > 0) squares.add(n * n);
    }
    return squares.toString();
}""",
    """def solve(nums):
    squares = [n * n for n in nums if n > 0]
    return str(squares)""",
    [([[-1, 2, 0, 3]], "[4, 9]"), ([[]], "[]"), ([[2, 2]], "[4, 4]"), ([[-3, 0]], "[]")],
    imports="import java.util.ArrayList;",
)

lesson(
    ("Enumerating items", "枚举索引"),
    (
        "Find the first negative number’s index, or return −1 if none exists.",
        "找到第一个负数的下标，没有则返回 −1。",
    ),
    (
        "enumerate pairs each item with its index, so there is no need to increment a counter.",
        "enumerate 同时提供索引和值，无需手动维护计数器。",
    ),
    """static int solve(int[] nums) {
    for (int i = 0; i < nums.length; i++) {
        if (nums[i] < 0) return i;
    }
    return -1;
}""",
    """def solve(nums):
    for i, value in enumerate(nums):
        if value < 0:
            return i
    return -1""",
    [([[9, 3, -1, 0]], 2), ([[]], -1), ([[-5, 3]], 0), ([[5, 0, 2]], -1)],
)

lesson(
    ("Pairing with zip", "使用 zip 配对"),
    (
        "Sum the products of matching pairs. Stop at the shorter list.",
        "把两个列表对应元素相乘后求和，以较短列表为准。",
    ),
    (
        "zip stops at the shortest input by default. Use strict=True to reject unequal lengths.",
        "zip 默认在最短输入耗尽时停止。使用 strict=True 可在长度不同时报错。",
    ),
    """static int solve(int[] a, int[] b) {
    int total = 0;
    int size = Math.min(a.length, b.length);
    for (int i = 0; i < size; i++) {
        total += a[i] * b[i];
    }
    return total;
}""",
    """def solve(a, b):
    total = 0
    for x, y in zip(a, b):
        total += x * y
    return total""",
    [([[2, 4, 6], [3, 5]], 26), ([[], [1]], 0), ([[3], [2, 9]], 6), ([[-2, 4], [3, -1]], -10)],
)

lesson(
    ("Lazy evaluation", "惰性求值"),
    (
        "Return “yes” if any number exceeds the threshold, otherwise “no”.",
        "如有数字超过阈值则返回 yes，否则返回 no。",
    ),
    (
        "any consumes a generator until its first true value. This resembles Java Stream.anyMatch.",
        "any 在生成器产生第一个真值时停止，类似 Java 的 Stream.anyMatch。",
    ),
    """static String solve(int[] nums, int limit) {
    boolean found = Arrays.stream(nums)
        .anyMatch(n -> n > limit);
    return found ? "yes" : "no";
}""",
    """def solve(nums, limit):
    found = any(n > limit for n in nums)
    return "yes" if found else "no" """,
    [([[3, 7, 1], 5], "yes"), ([[], 2], "no"), ([[2, 2], 2], "no"), ([[-1, -2], -3], "yes")],
    imports="import java.util.Arrays;",
)

ADVANCED_START = len(LESSONS)
LESSONS.extend(task.build(make_lesson) for task in advanced.CORE)
