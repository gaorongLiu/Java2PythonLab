"""Advanced lesson pairs. Each task keeps the contract, both references and case feedback together."""

from dataclasses import dataclass


CHAPTERS = [
    ("Functions & streams", "函数与数据流"),
    ("Python data models", "Python 数据模型"),
    ("Design & testing", "设计与测试"),
]


@dataclass(frozen=True)
class Task:
    title: tuple
    summary: tuple
    insight: tuple
    java: str
    python: str
    tests: list
    before: str = ""
    helpers: str = ""
    practice_target: str = "solve"

    @property
    def tips(self):
        return [(en, zh) for _, _, en, zh in self.tests]

    def build(self, factory):
        return factory(
            self.title,
            self.summary,
            self.insight,
            self.java,
            self.python,
            [(args, expected) for args, expected, _, _ in self.tests],
            imports="import java.util.*;",
            helpers=self.helpers,
            before=self.before,
            practice_target=self.practice_target,
        )


CORE = []
STRETCH = []


def topic(core, stretch):
    CORE.append(core)
    STRETCH.append(stretch)


topic(
    Task(
        ("Stream pipelines", "流式流水线"),
        (
            "Sum the squares of the first k positive readings. k is nonnegative.",
            "取前 k 个正数读数，求平方和。k 非负。",
        ),
        (
            "A Java terminal operation pulls from the stream. In Python sum pulls through islice. Put the filter before the limit so rejected readings cost no slots.",
            "Java 终止操作驱动流。Python 的 sum 通过 islice 取值。先筛选再限制数量，被拒绝的读数就不会占用名额。",
        ),
        """static int solve(int[] readings, int k) {
    return Arrays.stream(readings)
        .filter(n -> n > 0)
        .limit(k)
        .map(n -> n * n)
        .sum();
}""",
        """def solve(readings, k):
    positive = (n for n in readings if n > 0)
    first = islice(positive, k)
    total = sum(n * n for n in first)
    return total""",
        [
            (
                [[-3, 2, 0, 4, 9], 2],
                20,
                "Only 2 and 4 reach the squaring step. Stop before 9.",
                "只有 2 和 4 进入平方运算，在 9 之前停止。",
            ),
            ([[7, 8], 0], 0, "A zero limit pulls no readings.", "上限为零时不取任何读数。"),
            ([[-1, 0], 5], 0, "Zero fails the strict positivity check.", "零不满足严格大于零的条件。"),
            (
                [[2, 2, -2], 8],
                8,
                "The source may end before k matches. Keep both twos.",
                "匹配项可能少于 k，两个 2 都要保留。",
            ),
            ([[], 1], 0, "An empty sum starts at zero.", "空序列求和的初值是零。"),
        ],
        before="from itertools import islice",
    ),
    Task(
        ("Sum uphill changes", "累计上升量"),
        (
            "Add only positive changes between consecutive readings. Keep the original order.",
            "仅累加相邻读数之间的正向变化量，保持原顺序。",
        ),
        (
            "pairwise remembers one previous item. Filtering the readings first would join points that were never neighbors.",
            "pairwise 只需记住前一项。若先过滤读数，会把原本不相邻的点连在一起。",
        ),
        """static int solve(int[] readings) {
    int gain = 0;
    for (int i = 1; i < readings.length; i++)
        gain += Math.max(0, readings[i] - readings[i - 1]);
    return gain;
}""",
        """def solve(readings):
    return sum(b - a for a, b in pairwise(readings) if b > a)""",
        [
            (
                [[3, 7, 1, 5]],
                8,
                "Count both climbs of 4 even though the net change is 2.",
                "净变化仅为 2，但两次上升各贡献 4。",
            ),
            ([[]], 0, "There is no adjacent pair.", "空列表没有相邻对。"),
            ([[4]], 0, "A single reading has no predecessor.", "单个读数没有前一项。"),
            ([[3, 3, 1]], 0, "Flat and downhill steps contribute zero.", "持平和下降都不贡献上升量。"),
            ([[-4, -1, -6, 0]], 9, "A rise can start and end below zero.", "起点和终点均为负数也可能上升。"),
        ],
        before="from itertools import pairwise",
    ),
)

