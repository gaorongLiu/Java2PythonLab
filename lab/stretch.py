"""A second practice problem for each lesson. Order matches lab.lessons.LESSONS."""

from lab import advanced
from lab.lessons import make_lesson

STRETCH = []
CASE_TIPS = []


def exercise(title, summary, insight, java, python, tests, **kwargs):
    cases = [(args, expected) for args, expected, _, _ in tests]
    STRETCH.append(make_lesson(title, summary, insight, java, python, cases, **kwargs))
    CASE_TIPS.append([(en, zh) for _, _, en, zh in tests])


exercise(
    ("Longest even run", "最长连续偶数段"),
    (
        "Find the length of the longest uninterrupted run of even integers.",
        "返回列表中最长连续偶数段的长度。",
    ),
    (
        "Track two lengths. An odd value clears the current run, but the longest run survives. Update the best length as soon as a run grows.",
        "记录当前长度和历史最大长度。遇到奇数只清空当前长度，每次连续段增长时都更新最大值。",
    ),
    """static int solve(int[] nums) {
    int run = 0, best = 0;
    for (int n : nums) {
        run = n % 2 == 0 ? run + 1 : 0;
        best = Math.max(best, run);
    }
    return best;
}""",
    """def solve(nums):
    run = best = 0
    for n in nums:
        run = run + 1 if n % 2 == 0 else 0
        best = max(best, run)
    return best""",
    [
        (
            [[2, 4, 7, 6, 8, 0]],
            3,
            "The 7 splits two runs. The last one reaches the end.",
            "7 将偶数分成两段，较长的一段直到列表末尾。",
        ),
        ([[]], 0, "An empty input leaves the best length at zero.", "没有元素时最大长度应保持为零。"),
        ([[1, 3, -5]], 0, "No run starts on an odd number.", "奇数不能作为偶数段的开始。"),
        (
            [[-4, 0, 2, 5, 8]],
            3,
            "Negative evens and zero count. Keep the earlier maximum.",
            "负偶数和零也计入长度，保留前一段的最大值。",
        ),
        (
            [[2, 1, 2, 1, 2]],
            1,
            "Restart the run after each odd value.",
            "只统计连续的偶数，每个奇数都将当前段截断。",
        ),
    ],
)

exercise(
    ("Ceiling division", "向上取整除法"),
    (
        "Round a / b toward positive infinity using integers only. b is nonzero.",
        "仅用整数运算将 a / b 向上取整。b 非零。",
    ),
    (
        "Reflect the quotient around zero. Flooring the negated quotient and then negating the result gives the ceiling, even for a negative divisor.",
        "把商沿零点反转。对相反数向下取整，再将结果取反，即可向上取整。除数为负时也成立。",
    ),
    """static long solve(int a, int b) {
    return -Math.floorDiv(-(long) a, b);
}""",
    """def solve(a, b):
    return -((-a) // b)""",
    [
        (
            [7, 3],
            3,
            "Two full groups leave one extra item, requiring a third group.",
            "分成两整组后还剩一个，需要第三组。",
        ),
        ([-7, 3], -2, "The first integer above −2.33 is −2.", "−2.33 上方最近的整数为 −2。"),
        (
            [7, -3],
            -2,
            "Negating the denominator changes the sign of the quotient.",
            "除数变为负数，商的符号也会改变。",
        ),
        ([-7, -3], 3, "Two negative signs give a positive quotient.", "负负得正，商为正。"),
        ([-12, 4], -3, "Exact division needs no adjustment.", "能整除时无需调整。"),
    ],
)

exercise(
    ("Match whole words", "完整单词匹配"),
    (
        "Count whole-word matches in space-separated ASCII text, ignoring case.",
        "在空格分隔的 ASCII 文本中统计完整单词的出现次数，忽略大小写。",
    ),
    (
        "Split once, then compare each token to the normalized target. A substring count can include a shorter word inside a longer one.",
        "先按空白分词，再将每个单词与统一大小写后的目标比较。直接统计子串会把长单词中的一部分也算进去。",
    ),
    r"""static int solve(String text, String word) {
    int count = 0;
    for (String token : text.strip().split("\\s+")) {
        if (token.equalsIgnoreCase(word)) count++;
    }
    return count;
}""",
    """def solve(text, word):
    target = word.lower()
    return sum(token.lower() == target for token in text.split())""",
    [
        (
            ["Go go GONE", "go"],
            2,
            "GONE starts with the same letters but is a different word.",
            "GONE 的开头相同，但它是另一个单词。",
        ),
        (
            ["  A   a  ", "a"],
            2,
            "Runs of spaces separate words without adding matches.",
            "连续空格只起分隔作用。",
        ),
        (["", "x"], 0, "Empty input contains no tokens.", "空文本没有单词。"),
        (["yes, yes", "YES"], 1, "The comma stays attached to the first token.", "逗号属于第一个单词。"),
        (["cat dog cat", "CAT"], 2, "Normalize the target as well as the text.", "目标单词也要统一大小写。"),
    ],
)

