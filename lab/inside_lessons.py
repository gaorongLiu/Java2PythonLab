"""Bilingual worked examples for CPython 3.10. Diagrams describe the original examples."""

from dataclasses import dataclass
from textwrap import dedent

GROUPS = [
    ("Compilation & imports", "编译与导入"),
    ("The interpreter", "解释器"),
    ("Classes & objects", "类与对象"),
    ("Runtime behavior", "运行时行为"),
]
DOCS = "https://docs.python.org/3.10/"
JVM = "https://docs.oracle.com/javase/specs/jvms/se17/html/"
JLS = "https://docs.oracle.com/javase/specs/jls/se17/html/"
SOURCE = "https://github.com/python/cpython/blob/v3.10.6/"
CHAPTERS = []


@dataclass(frozen=True)
class Chapter:
    key: str
    title: tuple
    subtitle: tuple
    code: str
    output: str
    stages: tuple
    java: tuple
    experiment: tuple
    question: tuple
    choices: tuple
    answer: int
    why: tuple
    links: tuple


def pair(s):
    a, b = s.split("|")
    return a, b


def lesson(
    key,
    title,
    subtitle,
    code,
    output,
    steps,
    java,
    experiment,
    question,
    choices,
    answer,
    why,
    python_doc,
    java_doc,
    source,
):
    stages = []
    for row in steps.strip().splitlines():
        label, cn, body, zh = row.strip().split("|")
        stages.append(((label, cn), (body, zh)))
    CHAPTERS.append(
        Chapter(
            key,
            pair(title),
            pair(subtitle),
            dedent(code).strip() + "\n",
            output,
            tuple(stages),
            pair(java),
            pair(experiment),
            pair(question),
            tuple(pair(c) for c in choices),
            answer,
            pair(why),
            (DOCS + python_doc, java_doc, SOURCE + source),
        )
    )


lesson(
    "compiler",
    "From source to bytecode|从源码到字节码",
    "How does Python turn a line of text into instructions?|一行文本如何变成可执行的指令？",
    """
def price(qty):
    return qty * 3 + 1

print(price(4))
""",
    "13",
    """
Tokens|词法分析|Python decodes the source and groups characters into tokens. The name qty, the operator * and the number 3 have different roles. Indentation produces INDENT and DEDENT tokens that delimit the function body.|Python 先解码源码，再把字符分成词法单元。名称 qty、运算符 * 与数字 3 的角色各不相同。缩进产生 INDENT 和 DEDENT 标记，界定函数体范围。
AST|抽象语法树|The PEG parser builds an abstract syntax tree (AST). Addition is the outer operation. Its left child is a multiplication, so qty * 3 is evaluated before adding 1. Parentheses can change this shape.|PEG 解析器构建抽象语法树（AST）。最外层是加法，左子树是乘法，因此先算 qty * 3 再加 1。括号可以改变树的形状。
Scope|符号分析|The symbol table classifies qty as a local parameter of price. The compiler can now assign it a local slot. The name print belongs to the module expression and is looked up at runtime.|符号表把 qty 归为 price 的局部参数，编译器因而能为它分配局部槽位。print 出现在模块表达式中，到运行时才查找对应的值。
Bytecode|生成字节码|CPython 3.10 emits instructions in basic blocks, optimizes the control flow and assembles a code object. The module holds a second code object for price in co_consts. Running def creates the function that wraps it.|CPython 3.10 生成基本块中的指令，优化控制流，再组装成代码对象。模块的 co_consts 中还包含 price 的代码对象。执行 def 时才会把它包装为函数。
""",
    "javac emits class files with methods and a constant pool. Python's compile() can return a code object directly in memory. A code object contains instructions, constants and names. Calling the function supplies the argument values.|javac 生成包含方法和常量池的类文件。Python 的 compile() 可以在内存中直接返回代码对象。代码对象包含指令、常量与名称，调用函数时才提供实参。",
    "Change the return expression to qty * (3 + 1). Compile, compare AST with Bytecode, then run. Where did the addition go?|把返回表达式改为 qty * (3 + 1)。先编译并对比 AST 和字节码，再运行。加法指令去哪了？",
    "After compile() alone, how many times has price(4) run?|只执行 compile() 后，price(4) 被调用了几次？",
    ["Once|一次", "Zero|零次", "Once per AST node|每个 AST 节点一次"],
    1,
    "Compilation builds code objects. Executing the module binds price and reaches the call. Constant folding can simplify an expression during compilation without calling price.|编译负责生成代码对象。执行模块时才绑定 price 并走到调用处。编译器可以折叠常量表达式，无需调用 price。",
    "library/ast.html",
    JVM + "jvms-4.html",
    "Python/compile.c",
)

