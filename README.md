# Java2Python Lab 3.7

A local desktop workbook for Java developers learning Python. Open the **Start Java2Python Lab** shortcut or extract the portable ZIP and start **Java2Python Lab.exe** with its **_internal** folder beside it. The Windows build includes Python 3.10. Live Java runs need a full **JDK 17 or newer** with both `java` and `javac` on PATH. Lessons have recorded examples for immediate exploration.

## From a direct port to idiomatic Python

Open **Learn → Functions & streams → Closure state** (lesson 19). At the second walkthrough stop, the first call has returned, yet `balance` is still 13. Where does that state live in each language?

![A closure and a class keeping the same running balance in Coach](compare-styles.png)

1. Choose **Compare styles** to open both Python drafts in Coach. Press **F5** to check the sample. Both start at 10 and report `[13, 8, 9]`.
2. In the direct port, replace `account.add(n)` with `Account(start).add(n)`. Predict the result before running again. Creating a new account for each change produces `[13, 5, 11]` because the deposits and withdrawals no longer share state.
3. Switch to **Direct port vs Java** or **Idiom vs Java** to compare with the Java class. The two Python drafts save separately. The curved arrow above the right editor restores the direct port in the two-Python view. Press **Ctrl+Z** to undo a reset.
4. Select **Open lesson → Try practice → Stretch**. Build two independent counters and alternate updates between them. Each counter needs its own captured state.

| Lessons | Chapter | Questions to explore |
|---|---|---|
| 17–20 | Functions & streams | When does a pipeline read the next item? What survives a yield? When does a decorator run? |
| 21–24 | Python data models | Who closes the resource after an exception? What do annotations guarantee? What makes a useful key or protocol? |
| 25–28 | Design & testing | When does function order matter? How can a provider be replaced? How do tasks return results and mocks record calls? |

All 32 **Coach → Java → Python** topics have a Java reference, a direct Python port and a Python idiom. **Idiom vs direct port** runs both editable Python versions without a JDK. Only run trusted code. Matching examples check the displayed outputs. Practice evaluates case results and does not require a particular implementation.

## Work through a lesson

Open **Learn** or start with `--learn`. Each of the 28 lessons links an explanation, a prediction and two practice problems. Try **Recursion** to see how the same line can run with different local values.

![The recursion walkthrough showing the caller resuming with n equal to 5 and smaller equal to 24](walkthrough.png)

1. Select **Walkthrough** on the original example. **Next stop** moves the paired trace from the call to the base case and then back to the waiting caller. At the third stop, `smaller` is 24 and the highlighted multiplication has yet to execute. Step freely with **F9/F10** and choose **Return to stop** to rejoin the guide.
2. Select **Predict output** at the final stop. Both snippets add 3, 2 and 1 as their calls return. Predict how a different base case affects each answer. You can revisit all 34 questions through **Predict outputs**.
3. Choose **Try practice**. **Core** asks for factorial. Switch to **Stretch** to apply the same reasoning to Euclid’s algorithm. Identify which argument shrinks and when the recursion must stop.
4. Press **F5**. **Review case** opens the first failing input. Switch cases to compare what each one checks, then choose **Show approach** and **Study solution** when you need more help. Reading a solution leaves your code and score intact.

![A failed longest-run exercise showing three failing cases, two passes, a targeted explanation and the worked Python solution](stretch.png)

The 28 Core exercises have 129 cases and the 28 Stretch exercises add 140. Each level saves separate drafts and progress. The sidebar shows completion for the active level. In the copying and unique-value exercises the checker also verifies that inputs are unchanged when the function returns.

## Benchmark your own Python

Open **Coach → Benchmark** and select **Double the evens**. Press **F5** to compare the original loop with a list comprehension. Try **Count values** with mixed integers and then with many duplicates. Does the faster version change with input size?

![Benchmark comparing two Python functions on three list sizes](benchmark.png)