exercise(
    ("Count down by steps", "按步长倒数"),
    (
        "Sum start, start − step, … while strictly above stop. step is positive.",
        "从 start 起以正数 step 递减，仅累加严格大于 stop 的项。",
    ),
    (
        "The step determines direction. Use a negative stride in range and keep the stop exclusive. If the start is already too low, the range is empty.",
        "步长的符号决定方向。在 range 中使用负步长，终点依然不包含在内。起点过低时区间为空。",
    ),
    """static int solve(int start, int stop, int step) {
    int total = 0;
    for (int i = start; i > stop; i -= step) total += i;
    return total;
}""",
    """def solve(start, stop, step):
    return sum(range(start, stop, -step))""",
    [
        (
            [10, 1, 3],
            21,
            "Take 10, 7 and 4. The next value equals stop.",
            "取 10、7、4。下一项等于终点，应该排除。",
        ),
        ([5, 5, 2], 0, "Equal endpoints make an empty range.", "起点和终点相同时区间为空。"),
        ([2, 6, 1], 0, "Descending steps cannot reach a larger stop.", "递减无法到达更大的终点。"),
        ([2, -5, 2], -4, "The sequence crosses zero and includes −4.", "序列越过零，最后一项为 −4。"),
        (
            [8, 5, 10],
            8,
            "The starting value counts even if the first step overshoots.",
            "第一次递减就越界，仍然要计入起点。",
        ),
    ],
)

exercise(
    ("Rotate a copy", "旋转副本"),
    (
        "Return a list string rotated right by k. Negative k rotates left. Keep nums intact.",
        "返回右移 k 位后的列表字符串。k 为负时左移，原列表不变。",
    ),
    (
        "Handle an empty list before taking the remainder. For length n, k % n gives the number of trailing elements to move to the front.",
        "空列表要在求余前处理。长度为 n 时，k % n 就是需要移到开头的尾部元素个数。",
    ),
    """static String solve(int[] nums, int k) {
    var copy = new ArrayList<Integer>();
    for (int n : nums) copy.add(n);
    Collections.rotate(copy, k);
    return copy.toString();
}""",
    """def solve(nums, k):
    if not nums:
        return "[]"
    k %= len(nums)
    return str(nums[-k:] + nums[:-k])""",
    [
        (
            [[1, 2, 3, 4], 2],
            "[3, 4, 1, 2]",
            "Move the final two elements together, preserving their order.",
            "把末尾两个元素整体移到开头，保持顺序。",
        ),
        (
            [[], 3],
            "[]",
            "Taking a remainder with zero length raises an exception.",
            "对零长度求余会触发异常。",
        ),
        (
            [[1, 2, 3], -1],
            "[2, 3, 1]",
            "Left by one is right by two for three items.",
            "三个元素左移一位等价于右移两位。",
        ),
        (
            [[1, 2, 3], 7],
            "[3, 1, 2]",
            "Discard complete turns with a remainder.",
            "求余可去掉完整的旋转圈数。",
        ),
        (
            [[9, 1], 0],
            "[9, 1]",
            "In Python −0 is 0. The two slices are the whole list and an empty list.",
            "Python 中 −0 等于 0。两段切片分别是整个列表和空列表。",
        ),
    ],
    imports="import java.util.*;",
    preserve_inputs=True,
)

