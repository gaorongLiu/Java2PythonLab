"""Direct ports, semantic differences and runnable experiments in Code Coach."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Port:
    source: str
    tradeoff: tuple
    experiment: tuple


PORTS = {
    "Stream filters": Port(
        """xs = [1, 2, 3, 4]
selected = filter(lambda x: x % 2 == 0, xs)
mapped = map(lambda x: x * 2, selected)
print(list(mapped))""",
        (
            "filter and map stay lazy until list consumes them. A comprehension builds a reusable list in one expression.",
            "filter 和 map 延迟到 list 取值时才计算。列表推导式用一个表达式构造可复用的列表。",
        ),
        (
            "Print list(mapped) a second time. Compare the exhausted iterator with the stored list.",
            "再次打印 list(mapped)，对比耗尽的迭代器与保存好的列表。",
        ),
    ),
    "Map lookup": Port(
        """mapping = {"id": 0}
if "id" in mapping:
    value = mapping["id"]
else:
    value = -1
print(value)""",
        (
            "A branch makes the missing-key policy explicit. get combines the two paths for a cheap default. Both preserve zero.",
            "分支显式处理缺失键。默认值开销较小时可用 get 合并两条路径。两者都保留零。",
        ),
        (
            "Try mapping.get('id') or -1. Why does a present key now take the fallback path?",
            "尝试 mapping.get('id') or -1。为什么存在的键也使用了备用值？",
        ),
    ),
    "Frequency maps": Port(
        """counts = {}
for word in ["a", "b", "a"]:
    counts[word] = counts.get(word, 0) + 1
print(counts["a"])""",
        (
            "The loop exposes the increment and accepts custom weights. Counter supplies frequency operations and a zero default for missing items.",
            "循环便于定制每次增加的权重。Counter 提供频次操作，读取缺失项时返回零。",
        ),
        (
            "Read counts['z'] in each version. Does either lookup insert a new key?",
            "两版都读取 counts['z']。哪种查询会插入新键？",
        ),
    ),
    "Grouping": Port(
        """groups = {}
for n in [2, 3, 4]:
    key = n % 2
    if key not in groups:
        groups[key] = []
    groups[key].append(n)
print(groups[0])""",
        (
            "The branch initializes each bucket once. defaultdict(list) moves the rule to construction. A missing subscript read can now change the dictionary.",
            "显式分支只初始化每个桶一次。defaultdict(list) 在构造时设定规则，读取缺失下标也可能修改字典。",
        ),
        (
            "Compare len(groups) before and after groups[7]. Repeat with groups.get(7) on a fresh mapping.",
            "比较读取 groups[7] 前后的长度。重建映射再试 groups.get(7)。",
        ),
    ),
    "Optional values": Port(
        """def or_else(value, fallback):
    if value is None:
        return fallback
    return value

tag = None
print(or_else(tag, "guest"))""",
        (
            "A helper names a common fallback policy. An inline None check keeps a one-off decision near the value.",
            "辅助函数可以为通用备用策略命名。只用一次时，内联判断更贴近实际值。",
        ),
        (
            "Use an empty tag. Would or 'guest' erase an intentional blank label?",
            "把标签改为空字符串。or 'guest' 会覆盖有意留空的标签吗？",
        ),
    ),
    "Interfaces": Port(
        """from abc import ABC, abstractmethod

class Named(ABC):
    @abstractmethod
    def name(self): ...

class Item(Named):
    def name(self):
        return "lab"

print(Item().name())""",
        (
            "An abstract base class can block construction of an incomplete subclass. A Protocol lets unrelated classes satisfy a contract by shape.",
            "抽象基类可以阻止缺少实现的子类实例化。协议允许无继承关系的类按结构满足约定。",
        ),
        (
            "Replace Item.name with pass in the class body. Compare when each program first reports a missing method.",
            "把 Item 的类体改为 pass。比较两版首次报告缺少方法的时机。",
        ),
    ),
    "Data records": Port(
        """class Point:
    def __init__(self, x, y):
        self._x = x
        self._y = y
    def x(self):
        return self._x
    def y(self):
        return self._y

