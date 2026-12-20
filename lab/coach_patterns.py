"""Matched Python and Java 17 programs for the Code Coach."""

from dataclasses import dataclass
from textwrap import indent

from lab.lessons import LESSONS, ADVANCED_START
from lab.ports import PORTS


@dataclass(frozen=True)
class Pattern:
    title: tuple
    tip: tuple
    java_body: str
    python: str
    expected: str
    lesson_index: int | None = None

    @property
    def port(self):
        return PORTS[self.title[0]]

    @property
    def direct(self):
        code = self.port.source
        if self.lesson_index is None:
            return code
        args = LESSONS[self.lesson_index].cases[0][0]
        return code.rstrip() + "\n\nprint(solve(" + ", ".join(map(repr, args)) + "))\n"

    @property
    def java(self):
        if self.lesson_index is not None:
            return LESSONS[self.lesson_index].java
        return (
            "import java.util.*;\n\npublic class Main {\n"
            "    public static void main(String[] args) throws Exception {\n"
            + indent(self.java_body, "        ")
            + "\n    }\n}\n"
        )


PATTERNS = [
    Pattern(
        ("Stream filters", "流式筛选"),
        (
            "A comprehension builds a list eagerly. A generator computes items on demand.",
            "列表推导式立即生成列表。生成器按需计算元素。",
        ),
        """var xs = List.of(1, 2, 3, 4);
var even = xs.stream()
    .filter(x -> x % 2 == 0)
    .map(x -> x * 2)
    .toList();
System.out.println(even);""",
        """xs = [1, 2, 3, 4]
even = [x * 2 for x in xs if x % 2 == 0]
print(even)""",
        "[4, 8]",
    ),
    Pattern(
        ("Map lookup", "字典查询"),
        (
            "Use get with a default for a missing key. A stored zero is still a valid result.",
            "用 get 为缺失的键提供默认值。已存的零仍是有效结果。",
        ),
        'var map = Map.of("id", 0);\nSystem.out.println(map.getOrDefault("id", -1));',
        'mapping = {"id": 0}\nprint(mapping.get("id", -1))',
        "0",
    ),
    Pattern(
        ("Frequency maps", "频次统计"),
        (
            "Counter increments a count for each hashable value. Missing keys read as zero.",
            "Counter 为每个可哈希值计数，读取缺失的键会得到零。",
        ),
        """var count = new HashMap<String, Integer>();
for (String s : List.of("a", "b", "a"))
    count.merge(s, 1, Integer::sum);
System.out.println(count.get("a"));""",
        'from collections import Counter\ncounts = Counter(["a", "b", "a"])\nprint(counts["a"])',
        "2",
    ),
    Pattern(
        ("Grouping", "分组"),
        (
            "defaultdict calls its factory on a missing subscript. Reading with get does not create a group.",
            "下标访问缺失的键时，defaultdict 会调用工厂。get 不会新建分组。",
        ),
        """var groups = new HashMap<Integer, List<Integer>>();
for (int n : List.of(2, 3, 4))
    groups.computeIfAbsent(n % 2,
        k -> new ArrayList<>()).add(n);
System.out.println(groups.get(0));""",
        "from collections import defaultdict\ngroups = defaultdict(list)\nfor n in [2, 3, 4]:\n    groups[n % 2].append(n)\nprint(groups[0])",
        "[2, 4]",
    ),
    Pattern(
        ("Optional values", "可选值"),
        (
            "Use a union annotation to allow None. Check identity to preserve empty strings and zeros.",
            "用联合类型标注允许 None。用身份判断保留空字符串和零。",
        ),
        'Optional<String> tag = Optional.empty();\nSystem.out.println(tag.orElse("guest"));',
        'tag: str | None = None\nprint("guest" if tag is None else tag)',
        "guest",
    ),
    Pattern(
        ("Interfaces", "接口与协议"),
        (
            "Protocol describes the methods a type checker expects. Implementations need no explicit inheritance.",
            "Protocol 描述类型检查器所需的方法，实现类无需显式继承。",
        ),
        'interface Named { String name(); }\nNamed item = () -> "lab";\nSystem.out.println(item.name());',
        """from typing import Protocol

class Named(Protocol):
    def name(self) -> str: ...

class Item:
    def name(self):
        return "lab"

def show(item: Named):
    print(item.name())

show(Item())""",
        "lab",
    ),
    Pattern(
        ("Data records", "数据类"),
        (
            "A frozen dataclass generates construction and equality methods. Nested objects can still mutate.",
            "冻结的数据类自动生成构造和相等比较方法，内部对象仍可能改变。",
        ),
        "record Point(int x, int y) {}\nvar p = new Point(2, 3);\nSystem.out.println(p.x() + p.y());",
        "from dataclasses import dataclass\n\n@dataclass(frozen=True)\nclass Point:\n    x: int\n    y: int\n\np = Point(2, 3)\nprint(p.x + p.y)",
        "5",
    ),
    Pattern(
        ("Resource lifetime", "资源管理"),
        (
            "The with block exits even if the body raises an exception. Here the buffer closes at exit.",
            "即使发生异常也会退出 with 块。此处退出时缓冲区会关闭。",
        ),
        'try (var in = new Scanner("42")) {\n    System.out.println(in.nextInt());\n}',
        'from io import StringIO\nwith StringIO("42") as stream:\n    print(int(stream.read()))',
        "42",
    ),
    Pattern(
        ("Lazy iteration", "惰性迭代"),
        (
            "yield suspends a generator with its locals intact. next resumes it for one more value.",
            "yield 暂停生成器并保留局部变量。next 恢复它并获取下一个值。",
        ),
        "var it = List.of(2, 4, 6).iterator();\nit.next();\nSystem.out.println(it.next());",
        "def evens():\n    for n in range(1, 4):\n        yield 2 * n\n\nit = evens()\nnext(it)\nprint(next(it))",
        "4",
    ),
    Pattern(
        ("Lambda functions", "匿名函数"),
        (
            "Pass a callable directly. A lambda is limited to one expression in Python.",
            "直接传入可调用对象。Python 的 lambda 只允许一个表达式。",
        ),
        "java.util.function.IntUnaryOperator sq = x -> x*x;\nSystem.out.println(sq.applyAsInt(5));",
        "def apply(fn, n):\n    return fn(n)\n\nprint(apply(lambda x: x*x, 5))",
        "25",
    ),
    Pattern(
        ("Async tasks", "异步任务"),
        (
            "asyncio tasks cooperate on an event loop. CPU work needs a different strategy for parallelism.",
            "asyncio 任务在事件循环中协作。并行执行计算密集型任务需要其他方式。",
        ),
        "var task = java.util.concurrent.CompletableFuture\n    .supplyAsync(() -> 42);\nSystem.out.println(task.join());",
        "import asyncio\n\nasync def main():\n    task = asyncio.create_task(\n        asyncio.sleep(0, result=42))\n    print(await task)\n\nasyncio.run(main())",
        "42",
    ),
    Pattern(
        ("Metadata", "元数据"),
        (
            "A decorator runs when the definition is evaluated. Here it attaches metadata to a function.",
            "装饰器在定义时执行。这里为函数添加元数据。",
        ),
        """class Service {
    @Deprecated public void old() {}
}
var m = Service.class.getMethod("old");
if (m.isAnnotationPresent(Deprecated.class))
    System.out.println("legacy");""",
        """def legacy(fn):
    fn.tag = "legacy"
    return fn

@legacy
def old():
    pass

print(old.tag)""",
        "legacy",
    ),
    Pattern(
        ("Index and value", "下标与值"),
        (
            "enumerate yields each index alongside its value. Its optional start changes the numbering.",
            "enumerate 同时给出序号和值，可用 start 指定起始序号。",
        ),
        'var xs = List.of("a","b");\nfor (int i=0; i<xs.size(); i++)\n    System.out.println(i + " " + xs.get(i));',
        'for i, x in enumerate(["a", "b"]):\n    print(i, x)',
        "0 a\n1 b",
    ),
    Pattern(
        ("Parallel lists", "并行遍历"),
        (
            "zip stops at the shortest input by default. strict=True detects unequal lengths.",
            "zip 默认在最短序列结束时停止。strict=True 可发现长度差异。",
        ),
        "int[] a = {1, 3}, b = {2, 4};\nfor (int i=0; i<a.length; i++)\n    System.out.println(a[i]+b[i]);",
        "for x, y in zip([1, 3], [2, 4], strict=True):\n    print(x + y)",
        "3\n7",
    ),
    Pattern(
        ("Sort by key", "按键排序"),
        (
            "sorted creates a new list and evaluates the key once per element. Ties keep input order.",
            "sorted 返回新列表，对每个元素计算一次键，相同键保持原顺序。",
        ),
        'var xs = new ArrayList<>(List.of("long","a"));\nxs.sort(Comparator.comparingInt(String::length));\nSystem.out.println(xs.get(0));',
        'words = ["long", "a"]\nprint(sorted(words, key=len)[0])',
        "a",
    ),
    Pattern(
        ("Queue operations", "队列操作"),
        (
            "deque supports efficient insertion and removal at either end. Removing a list's first item shifts others.",
            "deque 高效支持两端增删。删除列表首项需要移动其他元素。",
        ),
        "var q = new ArrayDeque<Integer>();\nq.addLast(7);\nSystem.out.println(q.removeFirst());",
        "from collections import deque\nq = deque()\nq.append(7)\nprint(q.popleft())",
        "7",
    ),
    Pattern(
        ("Set intersection", "集合交集"),
        (
            "The & operator builds an intersection of sets. The original sets stay unchanged.",
            "运算符 & 生成交集，两个原集合保持不变。",
        ),
        "var a = new HashSet<>(Set.of(1,2,3));\na.retainAll(Set.of(2,3,4));\nSystem.out.println(a.size());",
        "a = {1, 2, 3}\nb = {2, 3, 4}\nprint(len(a & b))",
        "2",
    ),
    Pattern(
        ("Unpacking", "解包"),
        (
            "Unpacking checks the number of values. A starred target collects the rest into a list.",
            "解包会检查元素个数。星号目标将其余元素收集成列表。",
        ),
        "int[] xs = {3, 8, 5};\nSystem.out.println(xs[0] + xs[2]);",
        "first, *middle, last = [3, 8, 5]\nprint(first + last)",
        "8",
    ),
    Pattern(
        ("String building", "字符串拼接"),
        (
            "Join a sequence of strings in one call. Convert non-string elements explicitly.",
            "用 join 一次拼接多个字符串。非字符串元素要显式转换。",
        ),
        'System.out.println(String.join("/", "a", "b"));',
        'print("/".join(["a", "b"]))',
        "a/b",
    ),
    Pattern(
        ("Exception chains", "异常链"),
        (
            "raise ... from preserves the original cause when translating an exception.",
            "转换异常时用 raise ... from 保留原始原因。",
        ),
        """try {
    Integer.parseInt("bad");
} catch (NumberFormatException ex) {
    var err = new IllegalArgumentException("input", ex);
    System.out.println(err.getMessage());
}""",
        """try:
    try:
        int("bad")
    except ValueError as exc:
        raise ValueError("input") from exc
except ValueError as err:
    print(err)""",
        "input",
    ),
]

# Keep the original pattern indices stable for saved drafts.
PATTERN_START = len(PATTERNS)
for index, lesson in enumerate(LESSONS[ADVANCED_START:], ADVANCED_START):
    PATTERNS.append(Pattern(lesson.title, lesson.insight, "", lesson.python, str(lesson.cases[0][1]), index))
