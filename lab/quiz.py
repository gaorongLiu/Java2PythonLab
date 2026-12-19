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
    ]
)