p = Point(2, 3)
print(p.x() + p.y())""",
        (
            "Accessors preserve the Java call sites. The dataclass also generates equality and a representation. This hand-written class keeps identity equality.",
            "访问器保留 Java 调用形式。数据类还会生成相等比较和显示形式，这个手写类默认按对象身份比较。",
        ),
        (
            "Compare Point(2, 3) == Point(2, 3). Which class would work as a coordinate key?",
            "比较 Point(2, 3) == Point(2, 3)。哪种类适合用作坐标键？",
        ),
    ),
    "Resource lifetime": Port(
        """from io import StringIO
stream = StringIO("42")
try:
    print(int(stream.read()))
finally:
    stream.close()""",
        (
            "finally gives the caller explicit control of cleanup. with hands that responsibility to the context manager, including exceptional exits.",
            "finally 让调用方显式清理。with 把责任交给上下文管理器，异常退出时也会执行。",
        ),
        (
            "Change '42' to 'bad'. Catch ValueError outside the block and inspect stream.closed.",
            "把 '42' 改为 'bad'，在块外捕获 ValueError 并查看 stream.closed。",
        ),
    ),
    "Lazy iteration": Port(
        """values = []
for n in range(1, 4):
    values.append(2 * n)
it = iter(values)
next(it)
print(next(it))""",
        (
            "Building the list pays for every element up front. A generator keeps its frame and produces only the requested prefix.",
            "构造列表会预先计算全部元素。生成器保留栈帧，只产生被请求的前缀。",
        ),
        (
            "Print n before append or yield. With two next calls, how many values does each version compute?",
            "在 append 或 yield 前打印 n。只调用两次 next 时，两版各计算多少个值？",
        ),
    ),
    "Lambda functions": Port(
        """class Square:
    def apply_as_int(self, x):
        return x * x

operation = Square()
print(operation.apply_as_int(5))""",
        (
            "A class can combine related state and methods. For one transformation a plain function is already a callable object.",
            "类可以组合相关状态和方法。对于单个转换，普通函数本身就是可调用对象。",
        ),
        (
            "Pass abs and −5 to apply. What would the equivalent strategy class need?",
            "把 abs 和 −5 传给 apply。等价的策略类需要实现什么？",
        ),
    ),
    "Async tasks": Port(
        """from concurrent.futures import ThreadPoolExecutor

def load():
    return 42

with ThreadPoolExecutor(max_workers=1) as pool:
    task = pool.submit(load)
    print(task.result())""",
        (
            "A pool can run blocking calls in worker threads. An asyncio task shares the event loop and must yield control for its peers to progress.",
            "线程池可以把阻塞调用放在工作线程中。asyncio 任务共享事件循环，需要让出控制权以便其他任务推进。",
        ),
        (
            "Print a marker before await. Compare creating a coroutine with scheduling it via create_task.",
            "在 await 前打印标记。比较创建协程与用 create_task 调度协程的区别。",
        ),
    ),
    "Metadata": Port(
        """def old():
    pass

old.tag = "legacy"
if hasattr(old, "tag"):
    print(old.tag)""",
        (
            "An explicit attribute assignment is easy to inspect. A decorator packages the action for reuse. A Java annotation needs a reader or processor to act on it.",
            "显式属性赋值便于检查。装饰器将操作封装起来复用。Java 注解需要读取者或处理器才能产生相应行为。",
        ),
        (
            "Print a marker inside legacy. Does it appear when old is defined or when it is called?",
            "在 legacy 内打印标记。它是在定义 old 时出现，还是在调用 old 时出现？",
        ),
    ),
    "Index and value": Port(
        """xs = ["a", "b"]
for i in range(len(xs)):
    print(i, xs[i])""",
        (
            "Indexing is useful for replacing items. enumerate can also consume a stream with no length or random access.",
            "下标适合替换元素。enumerate 还可以消费没有长度或不支持随机访问的数据流。",
        ),
        (
            "Use iter(['a', 'b']) as the source. Which version asks the iterator for a length?",
            "用 iter(['a', 'b']) 作数据源。哪一版要求迭代器提供长度？",
        ),
    ),
    "Parallel lists": Port(
        """a = [1, 3]
b = [2, 4]
for i in range(len(a)):
    print(a[i] + b[i])""",
        (
            "The loop silently ignores extra items on the right. strict zip makes a length mismatch visible when iteration reaches it.",
            "下标循环忽略右侧多出的项。严格 zip 在迭代到长度差异时报告问题。",
        ),
        (
            "Append 6 to the second input. Inspect the partial output and the exception.",
            "给第二个输入追加 6，观察报错前的输出和最终异常。",
        ),
    ),
    "Sort by key": Port(
        """words = ["long", "a"]