exercise(
    ("First unique character", "首个唯一字符"),
    (
        "Return the first index whose character appears once, or −1. Use BMP text.",
        "返回第一个只出现一次的字符下标，找不到返回 −1。输入限基本多文种平面字符。",
    ),
    (
        "Build all counts before choosing a winner. Scan the original string again so that the earliest position wins regardless of map order.",
        "先完成全部计数，再按原字符串顺序查找。这样就能选中最早的位置，无需依赖映射的遍历顺序。",
    ),
    """static int solve(String text) {
    var counts = new HashMap<Character, Integer>();
    for (char c : text.toCharArray()) counts.merge(c, 1, Integer::sum);
    for (int i = 0; i < text.length(); i++) {
        if (counts.get(text.charAt(i)) == 1) return i;
    }
    return -1;
}""",
    """def solve(text):
    counts = {}
    for c in text:
        counts[c] = counts.get(c, 0) + 1
    for i, c in enumerate(text):
        if counts[c] == 1:
            return i
    return -1""",
    [
        (
            ["swiss"],
            1,
            "Both w and i occur once. Choose the earlier position.",
            "w 和 i 都只出现一次，选择较早的位置。",
        ),
        ([""], -1, "There are no candidate positions.", "没有候选位置。"),
        (["aabb"], -1, "Every candidate appears twice.", "每个候选字符都出现两次。"),
        (["茶果果"], 0, "Index zero is a valid answer.", "下标零也是有效答案。"),
        (["aabb!"], 4, "Punctuation participates in the count.", "标点符号也需要计数。"),
    ],
    imports="import java.util.HashMap;",
)

exercise(
    ("Stable duplicates", "按序找出重复值"),
    (
        "List each repeated value once, in order of its second appearance. Return a string.",
        "按第二次出现的先后顺序列出每个重复值一次，返回列表字符串。",
    ),
    (
        "One set tracks values seen at least once. A second collection records values already emitted. Append only on the transition between the two.",
        "一个集合记录见过的值，另一个容器记录已输出的值。仅在一个值从见过变成已输出时追加它。",
    ),
    """static String solve(int[] nums) {
    var seen = new HashSet<Integer>();
    var duplicates = new LinkedHashSet<Integer>();
    for (int n : nums) {
        if (!seen.add(n)) duplicates.add(n);
    }
    return duplicates.toString();
}""",
    """def solve(nums):
    seen = set()
    repeated = {}
    for n in nums:
        if n in seen:
            repeated[n] = None
        seen.add(n)
    return str(list(repeated))""",
    [
        (
            [[3, 1, 1, 3]],
            "[1, 3]",
            "1 repeats before 3 even though 3 arrived first.",
            "虽然 3 先出现，但 1 更早重复。",
        ),
        ([[4, 4, 4, 4]], "[4]", "A third visit must not emit another copy.", "第三次出现时无需再输出。"),
        ([[]], "[]", "Use the string form of an empty list.", "应返回空列表的字符串形式。"),
        ([[5, 2, 1]], "[]", "No value reaches its second occurrence.", "没有值出现第二次。"),
        (
            [[0, -1, 0, -1, 0]],
            "[0, -1]",
            "Keep arrival order even when sorting would reverse it.",
            "按出现顺序输出，排序会颠倒这里的结果。",
        ),
    ],
    imports="import java.util.*;",
)

exercise(
    ("Reverse each block", "分块反转"),
    (
        "Reverse each consecutive block of k characters, including the final short block. k > 0.",
        "每 k 个字符分为一组并分别反转，最后不足 k 个也要反转。k > 0。",
    ),
    (
        "Advance the start by k. Python clips the end of a slice to the string length. Reverse each slice before joining the pieces.",
        "每次把起点增加 k。Python 会把超过长度的切片终点截到末尾。反转每个分块后再拼接。",
    ),
    """static String solve(String text, int k) {
    var out = new StringBuilder();
    int[] chars = text.codePoints().toArray();
    for (int i = 0; i < chars.length; i += k) {
        int end = Math.min(i + k, chars.length);
        for (int j = end - 1; j >= i; j--) {
            out.appendCodePoint(chars[j]);
        }
    }
    return out.toString();
}""",
    """def solve(text, k):
    parts = []
    for i in range(0, len(text), k):
        parts.append(text[i:i + k][::-1])
    return "".join(parts)""",
    [
        (["abcdefgh", 3], "cbafedhg", "The final block gh becomes hg.", "最后一块 gh 也要反转成 hg。"),
        (["", 2], "", "Joining zero blocks produces the empty string.", "没有分块时拼接结果为空字符串。"),
        (["xyz", 8], "zyx", "The whole input fits in one short block.", "全部输入构成一个不足长度的分块。"),
        (["a b!", 2], " a!b", "Count spaces as characters.", "空格也占一个字符。"),
        (
            ["中🚀文", 2],
            "🚀中文",
            "The rocket is one Python character. Java uses codePoints() to keep it together.",
            "火箭在 Python 中是一个字符。Java 用 codePoints() 避免把它拆开。",
        ),
    ],
)