topic(
    Task(
        ("Iterators & yield", "迭代器与 yield"),
        (
            "Compress adjacent repeated integers. Return the list as text and keep later runs of the same value.",
            "压缩相邻的重复整数，以列表字符串返回。相同值出现在后续不同段时要保留。",
        ),
        (
            "A generator pauses at yield. Its previous value survives until the consumer requests the next item. A set would lose later runs.",
            "生成器在 yield 处暂停。上一次的值会保留到使用方请求下一项。集合会丢失后续的重复段。",
        ),
        """static String solve(int[] nums) {
    var out = new ArrayList<Integer>();
    for (int n : nums) {
        if (out.isEmpty() || out.get(out.size() - 1) != n)
            out.add(n);
    }
    return out.toString();
}""",
        """def solve(nums):
    def changes():
        previous = None
        for n in nums:
            if n != previous:
                yield n
                previous = n

    return str(list(changes()))""",
        [
            (
                [[4, 4, 2, 4]],
                "[4, 2, 4]",
                "The final 4 starts a fresh run after 2.",
                "最后的 4 位于 2 之后，开启新的一段。",
            ),
            ([[]], "[]", "An empty generator yields nothing.", "空生成器不产生元素。"),
            (
                [[0, 0]],
                "[0]",
                "Use a sentinel outside the integer domain so the first zero survives.",
                "初始标记应位于整数范围之外，保留第一个零。",
            ),
            ([[-1, -1, -1]], "[-1]", "Each run emits exactly once.", "每段只输出一次。"),
            (
                [[2, 1, 2]],
                "[2, 1, 2]",
                "All three positions begin separate runs.",
                "三个位置各自开始新的一段。",
            ),
        ],
    ),
    Task(
        ("Longest equal run", "最长相等段"),
        (
            "Find the longest block of consecutive equal values. Empty input returns zero.",
            "求连续相等元素的最长段长度，空输入返回零。",
        ),
        (
            "itertools.groupby shares the underlying iterator with each group. Count the current group before advancing to the next one.",
            "itertools.groupby 与各分组共享底层迭代器。进入下一组之前就要统计完当前组。",
        ),
        """static int solve(int[] nums) {
    int best = 0, length = 0;
    for (int i = 0; i < nums.length; i++) {
        length = i > 0 && nums[i] == nums[i - 1] ? length + 1 : 1;
        best = Math.max(best, length);
    }
    return best;
}""",
        """def solve(nums):
    lengths = (sum(1 for _ in group) for _, group in groupby(nums))
    return max(lengths, default=0)""",
        [
            (
                [[2, 2, 1, 2, 2, 2]],
                3,
                "The two blocks of 2 cannot be combined.",
                "两个由 2 构成的段不能合并。",
            ),
            (
                [[]],
                0,
                "Supply a default when max has no lengths to compare.",
                "max 没有可比较的长度时需要默认值。",
            ),
            ([[0]], 1, "One item forms one run.", "一个元素独自成段。"),
            ([[-1, -1, 3]], 2, "Keep the length of the earlier longer group.", "保留前面较长分组的长度。"),
            (
                [[1, 2, 1, 2]],
                1,
                "Sorting would incorrectly turn separated values into neighbors.",
                "排序会把原本分隔的值变成邻居。",
            ),
        ],
        before="from itertools import groupby",
    ),
)

topic(
    Task(
        ("Closure state", "闭包状态"),
        (
            "Build a running balance starting at start. Return the balance after each change as a list string.",
            "从 start 建立余额，返回每次变动后的余额列表字符串。",
        ),
        (
            "A Java object keeps a field. An inner Python function can keep an enclosing binding. nonlocal lets the inner function reassign that binding.",
            "Java 对象通过字段保存状态。Python 内部函数可保留外层绑定，nonlocal 允许它重新绑定外层变量。",
        ),
        """static String solve(int start, int[] changes) {
    class Account {
        int balance = start;
        int add(int n) { return balance += n; }
    }
    var account = new Account();
    var out = new ArrayList<Integer>();
    for (int n : changes) out.add(account.add(n));
    return out.toString();
}""",
        """def solve(start, changes):
    balance = start

    def add(delta):
        nonlocal balance
        balance += delta
        return balance

    return str([add(n) for n in changes])""",
        [
            (
                [10, [3, -5, 1]],
                "[13, 8, 9]",
                "The second call starts at 13, the first call’s result.",
                "第二次调用从第一次返回的 13 开始。",
            ),
            ([5, []], "[]", "Only completed changes produce entries.", "只记录完成变动后的余额。"),
            ([0, [0]], "[0]", "Zero is still a recorded change.", "零变动也要记录。"),
            ([-1, [-2, 4]], "[-3, 1]", "Negative balances can cross zero.", "负余额可以变为正数。"),
            (
                [2, [1, 1, 1]],
                "[3, 4, 5]",
                "Reuse the same binding across all three calls.",
                "三次调用共享同一个绑定。",
            ),
        ],
    ),
    Task(
        ("Independent counters", "独立计数器"),
        (
            "Start two counters at zero. Apply deltas alternately to A and B. Return their totals as 'A,B'.",
            "两个计数器均从零开始。把增量交替分给 A 和 B，返回格式为 'A,B' 的总数。",
        ),
        (
            "Call a factory twice. Each invocation creates a different cell for total. Copying the same function into two variables would share the cell.",
            "调用工厂两次，让每次调用都为 total 创建独立的存储单元。把同一个函数赋给两个变量则会共享状态。",
        ),
        """static String solve(int[] deltas) {
    int[] totals = {0, 0};
    for (int i = 0; i < deltas.length; i++)
        totals[i % 2] += deltas[i];
    return totals[0] + "," + totals[1];
}""",
        """def solve(deltas):
    def make():
        total = 0
        def add(n):
            nonlocal total
            total += n
            return total
        return add

    a, b = make(), make()
    for i, delta in enumerate(deltas):
        (b if i % 2 else a)(delta)
    return f"{a(0)},{b(0)}" """,
        [
            (
                [[1, 9, 2, 8]],
                "3,17",
                "A sees positions 0 and 2. B sees 1 and 3.",
                "A 处理位置 0 和 2，B 处理位置 1 和 3。",
            ),
            ([[]], "0,0", "Both counters must exist before any updates.", "没有更新时也应存在两个计数器。"),
            ([[7]], "7,0", "The first update goes to A only.", "第一次只更新 A。"),
            ([[1, -2, -1]], "0,-2", "A can cancel itself without touching B.", "A 的变动抵消时不应影响 B。"),
            ([[3, 3, 3]], "6,3", "The odd final update belongs to A.", "奇数次更新的最后一次属于 A。"),
        ],
    ),
)

