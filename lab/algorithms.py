"""Editable Python experiments. Each script receives the JSON input as data."""

import hashlib
from dataclasses import dataclass


@dataclass(frozen=True)
class Example:
    key: str
    title: tuple
    tip: tuple
    view: str
    variable: str
    data: str
    code: str
    focus: str = ""

    @property
    def digest(self):
        return hashlib.sha256((self.code + "\0" + self.data).encode()).hexdigest()


EXAMPLES = [
    Example(
        "binary",
        ("Binary search", "二分查找"),
        (
            "The target must lie between left and right if it exists. Keep the array sorted.",
            "若目标存在，它一定在左右边界之间。请保持数组有序。",
        ),
        "array",
        "nums",
        "[[2, 5, 8, 12, 17, 23, 36, 41, 53], 23]",
        """nums, target = data
left, right = 0, len(nums) - 1
answer = -1

while left <= right:
    mid = (left + right) // 2
    if nums[mid] == target:
        answer = mid
        break
    if nums[mid] < target:
        left = mid + 1
    else:
        right = mid - 1

print(answer)
""",
        "if nums[mid] == target",
    ),
    Example(
        "pairs",
        ("Two pointers", "双指针"),
        (
            "Move the shorter wall inward. The water level is limited by that wall.",
            "向中间移动较短的一侧。水位受较短的一侧限制。",
        ),
        "array",
        "height",
        "[1, 8, 6, 2, 5, 4, 8, 3, 7]",
        """height = data
left, right = 0, len(height) - 1
best = 0

while left < right:
    level = min(height[left], height[right])
    area = (right - left) * level
    best = max(best, area)
    if height[left] < height[right]:
        left += 1
    else:
        right -= 1

print(best)
""",
        "best = max",
    ),
    Example(
        "window",
        ("Sliding window", "滑动窗口"),
        (
            "Add one value on the right and remove the value that leaves the window.",
            "加入右侧元素，移除离开窗口的左侧元素。",
        ),
        "array",
        "nums",
        "[[2, 1, 5, 1, 3, 2, 6, 4], 3]",
        """nums, width = data
if not 1 <= width <= len(nums):
    raise ValueError("1 <= width <= len(nums)")
left = total = 0
best = None

for right, value in enumerate(nums):
    total += value
    if right - left + 1 > width:
        total -= nums[left]
        left += 1
    if right - left + 1 == width:
        best = total if best is None else max(best, total)

print(best)
""",
        "best = total",
    ),
    Example(
        "stack",
        ("Valid brackets", "有效括号"),
        (
            "Push the expected closer. The next closing bracket must match the top.",
            "把期望的右括号入栈。遇到右括号时应匹配栈顶。",
        ),
        "stack",
        "stack",
        '"{[()()]}"',
        """text = data
pairs = {"(": ")", "[": "]", "{": "}"}
stack = []
valid = True

for i, char in enumerate(text):
    if char in pairs:
        stack.append(pairs[char])
    elif not stack or stack.pop() != char:
        valid = False
        break

print(valid and not stack)
""",
        "elif not stack",
    ),
    Example(
        "hash",
        ("Two Sum", "两数之和"),
        (
            "Look up the complement before storing this index to avoid reusing an element.",
            "先查找差值，再保存当前下标，避免重复使用同一个元素。",
        ),
        "map",
        "seen",
        "[[5, 1, 3, 9, 4], 10]",
        """nums, target = data
seen = {}
answer = []

for i, value in enumerate(nums):
    need = target - value
    if need in seen:
        answer = [seen[need], i]
        break
    seen[value] = i

print(answer)
""",
        "answer = [seen",
    ),
    Example(
        "matrix",
        ("Edit distance", "编辑距离"),
        (
            "Each cell gives the cost for two prefixes. Inspect the cells above, left and diagonally above-left.",
            "每格记录两个前缀的最小编辑代价。观察上方、左侧和左上方的格子。",
        ),
        "matrix",
        "dp",
        '["horse", "ros"]',
        """a, b = data
dp = []
for i in range(len(a) + 1):
    dp.append([0] * (len(b) + 1))
    dp[i][0] = i
for j in range(len(b) + 1):
    dp[0][j] = j

for i in range(1, len(a) + 1):
    for j in range(1, len(b) + 1):
        cost = int(a[i - 1] != b[j - 1])
        dp[i][j] = min(dp[i-1][j] + 1,
                       dp[i][j-1] + 1,
                       dp[i-1][j-1] + cost)

print(dp[-1][-1])
""",
        "cost = int",
    ),
    Example(
        "calls",
        ("Recursion", "递归调用"),
        (
            "Each invocation has its own frame. Select a node to revisit that call.",
            "每次调用都有独立的栈帧。选择节点可跳回对应的调用。",
        ),
        "tree",
        "",
        "4",
        """def fib(n):
    if n < 2:
        return n
    a = fib(n - 1)
    b = fib(n - 2)
    return a + b

print(fib(data))
""",
        "return a + b",
    ),
    Example(
        "scratch",
        ("My code", "我的代码"),
        (
            "Use data for the JSON input. Select a recorded variable or the call tree.",
            "用 data 读取 JSON 输入。可选择已记录的变量或调用树。",
        ),
        "array",
        "nums",
        "[9, 4, 6, 1, 7, 2]",
        """nums = data
for end in range(len(nums) - 1, 0, -1):
    for i in range(end):
        if nums[i] > nums[i + 1]:
            nums[i], nums[i + 1] = nums[i + 1], nums[i]
print(nums)
""",
        "nums[i], nums",
    ),
]
BY_KEY = {sample.key: sample for sample in EXAMPLES}
