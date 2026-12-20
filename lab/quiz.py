"""Concept checks. Each pair can be run as a complete program in the test suite."""

from dataclasses import dataclass
from textwrap import indent


@dataclass(frozen=True)
class Question:
    title: tuple
    java: str
    py: str
    choices: tuple
    answer: int
    reason: tuple

    @property
    def source(self):
        return (
            "public class Main {\n    public static void main(String[] args) {\n"
            + indent(self.java, "        ")
            + "\n    }\n}\n"
        )


QUIZ = [
    Question(
        ("Negative division", "负数除法"),
        "int n = -7;\nSystem.out.println(n / 3);",
        "n = -7\nprint(n // 3)",
        (("-3", "-3"), ("-2", "-3"), ("-2", "-2")),
        1,
        (
            "Java integer division truncates toward zero. Python // rounds down toward negative infinity.",
            "Java 的整数除法向零截断。Python 的 // 向负无穷取整。",
        ),
    ),
    Question(
        ("Integer overflow", "整数溢出"),
        "int n = 2147483647;\nSystem.out.println(n + 1);",
        "n = 2147483647\nprint(n + 1)",
        (("2147483648", "2147483648"), ("Error", "2147483648"), ("-2147483648", "2147483648")),
        2,
        (
            "Adding one to Java’s largest int wraps to the smallest int. Python integers grow to hold larger values.",
            "Java 最大的 int 加一会回绕到最小值。Python 整数会自动扩展以容纳更大的值。",
        ),
    ),
    Question(
        ("Remainders", "取余"),
        "System.out.println(-7 % 3);",
        "print(-7 % 3)",
        (("-1", "2"), ("2", "2"), ("-1", "-1")),
        0,
        (
            "Java’s remainder follows the dividend’s sign. Python’s modulo follows the divisor’s sign.",
            "Java 余数的符号与被除数相同，Python 的模与除数同号。",
        ),
    ),
    Question(
        ("Equal strings", "相同文本"),
        'String a = new String("lab");\nString b = new String("lab");\nSystem.out.println(a == b ? 1 : 0);',
        'a = "lab"\nb = "lab"\nprint(1 if a == b else 0)',
        (("1", "1"), ("1", "0"), ("0", "1")),
        2,
        (
            "Java == compares the two String references here. Use a.equals(b) for content. Python == compares string values.",
            "这里 Java 的 == 比较 String 引用。比较内容可用 a.equals(b)。Python 的 == 比较字符串的值。",
        ),
    ),
    Question(
        ("Unicode length", "Unicode 长度"),
        'String s = "A🚀";\nSystem.out.println(s.length());',
        's = "A🚀"\nprint(len(s))',
        (("2", "2"), ("3", "2"), ("3", "3")),
        1,
        (
            "Java String.length() counts UTF-16 code units. The rocket uses two. Python len() counts Unicode code points.",
            "Java String.length() 统计 UTF-16 代码单元，火箭占两个。Python len() 统计 Unicode 码点。",
        ),
    ),
    Question(
        ("Aliasing", "共享引用"),
        "int[] a = {1, 2};\nint[] b = a;\nb[0] = 9;\nSystem.out.println(a[0]);",
        "a = [1, 2]\nb = a.copy()\nb[0] = 9\nprint(a[0])",
        (("9", "1"), ("9", "9"), ("1", "1")),
        0,
        (
            "The Java array has two references to the same object. The Python code creates a separate outer list with copy().",
            "两个 Java 变量引用同一个数组。Python 代码使用 copy() 创建了独立的外层列表。",
        ),
    ),
]

