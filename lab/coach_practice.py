"""Prediction exercises and refactoring tasks. Test vectors contain only built-in data."""

from dataclasses import dataclass
from textwrap import indent


@dataclass(frozen=True)
class Pitfall:
    title: tuple
    tip: tuple
    original: str
    revised: str
    before: str
    after: str


PITFALLS = [
    Pitfall(
        ("Index zero", "下标为零"),
        (
            "get returns 0 here. Membership still succeeds because the key exists.",
            "get 返回 0，但键存在，所以成员判断为真。",
        ),
        "seen = {6: 0}\nprint(bool(seen.get(6)))",
        "seen = {6: 0}\nprint(6 in seen)",
        "False",
        "True",
    ),
    Pitfall(
        ("Identity", "身份与相等"),
        (
            "Two lists can hold the same values while occupying separate objects.",
            "两个列表的内容可以相同，但属于不同对象。",
        ),
        "a = [1]\nb = [1]\nprint(a is b)",
        "a = [1]\nb = [1]\nprint(a == b)",
        "False",
        "True",
    ),
    Pitfall(
        ("Shared defaults", "共享默认值"),
        (
            "The list default is evaluated once. Allocate a fresh list inside the function.",
            "列表默认值只求值一次。在函数内部创建新列表。",
        ),
        "def add(x, bag=[]):\n    bag.append(x)\n    return bag\n\nadd(1)\nprint(add(2))",
        "def add(x, bag=None):\n    if bag is None:\n        bag = []\n    bag.append(x)\n    return bag\n\nadd(1)\nprint(add(2))",
        "[1, 2]",
        "[2]",
    ),
    Pitfall(
        ("Matrix aliases", "矩阵别名"),
        (
            "Repetition copies references to a row. A comprehension constructs separate rows.",
            "重复操作复制行引用。推导式可以为每行创建独立列表。",
        ),
        "grid = [[0] * 2] * 2\ngrid[0][0] = 7\nprint(grid)",
        "grid = [[0] * 2 for _ in range(2)]\ngrid[0][0] = 7\nprint(grid)",
        "[[7, 0], [7, 0]]",
        "[[7, 0], [0, 0]]",
    ),
    Pitfall(
        ("Shallow copies", "浅拷贝"),
        (
            "A shallow copy keeps the nested list shared. Copy each row for this structure.",
            "浅拷贝仍共享内层列表。此处可逐行复制。",
        ),
        "a = [[1]]\nb = a.copy()\nb[0].append(2)\nprint(a)",
        "a = [[1]]\nb = [row.copy() for row in a]\nb[0].append(2)\nprint(a)",
        "[[1, 2]]",
        "[[1]]",
    ),
    Pitfall(
        ("Division", "负数除法"),
        (
            "// floors the quotient. Java integer division truncates toward zero. Choose the rounding rule explicitly.",
            "// 对商向下取整，Java 整数除法向零截断。请明确所需的舍入规则。",
        ),
        "print(-7 // 3)",
        "print(-(7 // 3))",
        "-3",
        "-2",
    ),
    Pitfall(
        ("Remainders", "余数"),
        (
            "Python's remainder takes the divisor's sign. The second expression models Java for these operands.",
            "Python 的余数与除数同号。后一个表达式模拟本例的 Java 结果。",
        ),
        "print(-7 % 3)",
        "print(-(7 % 3))",
        "2",
        "-1",
    ),
    Pitfall(
        ("Removing items", "遍历中删除"),
        (
            "Removing an item shifts the next one past the iterator. A new list avoids skipped entries.",
            "删除元素后，下一个元素会移到已遍历的位置。用新列表避免跳过元素。",
        ),
        "xs = [2, 4, 1]\nfor n in xs:\n    if n % 2 == 0:\n        xs.remove(n)\nprint(xs)",
        "xs = [2, 4, 1]\nprint([n for n in xs if n % 2])",
        "[4, 1]",
        "[1]",
    ),
    Pitfall(
        ("In-place sort", "原地排序"),
        (
            "list.sort mutates the list and returns None. sorted creates a new list.",
            "list.sort 原地修改并返回 None。sorted 创建新列表。",
        ),
        "a = [3, 1]\nprint(a.sort())",
        "a = [3, 1]\nprint(sorted(a))",
        "None",
        "[1, 3]",
    ),
    Pitfall(
        ("Late binding", "延迟绑定"),
        (
            "The lambdas look up the current i when called. Capture each value in a default argument.",
            "lambda 调用时才读取 i。用默认参数捕获每轮的值。",
        ),
        "fs = [lambda: i for i in range(3)]\nprint(fs[0]())",
        "fs = [lambda i=i: i for i in range(3)]\nprint(fs[0]())",
        "2",
        "0",
    ),
    Pitfall(
        ("Iterator reuse", "重复使用迭代器"),
        (
            "sum consumes a generator. Store a list if two passes are required.",
            "sum 会耗尽生成器。需要重复遍历时可保存为列表。",
        ),
        "xs = (i for i in range(4))\nsum(xs)\nprint(sum(xs))",
        "xs = list(range(4))\nsum(xs)\nprint(sum(xs))",
        "0",
        "6",
    ),
    Pitfall(
        ("Empty fallback", "空值回退"),
        (
            "or replaces all falsy values. Check for None when zero is meaningful.",
            "or 会替换所有假值。零有效时应判断是否为 None。",
        ),
        "limit = 0\nprint(limit or 10)",
        "limit = 0\nprint(10 if limit is None else limit)",
        "10",
        "0",
    ),
    Pitfall(
        ("Hidden errors", "被隐藏的异常"),
        (
            "Catching everything can silently retain an old value. Handle the expected parsing error.",
            "捕获全部异常可能悄悄保留旧值。明确处理预期的解析错误。",
        ),
        'n = 8\ntry:\n    n = int("bad")\nexcept Exception:\n    pass\nprint(n)',
        'try:\n    n = int("bad")\nexcept ValueError:\n    n = 0\nprint(n)',
        "8",
        "0",
    ),
    Pitfall(
        ("Integer precision", "整数精度"),
        (
            "The true division step first creates a float and can lose low bits. Use integer arithmetic here.",
            "真除法先生成浮点数，可能丢失低位。本例可使用整数运算。",
        ),
        "print(int((2**53 + 1) / 1))",
        "print((2**53 + 1) // 1)",
        "9007199254740992",
        "9007199254740993",
    ),
    Pitfall(
        ("Rebinding", "重新绑定"),
        (
            "+= mutates this list in place. + constructs another list, leaving the alias unchanged.",
            "这里 += 原地修改列表，+ 生成新列表，别名仍指向原对象。",
        ),
        "a = [1]\nb = a\na += [2]\nprint(b)",
        "a = [1]\nb = a\na = a + [2]\nprint(b)",
        "[1, 2]",
        "[1]",
    ),
]