- Edit either version, choose **Copy A → B** to start from the original, or **Copy review pair** to bring in a suggestion from Review. Each example saves its two drafts separately. **Ctrl+Z** undoes changes in the focused editor.
- Define `solve(nums)` on each side. Allow for an empty list. Keep imports and function definitions at the top level, return a value without printing, and leave the input unchanged. Only benchmark trusted functions. The worker repeats both versions with your file and network permissions. **Esc** cancels the run. The time limit is 12 seconds.
- The worker compares returned values on three edge cases and fresh lists of 100, 1,000 and 10,000 integers. It checks every timed call against the first result for that size. A difference, changed input or error stops the comparison. Matching samples cannot prove equivalence.
- Each row shows the median of nine calls per version, alternating which runs first. Timing excludes startup, list copies and result checks. Bars are scaled within a row. Compare the numbers across rows. Very short timings and differences below 5% are flagged. **Copy CSV** copies the measurements in microseconds.

## Review Python with Code Coach

Open **Coach** or launch with `--coach`. Try **Loop demo** to see how a Java-style indexed loop becomes a Python list comprehension. Select a finding to highlight the relevant line and read the trade-offs.

![Code Coach comparing an indexed loop with a list comprehension and matching output](coach.png)

1. Press **F5** to run the two versions. Both should print `[16, 8, 12]`. **Apply edit** changes the Coach draft. **Ctrl+Z** undoes it. When the right pane shows the saved original, check **Run original too** to include it in the comparison.
2. Click **Time demo** to measure only the two built-in functions on 10,000 integers. The worker checks that their results agree, alternates run order and reports the median per call across nine batches of ten. This excludes startup and tracing. Timings vary by machine and input.
3. Try your own code with **Review in Coach** in the Python editor menu, or click the lightbulb in **Problems** to include the selected case. **Memory lab** takes a copy of the Coach draft for tracing. These actions leave the source draft and grading progress intact.

The offline reviewer checks up to 60,000 characters without executing the draft. Its 40 rules flag issues such as shared defaults, repeated indexing and missing dictionary keys. Some findings offer edits. Check the assumptions and run representative inputs before adopting a suggestion. **Run only trusted code** as running both versions can repeat side effects.

Choose **Java → Python** for 32 three-way comparisons, **Pitfalls** for 15 output predictions, or **Refactor** for 20 challenges. Each challenge checks four cases, input preservation and the presence of the requested Python construct in `solve`. Passing these checks cannot prove a general solution. Drafts, copied input and completion marks stay in `%LOCALAPPDATA%\Java2Python Lab\coach.json`.

## Visualize an algorithm

Open **Visualize** or launch with `--visualize`. Seven examples cover binary search, two pointers, sliding windows, stacks, dictionaries, edit distance and recursion. **My code** starts with an editable bubble sort. All eight include recordings you can explore offline.

![Binary search showing the active range, midpoint, Python source and recorded local variables](visualize.png)

1. Choose **Binary search**. Change the JSON input to `[[2, 5, 8, 12, 17, 23, 36], 17]`. The Python script receives that value as `data`. Edit the source or input and press **F5** to record a fresh run.
2. Press **F6** to play or pause, **F9/F10** to step, or drag the timeline. Click a line number or press **F8** to set a replay breakpoint. The marker shows the next line or a recorded return. The final output belongs to the completed run.
3. Select a variable above the diagram. Click a cell to pin its value, then choose **Next change** to skip to the next change in values or pointers. Array pointers use common local names such as `left`, `right`, `lo`, `hi`, `mid`, `i` and `j`.
4. Try **Recursion** and select a node to revisit the start of a call. The tree grows with the recording and displays return values as calls finish.

![A Fibonacci call tree in dark mode showing active and completed calls](recursion-dark.png)

Use **From Playground**, the Python editor's **Visualize algorithm** menu item, or the chart button above a Python problem submission to copy code into **My code**. A problem copy receives the selected case's arguments as `data`. Imports and saved drafts wait for **F5**. **Ctrl+S** exports the Python script with its current JSON input. Only run trusted code. The worker inherits your file and network permissions.

Visualize records Python execution on the main thread. It retains up to 1,200 events or 180 calls, with up to eight collections and 320 cells per snapshot. Large values are summarized. The display supports built-in lists, tuples, strings and dictionaries. Drafts stay in `visuals.json` alongside the other progress files.

Use the moon or sun in the header to switch themes. Drag the divider between panels to resize them or double-click it to restore the default width. These preferences are saved locally.

## Debug a failing case

![Two Sum paused at the second dictionary lookup with the watched value showing index zero](trace-case.png)