words.sort(key=len)
print(words[0])""",
        (
            "sort changes the list seen by aliases. sorted allocates a result and preserves the original order. min is enough to select one shortest item.",
            "sort 改变其他引用看到的列表。sorted 创建新结果并保留原顺序。只需要最短项时可用 min。",
        ),
        (
            "Print words afterward. Add another one-letter word and inspect which one wins the tie.",
            "排序后打印 words，再加一个单字母词，观察并列时选中哪一个。",
        ),
    ),
    "Queue operations": Port(
        """queue = []
queue.append(7)
print(queue.pop(0))""",
        (
            "The list port preserves FIFO order but shifts remaining items on front removal. deque avoids these shifts at its endpoints.",
            "列表保留先进先出顺序，但从头部删除会移动后续项。deque 的端点操作避免这些移动。",
        ),
        (
            "Enqueue 7, 8 and 9. Compare popleft() with pop() to see where a queue turns into a stack.",
            "依次加入 7、8、9。比较 popleft() 和 pop()，观察队列何时变成栈。",
        ),
    ),
    "Set intersection": Port(
        """a = {1, 2, 3}
b = {2, 3, 4}
a.intersection_update(b)
print(len(a))""",
        (
            "intersection_update mirrors retainAll by changing the receiver. The & expression allocates a result and preserves both inputs.",
            "intersection_update 与 retainAll 一样修改接收者。& 表达式创建新集合并保留两个输入。",
        ),
        (
            "Save alias = a before the operation and print alias afterward. Matching counts can hide different side effects.",
            "运算前保存 alias = a，之后打印 alias。相同的数量可能掩盖不同的副作用。",
        ),
    ),
    "Unpacking": Port(
        """xs = [3, 8, 5]
print(xs[0] + xs[2])""",
        (
            "Fixed indices express a fixed schema. Starred unpacking follows the ends as input grows and builds a list for the middle.",
            "固定下标表达固定结构。星号解包随长度变化找到首尾，并为中间项创建列表。",
        ),
        (
            "Append 10. Does the contract ask for the third item or the last item?",
            "末尾追加 10。需求是第三项还是末项？",
        ),
    ),
    "String building": Port(
        """parts = ["a", "b"]
text = ""
for i, part in enumerate(parts):
    if i:
        text += "/"
    text += part
print(text)""",
        (
            "A loop must manage separators and blank elements. join describes the delimiter once and accepts any iterable of strings.",
            "循环需要处理分隔符和空元素。join 只指定一次分隔符，并接收任意字符串可迭代对象。",
        ),
        (
            "Use ['', 'b']. Why would testing if text instead of the index lose the first separator?",
            "使用 ['', 'b']。若判断 if text 而非下标，为什么会漏掉首个分隔符？",
        ),
    ),
    "Exception chains": Port(
        """try:
    int("bad")
except ValueError as exc:
    error = ValueError("input")
    error.__cause__ = exc
    print(error)""",
        (
            "Constructing an exception creates a value. raise ... from also signals failure and links the original cause for a handler to inspect.",
            "构造异常只创建一个值。raise ... from 还会抛出异常并关联原始原因，供处理器检查。",
        ),
        (
            "Print type(err.__cause__).__name__ in the outer handler. What would a plain error string lose?",
            "在外层处理分支打印 type(err.__cause__).__name__。只保留错误字符串会丢失什么？",
        ),
    ),
    "Stream pipelines": Port(
        """def solve(readings, k):
    selected = []
    for n in readings:
        if n > 0:
            selected.append(n)
    total = 0
    for i in range(min(k, len(selected))):
        total += selected[i] * selected[i]
    return total""",
        (
            "The loop stores every positive reading. islice keeps the limit lazy, like Stream.limit. Materializing pays off only if another pass needs the filtered values.",
            "循环保存全部正读数。islice 像 Stream.limit 一样延迟截断。若需要再次遍历筛选结果，预先保存才可能值得。",
        ),
        (
            "Append None after 9. The eager loop reaches it. A pipeline that has already found two positives can stop earlier.",
            "在 9 后追加 None。立即求值的循环会访问它，已找到两个正数的流水线可以提前停止。",
        ),
    ),
    "Iterators & yield": Port(
        """def solve(nums):
    out = []
    for n in nums:
        if not out or out[-1] != n:
            out.append(n)
    return str(out)""",
        (
            "The loop is compact for a complete list. yield separates producing changes from choosing how many to consume. Both examples still build a final list for display.",
            "需要完整列表时循环很简洁。yield 把产生变化和选择消费数量分开。两例最后都为展示构造了列表。",
        ),
        (
            "Return next(changes(), None) in the generator version. Which inputs still need a full traversal?",
            "把生成器版的返回改为 next(changes(), None)。哪些输入仍需完整遍历？",
        ),
    ),
    "Closure state": Port(
        """class Account:
    def __init__(self, start):
        self.balance = start

    def add(self, delta):
        self.balance += delta
        return self.balance