@dataclass(frozen=True)
class Challenge:
    title: tuple
    tip: tuple
    goal: str
    start: str
    solution: str
    cases: list

    def script(self, answer=False):
        return "def solve(nums):\n" + indent(self.solution if answer else self.start, "    ") + "\n"


CHALLENGES = [
    Challenge(
        ("Double the evens", "偶数翻倍"),
        (
            "Use a list comprehension to double only even numbers. Preserve their order.",
            "用列表推导式把偶数翻倍，保持相对顺序。",
        ),
        "ListComp",
        "result = []\nfor i in range(len(nums)):\n    if nums[i] % 2 == 0:\n        result.append(nums[i] * 2)\nreturn result",
        "return [n * 2 for n in nums if n % 2 == 0]",
        [([1, 2, 3, 4], [4, 8]), ([], []), ([-2, 0, 5], [-4, 0]), ([2, 2], [4, 4])],
    ),
    Challenge(
        ("Count values", "统计频次"),
        (
            "Return a plain dictionary. Use Counter to collect frequencies.",
            "用 Counter 统计频次，返回普通字典。",
        ),
        "Counter",
        "out = {}\nfor n in nums:\n    out[n] = out.get(n, 0) + 1\nreturn out",
        "from collections import Counter\nreturn dict(Counter(nums))",
        [([1, 1, 2], {1: 2, 2: 1}), ([], {}), ([0, -2, 0], {0: 2, -2: 1}), ([3], {3: 1})],
    ),
    Challenge(
        ("Sum of squares", "平方和"),
        (
            "Use sum with a generator to avoid an intermediate list.",
            "用 sum 和生成器求平方和，避免中间列表。",
        ),
        "GeneratorExp",
        "total = 0\nfor x in nums:\n    total += x*x\nreturn total",
        "return sum(x*x for x in nums)",
        [([2, 3], 13), ([], 0), ([-2, 0], 4), ([1, 1], 2)],
    ),
    Challenge(
        ("Any negative", "是否有负数"),
        ("Use any to stop at the first negative number.", "用 any 在首个负数处停止。"),
        "any",
        "for n in nums:\n    if n < 0:\n        return True\nreturn False",
        "return any(n < 0 for n in nums)",
        [([1, -2], True), ([], False), ([0], False), ([-1, 2], True)],
    ),
    Challenge(
        ("All positive", "全部为正"),
        ("Use all to require every value to be above zero.", "用 all 判断所有值是否大于零。"),
        "all",
        "for n in nums:\n    if n <= 0:\n        return False\nreturn True",
        "return all(n > 0 for n in nums)",
        [([1, 3], True), ([], True), ([2, 0], False), ([-1], False)],
    ),
    Challenge(
        ("Zero positions", "零的下标"),
        ("Use enumerate to collect indices containing zero.", "用 enumerate 取得所有零的下标。"),
        "enumerate",
        "out = []\nfor i in range(len(nums)):\n    if nums[i] == 0:\n        out.append(i)\nreturn out",
        "return [i for i, n in enumerate(nums) if n == 0]",
        [([0, 1, 0], [0, 2]), ([], []), ([1], []), ([0], [0])],
    ),
    Challenge(
        ("Adjacent sums", "相邻和"),
        ("Use zip to pair each number with its successor.", "用 zip 将每个数和后一个数配对求和。"),
        "zip",
        "out = []\nfor i in range(len(nums) - 1):\n    out.append(nums[i] + nums[i+1])\nreturn out",
        "return [a + b for a, b in zip(nums, nums[1:])]",
        [([1, 2, 4], [3, 6]), ([], []), ([5], []), ([-2, 2], [0])],
    ),
    Challenge(
        ("Reverse copy", "反向复制"),
        (
            "Make a reversed list with a slice. Leave the input untouched.",
            "用切片返回逆序列表，保持输入不变。",
        ),
        "Slice",
        "out = []\nfor x in nums:\n    out.insert(0, x)\nreturn out",
        "return nums[::-1]",
        [([2, 3], [3, 2]), ([], []), ([0], [0]), ([4, 1, 4], [4, 1, 4])],
    ),
    Challenge(
        ("Unique count", "不同值数量"),
        ("Use set to count distinct numbers.", "用 set 统计不同数值的数量。"),
        "set",
        "out = []\nfor x in nums:\n    if x not in out:\n        out.append(x)\nreturn len(out)",
        "return len(set(nums))",
        [([3, 2, 3], 2), ([], 0), ([0, 0], 1), ([-1, 0, 1], 3)],
    ),
    Challenge(
        ("Stable unique", "保序去重"),
        ("Use dict.fromkeys to preserve first occurrences.", "用 dict.fromkeys 按首次出现的顺序去重。"),
        "fromkeys",
        "out = []\nfor x in nums:\n    if x not in out:\n        out.append(x)\nreturn out",
        "return list(dict.fromkeys(nums))",
        [([4, 2, 4], [4, 2]), ([], []), ([0], [0]), ([3, 3, 2, 3], [3, 2])],
    ),
    Challenge(
        ("Join numbers", "数字拼接"),
        ("Use join to make a comma-separated string.", "用 join 把数字拼成逗号分隔的字符串。"),
        "join",
        "text = ''\nfor n in nums:\n    if text:\n        text += ','\n    text += str(n)\nreturn text",
        "return ','.join(str(n) for n in nums)",
        [([1, 2], "1,2"), ([], ""), ([-2], "-2"), ([0, 0], "0,0")],
    ),
    Challenge(
        ("Square lookup", "平方映射"),
        ("Use a dictionary comprehension to map numbers to their squares.", "用字典推导式把数映射到平方值。"),
        "DictComp",
        "out = {}\nfor n in nums:\n    out[n] = n*n\nreturn out",
        "return {n: n*n for n in nums}",
        [([1, 3], {1: 1, 3: 9}), ([], {}), ([-2], {-2: 4}), ([2, 2], {2: 4})],
    ),
    Challenge(
        ("Sort by distance", "按距离排序"),
        (
            "Use sorted with key=abs. Preserve ties and the original list.",
            "用 sorted 和 key=abs 按绝对值排序，保留并列顺序与输入。",
        ),
        "sorted",
        "out = nums.copy()\nout.sort(key=abs)\nreturn out",
        "return sorted(nums, key=abs)",
        [([5, -1, 2], [-1, 2, 5]), ([], []), ([2, -2], [2, -2]), ([-3, 0], [0, -3])],
    ),
    Challenge(
        ("Maximum or zero", "最大值"),
        ("Use max with an empty-input default of zero.", "用 max 求最大值，空输入返回零。"),
        "max",
        "if not nums:\n    return 0\nbest = nums[0]\nfor x in nums:\n    if x > best:\n        best = x\nreturn best",
        "return max(nums, default=0)",
        [([-8, -2], -2), ([], 0), ([0], 0), ([1, 7, 3], 7)],
    ),
    Challenge(
        ("First odd", "首个奇数"),
        (
            "Use next with a default of None when no odd number exists.",
            "用 next 取首个奇数，没有则返回 None。",
        ),
        "next",
        "for x in nums:\n    if x % 2:\n        return x\nreturn None",
        "return next((x for x in nums if x % 2), None)",
        [([2, 5, 3], 5), ([], None), ([4, 0], None), ([-1], -1)],
    ),
    Challenge(
        ("Flatten rows", "展开矩阵"),
        ("Use a nested list comprehension to flatten one level.", "用嵌套列表推导式展开一层。"),
        "ListComp",
        "out = []\nfor row in nums:\n    for n in row:\n        out.append(n)\nreturn out",
        "return [n for row in nums for n in row]",
        [([[1], [2, 3]], [1, 2, 3]), ([], []), ([[], [1]], [1]), ([[], []], [])],
    ),
    Challenge(
        ("Even count", "偶数个数"),
        ("Use sum to count even values.", "用 sum 统计偶数个数。"),
        "sum",
        "count = 0\nfor x in nums:\n    if x % 2 == 0:\n        count += 1\nreturn count",
        "return sum(x % 2 == 0 for x in nums)",
        [([2, 3, 4], 2), ([], 0), ([-2, 0], 2), ([1, 3], 0)],
    ),
    Challenge(
        ("Transpose", "矩阵转置"),
        ("Use zip with unpacking to transpose a rectangular matrix.", "用 zip 和解包转置矩阵。"),
        "zip",
        "if not nums:\n    return []\nout = []\nfor j in range(len(nums[0])):\n    out.append([row[j] for row in nums])\nreturn out",
        "return [list(col) for col in zip(*nums)]",
        [([[1, 2], [3, 4]], [[1, 3], [2, 4]]), ([], []), ([[1], [2]], [[1, 2]]), ([[]], [])],
    ),
    Challenge(
        ("Shortest word", "最短单词"),
        (
            "Use min with key=len. Return an empty string for empty input.",
            "用 min 和 key=len 找首个最短单词，空输入返回空字符串。",
        ),
        "min",
        "if not nums:\n    return ''\nword = nums[0]\nfor x in nums:\n    if len(x) < len(word):\n        word = x\nreturn word",
        "return min(nums, key=len, default='')",
        [(["go", "python"], "go"), ([], ""), (["aa", "bb"], "aa"), (["a", ""], "")],
    ),
    Challenge(
        ("Rotate left", "左移一位"),
        (
            "Use slicing to move the first element to the end without mutating the input.",
            "用切片将首项移到最后，保持输入不变。",
        ),
        "Slice",
        "out = nums.copy()\nif out:\n    out.append(out.pop(0))\nreturn out",
        "return nums[1:] + nums[:1]",
        [([1, 2, 3], [2, 3, 1]), ([], []), ([2], [2]), ([1, 1], [1, 1])],
    ),
]

DEMO_CALL = "\nprint(solve([3, 8, 4, 7, 6]))\n"
DEMO = CHALLENGES[0].script() + DEMO_CALL