exercise(
    ("Inclusive overlap", "闭区间交集"),
    (
        "Count integers common to [a, b] and [c, d]. Each interval is ordered.",
        "求两个闭区间 [a, b] 和 [c, d] 中共有的整数个数。每个区间的端点已排好序。",
    ),
    (
        "Use the later start and the earlier end. Both endpoints count. Clamp the answer to zero when the intervals are disjoint.",
        "取较晚的起点和较早的终点。两端都计入，区间分离时把结果限制为零。",
    ),
    """static int solve(int a, int b, int c, int d) {
    int start = Math.max(a, c);
    int end = Math.min(b, d);
    return Math.max(0, end - start + 1);
}""",
    """def solve(a, b, c, d):
    start = max(a, c)
    end = min(b, d)
    return max(0, end - start + 1)""",
    [
        ([1, 5, 3, 9], 3, "The shared integers are 3, 4 and 5.", "共有的整数为 3、4、5。"),
        ([1, 4, 4, 6], 1, "Touching endpoints share one integer.", "端点重合时共有一个整数。"),
        ([-7, -4, 1, 5], 0, "A gap cannot produce a negative count.", "区间分离时数量不能为负。"),
        (
            [-1, 2, -9, 10],
            4,
            "The whole smaller interval lies inside the larger one.",
            "较小区间整个包含在大区间内。",
        ),
        ([0, 0, 0, 0], 1, "A point interval contains its endpoint.", "单点区间包含端点本身。"),
    ],
)

exercise(
    ("Sum valid fields", "有效字段求和"),
    (
        "Sum comma-separated integers. Ignore blank or invalid fields. Use small ASCII numbers.",
        "累加逗号分隔的整数，跳过空白和无效字段。输入为较小的 ASCII 数字。",
    ),
    (
        "Put the conversion inside the loop so one invalid field cannot discard later values. Limit the try block to the conversion.",
        "在循环内转换每个字段，这样错误字段不会影响后续数据。让 try 只包围转换操作。",
    ),
    """static int solve(String row) {
    int total = 0;
    for (String field : row.split(",")) {
        try {
            total += Integer.parseInt(field.strip());
        } catch (NumberFormatException e) {
            continue;
        }
    }
    return total;
}""",
    """def solve(row):
    total = 0
    for field in row.split(","):
        try:
            value = int(field)
        except ValueError:
            continue
        total += value
    return total""",
    [
        (
            ["4,oops, 6"],
            10,
            "Continue parsing after the invalid middle field.",
            "中间字段无效时仍要继续解析后面的字段。",
        ),
        ([""], 0, "An empty field contributes nothing.", "空字段不参与求和。"),
        ([" -3, +2, 0 "], -1, "Allow signs and surrounding spaces.", "允许正负号和两侧的空格。"),
        (["1.5,2,,3"], 5, "Skip decimals and empty fields without rounding.", "跳过小数和空字段，无需取整。"),
        (["bad,?, "], 0, "The total stays zero if every conversion fails.", "所有转换失败时总和保持为零。"),
    ],
)

exercise(
    ("Peak counter value", "计数器峰值"),
    (
        "Apply deltas to one Counter. Return the highest value reached, including start.",
        "对同一个 Counter 依次应用增量，返回包括初始值在内的历史最大值。",
    ),
    (
        "Create one instance before the loop. Call its add method for each delta and compare the updated value with the peak.",
        "循环前创建一个实例。每次调用 add 更新数值，再用更新后的值与历史峰值比较。",
    ),
    """static int solve(int start, int[] deltas) {
    Counter c = new Counter(start);
    int peak = start;
    for (int d : deltas) {
        c.add(d);
        peak = Math.max(peak, c.value);
    }
    return peak;
}""",
    """def solve(start, deltas):
    counter = Counter(start)
    peak = start
    for delta in deltas:
        counter.add(delta)
        peak = max(peak, counter.value)
    return peak""",
    [
        ([3, [2, -8, 4]], 5, "The peak occurs after the first update.", "第一次更新后就达到峰值。"),
        ([-3, []], -3, "The starting value counts even with no updates.", "即使没有更新，初始值也参与比较。"),
        ([5, [-1, -2]], 5, "A decreasing sequence peaks at the start.", "一直下降时，初始值就是峰值。"),
        (
            [-8, [1, 2]],
            -5,
            "All values are negative. Zero was never reached.",
            "所有值都为负数，从未达到零。",
        ),
        ([0, [1, 2, 3]], 6, "Accumulate changes on the same object.", "在同一对象上累积变化。"),
    ],
    helpers="""static class Counter {
    int value;
    Counter(int start) { value = start; }
    void add(int d) { value += d; }
}""",
    before="""class Counter:
    def __init__(self, start):
        self.value = start

    def add(self, delta):
        self.value += delta""",
)