1. In **Problems**, search for **#1 Two Sum**. Try the Python solution with `if seen.get(target - x):` in place of `if target - x in seen:`. Choose **Run examples**. The second example fails because the matching index is zero.
2. Select **Trace case** to run that input again with your submission and the other language's reference solution. The two editors contain temporary copies. Use **Problems** to return to your original draft. The comparison checks printed text. Use **Run case** for the problem's answer rules, including order-independent results.
3. In the Python editor, click the line number beside the lookup or press **F8** on that line. Select **Watch → seen** under Python locals. Press **F6** twice, waiting for each pause. On the second visit, the dictionary contains `{6: 0}`. The lookup succeeds but the condition treats zero as false.
4. Return to **Problems**, fix the condition and choose **Run case**. Press **F5** to grade every built-in case. Only the full suite earns credit.

Use **Custom** to save extra cases per problem. For Two Sum, enter `[[2, 7, 11], 9]` as the JSON argument array and `[0, 1]` as the expected result. Both languages share these inputs. Select a saved case and choose **Custom** again to edit, duplicate or delete it.

Breakpoints pause **recorded playback**. The program has already executed, including any side effects. Watches pin recorded values by name for the current pair of editors. Both controls work in Learn, Practice and Playground, including problem traces.

## Watch your Python code run

Open **Internals → Memory lab**, or launch the executable with `--memory`. Paste a script or choose **Open .py** for a UTF-8 Python file. You can also select **Inspect in Memory lab** from the three-dot menu in the Python Playground editor. The lab copies your code into a separate draft. Loading a file never executes it. **Run only code you trust** because the worker has your file and network permissions.

![Two frames sharing a Node and a pair of objects referring to each other](memory.png)

| Control | What happens |
|---|---|
| Live step | Starts a fresh Python worker and pauses before the first instruction. The editor locks while the run is live. |
| F10 / F9 | Advance or revisit a recorded snapshot. Use Line or Opcode to select the step size. |
| F6 | Play or pause. Change the playback speed between 0.5× and 4×. |
| Finish run | Continue the live program to completion without further pauses. |
| F5 | Record the execution for replay. During a running job, F5 or Escape stops the worker. |
| Next GC | Jump to the next recorded collection, wrapping back to the first. Orange ticks mark observed collections. |
| Object card | Select it to highlight its incoming and outgoing edges. Click again to clear the selection. |
| Chart or slider | Jump to a previous snapshot. Moving forward through saved history does not execute the statements twice. |

F9 shows history while the worker stays at its furthest pause. It cannot undo a file write or other external effect. At the newest snapshot F10 resumes the worker. Only the main thread is paused. Background threads, clocks and external effects can continue. Leaving a live run, changing language or switching modes stops the worker. The timeout is five seconds of uninterrupted running between pauses. An idle live pause expires after ten minutes.

### Follow the two-node example