topic(
    Task(
        ("Decorators", "装饰器"),
        (
            "Normalize a label by trimming and lowercasing it, then enclose it in brackets. Use ASCII labels.",
            "对 ASCII 标签去除首尾空白并转为小写，再用方括号包裹。",
        ),
        (
            "A Java annotation can mark a method for a processor. A Python decorator is called at definition time and can replace the function itself.",
            "Java 注解可供处理器识别方法。Python 装饰器在定义时被调用，可以替换函数本身。",
        ),
        """static String solve(String text) {
    String clean = text.strip().toLowerCase(Locale.ROOT);
    return label(clean);
}""",
        """def solve(text):
    @normalize
    def label(value):
        return f"[{value}]"

    return label(text)""",
        [
            (["  Lab "], "[lab]", "Normalize the argument before formatting it.", "先处理参数，再格式化。"),
            ([""], "[]", "The formatter still runs for empty input.", "空输入也要执行格式化。"),
            ([" A  B "], "[a  b]", "Keep both internal spaces.", "保留中间两个空格。"),
            (["abc"], "[abc]", "Already normalized text still needs brackets.", "已规范化的文本仍需方括号。"),
            (
                ["\tAPI2\n"],
                "[api2]",
                "Strip tabs and line breaks as well as spaces.",
                "制表符和换行符也属于首尾空白。",
            ),
        ],
        before="""from functools import wraps

def normalize(fn):
    @wraps(fn)
    def wrapped(text):
        clean = text.strip().lower()
        return fn(clean)
    return wrapped""",
        helpers="""@interface Normalize {}
@Normalize
static String label(String value) {
    return "[" + value + "]";
}""",
    ),
    Task(
        ("Cache misses", "缓存未命中"),
        (
            "Square each integer through a fresh cache. Return 'sum,misses' including repeated results in the sum.",
            "用新缓存计算每个整数的平方，返回 '总和,未命中次数'。重复结果仍要计入总和。",
        ),
        (
            "Decorate the inner function with functools.cache. Repeated calls reuse its result. Defining it inside solve gives each test a fresh cache.",
            "使用 functools.cache 装饰内部函数。重复调用会复用结果。在 solve 内部定义可让每个测试获得新缓存。",
        ),
        """static String solve(int[] nums) {
    var cache = new HashMap<Integer, Integer>();
    int sum = 0;
    for (int x : nums) sum += cache.computeIfAbsent(x, n -> n * n);
    return sum + "," + cache.size();
}""",
        """def solve(nums):
    @cache
    def square(n):
        return n * n
    total = sum(square(n) for n in nums)
    return f"{total},{square.cache_info().misses}" """,
        [
            (
                [[2, 3, 2]],
                "17,2",
                "The second 2 reuses 4, but adds it again.",
                "第二个 2 复用 4，仍要再累加一次。",
            ),
            ([[]], "0,0", "No calls means no cache misses.", "没有调用就没有未命中。"),
            ([[0, 0]], "0,1", "A cached zero is still a hit.", "缓存的值为零仍然是命中。"),
            (
                [[-2, 2]],
                "8,2",
                "Cache keys are arguments, so the signs matter.",
                "缓存键是参数，因此正负号有影响。",
            ),
            (
                [[3, 3, 3]],
                "27,1",
                "Start the cache over for each call to solve.",
                "每次调用 solve 都要重新创建缓存。",
            ),
        ],
        before="from functools import cache",
    ),
)

topic(
    Task(
        ("Context managers", "上下文管理器"),
        (
            "Read one signed integer or use the fallback. Report 'value,closed' after the buffer closes.",
            "读取一个带符号整数或使用备用值。缓冲区关闭后以 '数值,closed' 返回。",
        ),
        (
            "with calls the context manager’s exit method on success and on an exception. Handle the conversion failure outside the block so both paths finish cleanup.",
            "正常退出或抛出异常时，with 都会调用上下文管理器的退出方法。在块外处理转换错误，两条路径都会先完成清理。",
        ),
        """static String solve(String text, int fallback) {
    var input = new Scanner(text);
    int value;
    try (input) {
        value = input.hasNextLine()
            ? Integer.parseInt(input.nextLine().strip()) : fallback;
    } catch (NumberFormatException ex) {
        value = fallback;
    }
    return value + ",closed";
}""",
        """def solve(text, fallback):
    stream = StringIO(text)
    try:
        with stream:
            value = int(stream.readline())
    except ValueError:
        value = fallback
    state = "closed" if stream.closed else "open"
    return f"{value},{state}" """,
        [
            (
                ["bad", 7],
                "7,closed",
                "Failing int still exits the with block.",
                "int 转换失败也会退出 with 块。",
            ),
            (
                ["0", 4],
                "0,closed",
                "A successfully parsed zero beats the fallback.",
                "解析成功的零优先于备用值。",
            ),
            ([" -12 ", 8], "-12,closed", "Surrounding spaces are allowed.", "数字两侧可以有空格。"),
            (["", -1], "-1,closed", "Reading an empty buffer yields empty text.", "空缓冲区读出空文本。"),
            (["6\n99", 0], "6,closed", "Read only the first line.", "只读取第一行。"),
        ],
        before="from io import StringIO",
    ),
    Task(
        ("Restore a setting", "恢复临时设置"),
        (
            "Temporarily add delta to a setting. Return 'inside,after', restoring start even when fail is 1.",
            "临时给设置加上 delta。返回 '块内值,块后值'。fail 为 1 时也要恢复 start。",
        ),
        (
            "A contextmanager generator yields control to the body. Put restoration in finally so an exception thrown back at yield cannot skip it.",
            "contextmanager 生成器在 yield 处把控制交给块内代码。在 finally 中恢复设置，确保异常也不会跳过清理。",
        ),
        """static String solve(int start, int delta, int fail) {
    int value = start, inside = start;
    try {
        value += delta;
        inside = value;
        if (fail == 1) throw new IllegalStateException();
    } catch (IllegalStateException ex) {
        // This exercise records the value at failure.
    } finally {
        value = start;
    }
    return inside + "," + value;
}""",
        """def solve(start, delta, fail):
    value = start
    @contextmanager
    def temporary():
        nonlocal value
        value += delta
        try:
            yield
        finally:
            value = start
    try:
        with temporary():
            inside = value
            if fail:
                raise RuntimeError()
    except RuntimeError:
        pass
    return f"{inside},{value}" """,
        [
            ([4, 3, 1], "7,4", "An exception must still restore 4.", "发生异常也要恢复为 4。"),
            (
                [4, 3, 0],
                "7,4",
                "Normal exit has the same cleanup obligation.",
                "正常退出也要完成相同的清理。",
            ),
            (
                [0, -2, 0],
                "-2,0",
                "Remember zero as a legitimate previous setting.",
                "零也是需要保存的原设置。",
            ),
            ([-1, 1, 1], "0,-1", "The temporary value can be zero.", "临时值可以为零。"),
            (
                [9, 0, 1],
                "9,9",
                "An unchanged setting still goes through cleanup.",
                "即使值没变也要经过清理流程。",
            ),
        ],
        before="from contextlib import contextmanager",
    ),
)