lesson(
    "closure",
    "Scope and closure cells|作用域与闭包单元",
    "How can a function remember a variable after its caller returns?|外层函数返回后，内层函数如何记住变量？",
    """
def counter():
    n = 0
    def tick():
        nonlocal n
        n += 1
        return n
    return tick

f = counter()
print(f(), f())
""",
    "1 2",
    """
Binding|名称绑定|The compiler scans the whole function for bindings. In counter, assigning 0 binds n locally. The nested tick declares nonlocal n, so its updates target an existing enclosing function binding.|编译器会分析整个函数中的绑定。counter 内的赋值使 n 成为局部名称。tick 声明 nonlocal n，后续更新指向外层函数已有的绑定。
Cell|单元对象|Because tick needs n, counter keeps the binding in a cell. Compare counter.co_cellvars with tick.co_freevars on the code objects in Bytecode. Both refer to n from different scopes.|由于 tick 需要访问 n，counter 用单元对象保存该绑定。对比字节码面板中两个代码对象的 co_cellvars 与 co_freevars，它们从不同作用域指向 n。
Closure|形成闭包|Executing the nested def builds a function with a __closure__ tuple. It holds the cell alive when counter returns. The outer call can finish without keeping its whole frame active.|执行内层 def 时创建函数及其 __closure__ 元组。counter 返回后，元组仍持有单元对象，无需让整个外层调用帧继续运行。
Update|更新绑定|LOAD_DEREF reads the cell. STORE_DEREF replaces its contents. The second call observes the first update and returns 2. A second call to counter would create a separate cell.|LOAD_DEREF 读取单元，STORE_DEREF 替换其中的内容。第二次调用能看到第一次的更新，返回 2。重新调用 counter 会创建独立单元。
""",
    "Java lambdas capture local values whose variables are final or effectively final. Python's nonlocal permits rebinding a captured name. Mutating a shared object and rebinding a name are distinct operations.|Java 的 lambda 捕获 final 或事实不可变的局部变量值。Python 的 nonlocal 允许重新绑定被捕获名称。修改共享对象与重新绑定名称是两种操作。",
    "Remove nonlocal n. Look at Scope and run. Why does the read inside n += 1 now fail?|删掉 nonlocal n，查看作用域并运行。为什么 n += 1 里的读取现在会失败？",
    "What do f() and counter()() return if called once each on fresh counters?|若 f 来自新计数器，依次调用 f() 和 counter()() 会返回什么？",
    ["1 and 2|1 和 2", "0 and 0|0 和 0", "1 and 1|1 和 1"],
    2,
    "Each call to counter creates a new binding for n. The new tick functions share code but capture different cells.|每次调用 counter 都为 n 创建新绑定。两个 tick 函数共享代码，却捕获不同的单元。",
    "reference/executionmodel.html#resolution-of-names",
    JLS + "jls-15.html#jls-15.27.2",
    "Python/symtable.c",
)

lesson(
    "imports",
    "Imports and .pyc files|导入与 .pyc 缓存",
    "Which work can Python skip when you import twice?|第二次导入时，Python 能省掉哪些工作？",
    """
import sys
import fractions as first
import fractions as second

print(first is second)
print(sys.modules["fractions"] is first)
""",
    "True\nTrue",
    """
Lookup|查询缓存|An import first consults sys.modules under the fully qualified name. A cached module is usually returned immediately. The aliases first and second do not create new module names in the cache.|导入首先用完整模块名查询 sys.modules。命中模块通常直接返回。别名 first 和 second 不会成为缓存中的新模块名。
Find|定位模块|On a miss, meta path finders can supply a module spec describing its loader and origin. The loader may provide a built-in, frozen or filesystem module. The packaged lab can use frozen modules.|未命中时，元路径查找器可返回模块规格，其中包含加载器与来源。模块可能来自内建、冻结或文件系统。本实验室的打包版本可能使用冻结模块。
Load|创建模块|For a normal source module, import machinery creates a module and registers it before executing its code. A loader can reuse valid .pyc bytecode or compile source. The file cache saves compilation work across processes.|对普通源码模块，导入机制先创建模块并注册，再执行模块代码。加载器能复用有效的 .pyc 字节码，也能重新编译源码。文件缓存能跨进程节省编译工作。
Execute|执行模块|exec_module populates the module namespace. Early registration breaks recursive loading, but a circular import may observe a partially initialized module. A valid .pyc still requires executing module code on a fresh import.|exec_module 填充模块命名空间。提前注册能阻止递归加载，但循环导入可能看到尚未完成初始化的模块。新进程即使有有效 .pyc 仍需执行模块代码。
""",
    "JVM class identity uses the binary name and defining loader. In Python, an import normally shares a module by its sys.modules key in that interpreter. Java import declarations resolve names at compile time. Python import is executable.|JVM 类身份取决于二进制名和定义加载器。Python 通常以当前解释器的 sys.modules 键共享模块。Java 的 import 在编译期参与名称解析，Python 的 import 是可执行语句。",
    "Print first.__spec__.loader and first.__spec__.origin. Run twice. Each F5 starts a fresh process, while the two imports inside one run share a cache.|打印 first.__spec__.loader 与 first.__spec__.origin。每次 F5 都启动新进程，同一次运行中的两次导入则共享缓存。",
    "What does a valid .pyc let a source loader skip in a fresh process?|新进程中的源码加载器有有效 .pyc 时可以跳过什么？",
    [
        "Compiling the source again|重新编译源码",
        "Executing module statements|执行模块语句",
        "Creating a module namespace|创建模块命名空间",
    ],
    0,
    "The .pyc stores compiled code. The live module and its globals belong to this interpreter session.|.pyc 保存编译后的代码。运行中的模块及其全局变量属于当前解释器会话。",
    "reference/import.html",
    JVM + "jvms-5.html#jvms-5.3",
    "Lib/importlib/_bootstrap.py",
)