1. At `return right`, follow `root` in the module and `left` in the active frame. Both arrows lead to the same numbered object.
2. Advance to `del root`. The call has returned. The module now holds both `root` and `alias`. Each node points to the other through `.peer`.
3. Step past both deletions. With automatic cyclic collection disabled in this demo, the two objects remain in a cycle. Amber indicates that no strong path from a variable in the diagram was found. Other references can exist outside the graph.
4. Advance through `gc.collect()`. The weak references clear and the graph loses the two nodes. Distinguish the per-object observations from the generation totals returned by [CPython GC callbacks](https://docs.python.org/3.10/library/gc.html#gc.callbacks). The totals cover the entire worker, including tracing overhead. Reference counting can also release an object between GC cycles.
5. Copy `root` into `saved` before either deletion. Predict what remains after collection and run again.

### What the diagram measures

The graph follows visible frame locals, containers, user instance attributes, slots and selected closure and class bindings. Scalars appear inline. Dashed arrows are weak links. GC badges identify tracked objects. The chart sums the [shallow sizes](https://docs.python.org/3.10/library/sys.html#sys.getsizeof) of the expanded objects once each, excluding separate storage and inline values. A plus sign indicates missing sizes. The chart is a partial view of the heap.

Labels use observed object identities and [weak references](https://docs.python.org/3.10/library/weakref.html) when supported. CPython may reuse addresses. For tracked containers without weak-reference support, the lab looks for an intact previously observed cycle edge when a root disappears. Losing sight of an object alone cannot confirm that it was collected. The inspector never forces a collection between user steps.

The graph is bounded to 10 user frames, 14 names per frame, 28 expanded objects and 10 fields per object. It excludes internal temporaries and native allocations. Capture stops after 600 opcode events. **Live step** pauses at that boundary to let you stop or finish without further tracing. Changes to timing, reference counts and collection behavior are possible while inspecting a program.

## Python internals

Choose **Internals** in the top bar. You can also start the executable with `--internals`. The worked examples, diagrams, and VM comparisons are available offline. This edition teaches **CPython 3.10.6** and compares it with Java 17. Instruction names and runtime mechanisms can change between implementations and releases.

![Compilation stages, source code and the live Python syntax tree](internals.png)

| Lessons | Question to investigate | What to inspect |
|---|---|---|
| 01–03 | How does source become executable? | Tokens, AST, symbol tables, closure cells, import caches and .pyc files |
| 04–06 | What changes each time a function runs? | The evaluation loop, operands, frames, recursion and exception unwinding |
| 07–09 | When do a class and its instances come into existence? | Metaclasses, class bodies, hooks, allocation, initialization, descriptors and MRO |
| 10–12 | What can survive when execution stops or pauses? | Strong and weak references, cycles, generator state, thread scheduling and the GIL |

### Try a compiler experiment

1. Open **01 From source to bytecode**. Select **AST**. The expression `qty * 3 + 1` has an addition at its root. Select a node in the inspector to highlight the corresponding line. An operator without a line inherits the enclosing expression's line.
2. Edit the return expression to `qty * (3 + 1)`. Click **Compile** to inspect the program without executing it. The new **AST** still has an addition, but **Bytecode** shows a constant 4. CPython folded the constant expression while compiling.
3. Press **F5**. The result changes from 13 to 16. Open **Trace** and use **F9 / F10** to step or **F6** to play. Each snapshot shows the state just before the instruction. The trace lists the active calls and up to eight local bindings. Some instructions have [no associated source line](https://peps.python.org/pep-0626/).
4. Choose **Quick check** to test your prediction. A correct answer records progress for that lesson. The reset button restores the sample, and **Ctrl+Z** undoes a reset.

### Compare the two runtimes

**Compare VMs** places four pairs of small programs next to the instruction sequences produced by [javap](https://docs.oracle.com/en/java/javase/17/docs/specs/man/javap.html) and [dis](https://docs.python.org/3.10/library/dis.html). Start with addition, then follow a branch, a class initializer and a constructor call. Numbers in the two listings are byte offsets within their own code blocks.

![JVM and CPython instructions for creating an instance](compare-vms.png)

The four-stage illustrations model the supplied examples. The operand stack illustration in lesson 4 shows the effect **after** each operation. The live inspector shows data **before** each operation. Click **Memory** on an experiment to open the dynamic diagram for that script. **Lessons** returns to the worked example. Editing clears the old inspection results. The **Example recording** label identifies a verified preview. No edited code runs automatically.

Each experimental run uses a fresh local process with a five-second timeout. **Run only trusted code** because the worker has your file and network permissions. The inspector accepts up to 60,000 characters of source. It records up to 600 main-thread opcode events from the experiment, summarizes large values and caps long compiler listings at 1,200 rows. Worker threads can print output. Timing and object lifetime may change under tracing. See [Python tracing events](https://docs.python.org/3.10/library/sys.html#sys.settrace).

Each lesson links to Python documentation, Java documentation and a relevant file from CPython 3.10.6. Good starting points include the [compiler](https://github.com/python/cpython/blob/v3.10.6/Python/compile.c), [evaluation loop](https://github.com/python/cpython/blob/v3.10.6/Python/ceval.c), [Python class creation](https://docs.python.org/3.10/reference/datamodel.html#customizing-class-creation) and [JVM loading, linking and initialization](https://docs.oracle.com/javase/specs/jvms/se17/html/jvms-5.html).

Internals saves experiment drafts, the current topic and stage, and quiz progress in `%LOCALAPPDATA%\Java2Python Lab\internals.json`. Use **Ctrl+S** to export a Python script.

![The Problems workspace showing Trapping Rain Water](problems.png)

## Practice with 72 LeetCode problems

The app opens in **Problems**. The [full index](PROBLEMS.md) lists 16 Easy, 32 Medium and 24 Hard problems. Each entry links to its original LeetCode page. The lab includes independently written bilingual summaries, worked examples, hints, porting notes and reference solutions. It checks your work offline using 563 local cases. A local pass does not guarantee acceptance on LeetCode. The app never submits code to LeetCode.

1. Start with **#42 Trapping Rain Water**, or enter a number in search and press **Enter**. Prefix a number with `#` for an exact match. Filter by difficulty, topic or status. The star saves a problem for later.
2. Keep the supplied `Solution` method signature and replace the unfinished body. Switch between **Python** and **Java** at any time. Each problem keeps two separate drafts. **Ctrl+S** exports the active draft. Reset is undoable with **Ctrl+Z**.
3. **Run examples** tries the first two cases. **F5** runs every built-in case for the active language. The first failing case opens automatically. Use the case menu to review the others or read printed output under **Console**. The checker compares values and honors order-independent outputs where applicable. Complexity goals are study targets.
4. **Hint** includes a Java-to-Python note. **Solution → Trace both** opens example 1 in the side-by-side debugger. Press **F10** to advance or **F6** to play. Trace edits are stored separately from your submission and regular Playground drafts. Returning to a modified trace requires **F5** to execute it.
5. Checkmarks on each language record which versions have passed. The total counts a problem once, even if both pass. **Attempted** shows unfinished problems you have run. **Random from results** respects every active filter.

Try a sequence that builds on one idea.

| Focus | Start | Next | Challenge |
|---|---|---|---|
| Binary search | #704 Binary Search | #153 Find Minimum in Rotated Sorted Array | #4 Median of Two Sorted Arrays |
| Stacks | #20 Valid Parentheses | #739 Daily Temperatures | #84 Largest Rectangle in Histogram |
| Dynamic programming | #70 Climbing Stairs | #322 Coin Change | #312 Burst Balloons |
| Stock trading | #121 One trade | #123 Two trades | #188 Up to k trades |

![Java2Python Lab comparing the same loop in Java and Python](preview.png)

## Your first experiment

1. In **Learn**, open **Sum the evens**. The example opens before both programs add 4 to a running total of 8. Press **F10**. The next snapshot shows 12.
2. In the Python editor, change `n % 2 == 0` to `n % 2 != 0`. Press **F5**. The programs now sum different numbers. Click the difference indicator for the full output. The three-dot menu can restore the example.
3. Switch to **Practice**. Keep the supplied `solve(nums)` signature and replace the TODO and pass statement with your own solution. The test set includes an empty list and negative numbers. Use the arrow above Python to check just that side, or press F5 to run both.
4. Try **Stretch → Longest even run**. For `[2, 4, 7, 6, 8, 0]`, five numbers are even but the longest uninterrupted run has length three. Decide what should reset at 7 and what should survive.

## Modes and controls

- **Learn** gives you two editable implementations and a Python takeaway. Each original pair opens with real execution traces captured during the build. Edited files need a new run.
- **Practice** gives you a Java reference and an unfinished Python function. Fill in the function marked `# TODO`, which may be a helper such as `pick`, `checkout` or `quote`. Tests compare the types and values returned by `solve`. Passing all cases marks the current level complete for that lesson. The test counter opens case-by-case results.
- **Playground** accepts a Java program in a class named `Main` and a Python script. **Input** sends the same text to both programs on standard input. The editors keep separate drafts for all three modes.
- **Execution trace** shows local variables immediately before each highlighted line. The output boxes always show the final output of the last completed run. Select **Linked** to cycle through synchronized, Java-only and Python-only stepping.
- **F5** or **Ctrl+Enter** activates the current workspace’s run or check button. **F6** plays or pauses a trace. **F9 / F10** step back and forward. **Escape** stops a run. **F1** opens the guide. **Ctrl+S** exports the focused editor. The editor menus also open UTF-8 files, copy code and reset a draft.
- Click **English** in the top bar to switch to Simplified Chinese. The interface, lesson prompts, hints and quiz explanations are bilingual. Program output and runtime diagnostics stay in their original language.

## How the lab works

The Java helper compiles with debug metadata and uses the Java Debug Interface to inspect main-thread execution in `Main` and its nested classes. The Python runner uses `sys.settrace` on frames from `main.py`. The trace pairs similar operations, method names and local values. It preserves individual line events and may hold one side still for an extra step. This alignment is a teaching aid. Equal sample outputs do not establish that two programs are equivalent for every input.

The programs run in separate child processes using temporary working directories. **Run only code you trust.** They retain your account's file and network permissions. Timeouts are 14 seconds for Java, 12 seconds for Coach benchmark pairs and 4.5 seconds for ordinary Python runs. Paired traces keep up to 1,200 steps per side and summarize up to 20 local variables per frame. Outputs are limited to approximately 32 KB. The packaged Python environment supports the included lessons and common standard-library modules. Use the source build if you need additional packages.

Lessons, trace edits, shared input, language preference and quiz progress stay in `%LOCALAPPDATA%\Java2Python Lab\progress.json`. Problem drafts, stars and per-language progress use `problems.json` in the same folder. The app never executes saved drafts on startup. Use **Ctrl+S** for permanent copies. Launch with `--learn` to go directly to the original lessons.

## 中文快速入门

从 **学习 → 函数与数据流 → 闭包状态**（第 19 课）开始。第二处讲解时，首次调用已经结束，余额仍为 13。选择 **对比写法** 进入教练，按 **F5** 比较闭包和类的输出。把右侧的 `account.add(n)` 改为 `Account(start).add(n)`，预测余额为什么从 `[13, 8, 9]` 变成 `[13, 5, 11]`。点击 **进入课程 → 开始练习 → 进阶**，尝试实现两个互不影响的计数器。

第 17–20 课涵盖流、生成器、闭包与装饰器，第 21–24 课讲解上下文管理器、泛型、值对象和协议，第 25–28 课探讨函数组合、依赖注入、异步调度与测试替身。教练中的两份 Python 草稿独立保存，可与 Java 参考代码分别比较。选择「惯用写法与直接移植」时无需 JDK。只运行可信代码。练习按用例结果检查，不强制指定实现方式。

在 **学习** 中选择「递归调用」，点击 **分步讲解**，通过「下一处」查看调用、基准条件和逐层返回。第三处可以看到 n 为 5、smaller 为 24，高亮的乘法还未执行。用 **F9/F10** 自由回放，点击「返回讲解处」回到关键步骤。最后点击 **预测输出**，观察基准条件的变化怎样影响返回结果。28 课共 84 个讲解位置，侧栏可重做全部 34 道预测题。

进入 **练习** 后，在「基础」与「进阶」之间切换。递归课从阶乘延伸到欧几里得算法，配对课从最短列表截断延伸到补零配对。两个级别分别保存草稿与进度，共 56 道练习、269 个用例。按 **F5** 检查答案，点击 **分析用例** 查看首个失败原因，按需打开「查看思路」和「查看参考解法」。查看解法不会改动草稿或计入通过记录。

选择 **教练 → 性能对比**，打开「偶数翻倍」并按 **F5**。还可切换到「统计频次」，对比随机整数与大量重复值的耗时。两侧可分别编辑或从代码审查复制，每组草稿独立保存。顶层仅保留导入和函数定义。让 `solve(nums)` 返回结果，保持输入不变，不要打印。

程序先核对三个边界用例和长度为 100、1,000、10,000 的整数列表，再交替计时，每次使用新列表并检查结果。图表展示九次调用的中位数，每行独立缩放。点击「复制 CSV」可复制以微秒为单位的结果。样例一致无法证明程序完全等价。仅测试可信代码，两个版本都会以当前用户权限反复运行。按 **Esc** 停止，超时限制为 12 秒。

选择 **教练** 或使用 `--coach` 启动。打开「循环示例」，选择建议，按 **F5** 对比下标循环和列表推导式的输出。点击「应用修改」更新教练草稿，**Ctrl+Z** 撤销。右侧显示原始副本时，可勾选「同时运行原始副本」。**示例测速** 只执行内置函数，先核对结果，再对一万个整数交替计时，取九批次的单次耗时中位数，每批十次。结果会随机器和输入变化。

从 Python 编辑器菜单或题库灯泡按钮复制草稿，题库会带上当前用例。点击「内存实验室」可复制代码进行追踪。原草稿和评测进度保持不变。40 条离线规则最多检查 60,000 个字符，编辑和导入时不会执行代码。请只运行可信代码，同时执行两个版本会重复产生副作用。应用建议前请核对适用条件和典型输入。

「Java → Python」包含 32 组可运行的三种写法对照示例，「易错点」包含 15 道输出预测题，「重构练习」包含 20 道题。每题检查四组用例、输入是否被修改以及 `solve` 中是否出现指定语法，无法证明对所有输入都正确。草稿、复制的输入和完成记录保存在 `%LOCALAPPDATA%\Java2Python Lab\coach.json`。

选择 **可视化** 或使用 `--visualize` 启动，探索二分查找、双指针、滑动窗口、栈、哈希表、编辑距离和递归。「我的代码」内置冒泡排序。修改 JSON 输入（变量 `data`）或 Python 代码后按 **F5** 录制。**F6** 播放或暂停，**F9/F10** 单步回放，**F8** 切换回放断点。点击单元格可置顶数值，点击调用树节点可跳到该次调用。每次最多记录 1,200 个事件或 180 次调用。

从自由编程的 Python 编辑器菜单或题库 Python 编辑器上方的图表按钮导入代码。导入只复制草稿，按 **F5** 才会执行。请只运行可信代码。点击顶栏的月亮或太阳切换主题，拖动面板分隔条调整宽度，双击恢复默认比例。

在题库中选择失败的用例，点击「追踪此例」即可用相同输入运行当前提交的临时副本和另一种语言的参考题解。单击行号或在编辑器中按 **F8** 设置回放断点，按 **F6** 播放到下一处断点。程序已执行完毕，暂停回放不会撤销副作用。选择「监视」可置顶局部变量。回到题库修改原始代码。双栏追踪每侧最多保留 1,200 步。

点击「自定义」填写 JSON 参数数组和期望结果。例如第 1 题可输入 `[[2, 7, 11], 9]` 和 `[0, 1]`。两种语言共用自定义用例。选中后再次点击「自定义」即可修改、另存或删除。「运行此例」仅检查当前用例，只有按 **F5** 通过全部内置用例才计入进度。

进入 **底层原理 → 内存实验室**，粘贴代码或打开 UTF-8 的 .py 文件。选择 **实时单步** 在执行第一条指令前暂停。F10 前进，F9 回看，F6 自动播放或暂停，可在按行和按指令间切换。回看只显示历史快照，不能撤销写入文件等副作用。F5 可直接执行并记录回放。运行时按 Esc 或 F5 停止。点击 **执行到结束** 会继续执行剩余代码。

点击对象卡片高亮相关引用。虚线箭头表示弱引用，橙色表示未找到从图中变量出发的强引用路径，不等于对象已回收。点击 **下次 GC** 跳到已记录的回收事件。图表只统计展开对象的浅层大小，同一对象只计算一次。GC 回收数量来自整个运行进程。只暂停主线程，后台线程仍可运行。最多追踪 600 条指令。每次继续后有 5 秒连续运行时限，暂停闲置 10 分钟会结束。

点击 **底层原理** 进入 12 节交互式课程。从编译、解释执行和调用帧开始，逐步了解类创建、实例化、属性查找、循环回收、生成器与 GIL。每课包含四步原例图解、Java 对照、可编辑实验和随堂测验。左侧图解始终对应原例。右侧点击 **仅编译** 可以查看词元、语法树、作用域和字节码。点击语法树节点可定位源码行。按 **F5** 执行自己的代码，按 **F9 / F10** 在操作码之间步进。图中的操作数栈表示指令执行后的状态，追踪显示执行前的真实帧信息。实验最多记录主线程前 600 条指令，5 秒超时。

打开 **虚拟机对照** 并选择 **类初始化** 或 **实例创建**，可以直接对照 JVM 17 与 CPython 3.10.6 的指令。随堂测验答对后记录进度。实验草稿和原有课程、题库草稿分开保存。

新版默认进入 **题库**，含简单 16 题、中等 32 题、困难 24 题，共 563 个本地测试用例。[题目索引](PROBLEMS.md) 中的链接可打开力扣原题。题目概述、示例讲解、迁移技巧、题解和测试用例均为本项目编写，程序不会自动提交到力扣，本地通过也不保证在线评测通过。

输入题号并按回车可跳转，输入 `#42` 可精确搜索「接雨水」。保留 Solution 中的方法签名，填写函数体。**运行示例** 检查前两个用例，按 **F5** 检查全部内置用例。失败后自动定位到第一个失败用例。两种语言分别保存草稿与通过记录，同一道题只计入总数一次。打开 **提示** 查看 Java 到 Python 的迁移技巧。点击 **题解 → 对比执行** 可逐步对比两个参考程序的第一个示例，不会覆盖自由编程草稿。

顶栏点击 **English** 切换为简体中文。**学习** 中可以对照两种语言的代码，用 F9 / F10 回放。变量值对应高亮语句执行之前，输出框显示整次运行的最终结果。点击 **联动** 可切换为单侧步进。

进入 **练习**，保留函数签名，完成标有 TODO 的函数后按 F5。部分课程需要实现 `pick`、`checkout` 或 `quote`，并保留提供的 `solve` 调用方。通过全部测试后自动记录进度。**自由编程** 支持自定义 Java 和 Python 程序，输入框为两侧提供相同的标准输入。**预测输出** 可练习负数除法、溢出、取余、字符串、Unicode 和引用等差异。

只运行你信任的代码。执行程序具有你当前账户的文件和网络权限。Java 实时运行需要 JDK 17 或更高版本。

## Development

From the source folder with 64-bit Python 3.10 and JDK 17 installed, use PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
javac --release 17 -encoding UTF-8 -d jvm jvm\LabTrace.java
.\.venv\Scripts\python.exe tools\build_bank.py
.\.venv\Scripts\python.exe tools\record_internals.py
.\.venv\Scripts\python.exe tools\record_algorithms.py
.\.venv\Scripts\python.exe prepare.py
.\.venv\Scripts\python.exe main.py
```

Close the packaged app before rebuilding. Run `.\build.ps1 -Test` to compile the debugger helper, cross-check the full bank in both languages, verify all lesson pairs, regenerate the previews, package the app and run the tests against the packaged worker. Run `.\.venv\Scripts\python.exe release.py` to build, extract and smoke-test the portable ZIP.

The Windows workflow in `.github/workflows/windows.yml` checks the packaged workers, runs the source tests and smoke-tests the ZIP on pushes and pull requests. Set the ZIP version in `lab/__init__.py` before packaging.

- `lab/coach.py` manages Code Coach. `lab/coach_rules.py` analyzes the syntax tree. `lab/coach_runner.py` runs explicit comparisons, checks and timings. Edit `lab/coach_patterns.py` and `lab/coach_practice.py` for the exercises.
- `lab/bench_view.py` displays editable pairs and timing bars. `lab/benchmark.py` generates inputs, checks results and times the functions in a worker.
- `lab/cases.py` validates custom inputs and builds runnable pairs. `lab/replay.py` caches the most recent linked path and renders pinned variables. Long traces use a narrow band around the diagonal to limit alignment work. Each side still visits every recorded step.
- `lab/lessons.py` assembles 28 lesson pairs. `lab/advanced.py` contains the last 12 Core and Stretch tasks with bilingual case feedback. `lab/ports.py` contains direct ports and experiments. Keep the events and case explanations in `lab/guides.py`, the follow-up problems in `lab/stretch.py` and the lesson questions in `lab/quiz.py` in the same lesson order. Run `python -m unittest discover -s tests -p test_study.py` to check the trace references and all 269 cases in both languages.
- `lab/heaptrace.py` captures bounded snapshots and coordinates live stops. `lab/memory_view.py` draws the graph and its memory history. The test suite checks aliasing, cycles, weak references, address reuse and playback without repeating side effects.
- `lab/inside_lessons.py` contains the 12 Internals lessons, `lab/diagrams.py` draws their diagrams and `lab/internals.py` connects them to the inspector in `lab/microscope.py`. The build uses `tools/record_internals.py` and `tools/compare_vms.py` to verify the sample outputs and save compiled instruction listings. Rebuilding needs a full JDK with `javap`.
- `tools/easy.txt`, `tools/medium.txt` and `tools/hard.txt` contain the methods and examples. `tools/notes.py` holds walkthroughs and porting tips, and `tools/extra.py` supplies additional test inputs.
- `tools/build_bank.py` combines those files with `lab/sources.py`, checks all local answers using both implementations and writes `lab/bank.json` and `PROBLEMS.md`. `lab/problems.py` implements the workspace and `lab/checker.py` checks individual submissions.
- `jvm/LabTrace.java`, `lab/execution.py` and `lab/lifetime.py` implement local execution, tracing and worker lifetime handling.
- `lab/alignment.py` handles trace alignment and output comparison.
- `lab/window.py`, `lab/editor.py`, `lab/paint.py` and `lab/theme.py` implement the workspace and controls.