topic(
    Task(
        ("Generic functions", "泛型函数"),
        (
            "Pick a character at a zero-based index. Use the fallback for negative or missing indices. Use ASCII text.",
            "按从零开始的下标取 ASCII 字符。下标为负或越界时使用备用值。",
        ),
        (
            "Sequence[T] describes indexed access. Using T again for the default and the result expresses a relationship. Runtime bounds still need an explicit check.",
            "Sequence[T] 表示支持下标访问。默认值和返回值也使用 T 来表达类型关系。运行时仍要显式检查边界。",
        ),
        """static String solve(String text, int i, String fallback) {
    var chars = text.chars()
        .mapToObj(c -> String.valueOf((char) c)).toList();
    return pick(chars, i, fallback);
}""",
        """def solve(text, i, fallback):
    return pick(text, i, fallback)""",
        [
            (["lab", 1, "?"], "a", "Index 1 selects the second character.", "下标 1 选择第二个字符。"),
            (
                ["lab", -1, "?"],
                "?",
                "Python normally accepts −1. The contract explicitly rejects it.",
                "Python 通常接受 −1，此处约定需要拒绝。",
            ),
            (
                ["", 0, "none"],
                "none",
                "The fallback may contain multiple characters.",
                "备用值可以包含多个字符。",
            ),
            (["0", 0, "x"], "0", "The first index is valid.", "首个下标有效。"),
            (
                ["ab", 2, ""],
                "",
                "An index equal to the length is outside the sequence.",
                "下标等于序列长度时已越界。",
            ),
        ],
        practice_target="pick",
        before="""from typing import Sequence, TypeVar
T = TypeVar("T")

def pick(items: Sequence[T], index: int, default: T) -> T:
    if 0 <= index < len(items):
        return items[index]
    return default""",
        helpers="""static <T> T pick(List<T> items, int i, T fallback) {
    return i >= 0 && i < items.size() ? items.get(i) : fallback;
}""",
    ),
    Task(
        ("Typed fallback", "带类型的备用值"),
        (
            "Use the generic pick helper to sum integer lookups. Each invalid index contributes fallback once.",
            "复用泛型 pick 对整数列表进行多次查找并求和。每个无效下标都加一次备用值。",
        ),
        (
            "The same T now represents integers. Separate the lookup policy from the reduction, preserving duplicate indices and zero values.",
            "这次 T 表示整数。分离查找规则与求和逻辑，保留重复下标和零值。",
        ),
        """static int solve(int[] values, int[] indices, int fallback) {
    var items = Arrays.stream(values).boxed().toList();
    int total = 0;
    for (int i : indices) total += pick(items, i, fallback);
    return total;
}""",
        """def solve(values, indices, fallback):
    return sum(pick(values, i, fallback) for i in indices)""",
        [
            (
                [[5, 0, 7], [1, 2, -1], 9],
                16,
                "Zero is present. Only −1 contributes the fallback.",
                "零为有效值，只有 −1 使用备用值。",
            ),
            ([[], [0, 2], -3], -6, "Both lookups fail independently.", "两次查找各自失败。"),
            ([[1], [], 8], 0, "No indices means no lookups.", "没有下标就不进行查找。"),
            ([[2, 4], [1, 1], 0], 8, "Duplicate indices contribute repeatedly.", "重复下标需要多次计入。"),
            ([[-5], [0, 1], 2], -3, "Keep the negative stored value.", "保留有效的负数。"),
        ],
        before="""from typing import Sequence, TypeVar
T = TypeVar("T")

def pick(items: Sequence[T], index: int, default: T) -> T:
    return items[index] if 0 <= index < len(items) else default""",
        helpers="""static <T> T pick(List<T> items, int i, T fallback) {
    return i >= 0 && i < items.size() ? items.get(i) : fallback;
}""",
    ),
)