exercise(
    ("Euclid’s algorithm", "欧几里得算法"),
    (
        "Return the nonnegative greatest common divisor of two integers. Define gcd(0, 0) as 0.",
        "返回两个整数的非负最大公约数，约定 gcd(0, 0) 为 0。",
    ),
    (
        "Common divisors of a and b also divide a % b. Replace (a, b) by (b, a % b) until b is zero. Return the absolute value of a.",
        "a 和 b 的公因数也能整除 a % b。将参数换成 (b, a % b)，直到 b 为零，再返回 a 的绝对值。",
    ),
    """static int solve(int a, int b) {
    if (b == 0) return Math.abs(a);
    return solve(b, a % b);
}""",
    """def solve(a, b):
    if b == 0:
        return abs(a)
    return solve(b, a % b)""",
    [
        ([48, 18], 6, "Follow the remainders 12, 6, 0.", "依次得到余数 12、6、0。"),
        ([0, 0], 0, "Check the base case before taking a remainder.", "先检查终止条件，再求余。"),
        ([-21, 0], 21, "Normalize the sign even at the first call.", "即使首次调用就结束，也要处理符号。"),
        ([7, 13], 1, "Coprime inputs share only 1 as a positive divisor.", "互质时正公因数只有 1。"),
        (
            [12, -8],
            4,
            "Java and Python can take different remainder paths but reach the same magnitude.",
            "Java 与 Python 的余数路径可能不同，但最终绝对值相同。",
        ),
    ],
)

exercise(
    ("Filter by position", "按位置筛选"),
    (
        "Return a list string of squares of positive values at even zero-based indices.",
        "返回下标为偶数且值为正数的元素的平方列表字符串，下标从零开始。",
    ),
    (
        "Enumerate the original input before filtering. Removing values first would renumber later elements and change which positions qualify.",
        "先对原列表枚举，再筛选。提前删除元素会重排后面的下标，从而改变入选位置。",
    ),
    """static String solve(int[] nums) {
    var out = new ArrayList<Integer>();
    for (int i = 0; i < nums.length; i += 2) {
        if (nums[i] > 0) out.add(nums[i] * nums[i]);
    }
    return out.toString();
}""",
    """def solve(nums):
    return str([x * x for i, x in enumerate(nums) if i % 2 == 0 and x > 0])""",
    [
        (
            [[2, 9, -1, 4, 3]],
            "[4, 9]",
            "Indices 0 and 4 qualify. The value at index 2 is negative.",
            "下标 0 和 4 合格，下标 2 的值为负。",
        ),
        ([[]], "[]", "Return a string even for no matches.", "没有匹配项也要返回字符串。"),
        ([[0, 3, 0]], "[]", "The positive value is at an odd index.", "正数位于奇数下标。"),
        ([[-1, 2, 4]], "[16]", "Filtering out −1 first would shift the indices.", "先删除 −1 会使下标错位。"),
        (
            [[3, 0, 3]],
            "[9, 9]",
            "Keep both matching positions, including duplicates.",
            "两个位置都符合要求，重复值也要保留。",
        ),
    ],
    imports="import java.util.ArrayList;",
)

