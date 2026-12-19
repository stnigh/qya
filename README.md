# QYA Language

QYA 是一门轻量级脚本语言，计划用 Python 3.12 编写解释器。这个课程项目从设计语言规则开始，最终用自己实现的语言编写一个可交互的应用，并与 Python 对比运行性能。

**当前进度**　已实现[词法分析器](src/lexer.py)和 [Token 定义](src/token.py)。下一步开发语法分析器。下面的程序展示预期行为，暂时还不能直接执行。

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
| 4. Agent 指南 | 帮助 Coding Agent 编写、运行和排查 QYA 程序 | `docs/SKILL.md` |
| 5. 应用开发 | 使用 Coding Agent 开发 200+ 行 QYA 应用 | `app/` 中的源码、说明与演示用例 |

## 从哪里开始

1. 阅读[项目计划](docs/PLAN.md)，了解 M0 到 M5 的开发顺序和每个阶段的验收条件。
2. 按[第一步指南](docs/START.md)拆解[最小样例](tests/smoke.qya)，观察词法分析器如何将源码拆成 Token。
3. 遇到语法或运行结果不确定时，查阅 [QYA v1.0 语言规范](docs/SPEC.md)。这是实现和测试共同采用的版本。

现在可以在项目根目录运行[词法分析器测试](tests/test_lexer.py)，再查看表达式的 Token 序列。

```bash
python -m unittest discover -s tests -v
python -c "from src.lexer import Lexer; print(Lexer('2 + 3 * 4').tokenize())"
```

完成 M1 后，在项目根目录运行以下命令。预期输出一行 `14`，退出码为 `0`。

```bash
python qya.py tests/smoke.qya
```