topic(
    Task(
        ("Value objects", "值对象"),
        (
            "Count distinct coordinate pairs. Pair x and y until either input ends.",
            "计算不同坐标对的数量。任意一侧耗尽时停止配对。",
        ),
        (
            "A frozen dataclass with integer fields supplies value equality and a compatible hash. Two independently constructed points can share one set entry.",
            "仅含整数字段的冻结数据类提供值相等和相应哈希。分别构造的相同坐标在集合中只占一项。",
        ),
        """static int solve(int[] xs, int[] ys) {
    record Point(int x, int y) {}
    var seen = new HashSet<Point>();
    for (int i = 0; i < Math.min(xs.length, ys.length); i++)
        seen.add(new Point(xs[i], ys[i]));
    return seen.size();
}""",
        """def solve(xs, ys):
    seen = set()
    for x, y in zip(xs, ys):
        point = Point(x, y)
        seen.add(point)
    return len(seen)""",
        [
            (
                [[1, 2, 1], [4, 4, 4]],
                2,
                "Two constructions of Point(1, 4) describe one value.",
                "构造两次 Point(1, 4) 仍是同一个值。",
            ),
            (
                [[0, 0], [1, 2]],
                2,
                "The second field also participates in equality.",
                "第二个字段也参与相等比较。",
            ),
            ([[], [9]], 0, "No complete coordinate exists.", "没有完整坐标。"),
            ([[-1, 1], [1, -1]], 2, "Ordered coordinates distinguish x from y.", "有序坐标区分 x 和 y。"),
            ([[1, 2, 3], [0]], 1, "Ignore the unmatched x values.", "忽略没有配对的 x 值。"),
        ],
        before="""from dataclasses import dataclass

@dataclass(frozen=True)
class Point:
    x: int
    y: int""",
    ),
    Task(
        ("Undirected edges", "无向边去重"),
        (
            "Count unique undirected edges from paired endpoints. Ignore self-loops and unmatched entries.",
            "统计端点配对产生的不同无向边，忽略自环和多余端点。",
        ),
        (
            "Put the smaller endpoint first before constructing an Edge. The generated equality then handles both directions without custom comparison methods.",
            "构造 Edge 前把较小的端点放在前面。生成的相等方法便能处理两个方向，无需自定义比较。",
        ),
        """static int solve(int[] a, int[] b) {
    record Edge(int lo, int hi) {}
    var edges = new HashSet<Edge>();
    for (int i = 0; i < Math.min(a.length, b.length); i++) {
        int x = a[i], y = b[i];
        if (x != y) edges.add(new Edge(Math.min(x,y), Math.max(x,y)));
    }
    return edges.size();
}""",
        """def solve(a, b):
    edges = {Edge(min(x, y), max(x, y))
             for x, y in zip(a, b) if x != y}
    return len(edges)""",
        [
            (
                [[1, 2, 3], [2, 1, 4]],
                2,
                "The first two pairs describe the same connection.",
                "前两对描述同一条连接。",
            ),
            ([[2, 2], [2, 2]], 0, "Both pairs are self-loops.", "两对都是自环。"),
            ([[], []], 0, "Start with an empty set.", "从空集合开始。"),
            (
                [[-1, 0], [0, -1]],
                1,
                "Normalization also works for negative identifiers.",
                "负编号也适用相同规范化规则。",
            ),
            (
                [[1, 2, 3], [2, 3]],
                2,
                "A missing endpoint cannot form a third edge.",
                "缺失端点无法组成第三条边。",
            ),
        ],
        before="""from dataclasses import dataclass

@dataclass(frozen=True)
class Edge:
    lo: int
    hi: int""",
    ),
)

topic(
    Task(
        ("Protocols", "协议与鸭子类型"),
        (
            "Apply a flat discount to each price, flooring each at zero, then sum. Prices and discount are nonnegative.",
            "对每个价格应用固定折扣，每项最低为零，再求和。价格与折扣非负。",
        ),
        (
            "Checkout depends only on the charge method. Protocol documents that shape for type checkers. Flat can satisfy it without inheriting from it.",
            "结账只依赖 charge 方法。Protocol 向类型检查器说明这个接口，Flat 无需继承它也可以满足要求。",
        ),
        """static int solve(int[] prices, int discount) {
    Pricing rule = price -> Math.max(0, price - discount);
    int total = 0;
    for (int p : prices) total += rule.charge(p);
    return total;
}""",
        """def solve(prices, discount):
    rule = Flat(discount)
    return checkout(prices, rule)""",
        [
            (
                [[5, 12, 3], 4],
                9,
                "Discount each item separately to get 1, 8 and 0.",
                "逐项打折，得到 1、8 和 0。",
            ),
            ([[], 2], 0, "No items means no calls to charge.", "没有商品就无需调用 charge。"),
            ([[3, 3], 5], 0, "No individual charge can be negative.", "每一项收费都不能为负。"),
            ([[0, 7], 0], 7, "A zero discount preserves every price.", "折扣为零时保留原价。"),
            ([[7, 7], 2], 10, "Both occurrences receive a discount.", "两件相同商品都要打折。"),
        ],
        practice_target="checkout",
        before="""from typing import Protocol

class Pricing(Protocol):
    def charge(self, price: int) -> int: ...

class Flat:
    def __init__(self, discount):
        self.discount = discount

    def charge(self, price):
        return max(0, price - self.discount)

def checkout(prices, rule: Pricing):
    return sum(rule.charge(p) for p in prices)""",
        helpers="interface Pricing { int charge(int price); }",
    ),
    Task(
        ("Swappable pricing", "可替换定价策略"),
        (
            "Implement a pricing object for checkout. Charge half, rounded down, for prices at least threshold. All inputs are nonnegative.",
            "为 checkout 实现定价对象。达到阈值的价格减半并向下取整，所有输入非负。",
        ),
        (
            "Add a new object with charge(price). Keep checkout unchanged so it can accept either policy through the same protocol.",
            "创建提供 charge(price) 的新对象。保持 checkout 不变，通过同一协议接受任一定价策略。",
        ),
        """static int solve(int[] prices, int threshold) {
    Pricing half = p -> p >= threshold ? p / 2 : p;
    return Arrays.stream(prices).map(half::charge).sum();
}""",
        """def solve(prices, threshold):
    class Half:
        def charge(self, price):
            return price // 2 if price >= threshold else price
    return checkout(prices, Half())""",
        [
            (
                [[4, 5, 9], 5],
                10,
                "The threshold itself qualifies for the discount.",
                "价格正好达到阈值也打折。",
            ),
            ([[7, 7], 1], 6, "Round each item down before summing.", "先逐项向下取整，再累加。"),
            ([[], 5], 0, "An empty checkout totals zero.", "空购物车总价为零。"),
            ([[3, 4], 9], 7, "Prices below threshold remain unchanged.", "低于阈值的价格不变。"),
            ([[0, 1, 2], 0], 1, "A zero threshold includes every item.", "阈值为零时所有商品都参与打折。"),
        ],
        before="""from typing import Protocol

class Pricing(Protocol):
    def charge(self, price: int) -> int: ...

def checkout(prices, rule: Pricing):
    return sum(rule.charge(p) for p in prices)""",
        helpers="interface Pricing { int charge(int price); }",
    ),
)