exercise(
    ("Last maximum", "最后一个最大值"),
    (
        "Return the last index containing the maximum value. Return −1 for an empty list.",
        "返回最大值最后一次出现的下标，空列表返回 −1。",
    ),
    (
        "Save the best index. Allow equal values to replace it so that a tie moves the answer to the right.",
        "记录当前最优下标。允许相等的值覆盖它，平局时就会保留更右边的位置。",
    ),
    """static int solve(int[] nums) {
    int best = -1;
    for (int i = 0; i < nums.length; i++) {
        if (best == -1 || nums[i] >= nums[best]) best = i;
    }
    return best;
}""",
    """def solve(nums):
    best = -1
    for i, value in enumerate(nums):
        if best == -1 or value >= nums[best]:
            best = i
    return best""",
    [
        ([[3, 7, 7, 2]], 2, "Use the rightmost of the two sevens.", "取两个 7 中右边的那个。"),
        ([[]], -1, "Return the sentinel without reading an element.", "空列表直接返回约定值，不要访问元素。"),
        ([[-8, -3, -4]], 1, "A maximum can be negative.", "最大值也可能为负。"),
        ([[5]], 0, "The only element has index zero.", "唯一元素的下标是零。"),
        ([[4, 4, 4]], 2, "Every equal value advances the best index.", "每次遇到相等值都应更新下标。"),
    ],
)

exercise(
    ("Unequal pairs", "不等长配对"),
    (
        "Sum absolute differences of paired integers. Pad the shorter list with zeros.",
        "求对应位置整数之差的绝对值之和。较短列表末尾用零补齐。",
    ),
    (
        "Plain zip loses the tail. itertools.zip_longest keeps pairing until both inputs end. Choose fillvalue=0 so every subtraction uses two integers.",
        "普通 zip 会丢掉尾部。itertools.zip_longest 会配对到两个输入都耗尽。设置 fillvalue=0 可以保证每次都用两个整数相减。",
    ),
    """static int solve(int[] a, int[] b) {
    int sum = 0;
    for (int i = 0; i < Math.max(a.length, b.length); i++) {
        int x = i < a.length ? a[i] : 0;
        int y = i < b.length ? b[i] : 0;
        sum += Math.abs(x - y);
    }
    return sum;
}""",
    """def solve(a, b):
    from itertools import zip_longest
    return sum(abs(x - y) for x, y in zip_longest(a, b, fillvalue=0))""",
    [
        ([[2, 4, 6], [3, 5]], 8, "The last pair (6, 0) contributes 6.", "末尾的 (6, 0) 贡献 6。"),
        ([[], []], 0, "Two empty lists contribute zero.", "两个列表都为空时总和为零。"),
        ([[], [2, -3]], 5, "A missing left side contributes zeros.", "左侧缺失的位置补零。"),
        (
            [[-2, 1], [2, -1]],
            6,
            "Apply abs to each difference before adding.",
            "先分别取差的绝对值，再求和。",
        ),
        (
            [[4], [4, 0, 7]],
            7,
            "A zero inside the longer tail does not end iteration.",
            "较长尾部中的零不会终止遍历。",
        ),
    ],
)

exercise(
    ("First safe divisor", "首个有效因数"),
    (
        "Return the first nonzero item dividing target evenly. Return 0 if none exists.",
        "返回列表中首个能整除 target 的非零元素，找不到返回 0。",
    ),
    (
        "Check that the divisor is nonzero before evaluating %. Feed matching numbers to next with a default. It pulls only enough values to find the first match.",
        "在执行 % 前先检查除数是否非零。用带默认值的 next 获取匹配项，找到第一项就停止。",
    ),
    """static int solve(int[] nums, int target) {
    return Arrays.stream(nums)
        .filter(n -> n != 0 && target % n == 0)
        .findFirst().orElse(0);
}""",
    """def solve(nums, target):
    return next((n for n in nums if n != 0 and target % n == 0), 0)""",
    [
        (
            [[0, 5, 3, 2], 12],
            3,
            "Skip zero before dividing. Three qualifies before two.",
            "求余前跳过零。3 比 2 更早满足条件。",
        ),
        ([[], 9], 0, "next needs a fallback when the generator is empty.", "生成器为空时 next 需要默认值。"),
        (
            [[0, 0], 0],
            0,
            "Zero cannot be the divisor, even for a zero target.",
            "即使目标是零，除数也不能是零。",
        ),
        ([[-3, 2], 6], -3, "Keep the sign of the first valid item.", "保留首个合格元素的符号。"),
        ([[4, 5], 0], 4, "Every nonzero integer divides zero.", "任何非零整数都能整除零。"),
    ],
    imports="import java.util.Arrays;",
)

for task in advanced.STRETCH:
    STRETCH.append(task.build(make_lesson))
    CASE_TIPS.append(task.tips)
