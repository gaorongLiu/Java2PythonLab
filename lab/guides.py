"""Walkthroughs reference Python events in the shipped paired recordings, before execution."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Stop:
    event: int
    line: int
    text: tuple


@dataclass(frozen=True)
class Guide:
    stops: tuple
    tips: tuple


def guide(events, *cases):
    return Guide(tuple(Stop(i, line, (en, zh)) for i, line, en, zh in events), cases)


GUIDES = [
    # Sum the evens
    guide(
        [
            (
                4,
                4,
                "n is 3, the first value in nums. Both loops bind the element itself. The odd value skips the addition, so total stays at zero.",
                "n 是首个元素 3。两种循环直接取元素值。3 是奇数，跳过加法，total 仍为零。",
            ),
            (
                10,
                5,
                "The highlighted line runs next. Only 8 has been added so far. With n = 4, predict total, then press F10 to check it.",
                "高亮行即将执行。目前只累加了 8。现在 n = 4，先预测 total，再按 F10 验证。",
            ),
            (
                17,
                6,
                "At return, total holds 8 + 4 + 6. The loop kept one running sum. Moving return inside it would stop after the first pass.",
                "返回时 total 等于 8 + 4 + 6。整个循环共用一个累加器。若把 return 缩进循环，首次迭代就会结束。",
            ),
        ],
        (
            "Only 8, 4 and 6 contribute. Check where the sum is initialized.",
            "只有 8、4 和 6 参与求和，检查累加器在哪里初始化。",
        ),
        ("An empty loop still needs a numeric result.", "循环为空时也需要返回数字。"),
        ("Negative even numbers lower the total.", "负偶数会减小总和。"),
        ("When all numbers are odd the accumulator stays unchanged.", "全为奇数时累加器不变。"),
        ("Both copies of 2 count.", "两个 2 都要计入。"),
    ),
    # Integer division
    guide(
        [
            (
                0,
                1,
                "Executing def binds the function name. The body waits for a call. In Java the static method is already available when main starts.",
                "执行 def 将名字绑定到函数，函数体要等调用时才运行。Java 进入 main 时静态方法已经可用。",
            ),
            (
                1,
                4,
                "Python evaluates solve(−7, 3) before print. Imagine −7 on a number line between −9 and −6. Which multiple lies below it?",
                "Python 先计算 solve(−7, 3) 再打印。−7 介于 −9 与 −6 之间，哪个 3 的倍数在它下方？",
            ),
            (
                2,
                2,
                "The quotient is −3 because −7 = 3 × (−3) + 2. Java’s ordinary / would give −2. Math.floorDiv matches // here.",
                "由 −7 = 3 × (−3) + 2 得商 −3。Java 普通的 / 得到 −2，这里 Math.floorDiv 与 // 一致。",
            ),
        ],
        ("For −7 / 3 the floor is one below the truncated result.", "−7 / 3 向下取整比向零截断小一。"),
        ("The return type must be int even for positive inputs.", "即使输入为正也要返回 int。"),
        ("Zero divided by a nonzero number is zero.", "零除以非零数等于零。"),
        ("A negative divisor also makes the quotient negative.", "除数为负也会令商为负。"),
        ("Two negative operands give a positive quotient.", "两个负数相除，商为正。"),
    ),
    # String comparison
    guide(
        [
            (
                2,
                2,
                "The original inputs still have spaces on opposite ends. strip removes boundary whitespace. It leaves spaces inside a word sequence alone.",
                "两个原始输入的空格分别在不同一端。strip 去掉首尾空白，保留文本内部的空格。",
            ),
            (
                3,
                3,
                "left is now 'hello' while a still contains '  Hello'. Strings are immutable. Each normalization produces a value you must use.",
                "left 已是 'hello'，a 仍为 '  Hello'。字符串不可变，需要使用规范化操作返回的值。",
            ),
            (
                4,
                4,
                "left and right have equal contents. Python == plays the role of String.equals here. The expression maps the comparison to integer 1 or 0.",
                "left 与 right 内容相同。这里 Python 的 == 对应 String.equals。条件表达式把比较结果转为整数 1 或 0。",
            ),
        ],
        ("Normalize both strings before comparison.", "先规范化两个字符串再比较。"),
        ("Return integer 0 for different contents.", "内容不同时返回整数 0。"),
        ("Whitespace alone becomes empty text.", "仅含空白的字符串会变为空字符串。"),
        ("Keep the space between a and b.", "保留 a 和 b 之间的空格。"),
        ("A bool compares equal to an int but has a different type.", "布尔值与整数可能相等，但类型不同。"),
    ),
    # Ranges
    guide(
        [
            (
                3,
                3,
                "range(1, 12, 3) describes a sequence without building a list. Its three arguments correspond to the initial value, bound and increment in Java.",
                "range(1, 12, 3) 描述序列，无需创建列表。三个参数对应 Java 循环的初值、边界和增量。",
            ),
            (
                8,
                4,
                "i has advanced to 7. The sum is still 5 because only 1 and 4 have been added. Step once to see 12.",
                "i 已到 7。此时只加过 1 和 4，所以总和仍是 5。前进一步可见 12。",
            ),
            (
                12,
                5,
                "The last value was 10. The next candidate, 13, is past the bound. Changing the limit to 10 would exclude 10 itself.",
                "最后一项为 10，下一项 13 已越界。若把上限改为 10，连 10 本身也不会计入。",
            ),
        ],
        ("Start at 1 and advance by 3, giving 1, 4, 7, 10.", "从 1 开始步长为 3，依次得到 1、4、7、10。"),
        ("The start equals the excluded stop.", "起点恰好等于被排除的终点。"),
        ("Only 1 is below 4 in this sequence.", "本序列中只有 1 小于 4。"),
        ("The last included value is 7.", "最后计入的是 7。"),
        ("A positive stride cannot descend to −1.", "正步长不能向下到达 −1。"),
    ),
    # Lists and copies
    guide(
        [
            (
                2,
                2,
                "Assignment would create a second name for nums. Calling copy creates a separate outer list, just as the Java loop builds a new container.",
                "直接赋值会给 nums 增加一个别名。copy 创建独立的外层列表，对应 Java 循环创建的新容器。",
            ),
            (
                3,
                3,
                "The two lists look identical before append. Predict which length will change. append mutates its receiver and returns None.",
                "执行 append 前两个列表看起来相同。预测哪个长度会改变。append 修改接收者并返回 None。",
            ),
            (
                4,
                4,
                "copy now has three entries while nums has two. For nested lists the inner objects would still be shared. Try Matrix aliases in Coach.",
                "copy 现在有三个元素，nums 仍有两个。若元素是嵌套列表，内层对象仍共享。可试试教练里的矩阵别名题。",
            ),
        ],
        (
            "Read the length from the original list after appending to its copy.",
            "向副本追加后，从原列表读取长度。",
        ),
        ("The original empty list must keep length zero.", "空列表原件长度应保持为零。"),
        ("Appending a duplicate still increases the copy’s length.", "追加重复值也会增加副本长度。"),
        (
            "Return one string with a space before the original length.",
            "返回一个字符串，在原长度前留一个空格。",
        ),
    ),
    # Maps
    guide(
        [
            (
                4,
                4,
                "The first key is 'b'. get returns its fallback 0 without inserting anything. Assignment writes the first count, 1.",
                "首个键为 'b'。get 返回默认值 0，此时不会插入键。赋值才会写入首次计数 1。",
            ),
            (
                10,
                4,
                "The second 'a' finds a stored count of 1. Read, add one and store back under the same key. The dictionary still has three keys.",
                "第二个 'a' 读到已有计数 1。加一后写回同一个键，字典仍只有三个键。",
            ),
            (
                16,
                5,
                "max examines the counts 1, 3 and 2. Without values() it would compare characters instead. default=0 covers the empty dictionary.",
                "max 比较计数 1、3、2。省略 values() 就会比较字符。default=0 处理空字典。",
            ),
        ],
        (
            "Track how often each character, including a, appears.",
            "统计 a 的出现次数，注意它与键总数是不同概念。",
        ),
        ("max needs a default on empty input.", "空输入上 max 需要默认值。"),
        ("Distinct characters tie at one occurrence each.", "每个不同字符都只出现一次。"),
        ("Spaces count as characters too.", "空格也参与计数。"),
        ("Use each whole character as a dictionary key.", "把每个完整字符用作键。"),
    ),
    # Sets
    guide(
        [
            (
                1,
                5,
                "The call supplies five positions, including two 2s and two 7s. Predict the number of distinct values before entering solve.",
                "调用传入五个位置，其中 2 和 7 都重复出现。进入 solve 前先预测不同值的个数。",
            ),
            (
                2,
                2,
                "set(nums) performs the insertions made explicit by Java’s add loop. Equal integers occupy one entry in the new collection.",
                "set(nums) 完成 Java 中显式 add 循环的插入操作。相等整数在新集合中只占一个条目。",
            ),
            (
                3,
                3,
                "seen contains three values. Its displayed order is incidental. If first occurrence order matters, consider dict.fromkeys(nums).",
                "seen 有三个值。显示出来的顺序没有保证。如果要保持首次出现的顺序，可考虑 dict.fromkeys(nums)。",
            ),
        ],
        ("Keep one representative of each of 2, 7 and 4.", "2、7、4 各计一次。"),
        ("The empty set has length zero.", "空集合长度为零。"),
        ("Zero is a distinct integer even though it is falsy.", "零虽然为假值，仍是一个独立整数。"),
        ("Any number of equal values gives one distinct value.", "任意多个相等的值只算一个不同值。"),
    ),
    # Slicing
    guide(
        [
            (
                0,
                1,
                "Defining solve creates the function. Its slice runs only after a string has been passed in. Watch the frame name change on the next two stops.",
                "定义 solve 时只创建函数。传入字符串后才执行切片。留意后两个停靠点的栈帧名称变化。",
            ),
            (
                1,
                4,
                "The input 'orbit' has indices 0 through 4. To read backwards, start at index 4. A negative step supplies that default starting position.",
                "输入 'orbit' 的下标为 0 到 4。逆向读取从下标 4 开始，负步长会选择这个默认起点。",
            ),
            (
                2,
                2,
                "With step −1, omitted bounds include index 0. An explicit stop of 0 would drop the 'o'. The original string stays unchanged.",
                "步长为 −1 且省略边界时会包含下标 0。显式写终点 0 会丢掉 'o'。原字符串保持不变。",
            ),
        ],
        ("The first character becomes the last.", "原来的首字符变为末字符。"),
        ("Slicing an empty string is valid.", "空字符串也可以切片。"),
        ("Reverse spaces and punctuation along with letters.", "空格、标点和字母一起反转。"),
        ("Process characters directly without encoding to bytes.", "直接处理字符，无需转成字节。"),
    ),
    # Parameters and returns
    guide(
        [
            (
                1,
                5,
                "The call passes 42, 1 and 10 in order. Python binds them to x, lo and hi. The annotations document the expected types without converting the values.",
                "实参 42、1、10 按顺序绑定到 x、lo、hi。类型注解记录预期类型，不会转换传入的值。",
            ),
            (
                2,
                2,
                "min(x, hi) applies just the upper bound. With x = 42 the result will be 10. A value below lo would pass this step unchanged.",
                "min(x, hi) 只处理上界。x 为 42 时结果将是 10。小于 lo 的值则会原样通过。",
            ),
            (
                3,
                3,
                "capped now holds 10. max(lo, capped) applies the lower bound. When lo ≤ hi, any value already inside the interval survives both operations.",
                "capped 现在是 10。max(lo, capped) 再处理下界。当 lo ≤ hi 时，区间内的值在两步中都保持不变。",
            ),
        ],
        ("First enforce the upper bound.", "先应用上界。"),
        ("A value below lo must rise to lo.", "小于 lo 的值应提升到 lo。"),
        ("An interior value needs no change.", "区间内的值无需改变。"),
        ("Equal bounds permit one result.", "两个边界相等时只有一个合法结果。"),
    ),
    # Exceptions
    guide(
        [
            (
                3,
                3,
                "int('oops') cannot produce a number. Predict whether the return completes. A failed expression interrupts the return and transfers control to a handler.",
                "int('oops') 无法产生数字。预测 return 能否完成。表达式失败会打断返回并转入异常处理。",
            ),
            (
                4,
                4,
                "Python checks whether ValueError matches the failure. This is the same decision Java makes with NumberFormatException for invalid text.",
                "Python 判断 ValueError 能否匹配本次异常。Java 解析无效文本时会用 NumberFormatException 做类似的判断。",
            ),
            (
                5,
                5,
                "The fallback is used only on failure. A successful conversion of '0' returns 0 directly. Writing int(text) or fallback would silently change that answer.",
                "只有失败时才用备用值。成功转换 '0' 应直接返回 0。写成 int(text) or fallback 会悄悄改变结果。",
            ),
        ],
        ("Catch a malformed number and return the provided fallback.", "捕获格式错误，并返回传入的备用值。"),
        ("Allow leading whitespace and a minus sign.", "允许前导空白和负号。"),
        ("A decimal string fails direct integer parsing.", "小数字符串不能直接按整数解析。"),
        ("Zero is a successful parse, even though it is falsy.", "零虽然为假值，却是成功解析的结果。"),
    ),
    # Classes
    guide(
        [
            (
                6,
                3,
                "Inside __init__, self refers to the new object. Its attributes are still empty. Assigning self.value stores start on this particular instance.",
                "进入 __init__ 后 self 指向新对象，此时属性仍为空。给 self.value 赋值会将 start 保存到当前实例。",
            ),
            (
                7,
                7,
                "Back in solve, c holds an object with value 3. Java uses a field declared on Counter. Python created the attribute during initialization.",
                "回到 solve，c 指向 value 为 3 的对象。Java 在 Counter 中声明字段，Python 在初始化时创建属性。",
            ),
            (
                8,
                8,
                "The same object now has value 7. A second name bound to c would observe this update too. A fresh Counter(3) would have its own value.",
                "同一对象的 value 现为 7。指向 c 的另一个名字也能看到更新。新建的 Counter(3) 会拥有自己的值。",
            ),
        ],
        ("Initialize from start, then update the instance attribute.", "用 start 初始化，再更新实例属性。"),
        ("A negative delta can decrease the value below zero.", "负增量可以使数值降至零以下。"),
        ("Opposite values cancel exactly.", "相反数相加正好为零。"),
        ("Each call should create an independent counter.", "每次调用都应该创建独立计数器。"),
    ),
    # Recursion
    guide(
        [
            (
                3,
                4,
                "The frame for n = 5 waits for solve(4). The assignment to smaller cannot finish yet. Each recursive call gets its own n.",
                "n 为 5 的栈帧正在等待 solve(4)。此时还无法给 smaller 赋值。每层递归都有独立的 n。",
            ),
            (
                11,
                3,
                "At n = 1 the base case returns 1. No further call is needed. Starting at 0 takes this same branch and gives 0! = 1.",
                "n 为 1 时基准条件返回 1，无需继续调用。从 0 开始也走这一分支，得到 0! = 1。",
            ),
            (
                15,
                5,
                "The waiting frame for 5 resumes with smaller = 24. It returns 5 × 24. The work after the recursive call is why each frame must remember its own n.",
                "等待中的栈帧参数 n = 5，恢复时 smaller 为 24，返回 5 × 24。递归返回后还要相乘，因此每层都要保留自己的 n。",
            ),
        ],
        ("Multiply by the value returned from the smaller problem.", "用较小问题返回的值参与乘法。"),
        ("Zero factorial is the empty product, 1.", "零的阶乘是空乘积，等于 1。"),
        ("The base case should finish immediately at one.", "输入为 1 时基准条件应立即结束递归。"),
        ("Check that all factors down to 2 are included.", "检查是否乘到了 2 为止的所有因子。"),
    ),
    # Comprehensions
    guide(
        [
            (
                2,
                2,
                "Read the comprehension in execution order. Take n from nums, test n > 0, then evaluate n * n for the surviving item.",
                "按执行顺序理解推导式。先从 nums 取出 n，判断 n > 0，通过后才计算 n * n。",
            ),
            (
                5,
                2,
                "The comprehension frame has reached n = 2. The preceding −1 failed the filter. Squaring before filtering would have incorrectly admitted 1.",
                "推导式栈帧已经取到 n = 2。前面的 −1 被筛掉了。如果先平方再判断正负，就会误收 1。",
            ),
            (
                8,
                3,
                "Back in solve, squares is [4, 9]. The task requests a string, so str converts the list. Printing a list and returning its text are different operations.",
                "回到 solve，squares 是 [4, 9]。题目要求字符串，因此调用 str。打印列表和返回列表文本是两种操作。",
            ),
        ],
        ("Filter original values before squaring them.", "先按原值筛选再平方。"),
        ("The expected empty result is the string '[]'.", "空结果应为字符串 '[]'。"),
        ("Preserve both copies of the same square.", "保留重复出现的平方值。"),
        ("A strictly positive number must exceed zero.", "正数必须严格大于零。"),
    ),
    # enumerate
    guide(
        [
            (
                3,
                3,
                "enumerate produces (0, 9) first. Unpacking binds i and value separately. Compare the value with zero and keep the index for the return.",
                "enumerate 首先产生 (0, 9)。解包分别绑定 i 和 value。判断值是否小于零，保留下标用于返回。",
            ),
            (
                7,
                3,
                "i is 2 while value is −1. The negative value signals a match. Returning value itself would collide with the missing-result sentinel.",
                "i 为 2，value 为 −1。负值说明匹配成功。直接返回值本身会和未找到时的标记混淆。",
            ),
            (
                8,
                4,
                "Returning index 2 ends the search before the trailing zero. The final return −1 runs only when every item has been examined without a match.",
                "返回下标 2 后不会检查末尾的零。只有全部检查后仍无匹配，才会执行最后的 return −1。",
            ),
        ],
        ("The first negative value is at the third position, index 2.", "首个负数位于第三个位置，下标是 2。"),
        ("Provide a result even when the loop never starts.", "即使循环没有开始也应返回结果。"),
        ("Index 0 must survive any fallback logic.", "不要用备用逻辑覆盖合法下标 0。"),
        ("Zero does not satisfy a strict less-than test.", "零不满足严格小于零的条件。"),
    ),
    # zip
    guide(
        [
            (
                4,
                4,
                "zip has yielded (2, 3). Java uses a shared index up to the shorter length. Here unpacking directly provides the two operands.",
                "zip 产生了 (2, 3)。Java 使用同一下标并以较短长度为界，这里通过解包直接取得两个操作数。",
            ),
            (
                6,
                4,
                "The first product contributed 6. Now x = 4 and y = 5. The next update adds 20 to the existing total.",
                "第一对的乘积贡献了 6。现在 x = 4、y = 5，下一步将在已有总和上加 20。",
            ),
            (
                8,
                5,
                "The second list is exhausted, so 6 has no partner. Default zip stops here. strict=True would raise ValueError when the mismatch is reached.",
                "第二个列表已经耗尽，6 无法配对。默认 zip 在这里停止。使用 strict=True 时，检测到长度不同时会抛出 ValueError。",
            ),
        ],
        ("Multiply only the first two pairs.", "只计算前两对的乘积。"),
        ("An empty side yields no pairs.", "一侧为空时没有配对。"),
        ("The left input can be shorter too.", "左侧输入也可能更短。"),
        ("Keep the sign of each product.", "保留每个乘积的符号。"),
    ),
    # Lazy evaluation
    guide(
        [
            (
                2,
                2,
                "The generator supplies one comparison at a time to any. A list comprehension would build all the booleans before any could inspect the first one.",
                "生成器逐个向 any 提供比较结果。若使用列表推导式，any 检查第一项前就必须算完所有布尔值。",
            ),
            (
                4,
                2,
                "The first candidate, 3, falls below 5. any requests another value. Several generator operations share this source line, so a step need not equal one item.",
                "第一项 3 小于 5，any 会继续取值。多个生成器操作共用这一行源码，因此一次单步不一定对应一个元素。",
            ),
            (
                5,
                3,
                "The 7 satisfied the predicate. found is True and the last 1 was never tested. Java’s anyMatch stops early for the same reason.",
                "7 满足条件，found 为 True，最后的 1 未被检查。Java 的 anyMatch 也会在首次匹配时提前停止。",
            ),
        ],
        ("A single value above the limit suffices.", "只要有一个数超过阈值即可。"),
        ("any on an empty input is false.", "对空输入调用 any 得到假。"),
        ("Equality with the threshold is insufficient.", "等于阈值不算超过。"),
        (
            "Compare signed values directly, including negative limits.",
            "直接比较带符号的数值，阈值也可以是负数。",
        ),
    ),
]