topic(
    Task(
        ("Compose functions", "组合函数"),
        (
            "Apply a coupon with a zero floor, then add a fixed fee. All inputs are nonnegative.",
            "先用优惠券抵扣，最低为零，再加固定费用。输入均非负。",
        ),
        (
            "Java andThen runs the left operator first. A Python pipeline can store plain callables in a tuple. Each step receives the previous result.",
            "Java 的 andThen 先运行左侧操作。Python 可把可调用对象放入元组组成流水线，每一步都接收上一步的结果。",
        ),
        """static int solve(int price, int coupon, int fee) {
    java.util.function.IntUnaryOperator reduce =
        p -> Math.max(0, p - coupon);
    return reduce.andThen(p -> p + fee).applyAsInt(price);
}""",
        """def solve(price, coupon, fee):
    steps = (partial(discount, coupon), partial(add, fee))
    for step in steps:
        price = step(price)
    return price""",
        [
            (
                [4, 8, 3],
                3,
                "The fee survives because the coupon is applied first.",
                "优惠券先抵扣，最后的费用不受影响。",
            ),
            ([20, 3, 2], 19, "Apply the fee once to the reduced price.", "抵扣后仅加一次费用。"),
            ([0, 0, 0], 0, "Neither operation changes zero here.", "这里两步都不会改变零。"),
            ([5, 5, 7], 7, "A fully discounted purchase still pays the fee.", "抵扣至零仍要支付费用。"),
            (
                [8, 0, 0],
                8,
                "Both functions act as the identity for this input.",
                "本例中两个函数都保持原值。",
            ),
        ],
        before="""from functools import partial
from operator import add

def discount(coupon, price):
    return max(0, price - coupon)""",
    ),
    Task(
        ("Compose commands", "组合指令"),
        (
            "Start at x. Apply D to double, I to add one and N to negate, from left to right. Ignore unknown letters.",
            "从 x 开始，从左到右执行指令。D 翻倍，I 加一，N 取反，忽略其他字母。",
        ),
        (
            "Map each symbol to a function. A default identity function keeps the pipeline running through an unknown symbol.",
            "把每个符号映射到一个函数。用恒等函数作默认值，遇到未知符号时流水线仍可继续。",
        ),
        """static int solve(int x, String commands) {
    for (char op : commands.toCharArray()) {
        x = switch (op) {
            case 'D' -> x * 2;
            case 'I' -> x + 1;
            case 'N' -> -x;
            default -> x;
        };
    }
    return x;
}""",
        """def solve(x, commands):
    operations = {"D": lambda n: 2*n, "I": lambda n: n+1, "N": lambda n: -n}
    for symbol in commands:
        x = operations.get(symbol, lambda n: n)(x)
    return x""",
        [
            ([3, "IDN"], -8, "Increment before doubling, then negate.", "先加一，再翻倍，最后取反。"),
            ([3, "DI"], 7, "Switching the order changes the result.", "调换顺序会改变结果。"),
            ([-2, ""], -2, "No commands preserve the starting value.", "没有指令时保持原值。"),
            (
                [5, "N?N"],
                5,
                "An unknown command leaves the current result untouched.",
                "未知指令保留当前值。",
            ),
            ([0, "IID"], 4, "Apply repeated symbols separately.", "重复符号要分别执行。"),
        ],
    ),
)