lesson(
    "stack",
    "The bytecode interpreter|字节码解释器",
    "Where do the operands live while Python evaluates a + b?|计算 a + b 时，操作数存放在哪里？",
    """
def add(a, b):
    return a + b

print(add(7, 5))
""",
    "12",
    """
LOAD_FAST a|载入 a|CPython's evaluation loop dispatches an instruction using the current frame. LOAD_FAST reads local slot 0, bound to 7, and pushes a reference onto the frame’s value stack. The local binding remains.|CPython 的求值循环在当前帧中分派指令。LOAD_FAST 读取绑定到 7 的局部槽 0，把对象引用压入帧内的值栈。局部绑定依然存在。
LOAD_FAST b|载入 b|The next instruction reads slot 1. The stack now holds references to 7 and 5, with 5 on top. co_stacksize on the code object states the maximum stack depth the compiler reserved for this code.|下一条指令读取槽 1。此时值栈持有指向 7 和 5 的引用，5 位于栈顶。代码对象的 co_stacksize 表示编译器为这段代码计算的最大栈深度。
BINARY_ADD|执行加法|In CPython 3.10, BINARY_ADD consumes both operands and pushes the result. Numeric and sequence protocols decide how + behaves for the actual types. Two ints produce 12, while two strings concatenate.|在 CPython 3.10 中，BINARY_ADD 消耗两个操作数并压入结果。数值和序列协议根据实际类型决定 + 的含义。两个整数得到 12，两个字符串则拼接。
RETURN_VALUE|返回结果|RETURN_VALUE removes the result from the callee’s stack. The caller receives 12 as the result of the call and passes it to print. This diagram models the example. Trace records the opcodes CPython actually visits.|RETURN_VALUE 从被调用帧弹出结果。调用方得到 12 并传给 print。图中演示该例的栈变化，追踪面板记录 CPython 实际经过的指令。
""",
    "The JVM uses iadd for two int operands and different instructions for other numeric types. CPython 3.10 can use BINARY_ADD for several types. Later CPython releases have different bytecode, including BINARY_OP.|JVM 用 iadd 处理两个 int，其他数值类型有不同指令。CPython 3.10 的 BINARY_ADD 能处理多种类型。后续版本的字节码有所变化，例如改用 BINARY_OP。",
    "Replace 7 and 5 with '7' and '5'. Compare the add function’s instructions and its result. Then try one string and one integer.|把 7 和 5 换成 '7' 和 '5'。对比 add 的指令与输出，再试一个字符串加一个整数。",
    "Just after BINARY_ADD in the original example, what is on the value stack?|原例执行完 BINARY_ADD 后，值栈里有什么？",
    ["7 and 5|7 和 5", "12|12", "Nothing|空栈"],
    1,
    "The instruction pops two operands and pushes one result. RETURN_VALUE consumes it later.|指令弹出两个操作数，再压入一个结果。随后 RETURN_VALUE 才取走它。",
    "library/dis.html",
    JVM + "jvms-2.html#jvms-2.6.2",
    "Python/ceval.c",
)