# Preserve existing progress indices. One additional prediction follows each Learn walkthrough.
LESSON_OFFSET = len(QUIZ)
QUIZ.extend(
    [
        Question(
            ("Even values or positions?", "偶数值还是偶数下标？"),
            "int[] a = {5, 2, 6, 1};\nint s = 0;\nfor (int i = 0; i < a.length; i += 2) s += a[i];\nSystem.out.println(s);",
            "a = [5, 2, 6, 1]\nprint(sum(n for n in a if n % 2 == 0))",
            (("8", "8"), ("11", "8"), ("11", "11")),
            1,
            (
                "Java selects indices 0 and 2, adding 5 and 6. Python tests the values, so it adds 2 and 6.",
                "Java 选下标 0 和 2，将 5 与 6 相加。Python 检查值，将 2 与 6 相加。",
            ),
        ),
        Question(
            ("Negative divisor", "负除数"),
            "System.out.println(7 / -3);",
            "print(7 // -3)",
            (("-2", "-2"), ("-3", "-3"), ("-2", "-3")),
            2,
            (
                "The quotient is negative in both cases. Java drops the fraction toward zero. Python chooses the lower integer.",
                "两个商均为负。Java 向零截断，Python 取较小的整数。",
            ),
        ),
        Question(
            ("Spaces inside a string", "文本内部的空格"),
            'String s = " a  b ";\nSystem.out.println(s.strip().length());',
            's = " a  b "\nprint(len(" ".join(s.split())))',
            (("4", "3"), ("3", "3"), ("4", "4")),
            0,
            (
                "strip preserves the two internal spaces. split creates two tokens and join puts one space between them.",
                "strip 保留内部两个空格。split 得到两个单词，join 在中间插入一个空格。",
            ),
        ),
        Question(
            ("Countdown boundary", "倒数边界"),
            "int s = 0;\nfor (int i = 7; i >= 1; i -= 3) s += i;\nSystem.out.println(s);",
            "print(sum(range(7, 1, -3)))",
            (("12", "12"), ("12", "11"), ("11", "12")),
            1,
            (
                "Java includes 1 because of >=. The negative stride in Python still excludes the stop, giving 7 + 4.",
                "Java 使用 >= 所以包含 1。Python 即使步长为负也不含终点，只取 7 和 4。",
            ),
        ),
        Question(
            ("Copying a matrix", "复制矩阵"),
            "int[][] a = {{1}};\nint[][] b = a.clone();\nb[0][0] = 8;\nSystem.out.println(a[0][0]);",
            "a = [[1]]\nb = a.copy()\nb[0][0] = 8\nprint(a[0][0])",
            (("1", "1"), ("8", "1"), ("8", "8")),
            2,
            (
                "Both operations copy only the outer container. The inner row still has two references, so editing it is visible from a.",
                "两种操作都只复制外层容器。内层行仍有两个引用，从 a 也能看到修改。",
            ),
        ),
        Question(
            ("Reading a missing key", "读取不存在的键"),
            'var m = new java.util.HashMap<String, Integer>();\nm.getOrDefault("x", 0);\nSystem.out.println(m.size());',
            'm = {}\nm.setdefault("x", 0)\nprint(len(m))',
            (("0", "1"), ("0", "0"), ("1", "1")),
            0,
            (
                "getOrDefault reads without inserting. Python setdefault stores the fallback on a miss. Use get for a read alone.",
                "getOrDefault 只读，Python 的 setdefault 会在键缺失时插入默认值。只读可用 get。",
            ),
        ),
        Question(
            ("Distinct keys", "不同的键"),
            "var s = new java.util.HashSet<Object>();\ns.add(1);\ns.add(true);\nSystem.out.println(s.size());",
            "print(len({1, True}))",
            (("2", "2"), ("1", "1"), ("2", "1")),
            2,
            (
                "Java’s Integer and Boolean wrappers are unequal. In Python True compares equal to 1 and hashes the same, so one set entry remains.",
                "Java 的 Integer 与 Boolean 不相等。Python 中 True 与 1 相等且哈希相同，因此只占一个集合条目。",
            ),
        ),
        Question(
            ("Reverse slice bounds", "逆向切片的边界"),
            'System.out.println(new StringBuilder("abc").reverse());',
            'print("abc"[:0:-1])',
            (("cba", "cba"), ("cba", "cb"), ("cb", "cb")),
            1,
            (
                "The explicit stop 0 excludes index 0. Omit the stop to include a in the reversed string.",
                "显式终点 0 排除了下标 0。省略终点才会包含 a。",
            ),
        ),
        Question(
            ("Parameter rebinding", "参数重新绑定"),
            "int a = 4;\nint b = a;\nb += 2;\nSystem.out.println(a);",
            "def bump(x):\n    x += 2\n    return x\n\na = 4\nbump(a)\nprint(a)",
            (("4", "4"), ("4", "6"), ("6", "6")),
            0,
            (
                "The Java copy changes independently. The Python assignment rebinds the local name x, and the caller discards the return value.",
                "Java 修改的是副本。Python 重新绑定局部名称 x，调用者又丢弃了返回值。",
            ),
        ),
        Question(
            ("Valid zero", "合法的零"),
            'System.out.println(Integer.parseInt("0"));',
            'print(int("0") or 9)',
            (("0", "0"), ("9", "9"), ("0", "9")),
            2,
            (
                "Both conversions succeed. Python or evaluates the fallback because 0 is falsy. Handle a parsing exception to preserve zero.",
                "两个转换都成功。Python 中 0 为假值，or 会选备用值。通过捕获解析异常可保留零。",
            ),
        ),
        Question(
            ("Shared class state", "共享类属性"),
            "class Box { int value; }\nBox a = new Box(), b = new Box();\na.value++;\nSystem.out.println(b.value);",
            "class Box:\n    items = []\na, b = Box(), Box()\na.items.append(2)\nprint(len(b.items))",
            (("0", "0"), ("0", "1"), ("1", "1")),
            1,
            (
                "Each Java instance owns its field. Both Python lookups reach one list on the class. Allocate the list in __init__ for independent instances.",
                "Java 对象各有字段。两个 Python 实例都访问类上的同一个列表。需要独立列表时在 __init__ 中创建。",
            ),
        ),
        Question(
            ("Return through frames", "逐层返回"),
            "class Sum {\n    int f(int n) {\n        return n == 0 ? 0 : n + f(n - 1);\n    }\n}\nSystem.out.println(new Sum().f(3));",
            "def f(n):\n    if n == 0:\n        return 1\n    return n + f(n - 1)\nprint(f(3))",
            (("6", "6"), ("7", "7"), ("6", "7")),
            2,
            (
                "Both unwind through 1, 2 and 3. The Python base case contributes one extra unit to the total.",
                "两侧都逐层加上 1、2、3。Python 终止分支还额外贡献了 1。",
            ),
        ),
        Question(
            ("Filter before mapping", "先筛选再映射"),
            "int count = 0;\nfor (int n : new int[]{-2, 0, 3}) {\n    if (n * n > 0) count++;\n}\nSystem.out.println(count);",
            "xs = [-2, 0, 3]\nprint(len([n * n for n in xs if n > 0]))",
            (("2", "1"), ("1", "1"), ("2", "2")),
            0,
            (
                "Squaring −2 makes it positive for Java’s test. Python filters the original value, so only 3 survives.",
                "Java 先平方，−2 的平方为正。Python 先检查原值，只有 3 入选。",
            ),
        ),
        Question(
            ("Start counting at one", "从一开始编号"),
            "int[] a = {5, -1};\nfor (int i = 0; i < a.length; i++) {\n    if (a[i] < 0) System.out.println(i);\n}",
            "for i, x in enumerate([5, -1], start=1):\n    if x < 0:\n        print(i)",
            (("2", "2"), ("1", "2"), ("1", "1")),
            1,
            (
                "start=1 changes the first label, while the first element is still 5. The second value gets label 2.",
                "start=1 改变起始编号，首个元素仍是 5。第二项的编号是 2。",
            ),
        ),
        Question(
            ("A consumed zip", "耗尽的 zip"),
            "var a = java.util.List.of(2, 4);\nint sum = 0;\nfor (int x : a) sum += x;\nfor (int x : a) sum += x;\nSystem.out.println(sum);",
            "pairs = zip([2, 4], [1, 1])\na = sum(x*y for x, y in pairs)\nb = sum(x*y for x, y in pairs)\nprint(a + b)",
            (("12", "6"), ("12", "12"), ("6", "6")),
            0,
            (
                "Each Java loop asks the list for another iterator. The first Python sum exhausted the zip object, leaving no pairs for the second.",
                "Java 的每次循环都向列表获取新迭代器。第一次 Python 求和已经耗尽 zip，第二次没有可用配对。",
            ),
        ),
        Question(
            ("Short-circuit work", "短路求值"),
            "int calls = 0;\nfor (int n : new int[]{1, 4, 8}) {\n    calls++;\n    if (n > 2) break;\n}\nSystem.out.println(calls);",
            "seen = []\ndef check(n):\n    seen.append(n)\n    return n > 2\nany([check(n) for n in [1, 4, 8]])\nprint(len(seen))",
            (("2", "2"), ("3", "3"), ("2", "3")),
            2,
            (
                "Java exits on 4. The Python list is already complete when any begins. Removing the square brackets lets any stop after two checks.",
                "Java 遇到 4 就结束。Python 调用 any 时列表已经构建完毕。去掉方括号，any 便可检查两次后停止。",
            ),
        ),
        Question(
            ("Limit before filtering", "先限制再筛选"),
            "int n = java.util.stream.IntStream.of(-1, 2, 3)\n    .limit(2).filter(x -> x > 0).sum();\nSystem.out.println(n);",
            "from itertools import islice\nxs = (x for x in [-1, 2, 3] if x > 0)\nprint(sum(islice(xs, 2)))",
            (("2", "2"), ("2", "5"), ("5", "5")),
            1,
            (
                "Java spends one slot on −1. Python spends both slots on successful matches, so 3 is included.",
                "Java 的一个名额被 −1 占用。Python 把两个名额都留给匹配值，因此 3 也参与求和。",
            ),
        ),
        Question(
            ("Resume an iterator", "恢复迭代器"),
            "var xs = java.util.List.of(2, 3);\nvar it = xs.iterator();\nit.next();\nSystem.out.println(xs.iterator().next());",
            "def values():\n    yield 2\n    yield 3\nit = values()\nnext(it)\nprint(next(it))",
            (("3", "3"), ("2", "2"), ("2", "3")),
            2,
            (
                "Java obtains a fresh iterator for the last read. Python resumes the original generator after its first yield.",
                "Java 最后重新取得一个迭代器。Python 从原生成器的第一次 yield 之后继续。",
            ),
        ),
        Question(
            ("Capture a loop variable", "捕获循环变量"),
            "var jobs = new java.util.ArrayList<java.util.function.IntSupplier>();\nfor (int i = 0; i < 3; i++) {\n    int copy = i;\n    jobs.add(() -> copy);\n}\nSystem.out.println(jobs.get(0).getAsInt());",
            "jobs = [lambda: i for i in range(3)]\nprint(jobs[0]())",
            (("0", "2"), ("0", "0"), ("2", "2")),
            0,
            (
                "Each Java copy belongs to one iteration. The Python closures read the same final binding. A default argument such as lambda i=i: i captures the current value.",
                "每次 Java 循环都有独立的 copy。Python 闭包在调用时读取同一绑定的最终值。使用 lambda i=i: i 可以保存当时的值。",
            ),
        ),
        Question(
            ("When a decorator runs", "装饰器何时执行"),
            "class Service {\n    @Deprecated void work() {}\n}\nSystem.out.println(0);",
            "events = []\ndef register(fn):\n    events.append(fn)\n    return fn\n@register\ndef work(): pass\nprint(len(events))",
            (("0", "0"), ("0", "1"), ("1", "1")),
            1,
            (
                "Attaching @Deprecated alone makes no call to work. Python calls register when work is defined, before anyone invokes work.",
                "仅加 @Deprecated 不会调用 work。Python 在定义 work 时就执行 register，早于任何对 work 的调用。",
            ),
        ),
        Question(
            ("Leaving a block", "退出资源块"),
            'var in = new java.util.Scanner("5");\ntry (in) { in.nextInt(); }\ntry { in.hasNext(); }\ncatch (IllegalStateException e) {\n    System.out.println(1);\n}',
            "from io import StringIO\nwith StringIO('5') as stream:\n    stream.read()\nprint(int(stream.closed))",
            (("0", "0"), ("1", "0"), ("1", "1")),
            2,
            (
                "Both scopes closed the resource. The Java check raises an exception. The Python closed attribute can be read after exit.",
                "两侧离开作用域后均已关闭资源。Java 的检查会抛出异常，Python 退出后仍可读取 closed 属性。",
            ),
        ),
        Question(
            ("A negative index", "负下标"),
            "var xs = java.util.List.of(8, 9);\nint i = -1;\nSystem.out.println(i < 0 ? 5 : xs.get(i));",
            "from typing import Sequence\ndef last(xs: Sequence[int]) -> int:\n    return xs[-1]\nprint(last([8, 9]))",
            (("5", "9"), ("5", "5"), ("9", "9")),
            0,
            (
                "The Java guard returns the fallback. The annotation leaves normal Python indexing intact, so −1 selects the last element.",
                "Java 的保护条件返回备用值。类型注解不改变 Python 的下标规则，−1 仍会选择末项。",
            ),
        ),
        Question(
            ("Key equality", "键的相等性"),
            "record Key(int id) {}\nvar s = new java.util.HashSet<Key>();\ns.add(new Key(1));\ns.add(new Key(1));\nSystem.out.println(s.size());",
            "from dataclasses import dataclass\n@dataclass(eq=False)\nclass Key:\n    id: int\nprint(len({Key(1), Key(1)}))",
            (("2", "2"), ("1", "1"), ("1", "2")),
            2,
            (
                "Java records compare component values. Here eq=False leaves object identity as the Python equality rule, so both instances survive.",
                "Java record 依据字段值比较。这里 eq=False 保留基于对象身份的相等规则，因此两个实例都被保留。",
            ),
        ),
        Question(
            ("Structural matching", "结构匹配"),
            "class Tag { int cost() { return 4; } }\nSystem.out.println(new Tag().cost());",
            "from typing import Protocol\nclass Priced(Protocol):\n    def cost(self) -> int: ...\nclass Tag:\n    def cost(self): return 4\ndef price(t: Priced): return t.cost()\nprint(price(Tag()))",
            (("4", "Error"), ("4", "4"), ("Error", "4")),
            1,
            (
                "The Python object supplies cost. Ordinary calls work without explicit protocol inheritance. An annotation alone does not add runtime validation.",
                "Python 对象提供了 cost，无需显式继承协议就能调用。单独的类型注解不会添加运行时验证。",
            ),
        ),
        Question(
            ("Order of composition", "组合顺序"),
            "java.util.function.IntUnaryOperator twice = n -> n * 2;\nSystem.out.println(twice.andThen(n -> n + 1).applyAsInt(3));",
            "steps = (lambda x: x + 1, lambda x: 2 * x)\nn = 3\nfor fn in steps:\n    n = fn(n)\nprint(n)",
            (("7", "8"), ("8", "8"), ("7", "7")),
            0,
            (
                "Java doubles 3 before adding one. Python adds one before doubling, producing 8.",
                "Java 先把 3 翻倍再加一。Python 先加一再翻倍，得到 8。",
            ),
        ),
        Question(
            ("Lazy dependency", "延迟调用依赖"),
            "int[] calls = {0};\njava.util.function.IntSupplier fee = () -> ++calls[0];\nint total = 50 >= 30 ? 50 : 50 + fee.getAsInt();\nSystem.out.println(calls[0]);",
            "calls = []\ndef fee():\n    calls.append(1)\n    return 4\ndef quote(cost, extra):\n    return cost if cost >= 30 else cost + extra\nquote(50, fee())\nprint(len(calls))",
            (("0", "0"), ("1", "1"), ("0", "1")),
            2,
            (
                "The Java branch skips the supplier. Python evaluates fee() before entering quote. Pass the callable to delay that work.",
                "Java 分支跳过了供应者。Python 进入 quote 之前已求值 fee()。要推迟工作可以传入函数本身。",
            ),
        ),
        Question(
            ("Creating work", "创建异步工作"),
            "var f = java.util.concurrent.CompletableFuture\n    .supplyAsync(() -> 7);\nSystem.out.println(f.join());",
            "import asyncio\nseen = []\nasync def run(): seen.append(7)\njob = run()\nprint(len(seen))\nasyncio.run(job)",
            (("7", "1"), ("7", "0"), ("0", "0")),
            1,
            (
                "join waits for the submitted computation. The Python coroutine body first runs after the print, when asyncio.run drives it.",
                "join 会等待已经提交的计算。Python 在打印之后才由 asyncio.run 驱动协程体。",
            ),
        ),
        Question(
            ("Calls versus values", "调用次数与不同值"),
            "var seen = new java.util.HashSet<Integer>();\nseen.add(3);\nseen.add(3);\nSystem.out.println(seen.size());",
            "from unittest.mock import Mock\nsend = Mock()\nsend(3)\nsend(3)\nprint(send.call_count)",
            (("1", "2"), ("2", "2"), ("1", "1")),
            0,
            (
                "The set collapses equal entries. A mock records both calls, which matters when checking for duplicate side effects.",
                "集合合并相等的值。模拟对象会记录两次调用，适合检查重复的副作用。",
            ),
        ),
    ]
)
