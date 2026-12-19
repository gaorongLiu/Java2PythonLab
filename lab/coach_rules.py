"""Static Python 3.10 review. Never import or run a draft to analyze it."""

import ast
import math
import warnings
from dataclasses import dataclass


@dataclass(frozen=True)
class Note:
    rule: str
    line: int
    title: tuple
    tip: tuple
    replacement: str = ""


def named(node, name):
    return isinstance(node, ast.Name) and node.id == name


def call(node, name):
    return isinstance(node, ast.Call) and named(node.func, name)


def method(node, name):
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == name


def is_value(node, value):
    return isinstance(node, ast.Constant) and node.value is value


def indexed(node):
    return (
        call(node, "range")
        and len(node.args) == 1
        and not node.keywords
        and call(node.args[0], "len")
        and len(node.args[0].args) == 1
        and not node.args[0].keywords
        and isinstance(node.args[0].args[0], ast.Name)
    )


def reviewed_loop(fn, shadowed):
    """Only convert a complete local filter/map with no escaping counter or accumulator."""
    if len(fn.body) != 3 or shadowed:
        return
    init, loop, end = fn.body
    if not (
        isinstance(init, ast.Assign)
        and len(init.targets) == 1
        and isinstance(init.targets[0], ast.Name)
        and isinstance(init.value, ast.List)
        and not init.value.elts
        and isinstance(loop, ast.For)
        and isinstance(loop.target, ast.Name)
        and not loop.orelse
        and len(loop.body) == 1
        and indexed(loop.iter)
        and isinstance(end, ast.Return)
        and named(end.value, init.targets[0].id)
    ):
        return
    source = loop.iter.args[0].args[0].id
    index = loop.target.id
    result = init.targets[0].id
    if len({source, index, result}) != 3 or source not in [a.arg for a in fn.args.args]:
        return
    step = loop.body[0]
    cond = None
    if isinstance(step, ast.If) and len(step.body) == 1 and not step.orelse:
        cond, step = step.test, step.body[0]
    if not (
        isinstance(step, ast.Expr)
        and method(step.value, "append")
        and named(step.value.func.value, result)
        and len(step.value.args) == 1
        and not step.value.keywords
    ):
        return
    value = step.value.args[0]

    # Restrict the rewrite to ordinary numeric expressions on the indexed item.
    def expr(n):
        if isinstance(n, ast.Subscript) and named(n.value, source) and named(n.slice, index):
            return "n"
        if isinstance(n, ast.Constant) and (
            type(n.value) is int or type(n.value) is float and math.isfinite(n.value)
        ):
            return repr(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in (ast.Mult, ast.Mod, ast.Add, ast.Sub):
            op = {ast.Mult: "*", ast.Mod: "%", ast.Add: "+", ast.Sub: "-"}[type(n.op)]
            a, b = expr(n.left), expr(n.right)
            if a and b:
                return f"({a} {op} {b})"
        if isinstance(n, ast.Compare) and len(n.ops) == 1 and type(n.ops[0]) in (ast.Eq, ast.NotEq):
            a, b = expr(n.left), expr(n.comparators[0])
            if a and b:
                return f"({a} {'==' if isinstance(n.ops[0], ast.Eq) else '!='} {b})"

    body = expr(value)
    test = expr(cond) if cond else ""
    if body and (not cond or test) and "n" in body and source != "n":
        code = f"return [{body} for n in {source}" + (f" if {test}" if test else "") + "]"
        return init, end, ast.unparse(ast.parse(code).body[0])


def analyze(source):
    if len(source) > 60000:
        return [
            Note(
                "size",
                1,
                ("Large draft", "代码过长"),
                ("Review up to 60,000 characters at a time.", "每次最多检查 60,000 个字符。"),
            )
        ]
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            tree = ast.parse(source)
            compile(tree, "<review>", "exec")
    except (SyntaxError, ValueError, RecursionError, OverflowError, MemoryError) as exc:
        message = getattr(exc, "msg", str(exc))
        return [
            Note("syntax", getattr(exc, "lineno", 1) or 1, ("Syntax error", "语法错误"), (message, message))
        ]
    notes = []
    lines = source.split("\n")
    nodes = list(ast.walk(tree))
    shadowed = any(
        (isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and n.id in ("len", "range"))
        or (isinstance(n, ast.arg) and n.arg in ("len", "range"))
        or (isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in ("len", "range"))
        or (isinstance(n, ast.alias) and (n.asname or n.name) in ("len", "range", "*"))
        for n in nodes
    )
    loops = set()

    def add(key, title, cn, tip, zh, patch=None):
        replacement = ""
        if patch and len(notes) < 30:
            start, end, text = patch
            chunk = lines[start.lineno - 1 : end.end_lineno]
            prefix = chunk[0].encode()[: start.col_offset].decode()
            suffix = chunk[-1].encode()[end.end_col_offset :].decode()
            if not prefix.strip() and not suffix.strip() and not any("#" in row for row in chunk):
                replacement = "\n".join(lines[: start.lineno - 1] + [prefix + text] + lines[end.end_lineno :])
        line = patch[0].lineno if patch else n.lineno
        notes.append(Note(key, line, (title, cn), (tip, zh), replacement))

    for n in nodes:
        if len(notes) >= 80:
            break
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defaults = n.args.defaults + n.args.kw_defaults
            if any(
                isinstance(d, (ast.List, ast.Dict, ast.Set))
                or any(call(d, k) for k in ("list", "dict", "set"))
                for d in defaults
            ):
                add(
                    "default",
                    "Shared default",
                    "共享默认值",
                    "A mutable default survives calls. For a fresh container use None and allocate inside the function.",
                    "可变默认值会跨调用共享。用 None 作默认值，在函数内创建容器。",
                )
            try:
                patch = reviewed_loop(n, shadowed)
            except (RecursionError, SyntaxError, ValueError, OverflowError):
                patch = None
            if patch:
                loops.add(n.body[1])
                add(
                    "filter",
                    "Build a comprehension",
                    "使用列表推导式",
                    "For a list of numbers, iterate over values directly. This removes repeated indexing and append calls. Custom sequences can iterate differently. Check the output before adopting it.",
                    "对于普通数字列表，可直接遍历值，省去重复索引和 append 调用。自定义序列的迭代行为可能不同，请先核对输出。",
                    patch,
                )
        if isinstance(n, ast.For):
            if indexed(n.iter) and n not in loops:
                add(
                    "index",
                    "Avoid index-only loops",
                    "简化下标循环",
                    "Use direct iteration for values or enumerate for index and value. Keep indices for neighbor access or writes.",
                    "只读元素时直接遍历，需下标时用 enumerate。访问相邻元素或按位置写入时可保留下标。",
                )
            if isinstance(n.iter, ast.Name) and any(
                isinstance(s, ast.Expr)
                and any(method(s.value, k) for k in ("remove", "pop", "append", "clear"))
                and named(s.value.func.value, n.iter.id)
                for s in n.body
            ):
                add(
                    "mutation",
                    "Mutation during iteration",
                    "遍历中修改",
                    "Changing the collection can skip entries or extend the loop. Iterate over a copy or build a result.",
                    "修改容器可能跳过元素或延长循环。遍历副本或创建新结果。",
                )
            if method(n.iter, "keys") and not n.iter.args:
                add(
                    "keyloop",
                    "Iterate over keys",
                    "直接遍历键",
                    "A dictionary already iterates over keys. Use items() if you need values too.",
                    "字典默认遍历键。还需要值时用 items()。",
                )
            if (
                isinstance(n.iter, ast.Call)
                and method(n.iter, "items")
                and isinstance(n.target, ast.Tuple)
                and len(n.target.elts) == 2
                and named(n.target.elts[0], "_")
            ):
                add(
                    "values",
                    "Use values()",
                    "直接遍历值",
                    "If the key is unused, for value in mapping.values() avoids unpacking it.",
                    "如果不使用键，直接遍历 mapping.values()。",
                )
        if isinstance(n, (ast.If, ast.While, ast.IfExp)):
            test = n.test
            if method(test, "get") and len(test.args) == 1:
                add(
                    "get",
                    "Zero is a valid value",
                    "零也是有效值",
                    "get can return 0, False or an empty value. If you mean existence, use key in mapping.",
                    "get 可能返回 0、False 或空值。判断键是否存在时用 key in mapping。",
                )
            if call(test, "len"):
                add(
                    "length",
                    "Test a collection directly",
                    "直接测试容器",
                    "For built-in containers, if items tests whether the collection is nonempty.",
                    "对内置容器使用 if items 即可判断非空。",
                )
            if isinstance(test, ast.Call) and named(test.func, "bool"):
                add(
                    "bool",
                    "Redundant bool()",
                    "多余的 bool()",
                    "The condition already tests truthiness. Remove bool() if it is the built-in.",
                    "条件已判断真值。若使用内置 bool，可省略调用。",
                )
            if (
                isinstance(n, ast.If)
                and len(n.body) == len(n.orelse) == 1
                and all(isinstance(s, ast.Return) for s in (n.body[0], n.orelse[0]))
            ):
                a, b = n.body[0].value, n.orelse[0].value
                if (is_value(a, True) and is_value(b, False)) or (is_value(a, False) and is_value(b, True)):
                    patch = None
                    if isinstance(test, ast.Name) and not a.value:
                        patch = (n, n, f"return not {test.id}")
                    add(
                        "boolean_return",
                        "Return the condition",
                        "直接返回判断结果",
                        "For a boolean result use return bool(test), or return not test for the reversed branches.",
                        "需要布尔返回值时可用 return bool(test)，反向分支可用 return not test。",
                        patch,
                    )
        if isinstance(n, ast.Compare) and len(n.ops) == 1:
            a, b = n.left, n.comparators[0]
            op = n.ops[0]
            if isinstance(op, (ast.Eq, ast.NotEq)):
                if is_value(a, None) or is_value(b, None):
                    add(
                        "none",
                        "Check None by identity",
                        "用身份判断 None",
                        "Use is None or is not None. Equality can be overloaded.",
                        "使用 is None 或 is not None。对象可以重载相等比较。",
                    )
                if any(isinstance(v, ast.Constant) and type(v.value) is bool for v in (a, b)):
                    add(
                        "boolean",
                        "Boolean comparison",
                        "布尔值比较",
                        "Check whether you need truthiness or a strict boolean. The number 1 compares equal to True.",
                        "确认是检查真值还是严格的布尔类型。数字 1 与 True 相等。",
                    )
                if call(a, "type") or call(b, "type"):
                    add(
                        "type",
                        "Subclass handling",
                        "子类处理",
                        "Use isinstance when subclasses should count. An exact type check excludes them.",
                        "允许子类时使用 isinstance，精确类型比较会排除子类。",
                    )
            if isinstance(op, (ast.Is, ast.IsNot)) and any(
                isinstance(v, ast.Constant) and type(v.value) in (int, str, float, bytes) for v in (a, b)
            ):
                add(
                    "identity",
                    "Compare values",
                    "比较值",
                    "is checks object identity. Use == or != for numeric or text content.",
                    "is 检查对象身份。比较数字或文本内容请用 == 或 !=。",
                )
            if isinstance(op, (ast.In, ast.NotIn)) and method(b, "keys") and not b.args:
                add(
                    "keys",
                    "Direct key membership",
                    "直接判断键",
                    "For a dict use key in mapping. The keys view adds a method call.",
                    "对字典直接使用 key in mapping，省去一次方法调用。",
                )
            if isinstance(op, (ast.In, ast.NotIn)) and call(b, "list"):
                add(
                    "membership",
                    "Avoid a temporary list",
                    "避免临时列表",
                    "Membership accepts iterables directly. A generator will stop at the first match.",
                    "成员测试可直接使用可迭代对象。生成器会在首次匹配时停止。",
                )
            if call(a, "len") and isinstance(b, ast.Constant) and b.value == 0:
                add(
                    "empty",
                    "Empty collection",
                    "空容器判断",
                    "For built-in collections if not items means empty. For arrays with custom truth tests keep len.",
                    "内置容器可用 if not items 判断空。对自定义真值行为的数组保留 len。",
                )
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not) and isinstance(n.operand, ast.Compare):
            cmp = n.operand
            if len(cmp.ops) == 1 and isinstance(cmp.ops[0], (ast.In, ast.Is)):
                add(
                    "negation",
                    "Read comparisons naturally",
                    "简化否定比较",
                    "Use x not in items or x is not None to keep the operator together.",
                    "可用 x not in items 或 x is not None 使比较更易读。",
                )
        if isinstance(n, ast.Return) and isinstance(n.value, ast.Constant) and n.value.value is None:
            add(
                "return_none",
                "Explicit None",
                "显式返回 None",
                "A bare return also produces None. Keep the explicit form when it clarifies the API.",
                "单独 return 也返回 None。如需强调接口约定，可保留显式写法。",
                (n, n, "return"),
            )
        if isinstance(n, ast.BinOp):
            if isinstance(n.op, ast.Mult) and any(
                isinstance(v, ast.List)
                and any(
                    isinstance(e, (ast.Dict, ast.List, ast.Set))
                    or isinstance(e, ast.BinOp)
                    and isinstance(e.left, ast.List)
                    for e in v.elts
                )
                for v in (n.left, n.right)
            ):
                add(
                    "aliases",
                    "Rows share references",
                    "多行共享引用",
                    "Repetition shares nested objects. Use a comprehension to allocate each row separately.",
                    "重复操作会共享内层对象。用推导式分别创建各行。",
                )
            if (
                isinstance(n.op, ast.Add)
                and isinstance(n.left, ast.Constant)
                and isinstance(n.left.value, str)
                and call(n.right, "str")
            ):
                add(
                    "format",
                    "Format a value",
                    "格式化数值",
                    "An f-string can keep labels and values together. Check formatting for custom objects.",
                    "用 f 字符串组合标签和值。自定义对象需检查格式化行为。",
                )
        if isinstance(n, ast.ExceptHandler):
            if n.type is None:
                add(
                    "bare",
                    "Bare except",
                    "裸异常捕获",
                    "Catch the expected exception so interrupts and exits can propagate.",
                    "捕获预期异常，让中断和退出信号继续传播。",
                )
            if len(n.body) == 1 and isinstance(n.body[0], ast.Pass):
                add(
                    "silent",
                    "Silent exception",
                    "静默异常",
                    "An empty handler hides failures. Document the fallback or expose the cause.",
                    "空处理器隐藏错误。说明回退逻辑或报告原因。",
                )
        if (
            isinstance(n, ast.Assign)
            and isinstance(n.value, ast.Call)
            and any(method(n.value, k) for k in ("sort", "append", "reverse", "extend", "update"))
        ):
            add(
                "inplace",
                "Check the return value",
                "检查返回值",
                "Built-in mutating methods like list.sort return None. Inspect the collection after the call.",
                "list.sort 等内置修改方法返回 None，调用后查看原容器。",
            )
        if isinstance(n, ast.Assign) and call(n.value, "open"):
            add(
                "file",
                "Close the file reliably",
                "可靠关闭文件",
                "Use with open(...) as stream so exceptions also close the file.",
                "使用 with open(...) as stream，异常时也能关闭文件。",
            )
        if isinstance(n, ast.Call):
            if (
                call(n, "int")
                and n.args
                and isinstance(n.args[0], ast.BinOp)
                and isinstance(n.args[0].op, ast.Div)
            ):
                add(
                    "division",
                    "Float conversion",
                    "浮点转换",
                    "int(a / b) can lose precision. // floors negative quotients, so choose rounding deliberately.",
                    "int(a / b) 可能损失精度。// 对负商向下取整，请明确所需规则。",
                )
            if (
                call(n, "range")
                and len(n.args) == 3
                and isinstance(n.args[-1], ast.Constant)
                and type(n.args[-1].value) is int
                and n.args[-1].value == 0
            ):
                add(
                    "step",
                    "Zero range step",
                    "步长为零",
                    "range requires a nonzero step. Use a negative step to count down.",
                    "range 要求非零步长，倒序遍历可使用负数。",
                )
            if (
                call(n, "range")
                and len(n.args) == 2
                and isinstance(n.args[0], ast.Constant)
                and type(n.args[0].value) is int
                and n.args[0].value == 0
            ):
                add(
                    "start",
                    "Default range start",
                    "默认起点",
                    "range(stop) already starts at zero.",
                    "range(stop) 默认从零开始。",
                )
            if (
                method(n, "pop")
                and len(n.args) == 1
                and isinstance(n.args[0], ast.Constant)
                and n.args[0].value == 0
            ):
                add(
                    "queue",
                    "Front removal",
                    "移除首项",
                    "Repeated list.pop(0) shifts remaining elements. For a FIFO queue try deque.popleft().",
                    "反复 list.pop(0) 需要移动剩余元素。队列可用 deque.popleft()。",
                )
            if (
                any(call(n, k) for k in ("sum", "any", "all", "min", "max"))
                and n.args
                and isinstance(n.args[0], ast.ListComp)
            ):
                add(
                    "generator",
                    "Avoid eager allocation",
                    "避免提前分配",
                    "A generator avoids building the list. any and all can then skip later work and side effects.",
                    "生成器避免构建完整列表。any 和 all 还会跳过后续计算及其副作用。",
                )
            if call(n, "list") and len(n.args) == 1 and isinstance(n.args[0], ast.ListComp):
                add(
                    "listcopy",
                    "Extra list copy",
                    "多余的列表复制",
                    "A list comprehension already creates a new list. The outer list call copies it.",
                    "列表推导式已经生成新列表，外层 list 又复制了一次。",
                )
            if call(n, "sorted") and n.args and call(n.args[0], "list"):
                add(
                    "sortcopy",
                    "Sort the iterable",
                    "直接排序",
                    "sorted accepts an iterable and returns a fresh list. The inner list may be redundant.",
                    "sorted 接收可迭代对象并返回新列表。内部 list 可能多余。",
                )
            if call(n, "dict") and not n.args and not n.keywords:
                add(
                    "dict",
                    "Empty dictionary",
                    "空字典",
                    "The literal {} creates a plain dictionary without looking up the dict name.",
                    "字面量 {} 直接创建普通字典，不需要查找 dict 名称。",
                )
            if call(n, "list") and not n.args and not n.keywords:
                add(
                    "list",
                    "Empty list",
                    "空列表",
                    "The literal [] creates a plain list without a constructor lookup.",
                    "字面量 [] 直接创建普通列表，无需查找构造函数。",
                )
            if (
                method(n, "split")
                and n.args
                and isinstance(n.args[0], ast.Constant)
                and n.args[0].value == " "
            ):
                add(
                    "split",
                    "Repeated spaces",
                    "连续空格",
                    "split(' ') preserves empty fields. split() groups whitespace and drops leading and trailing runs.",
                    "split(' ') 保留空字段，split() 合并空白并忽略首尾空白。",
                )
            if (
                method(n, "strip")
                and n.args
                and isinstance(n.args[0], ast.Constant)
                and isinstance(n.args[0].value, str)
                and len(n.args[0].value) > 1
            ):
                add(
                    "strip",
                    "Character set or prefix?",
                    "字符集还是前缀？",
                    "strip removes a set of characters from both ends. Use removeprefix for an exact prefix.",
                    "strip 从两端移除字符集合。删除完整前缀用 removeprefix。",
                )
            if method(n, "get") and len(n.args) == 2 and isinstance(n.args[1], ast.Call):
                add(
                    "eager",
                    "Eager fallback",
                    "回退值提前求值",
                    "Python evaluates the default even on a hit. Use an explicit membership test if creation is expensive.",
                    "即使命中也会计算默认参数。创建成本较高时先判断键是否存在。",
                )
            if call(n, "len") and n.args and call(n.args[0], "list"):
                add(
                    "size",
                    "Materialized length",
                    "先转换再求长度",
                    "Use len directly on sized objects. Counting an iterator consumes it.",
                    "有长度的对象可直接用 len。统计迭代器会耗尽它。",
                )
        if isinstance(n, ast.ImportFrom) and any(alias.name == "*" for alias in n.names):
            add(
                "wildcard",
                "Wildcard import",
                "通配符导入",
                "Import named symbols to make their origins visible and avoid collisions.",
                "显式导入所需名称，便于识别来源并避免冲突。",
            )
        if isinstance(n, ast.Assert) and isinstance(n.test, ast.Tuple) and n.test.elts:
            add(
                "assert",
                "Tuple in assert",
                "断言中的元组",
                "A nonempty tuple is truthy. Write assert condition, message without tuple parentheses.",
                "非空元组总为真。写 assert 条件, 消息，无需元组括号。",
            )
    return sorted(notes, key=lambda note: note.line)