lesson(
    "frames",
    "Functions and call frames|函数与调用帧",
    "How can recursive calls use the same local name safely?|递归调用为什么能安全使用同名局部变量？",
    """
def total(n):
    if n == 1:
        return 1
    return n + total(n - 1)

print(total(3))
""",
    "6",
    """
Call 3|调用 3|Executing def constructs a function from a code object and its globals. Calling total(3) establishes an execution frame with n bound to 3, a current instruction position and its own temporary value stack.|执行 def 会用代码对象和全局环境构建函数。调用 total(3) 时建立执行帧，其中 n 绑定为 3，帧还持有指令位置和自己的临时值栈。
Call 2|调用 2|The caller needs the result of total(2) before it can add. Its instruction position and pending operand remain suspended while another frame uses the same code object with n bound to 2.|调用方要先得到 total(2) 才能相加。原帧保留指令位置与待用操作数，另一个帧复用同一代码对象，但 n 绑定为 2。
Call 1|调用 1|The third invocation takes the base case. Its f_code matches the other two, while f_locals differs. Following f_back during the call identifies the waiting callers.|第三次调用进入终止条件。它的 f_code 与前两次相同，f_locals 却不同。沿调用时的 f_back 能找到等待中的调用方。
Unwind|逐层返回|The innermost call returns 1. The middle frame resumes and computes 2 + 1. The first then computes 3 + 3. A returned frame may stay alive if a traceback or debugger still references it.|最内层返回 1。中间帧恢复并计算 2 + 1。最外层随后计算 3 + 3。如果回溯或调试器仍有引用，已返回的帧也可能继续存活。
""",
    "Both runtimes give a call its own locals and operand stack. Python exposes frame objects to inspection. CPython limits recursion depth, so a deep algorithm can require an explicit stack.|两种运行时都给调用分配独立的局部变量和操作数栈。Python 还允许检查帧对象。CPython 有递归深度限制，深层算法可能需要显式栈。",
    "Change total(3) to total(5). In Trace, step through the calls and watch n decrease and then increase as earlier frames resume.|把 total(3) 改成 total(5)。在追踪中观察递归时 n 变小，旧帧恢复时 n 又变大。",
    "Which part do the three calls share?|三次调用共享哪一项？",
    ["The local variable n|局部变量 n", "Their current instruction|当前指令位置", "The code object|代码对象"],
    2,
    "Each activation has its own state. All three execute instructions from the same total.__code__.|每次调用有独立状态，三次都执行同一个 total.__code__ 中的指令。",
    "reference/datamodel.html#frame-objects",
    JVM + "jvms-2.html#jvms-2.6",
    "Objects/frameobject.c",
)

lesson(
    "errors",
    "Exceptions and unwinding|异常与栈展开",
    "How does a caller catch a failure inside another function?|调用者怎样捕获另一个函数中的异常？",
    """
def read():
    try:
        return int("bad")
    finally:
        print("cleanup")

try:
    read()
except ValueError as err:
    print(type(err).__name__)
""",
    "cleanup\nValueError",
    """
Raise|抛出异常|int cannot parse the string. A ValueError interrupts normal evaluation before the return completes. The exception carries traceback information about where the failure traveled.|int 无法解析该字符串。ValueError 在返回完成前中断正常求值。异常携带回溯信息，记录错误传播经过的位置。
Finally|执行清理|The pending exception transfers control to the finally suite inside read. The cleanup print runs first. This suite finishes normally, so the original exception continues propagating.|待处理的异常把控制权转到 read 内部的 finally。清理信息先打印。该代码块正常结束，于是原异常继续传播。
Unwind|展开调用帧|No handler in read consumes this error. The call exits exceptionally and the caller's protected region gets a chance to handle the exception. A traceback can retain references to those frames.|read 中没有处理该错误的 except。调用异常结束，外层受保护区域获得处理机会。回溯对象可能继续持有这些帧的引用。
Catch|捕获异常|The caller matches ValueError, temporarily binds err and prints its type. Python clears the exception target when leaving the except suite to help break reference cycles.|调用方匹配 ValueError，临时绑定 err 并打印异常类型。退出 except 时 Python 清除异常目标，以帮助打破引用环。
""",
    "Both languages unwind calls and run cleanup code. Java has checked exceptions. Python selects handlers at runtime without a throws declaration. CPython 3.10 bytecode for protected regions differs from 3.11 and later.|两种语言都会展开调用并执行清理。Java 有受检异常，Python 在运行时选择处理器，无需 throws 声明。CPython 3.10 的异常相关字节码与 3.11 及之后版本不同。",
    "Replace ValueError with TypeError in the handler. Which output survives the uncaught exception? Then replace 'bad' with '9'.|把处理器里的 ValueError 改成 TypeError。异常未被捕获时仍有哪些输出？再把 'bad' 换成 '9'。",
    "Which line appears first with the original input?|原始程序先打印哪一行？",
    ["cleanup|cleanup", "ValueError|ValueError", "No output|没有输出"],
    0,
    "The inner finally runs while leaving read. Only then can the outer handler print the exception type.|离开 read 时先执行内部 finally，然后外层处理器才会打印异常类型。",
    "reference/compound_stmts.html#the-try-statement",
    JVM + "jvms-2.html#jvms-2.10",
    "Python/ceval.c",
)


