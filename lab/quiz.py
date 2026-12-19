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