def solve(start, changes):
    account = Account(start)
    return str([account.add(n) for n in changes])""",
        (
            "A class exposes a named state and can grow more methods. A closure keeps one operation and its state together without exposing the balance attribute.",
            "类显式保存具名状态，便于扩展方法。闭包将一个操作和它的状态保存在一起，无需公开余额属性。",
        ),
        (
            "Create the Account inside the comprehension. The second update now starts from the opening balance. Explain why.",
            "把 Account 的创建移入推导式。第二次更新会从初始余额开始，解释原因。",
        ),
    ),
    "Decorators": Port(
        """def label(value):
    return f"[{value}]"

def solve(text):
    clean = text.strip().lower()
    return label(clean)""",
        (
            "The direct caller controls normalization. A decorator applies the policy to every call through the decorated name. Java annotations need processing to produce behavior.",
            "直接移植时由调用者控制规范化。装饰器让经装饰名称发起的每次调用都应用规则。Java 注解则需要处理逻辑才能产生行为。",
        ),
        (
            "Remove @normalize. The function still formats its argument. Which spaces now remain inside the brackets?",
            "移除 @normalize。函数仍能格式化参数，哪些空格会留在括号中？",
        ),
    ),
    "Context managers": Port(
        """from io import StringIO

def solve(text, fallback):
    stream = StringIO(text)
    try:
        value = int(stream.readline())
    except ValueError:
        value = fallback
    finally:
        stream.close()
    state = "closed" if stream.closed else "open"
    return f"{value},{state}" """,
        (
            "The explicit finally closes after the handler. With the handler outside with, cleanup happens before the handler. Equal final results can hide different lifetimes.",
            "显式 finally 在处理异常之后关闭流。若处理器位于 with 外，清理在异常处理前发生。最终结果一致也可能隐藏生命周期差异。",
        ),
        (
            "Print stream.closed inside except on each side with 'bad'. Predict which handler still sees an open stream.",
            "用 'bad' 输入，在两版 except 内打印 stream.closed。预测哪一侧的处理器还能看到打开的流。",
        ),
    ),
    "Generic functions": Port(
        """def pick(items, index, fallback):
    if index < 0 or index >= len(items):
        return fallback
    return items[index]

def solve(text, i, fallback):
    chars = []
    for ch in text:
        chars.append(ch)
    return pick(chars, i, fallback)""",
        (
            "Converting to a list reproduces the Java helper’s input. Sequence[T] allows a string to be indexed directly. The annotation leaves bounds checks to the implementation.",
            "转换为列表复现了 Java 辅助函数的输入。Sequence[T] 允许直接访问字符串，边界检查仍由实现负责。",
        ),
        (
            "Try a negative index. Remove the lower bound in just one version to see why a type hint cannot enforce this contract.",
            "尝试负下标。仅在一版中移除下界检查，观察为什么类型注解无法保证这个约定。",
        ),
    ),
    "Value objects": Port(
        """class Point:
    def __init__(self, x, y):
        self.x, self.y = x, y

    def __eq__(self, other):
        return isinstance(other, Point) and (self.x, self.y) == (other.x, other.y)

    def __hash__(self):
        return hash((self.x, self.y))

def solve(xs, ys):
    seen = set()
    for i in range(min(len(xs), len(ys))):
        seen.add(Point(xs[i], ys[i]))
    return len(seen)""",
        (
            "Manual hashing must stay consistent with equality and fields must remain stable while stored. A frozen dataclass supplies those methods and blocks ordinary field reassignment.",
            "手写哈希必须与相等规则一致，存入集合后字段也要保持稳定。冻结数据类生成相应方法并阻止普通字段重新赋值。",
        ),
        (
            "Remove both __eq__ and __hash__ from the port. Count how many points the set now retains.",
            "从移植版同时删除 __eq__ 和 __hash__，观察集合现在保留几个坐标。",
        ),
    ),
    "Protocols": Port(
        """from abc import ABC, abstractmethod