lesson(
    "class",
    "How a class is created|类的创建过程",
    "When does the class body run, and when does the name exist?|类体何时运行？类名何时才可用？",
    """
class Field:
    def __set_name__(self, owner, name):
        print("field", name)

class Base:
    def __init_subclass__(cls):
        print("base", cls.__name__)

class Book(Base):
    print("body")
    title = Field()

print("bound", Book.__name__)
""",
    "body\nfield title\nbase Book\nbound Book",
    """
Prepare|准备命名空间|When execution reaches class Book(Base), Python evaluates the base and chooses a compatible metaclass, here type. The metaclass's __prepare__ hook supplies the namespace for the body.|执行到 class Book(Base) 时，Python 求出基类并选择兼容的元类，此处为 type。元类的 __prepare__ 钩子为类体提供命名空间。
Body|执行类体|The class body is executable code. It prints body and binds the Field instance under title in the prepared namespace. A def here would create a function without running its body.|类体是一段可执行代码。它打印 body，并在准备好的命名空间里把 Field 实例绑定到 title。类体中的 def 则创建函数，不会立即执行函数体。
Build type|构造类对象|The metaclass receives the name, bases and populated namespace. During type.__new__, the title object receives __set_name__(Book, 'title'). Next the parent hook __init_subclass__ runs for Book.|元类接收类名、基类和填充后的命名空间。type.__new__ 期间，title 对象收到 __set_name__(Book, 'title')，随后执行父类的 __init_subclass__ 钩子。
Bind name|绑定类名|Once class construction completes, class decorators, if present, are applied from the inside out. The final result is bound to Book in the surrounding scope. No Book instance was required.|类构造结束后，若有类装饰器，会从内向外依次应用。最终结果才在外层作用域绑定为 Book。整个过程无需创建 Book 实例。
""",
    "The JVM loads a class, links it through verification and preparation with resolution potentially deferred, then initializes it on specified uses. Python executes a class statement to build an object. Reaching the same statement again can create a new class.|JVM 加载类后进行链接，其中包含验证、准备和可延迟的解析，再在指定使用场景下初始化。Python 执行 class 语句来构建对象。再次执行同一语句可以产生新类。",
    "Add author = Field() directly under title. Run and compare the order of __set_name__ and __init_subclass__. Try a decorator that prints before returning the class.|在 title 下一行添加 author = Field()。运行并比较两个钩子的顺序。再加一个返回类之前先打印的类装饰器。",
    "Which hook observes the title field before the parent subclass hook runs?|父类的子类初始化钩子运行前，哪个钩子先收到 title 字段名？",
    ["Book.__init__|Book.__init__", "Field.__set_name__|Field.__set_name__", "Book.__del__|Book.__del__"],
    1,
    "type.__new__ first dispatches __set_name__ to attributes that define it, then calls the immediate parent’s __init_subclass__ in method resolution order.|type.__new__ 先通知提供 __set_name__ 的属性，随后按方法解析顺序调用直接父类的 __init_subclass__。",
    "reference/datamodel.html#customizing-class-creation",
    JVM + "jvms-5.html",
    "Objects/typeobject.c",
)