topic(
    Task(
        ("Inject a dependency", "依赖注入"),
        (
            "Quote a nonnegative subtotal. Add delivery below the free-shipping threshold. Keep the delivery lookup replaceable.",
            "为非负小计报价。未达到免邮阈值时加运费，运费查询逻辑应可替换。",
        ),
        (
            "Inject a callable instead of looking up a global service. The caller controls the fee. Passing the function itself also lets quote skip the lookup.",
            "通过可调用对象注入依赖，调用者决定运费。传递函数本身也让 quote 可以跳过查询。",
        ),
        """static int solve(int subtotal, int threshold, int fee) {
    return quote(subtotal, threshold, () -> fee);
}""",
        """def solve(subtotal, threshold, fee):
    def delivery():
        return fee

    return quote(subtotal, threshold, delivery)""",
        [
            (
                [25, 30, 4],
                29,
                "Below the threshold, call the provider and add its result.",
                "未达到阈值时调用提供者并加上运费。",
            ),
            ([30, 30, 4], 30, "The boundary already qualifies for free shipping.", "恰好达到阈值即可免邮。"),
            ([80, 50, 99], 80, "Ignore the provider on the free path.", "免邮时跳过提供者。"),
            ([0, 10, 2], 2, "The empty subtotal is still below the threshold.", "小计为零也可能需要运费。"),
            ([1, 9, 0], 1, "A lookup returning zero is valid.", "查询返回零也有效。"),
        ],
        practice_target="quote",
        before="""from typing import Callable

def quote(subtotal: int, threshold: int, delivery: Callable[[], int]) -> int:
    if subtotal >= threshold:
        return subtotal
    return subtotal + delivery()""",
        helpers="""static int quote(int subtotal, int threshold,
                 java.util.function.IntSupplier delivery) {
    if (subtotal >= threshold) return subtotal;
    return subtotal + delivery.getAsInt();
}""",
    ),
    Task(
        ("Retry a provider", "重试数据源"),
        (
            "Try up to k reads, with k nonnegative. Negative readings fail. Return the first success or −1 when attempts or data run out.",
            "最多尝试读取 k 次，k 非负。负读数代表失败。返回首个成功值，次数或数据耗尽时返回 −1。",
        ),
        (
            "Pass a read function to the retry loop. Distinguish a transient failure from StopIteration, which says that the scripted source is exhausted.",
            "给重试循环传入读取函数。区分临时失败和表示模拟数据源耗尽的 StopIteration。",
        ),
        """static int solve(int[] readings, int k) {
    var source = Arrays.stream(readings).iterator();
    for (int i = 0; i < k && source.hasNext(); i++) {
        int n = source.nextInt();
        if (n >= 0) return n;
    }
    return -1;
}""",
        """def solve(readings, k):
    def retry(read):
        for _ in range(k):
            try:
                n = read()
            except StopIteration:
                break
            if n >= 0:
                return n
        return -1
    return retry(iter(readings).__next__)""",
        [
            (
                [[-1, -2, 7, 8], 3],
                7,
                "The last permitted attempt can succeed.",
                "最后一次允许的尝试也可能成功。",
            ),
            ([[7], 0], -1, "A zero attempt budget must skip the read.", "尝试次数为零就不读取。"),
            ([[-1, 0, 3], 5], 0, "Zero is the first successful reading.", "零是第一个成功读数。"),
            ([[-1, 2], 1], -1, "The second item lies outside the attempt budget.", "第二项超出允许的次数。"),
            ([[], 2], -1, "An exhausted source has no future success.", "数据已耗尽，无法再读取成功值。"),
        ],
    ),
)

topic(
    Task(
        ("Async results", "异步结果"),
        (
            "Start two asynchronous computations. Return their doubled values in request order as 'first,second'.",
            "启动两个异步计算，按请求顺序返回翻倍后的值，格式为 '第一个,第二个'。",
        ),
        (
            "CompletableFuture.supplyAsync submits work. Calling async def creates a coroutine, and gather schedules both and collects results in argument order.",
            "CompletableFuture.supplyAsync 提交工作。调用 async def 创建协程，gather 调度两者并按参数顺序收集结果。",
        ),
        """static String solve(int first, int second) {
    var a = java.util.concurrent.CompletableFuture
        .supplyAsync(() -> first * 2);
    var b = java.util.concurrent.CompletableFuture
        .supplyAsync(() -> second * 2);
    return a.join() + "," + b.join();
}""",
        """def solve(first, second):
    async def batch():
        a, b = await asyncio.gather(double(first), double(second))
        return f"{a},{b}"

    return asyncio.run(batch())""",
        [
            ([7, 2], "14,4", "The larger request stays first.", "较大的请求仍排在第一位。"),
            ([0, -3], "0,-6", "Keep zero and the negative sign.", "保留零和负号。"),
            (
                [2, 7],
                "4,14",
                "Changing submission order changes output order.",
                "改变提交顺序就会改变输出顺序。",
            ),
            ([-4, -4], "-8,-8", "Equal arguments still create two results.", "相同参数仍产生两个结果。"),
            ([1, 0], "2,0", "Do not drop a falsy second result.", "不要漏掉假值形式的第二个结果。"),
        ],
        before="""import asyncio

async def double(n):
    await asyncio.sleep(0)
    return n * 2""",
    ),
    Task(
        ("Partial failures", "部分失败"),
        (
            "Run a batch of reads. A negative input raises ValueError. Return 'sum,failures' for successful values and failed reads.",
            "批量读取数据。负数输入抛出 ValueError。返回成功值总和和失败次数，格式为 '总和,失败数'。",
        ),
        (
            "gather(..., return_exceptions=True) returns an outcome for each request. Handle the expected exception explicitly so successful siblings still count.",
            "gather(..., return_exceptions=True) 为每个请求返回一个结果。显式处理预期异常，仍可统计其他成功项。",
        ),
        """static String solve(int[] values) {
    int total = 0, failed = 0;
    for (int value : values) {
        var task = java.util.concurrent.CompletableFuture.supplyAsync(() -> {
            if (value < 0) throw new IllegalArgumentException();
            return value;
        });
        try { total += task.join(); }
        catch (java.util.concurrent.CompletionException ex) { failed++; }
    }
    return total + "," + failed;
}""",
        """def solve(values):
    async def batch():
        jobs = (read(n) for n in values)
        outcomes = await asyncio.gather(*jobs, return_exceptions=True)
        total = failures = 0
        for value in outcomes:
            if isinstance(value, ValueError):
                failures += 1
            elif isinstance(value, BaseException):
                raise value
            else:
                total += value
        return f"{total},{failures}"
    return asyncio.run(batch())""",
        [
            (
                [[3, -1, 4]],
                "7,1",
                "Retain the final successful value after a failed read.",
                "读取失败后仍要保留最后一个成功值。",
            ),
            ([[]], "0,0", "No jobs produce no failures.", "没有任务就没有失败。"),
            ([[-2, -5]], "0,2", "Each failed request counts once.", "每个失败请求分别计数。"),
            ([[0, 0]], "0,0", "Zero is a successful value.", "零也是成功值。"),
            (
                [[2, -1, 2, -1]],
                "4,2",
                "Repeated inputs are separate requests.",
                "相同输入的请求也要分别处理。",
            ),
        ],
        before="""import asyncio

async def read(n):
    await asyncio.sleep(0)
    if n < 0:
        raise ValueError(n)
    return n""",
    ),
)

