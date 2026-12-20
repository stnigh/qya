# QYA Language

QYA 是一门用 Python 3.12 实现的轻量级脚本语言。这个课程项目从设计语言规则开始，最终用自己实现的语言编写一个可交互的应用，并与 Python 对比运行性能。

**快速运行**　在仓库根目录执行 `python qya.py tests/smoke.qya`，预期输出 `14`。再运行 `python qya.py examples/grades.qya`，查看[成绩统计示例](examples/grades.qya)如何使用函数、循环、管道和错误捕获。

## 用 QYA 写一个成绩判断程序

```qya
// 管道把左侧的值传给右侧函数的第一个参数
fn grade(score) {
    if score >= 60 { "及格" } else { "未及格" }
}

let student = {name: "小林", score: 84}
let level = student.score |> grade()
print("${student.name}的成绩为${level}")
```

预期输出为 `小林的成绩为及格`。这里的 `if` 表达式直接产生函数返回值。字符串插值只接受变量名和属性路径，因此先计算 `level` 再输出。QYA 在运行时检查类型，例如 `"84" + 1` 会触发 `TypeError`。

## 项目路线

| 任务 | 目标 | 计划交付 |
| --- | --- | --- |
| 1. 解释器 | 从源码生成词法单元和语法树，再执行程序 | `qya.py`、`src/`、语言规范与使用指南 |
| 2. 自动化测试 | 用 QYA 验证语言行为，用外部脚本检查进程输出与退出码 | `tests/`，覆盖规范附录 A 的 44 项特性 |
| 3. 性能对比 | 在同样的输入和算法下比较 QYA 与 Python | `bench/` 中的程序、数据与报告 |
| 4. Agent 指南 | 帮助 Coding Agent 编写、运行和排查 QYA 程序 | [SKILL.md](docs/SKILL.md) |
| 5. 应用开发 | 用 QYA 实现 [QYA Calc 表达式计算器](app/README.md) | [源码](app/main.qya)、[验收样例](app/sample.in)、[预期输出](app/sample.out)、[协作记录](app/DEVELOPMENT.md) |

运行 `python -X utf8 qya.py app/main.qya` 启动计算器。输入 `:ast 2+3*4` 查看前缀表达式 `(+ 2 (* 3 4))`，再输入 `2+3*4` 得到 `14`。

## 从哪里开始

1. 阅读[项目计划](docs/PLAN.md)，了解 M0 到 M5 的开发顺序和每个阶段的验收条件。
2. 按[第一步指南](docs/START.md)拆解[最小样例](tests/smoke.qya)，观察词法分析器如何将源码拆成 Token。
3. 遇到语法或运行结果不确定时，查阅 [QYA v1.0 语言规范](docs/SPEC.md)。这是实现和测试共同采用的版本。

在项目根目录运行 `python tests/run_all.py` 完成[任务二黑盒验收](tests/REPORT.md)。它会从命令行执行 [QYA 自测脚本](tests/tests.qya)和独立样例，按规范附录 A 汇总 44 项结果。单独运行 `python qya.py tests/tests.qya` 只执行语言内断言。

以下命令用于运行开发阶段的 Python 测试和查看语法分析结果。

```bash
python -m unittest discover -s tests -v
python -c "from src.lexer import Lexer; print(Lexer('2 + 3 * 4').tokenize())"
python -m src.parser
```

## 跟着一行代码读解释器

以 `let x = 2 + 3 * 4` 为例，可以按以下顺序阅读。

1. [qya.py](qya.py) 读取整个文件，调用 [Lexer](src/lexer.py) 和 [Parser](src/parser.py)，得到[语法树节点](src/nodes.py)列表。全部解析成功后才执行。
2. [interpreter.py](src/interpreter.py) 中的 `run()` 逐条调用 `execute()`。遇到 `Let` 节点时，先用 `evaluate()` 求右侧表达式的值。
3. 在 `binary()` 里跟踪两次递归求值。乘法返回 12，加法返回 14。具体的运算和类型检查在 [values.py](src/values.py) 的 `calculate()` 中。
4. 回到 `execute()`，通过 [environment.py](src/environment.py) 的 `define()` 把 14 保存到变量 x。下一行 `print(x)` 会先用 `get()` 读出 14，再由 [builtins_qya.py](src/builtins_qya.py) 输出。

可以在[执行测试](tests/test_interpreter.py)中查看闭包、循环、容器和异常的输入及预期输出。用例采用 Python 3.12 验证。运行期间解释器临时调高 Python 的递归上限，并单独限制 QYA 用户函数最多同时调用 10,000 层。