lesson(
    "instance",
    "Allocation and initialization|分配与初始化",
    "What actually happens when you call a class?|像函数一样调用类时，究竟发生了什么？",
    """
class Ticket:
    def __new__(cls, seat):
        print("new", seat)
        return super().__new__(cls)

    def __init__(self, seat):
        print("init", seat)
        self.seat = seat

item = Ticket(8)
print(item.seat)
""",
    "new 8\ninit 8\n8",
    """
Call type|调用元类|Ticket is an object whose type is type. Ticket(8) invokes the metaclass call machinery, here type.__call__. This orchestrates object creation after the class already exists.|Ticket 本身是一个类型为 type 的对象。Ticket(8) 进入元类的调用逻辑，此处为 type.__call__。它在类已存在后协调实例创建。
__new__|创建对象|Ticket.__new__ receives the class and the requested seat. Delegating to object.__new__ via super creates an instance. A custom __new__ could return an existing object instead.|Ticket.__new__ 接收类与指定座位。通过 super 委托给 object.__new__ 创建实例。自定义 __new__ 也可以返回已存在的对象。
__init__|初始化|The result is a Ticket instance, so normal type calling invokes its initializer with the original argument. __init__ sets the instance attribute and must return None.|返回值是 Ticket 实例，因此默认元类调用会用原实参执行初始化方法。__init__ 设置实例属性，且必须返回 None。
Bind item|绑定实例|After initialization succeeds the call result is bound to item. Names hold references. Reassigning item later changes that binding and does not call __init__ again on the old object.|初始化成功后调用结果绑定为 item。名称持有引用。之后重新给 item 赋值会改变绑定，并不会再次调用旧对象的 __init__。
""",
    "Java bytecode typically uses new followed by invokespecial for the constructor <init>. Python separates __new__ and __init__ and can customize the metaclass call itself. Java class initialization <clinit> is a separate phase.|Java 字节码通常用 new 分配对象，再用 invokespecial 调用构造器 <init>。Python 分离 __new__ 与 __init__，还可自定义元类调用。Java 的类初始化 <clinit> 是另一阶段。",
    "Return 42 from __new__ and print item instead of item.seat. Observe which print disappears and what item becomes.|让 __new__ 返回 42，并把最后一行改成打印 item。观察哪条输出消失，以及 item 变成了什么。",
    "If __new__ returns an unrelated int under the default metaclass, what happens next?|默认元类下，若 __new__ 返回一个无关的 int，接下来会怎样？",
    [
        "Ticket.__init__ runs twice|执行两次 Ticket.__init__",
        "Python wraps the int in Ticket|Python 自动封装成 Ticket",
        "Ticket.__init__ is skipped|跳过 Ticket.__init__",
    ],
    2,
    "The usual initialization step requires the result to be an instance of the requested class or a subclass.|常规初始化步骤要求返回值是所请求类或其子类的实例。",
    "reference/datamodel.html#object.__new__",
    JLS + "jls-12.html#jls-12.5",
    "Objects/typeobject.c",
)

lesson(
    "lookup",
    "Descriptors and the MRO|描述符与方法解析顺序",
    "Why can a property override a value in an instance dictionary?|为什么属性可以覆盖实例字典里的同名值？",
    """
class Base:
    @property
    def label(self):
        return "property"

class Child(Base):
    pass

obj = Child()
obj.__dict__["label"] = "instance"
print(obj.label)
print([c.__name__ for c in Child.__mro__])
""",
    "property\n['Child', 'Base', 'object']",
    """
Search MRO|查找 MRO|For normal obj.label lookup, object.__getattribute__ searches for the first class attribute named label along Child's method resolution order (MRO). Python uses C3 linearization for ordinary inheritance.|正常读取 obj.label 时，object.__getattribute__ 沿 Child 的方法解析顺序（MRO）查找第一个名为 label 的类属性。通常继承使用 C3 线性化。
Descriptor|数据描述符|Base provides a property. Its type defines a getter and the data descriptor machinery for setting, even when no setter function was supplied. Such a readable data descriptor takes priority over the instance dictionary.|Base 提供一个 property。其类型具有读取和设置相关的数据描述符机制，即使没有提供 setter 函数也是如此。可读的数据描述符优先于实例字典。
Instance|实例字典|If that priority rule does not apply, the next candidate is the instance dictionary. A normal Python method is a non-data descriptor, so an instance entry can shadow it. This branch is skipped in our example.|若上述优先规则不适用，再查找实例字典。普通 Python 方法是非数据描述符，可能被实例属性遮蔽。原例跳过这一分支。
Fallback|后备查找|Otherwise Python uses the class candidate, binding a non-data descriptor via __get__ when applicable. If attribute access raises AttributeError, normal dot access can invoke __getattr__ as a final fallback.|否则使用类中的候选属性，若它是非数据描述符则通过 __get__ 绑定。当属性访问抛出 AttributeError 时，点号访问还可调用 __getattr__ 兜底。
""",
    "Java fields and virtual methods follow different selection rules. Python's attribute access protocol can turn a function stored on the class into a bound method or run a property getter through the same dot syntax.|Java 的字段和虚方法遵循不同的选择规则。Python 的属性协议可用相同的点号语法把类中的函数变为绑定方法，或执行 property 的 getter。",
    "Remove @property while keeping the dictionary entry. Run, then remove that entry as well and try obj.label().|删掉 @property，保留字典中的同名项并运行。然后再删掉字典项，尝试 obj.label()。",
    "What does obj.label produce in the original code?|原代码的 obj.label 会得到什么？",
    ["'property'|'property'", "'instance'|'instance'", "A bound method|绑定方法"],
    0,
    "property is a data descriptor. Its getter wins even though the instance dictionary contains the same key.|property 是数据描述符。即使实例字典里存在同名键，依然优先调用 getter。",
    "howto/descriptor.html#invocation-from-an-instance",
    JLS + "jls-15.html#jls-15.11",
    "Objects/object.c",
)