topic(
    Task(
        ("Test doubles", "测试替身"),
        (
            "Test an alert sender without sending anything. Return 'calls,last' for readings above limit, using 'none' for no alerts.",
            "用测试替身验证告警发送逻辑，不实际发送。返回超过阈值的调用次数和最后一个告警值，格式为 '次数,最后值'，无告警时最后值用 none。",
        ),
        (
            "A spy records interactions. Mock lets the test inspect the call count and arguments without network access. Use the real alert rule and replace only its sender.",
            "测试间谍会记录交互。Mock 无需网络即可检查调用次数和参数。保留真实告警规则，只替换发送者。",
        ),
        """static String solve(int[] values, int limit) {
    var sent = new ArrayList<Integer>();
    alert(values, limit, sent::add);
    String last = sent.isEmpty() ? "none"
        : sent.get(sent.size() - 1).toString();
    return sent.size() + "," + last;
}""",
        """def solve(values, limit):
    send = Mock()
    alert(values, limit, send)
    last = send.call_args.args[0] if send.called else "none"
    return f"{send.call_count},{last}" """,
        [
            (
                [[5, 1, 8, 7], 4],
                "3,7",
                "The last alert is 7 even though 8 was larger.",
                "尽管 8 更大，最后一个告警值是 7。",
            ),
            (
                [[], 0],
                "0,none",
                "Check called before reading call_args.",
                "读取 call_args 之前先检查 called。",
            ),
            ([[4, 4], 4], "0,none", "The threshold itself triggers no alert.", "恰好达到阈值不会告警。"),
            ([[2, 2], 1], "2,2", "A duplicate reading triggers another call.", "相同读数会再次调用。"),
            (
                [[-1, 0], -2],
                "2,0",
                "A recorded zero must survive formatting.",
                "记录到的零必须保留在结果中。",
            ),
        ],
        before="""from unittest.mock import Mock

def alert(values, limit, send):
    for value in values:
        if value > limit:
            send(value)""",
        helpers="""static void alert(int[] values, int limit,
                  java.util.function.IntConsumer send) {
    for (int n : values) if (n > limit) send.accept(n);
}""",
    ),
    Task(
        ("Verify call order", "验证调用顺序"),
        (
            "Check an alert log against expected values. Return the first different call index, or −1 for an exact match. Missing or extra calls also differ.",
            "对比告警记录与期望序列。返回首个不同的调用下标，完全一致返回 −1。缺少和多余调用均算差异。",
        ),
        (
            "Inspect the entire call_args_list. Compare pairs up to the shorter length, then test lengths to detect a missing or extra tail.",
            "读取完整的 call_args_list。先比较共同长度内的每一对，再检查长度，识别缺失或多余的尾部。",
        ),
        """static int solve(int[] values, int limit, int[] expected) {
    int[] calls = Arrays.stream(values).filter(n -> n > limit).toArray();
    return Arrays.mismatch(calls, expected);
}""",
        """def solve(values, limit, expected):
    send = Mock()
    alert(values, limit, send)
    actual = [c.args[0] for c in send.call_args_list]
    for i, (a, b) in enumerate(zip(actual, expected)):
        if a != b:
            return i
    return -1 if len(actual) == len(expected) else min(len(actual), len(expected))""",
        [
            (
                [[2, 7, 5], 1, [2, 5, 7]],
                1,
                "Equal sets can have different call order.",
                "调用值的集合相同，顺序也可能不同。",
            ),
            ([[], 9, []], -1, "Two empty logs agree.", "两个空记录完全一致。"),
            ([[5, 5], 4, [5]], 1, "The extra second call is significant.", "多出的第二次调用不能忽略。"),
            ([[1], 1, [1]], 0, "The first expected call is missing.", "期望的第一次调用缺失。"),
            (
                [[2, 4, 8], 2, [4, 8]],
                -1,
                "Matching order and length produce the success sentinel.",
                "顺序和长度完全相同时返回约定的成功标记。",
            ),
        ],
        before="""from unittest.mock import Mock

def alert(values, limit, send):
    for n in values:
        if n > limit:
            send(n)""",
    ),
)