class Pricing(ABC):
    @abstractmethod
    def charge(self, price): ...

class Flat(Pricing):
    def __init__(self, discount):
        self.discount = discount

    def charge(self, price):
        return max(0, price - self.discount)

def solve(prices, discount):
    rule = Flat(discount)
    return sum(rule.charge(p) for p in prices)""",
        (
            "The class hierarchy makes membership explicit. A protocol lets a third-party object with the same method participate without changing its base classes.",
            "类层级显式声明成员关系。协议让提供同名方法的第三方对象无需修改基类即可使用。",
        ),
        (
            "Give checkout a different object with a charge method. Try returning the full price. Does checkout itself need editing?",
            "向 checkout 传入另一个有 charge 方法的对象，尝试返回原价。需要修改 checkout 吗？",
        ),
    ),
    "Compose functions": Port(
        """class Discount:
    def __init__(self, coupon):
        self.coupon = coupon

    def apply(self, price):
        return max(0, price - self.coupon)

def solve(price, coupon, fee):
    reduced = Discount(coupon).apply(price)
    return reduced + fee""",
        (
            "A named operation object can hold state and validation. partial binds one argument to a function so pricing stages can be composed without a wrapper class.",
            "具名操作对象可封装状态和验证。partial 将参数绑定到函数上，使定价步骤无需包装类也能组合。",
        ),
        (
            "Reverse the two steps in the idiom. With a coupon larger than the price, does the fee survive?",
            "交换惯用写法中的两个步骤。当优惠券金额大于原价时，最后还会收取费用吗？",
        ),
    ),
    "Inject a dependency": Port(
        """class Delivery:
    def __init__(self, fee):
        self.fee = fee

    def get(self):
        return self.fee

def quote(subtotal, threshold, provider):
    if subtotal >= threshold:
        return subtotal
    return subtotal + provider.get()

def solve(subtotal, threshold, fee):
    return quote(subtotal, threshold, Delivery(fee))""",
        (
            "A provider object suits dependencies with several methods. A zero-argument callable is enough for one lookup. Both approaches keep a real service out of the test.",
            "多方法依赖适合使用提供者对象。一次查询只需要无参可调用对象。两种方案都让测试无需访问真实服务。",
        ),
        (
            "Make delivery raise an error, then set subtotal to 30. Check that the free path never calls the provider.",
            "让 delivery 抛出异常，把小计设为 30。验证免邮分支不会调用提供者。",
        ),
    ),
    "Async results": Port(
        """from concurrent.futures import ThreadPoolExecutor

def double(n):
    return n * 2

def solve(first, second):
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(double, first)
        b = pool.submit(double, second)
        return f"{a.result()},{b.result()}" """,
        (
            "submit starts independent work on worker threads. gather schedules cooperative coroutines. Both collect in request order here. The arithmetic illustrates ordering.",
            "submit 把任务提交到工作线程。gather 调度协作式协程。两版均按请求顺序收集结果，算术示例用于展示顺序。",
        ),
        (
            "Delay only the first double with await asyncio.sleep(0.01). Does gather reorder its returned pair?",
            "仅在首个 double 内用 await asyncio.sleep(0.01) 延迟执行。gather 会重排返回结果吗？",
        ),
    ),
    "Test doubles": Port(
        """def alert(values, limit, send):
    for value in values:
        if value > limit:
            send(value)

def solve(values, limit):
    sent = []
    alert(values, limit, sent.append)
    last = sent[-1] if sent else "none"
    return f"{len(sent)},{last}" """,
        (
            "A list is enough to capture simple positional values. Mock keeps a full history of calls, including keyword arguments, and offers assertions about the interaction.",
            "列表可记录简单位置参数。Mock 会保存完整调用历史，包括关键字参数，并提供交互断言。",
        ),
        (
            "After alert, add send.assert_called_once() to the idiom. Which repeated side effect makes the assertion fail?",
            "在惯用版 alert 后加上 send.assert_called_once()。哪项重复副作用使断言失败？",
        ),
    ),
}