lesson(
    "memory",
    "References and cyclic GC|引用计数与循环回收",
    "Why can unreachable objects still have references?|为什么已经不可达的对象仍可能有引用？",
    """
import gc, weakref

class Node:
    pass

gc.disable()
a, b = Node(), Node()
a.peer, b.peer = b, a
watch = weakref.ref(a)
del a, b
print(watch() is None)
gc.collect()
print(watch() is None)
gc.enable()
""",
    "False\nTrue",
    """
Link|建立引用|Each name refers to an object. Storing b as a.peer and a as b.peer adds strong edges in both directions. The weak reference watch lets us observe A without keeping it alive.|每个名称都指向一个对象。把 b 存入 a.peer、把 a 存入 b.peer 后形成双向强引用。弱引用 watch 能观察 A，却不会延长其寿命。
Delete|删除绑定|del a, b removes the two names. Each node still has an incoming strong edge from the other, so neither reaches a zero reference count. Automatic cyclic collection is disabled here for the demonstration.|del a, b 删除两个名称。节点仍各有一条来自对方的强引用，因此引用计数都没有降至零。本例为演示而暂时关闭自动循环回收。
Trace cycle|识别循环|An explicit gc.collect() still works. CPython's cycle collector examines tracked objects, accounts for internal references and separates the unreachable group from objects reachable from outside the group.|显式 gc.collect() 仍然有效。CPython 循环收集器检查受跟踪对象，扣除内部引用的影响，将从外部仍可达的对象与不可达组区分开。
Collect|释放对象|The isolated cycle is reclaimed and the weak reference returns None. This is CPython behavior under the conditions shown. Use a context manager when a file or socket must close at a predictable time.|孤立环被回收，弱引用返回 None。这是在所示条件下的 CPython 行为。需要确定文件或套接字的关闭时机时应使用上下文管理器。
""",
    "JVM collectors typically reason about reachability from roots. CPython 3.10 normally releases objects at zero references and supplements this with cyclic GC. Neither language promises a specific time for memory to return to the operating system.|JVM 收集器通常从根对象分析可达性。CPython 3.10 通常在引用计数归零时释放对象，并以循环回收补充。两种语言都不承诺何时把内存归还给操作系统。",
    "Keep another strong reference with saved = a before del. Run again. Why does watch() survive a full collection?|在 del 前加入 saved = a 保留强引用。再次运行，为什么完整回收后 watch() 仍然有效？",
    "Does gc.disable() stop an explicit gc.collect()?|gc.disable() 会阻止显式调用 gc.collect() 吗？",
    [
        "Yes, all collection stops|会，所有回收都停止",
        "No, it disables automatic cycle collection|不会，它只关闭自动循环回收",
        "Only on Windows|只有 Windows 会",
    ],
    1,
    "The demonstration controls the timing of cyclic collection. Reference counting continues, and the explicit collection still runs.|本例控制自动循环回收的时机。引用计数继续工作，显式回收仍然执行。",
    "library/gc.html",
    JVM + "jvms-2.html#jvms-2.5.3",
    "Modules/gcmodule.c",
)


lesson(
    "yield",
    "Generators and suspension|生成器与挂起",
    "How does next() resume a computation in the middle?|next() 怎样从中间继续计算？",
    """
import inspect

def stream():
    x = 3
    yield x
    yield x + 1

g = stream()
print(inspect.getgeneratorstate(g))
print(next(g))
print(inspect.getgeneratorstate(g))
print(next(g))
print(next(g, "done"))
print(inspect.getgeneratorstate(g))
""",
    "GEN_CREATED\n3\nGEN_SUSPENDED\n4\ndone\nGEN_CLOSED",
    """
Create|创建|A yield in the body makes stream a generator function. Calling stream() produces a generator iterator and leaves its body waiting. At GEN_CREATED, no assignment to x has executed yet.|函数体内的 yield 使 stream 成为生成器函数。stream() 返回生成器迭代器，函数体仍在等待。GEN_CREATED 状态下尚未给 x 赋值。
Start|首次执行|The first next(g) begins running the body. While it executes, its state is GEN_RUNNING. The generator binds x to 3 and reaches the first yield.|第一次 next(g) 启动函数体。执行时状态为 GEN_RUNNING。生成器将 x 绑定到 3，运行到首个 yield。
Suspend|挂起|yield delivers a value to the caller while preserving the frame's progress and locals. In GEN_SUSPENDED the next advance can reuse x. The second next(g) resumes and yields 4.|yield 向调用者交出一个值，并保存执行进度和局部变量。GEN_SUSPENDED 状态下，下次推进仍可使用 x。第二次 next(g) 恢复执行并产出 4。
Finish|结束|The third advance reaches the end. The iterator reports exhaustion with StopIteration. next(g, 'done') converts that outcome to a default value. Further advances cannot restart this generator.|第三次推进到达结尾，迭代器以 StopIteration 表示耗尽。next(g, 'done') 将此结果转换为默认值。继续推进无法重新启动该生成器。
""",
    "A Java Iterator can keep a position in fields between calls. A Python generator retains the suspended computation itself. It can express that state using ordinary local variables and yield.|Java 的 Iterator 可把位置保存在字段中。Python 生成器保留被挂起的计算本身，用普通局部变量和 yield 表达迭代状态。",
    "Insert print(g.gi_frame.f_locals) immediately after the first next. Then replace next(g, 'done') with next(g) and inspect the exception.|第一次 next 后加入 print(g.gi_frame.f_locals)。再把 next(g, 'done') 换成 next(g)，查看异常。",
    "When does x = 3 first execute?|x = 3 第一次在何时执行？",
    [
        "When def executes|执行 def 时",
        "When g is created|创建 g 时",
        "On the first next(g)|第一次 next(g) 时",
    ],
    2,
    "Creating the iterator defers the body. The first advance runs through the first yield.|创建迭代器时函数体尚未执行，第一次推进才会运行到第一个 yield。",
    "reference/expressions.html#yield-expressions",
    "https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/Iterator.html",
    "Objects/genobject.c",
)

lesson(
    "gil",
    "Threads and the GIL|线程与全局解释器锁",
    "What can a second thread do while the first one waits?|第一个线程等待时，另一个线程可以做什么？",
    """
from threading import Thread, Event

ready = Event()

def worker():
    ready.wait()
    print("worker")

t = Thread(target=worker)
t.start()
print("main")
ready.set()
t.join()
print("joined")
""",
    "main\nworker\njoined",
    """
Start|启动线程|This lab uses CPython 3.10. Its global interpreter lock (GIL) allows only one thread at a time to execute Python bytecode in the process. Starting a thread makes another execution path available.|本实验室使用 CPython 3.10。全局解释器锁（GIL）使进程中同一时刻只能有一个线程执行 Python 字节码。启动线程后多了一条可调度的执行路径。
Wait|等待信号|If the worker reaches ready.wait() before the event is set, it blocks and allows another thread to run. Blocking I/O often releases the GIL too. If the flag is already set, wait returns immediately.|若工作线程在事件置位前执行 ready.wait()，它会阻塞并允许其他线程运行。阻塞式 I/O 通常也会释放 GIL。如果事件已置位，wait 就立即返回。
Signal|发出信号|The main thread prints first, then sets the event. Only now may the worker pass wait and print. The ordering comes from Event. A read, change and write across several instructions still needs synchronization.|主线程先打印，再设置事件。此后工作线程才能通过 wait 并打印。顺序由 Event 保证。跨多条指令的读改写仍需同步机制。
Join|等待结束|join waits for the worker to finish. CPU-heavy pure Python often benefits from separate processes in this runtime. Native code may run in parallel when it releases the GIL. Other builds and implementations can differ.|join 等待工作线程结束。本运行时的纯 Python 计算密集型任务常可受益于多进程。释放 GIL 的原生代码也可并行运行。其他构建和实现可能不同。
""",
    "Java threads can execute Java code in parallel on different cores. Both languages provide explicit synchronization for application invariants. Python's GIL in this build cannot promise a whole operation involving several statements is atomic.|Java 的多个线程可以在不同核心上并行执行 Java 代码。两种语言都提供显式同步来维护应用约束。本版本 Python 的 GIL 无法保证多条语句组成的操作具有原子性。",
    "Move print('joined') above ready.set(). Predict the new order before running. Trace follows the main thread only. Output includes both threads.|把 print('joined') 移到 ready.set() 上方。运行前先预测顺序。追踪只记录主线程，输出包含两个线程。",
    "What guarantees that worker prints after main in this example?|本例中什么保证 worker 在 main 后打印？",
    ["The Event flag|Event 事件标志", "The GIL alone|仅靠 GIL", "The thread name|线程名称"],
    0,
    "The worker cannot pass wait until the event is set. The main thread sets it after printing. No particular OS schedule is assumed.|事件置位之前工作线程不能通过 wait。主线程先打印后置位，无需假设特定的系统调度顺序。",
    "library/threading.html",
    JLS + "jls-17.html",
    "Python/ceval_gil.h",
)
