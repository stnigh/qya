# QYA 脚本开发指南

已有编程经验的读者可以直接看[完整示例](#example)或[错误排查](#debug)。查阅精确的语法和类型规则请看[语言规范](SPEC.md)，给编程 Agent 使用的说明见 [SKILL.md](SKILL.md)。

## 1. 运行第一份脚本

本项目用 Python 3.12 验证，解释器只依赖 Python 标准库。下载或克隆完整仓库后，在同时包含 `qya.py` 和 `src/` 的目录打开终端。下文所有命令都从这里执行。Linux 或 macOS 上若没有 `python` 命令，请改用 `python3`。
```
python --version
python -X utf8 qya.py tests/smoke.qya
```
第二条命令应输出 `14`。打开[这个脚本](../tests/smoke.qya)，可以看到它先算乘法，再做加法，最后打印结果。

接下来在仓库根目录新建 `demo.qya`，使用 UTF-8 编码保存。**每个 标为 qya 的代码块都是一份独立程序**，练习下一段时请替换文件内容，再次运行同一条命令。
```qya
// 双斜杠后面是注释
let name = "小林"
let score = 2 + 3 * 4
print("${name}的得分为${score}")
```
运行命令
```s
python -X utf8 qya.py demo.qya
```
预期输出
```tex
小林的得分为14
```
`qya.py` 每次执行一个脚本。按换行分隔语句，用花括号划定代码块。运行时只会显示 `print` 打印的内容或输入提示，单独写一个表达式不会自动打印它的值。

## 2. 声明变量和转换类型

用 `let` 声明变量，更新已有变量时直接赋值。一次声明后可以用 `+=`、`-=`、`*=`、`/=`、`%=` 进行复合赋值。
```qya
let score = int("58")
score += 2
let passed = score >= 60
print(score, type(score), passed)
print(6 / 3, div(7, 3), 7 % 3)
print("得分 " + str(score))
```
预期输出
```text
60 int true
2.0 2 1
得分 60
```
| 常用值 | 写法 | 使用时注意 |
| --- | --- | --- |
| 整数和浮点数 | `42`、`3.5` | 整数为有符号 64 位，溢出会报 `OverflowError`。`/` 总返回浮点数，`div` 向下整除 |
| 字符串 | `"60"` | 用双引号。`"60" + 1` 会报 `TypeError`，拼接前先用 `str` 转换 |
| 布尔值 | `true`、`false` | 条件和逻辑运算要求布尔值。逻辑与、或、非分别写作 `&&`、`\|\|`、`!` |
| 空值 | `nil` | 用 `x == nil` 检查值是否为空。空字符串 `""` 和数字 `0` 均不等于 `nil` |
| 数组和对象 | `[85, 90]`、`{name: "小林"}` | 数组按位置访问，对象按字符串键访问。两者都可以修改 |
| 函数 | `fn(x) { x * 2 }` | 可以赋给变量、作为参数传入，也可以从另一个函数返回 |
`int("3.5")` 会报 `ValueError`。若输入允许小数且只需整数部分，写 `int(float("3.5"))`，结果为 `3`。这种转换向零截断，`-3.5` 会得到 `-3`。

## 3. 用分支和循环处理成绩

约定 `-1` 表示缺考。下面的程序跳过缺考记录，再统计及格人数。及格线是 60 分，正好 60 分也要算进去。
```qya
let scores = [85, -1, 59, 60]
let passed = 0
for score in scores {
    if score == -1 { continue }
    if score >= 60 {
        passed += 1
    }
}
let result = if passed > 0 { "有人及格" } else { "无人及格" }
print(result, passed)
```
预期输出
```text
有人及格 2
```
- 需要按条件执行不同操作时，写 `if … else if … else …`。把整个分支的值赋给变量时，必须写 `else`。
- `if score` 会报 `TypeError`。请写出 `score >= 60` 等明确条件。
- `continue` 跳过当前一轮，`break` 退出最内层循环。循环次数取决于用户输入时，可以用 `while true` 配合 `break`，见第 8 节。
- `range(3)` 生成 `[0, 1, 2]`。需要下标时用 `for i in range(len(scores))`。上界不包含在结果里。

## 4. 用数组和对象组织数据

同一名学生有多次成绩。用对象保存姓名和成绩数组，用 `push` 追加新成绩。
```qya
let student = {name: "小林", scores: [85, 90]}
push(student.scores, 95)
let last = student.scores[-1]
print("${student.name}最近一次得分为${last}")
print(student.scores[0:2])
let key = "class"
student[key] = "一班"
if has_key(student, key) {
    print(student[key])
}
delete student[key]
print(has_key(student, key))
```
预期输出
```text
小林最近一次得分为95
[85, 90]
一班
false
```
数组和字符串下标从 0 开始，`-1` 表示最后一项。切片 `[0:2]` 取下标 0 和 1，不含 2。空数组没有最后一项，取值前先检查 `len(arr) > 0`。

固定字段写 `student.name`，键名来自变量时写 `student[key]`。遍历对象使用 `for k in keys(student)`。字符串插值只接受变量名和属性路径，像 `${student.scores[-1]}` 这样的下标表达式要先赋给局部变量，再插入字符串。

## 5. 编写函数和闭包

先定义函数，再调用它。实参数量应与形参数量一致。需要提前结束时写 `return 值`，返回表达式从同一行开始。若函数体以表达式结尾，函数会返回该表达式的值。
```qya
fn makeCounter() {
    let n = 0
    return fn() {
        n += 1
        n
    }
}

let a = makeCounter()
let b = makeCounter()
print(a(), a(), b(), a())
```
预期输出
```text
1 2 1 3
```
返回的匿名函数记住了它定义时所在的环境。每次调用 `makeCounter()` 都会创建一个新的 `n`。因此第三次调用使用的 `b` 从 1 开始，第四次调用的 `a` 仍接着上一次计数。

同一作用域不能重复声明变量。形参和函数体共用一个作用域，更新参数用 `n = n * 2`。也应避免用 `len`、`input`、`max` 等内置函数名给变量命名，否则原函数会被遮蔽。

## 6. 用管道表达处理顺序

学校要给所有到考的学生加 5 分，上限 100 分，再按升序排列。先过滤缺考项很重要，否则 `-1` 会被加成 `4`，混入有效成绩。
```qya
let scores = [85, -1, 59, 100]
let adjusted = scores
    |> filter(fn(x) { x >= 0 })
    |> map(fn(x) { min(x + 5, 100) })
    |> sort()
print(adjusted)
print(scores)
```
预期输出
```text
[64, 90, 100]
[85, -1, 59, 100]
```
`x |> f(a)` 将 `x` 作为第一个实参传给 `f`。当下一行以 `|>` 开头时，表达式会继续。管道右侧可以是函数名或属性路径，允许附带一组调用参数。管道右侧不能直接写匿名函数。可以先给函数命名，或像上例一样把它作为 `filter`、`map` 的参数。

| 步骤 | 这一步的结果 | 使用条件 |
| --- | --- | --- |
| `filter` | `[85, 59, 100]` | 回调接收一个元素，返回布尔值 |
| `map` | `[90, 64, 100]` | 回调接收一个元素，返回转换后的值 |
| `sort` | `[64, 90, 100]` | 接受全为数值或全为字符串的数组，返回升序新数组 |

## 7. 捕获运行时错误

`try` 是内置函数。它接收一个可以无参调用的函数，调用后返回结果对象。把容易出错的操作写在匿名函数体内。如果写成 `try(int("bad"))`，参数会在进入 `try` 前求值，转换错误就无法被这次调用捕获。
```qy
let r = try(fn() { int("bad") })
if r.ok {
    print(r.value)
} else {
    print(r.error, r.message, r.line)
}
print("继续处理")
```
从文件第一行开始粘贴时，预期输出为
```text
ValueError 无效的整数 1
继续处理
```
先检查 `r.ok`。成功时读取 `r.value`，失败时读取 `r.error`（类别）、`r.message`（说明）和 `r.line`（出错的源码行号）。主动调用 `error("成绩超出范围")` 会得到类别为 `Error` 的运行时错误。

`try` 不会撤销已经完成的赋值。要保证无效输入不污染数据，应先完成转换和检查，再把有效结果写入数组。脚本本身的语法错误发生在执行之前，无法由脚本里的 `try` 捕获。

<a id="example"></a>

## 8. 完整示例

下面的程序每行读入一项成绩，忽略空行和缺考标记 `-1`，报告非法输入，最后输出排序结果、平均分和等级。将整段保存为 `demo.qya`。
```qya
fn grade(avg) {
    if avg >= 90 { "A" }
    else if avg >= 60 { "B" }
    else { "C" }
}

fn readScore(text) {
    let n = int(text)
    if n < -1 || n > 100 {
        error("成绩超出范围")
    }
    n
}

let scores = []
while true {
    let line = input()
    if line == nil { break }
    let text = trim(line)
    if text == "" { continue }

    let r = try(fn() { readScore(text) })
    if !r.ok {
        print("跳过", text, r.error, r.message)
        continue
    }
    if r.value != -1 {
        push(scores, r.value)
    }
}

if len(scores) == 0 {
    print("没有有效成绩")
} else {
    let total = 0
    for score in scores {
        total += score
    }
    let avg = total / len(scores)
    let level = avg |> grade()
    print("升序", sort(scores))
    print("平均分", avg, "等级", level)
}
```
`input()` 读取一行，空行得到 `""`，输入结束得到 `nil`。如果想显示提示，可以用 `input("分数> ")`。手动输入时，Windows 在新行按 Ctrl+Z 再按回车结束，Linux 和 macOS 在空行按 Ctrl+D。

也可以一次提供整组输入。Windows PowerShell 使用

```powershell
'90', '-1', 'bad', '105', '60', '75' | python -X utf8 qya.py demo.qya
```

Linux 或 macOS 使用

```sh
printf '90\n-1\nbad\n105\n60\n75\n' | python3 -X utf8 qya.py demo.qya
```
预期输出
```text
跳过 bad ValueError 无效的整数
跳过 105 Error 成绩超出范围
升序 [60, 75, 90]
平均分 75.0 等级 B
```


再试两组边界输入。只输入 `-1` 后结束，程序应输出 `没有有效成绩`，避免除零。只输入 `0` 和 `100`，两项均应保留，平均分为 `50.0`，等级为 `C`。

仓库还提供了[固定成绩示例](../examples/grades.qya)。它从学生对象读取三项成绩，不需要键盘输入。运行 `python -X utf8 qya.py examples/grades.qya`，可观察平均分 `84.0`、等级 `B` 和一次主动演示的类型错误捕获。

<a id="debug"></a>

## 9. 错误排查

先看终端中的错误类别和行号，再打开对应源文件。若提示的位置在下一行开头，检查上一行是否少了括号、引号或运算符右侧的表达式。

| 提示 | 优先检查 |
| --- | --- |
| `SyntaxError` | 花括号是否配对，是否使用了 `#` 注释，插值里是否写了调用或运算 |
| `NameError` | 名称拼写、定义顺序、作用域和重复声明 |
| `TypeError` | 条件是否为布尔值，数字和字符串是否混合相加 |
| `ValueError` | 输入能否转为指定的数字类型 |
| `IndexError` 或 `KeyError` | 数组下标是否越界，对象是否包含该键 |
| `ArgumentError` | 实参数量是否正确，管道是否已经传入首个参数 |
| `DivisionByZeroError` | 分母是否为零，统计前是否已排除空数组 |
| `OverflowError` 或 `RecursionError` | 数值范围、递归终止条件和调用深度 |

退出码为 `0` 表示执行正常结束，`1` 表示语法错误或未捕获的运行时错误，`2` 表示命令用法错误或文件读取失败。执行后立即在 PowerShell 输入 `$LASTEXITCODE`，在 Bash 或 Zsh 中输入 `echo $?`。被 `try` 处理的错误不会单独导致进程以 `1` 退出。

## 10. 运行应用和测试

用 [QYA Calc](../app/README.md) 试试交互程序。在仓库根目录启动它，直接输入下面的算式和命令，每行按一次回车。

```sh
python -X utf8 qya.py app/main.qya
```

| 计算器输入 | 预期输出 |
| --- | --- |
| `:ast 2+3*4` | `(+ 2 (* 3 4))` |
| `2+3*4` | `14` |
| `let x = 10` | `x = 10` |
| `1/0` | `Error: 除数不能为零` |
| `x+2` | `12` |

`:ast` 是计算器提供的命令。编写普通 `.qya` 文件时，用 `print` 显示结果。计算器的变量只保存在本次会话中，退出后再次启动会清空。

如需检查本地解释器和应用，依次运行下列命令。第一条核对 44 项语言特性，第二条运行 Python 开发测试，包含计算器的回归用例。
```sh
python -X utf8 tests/run_all.py
python -X utf8 -m unittest discover -s tests
```

进一步阅读可参考[内置函数与语言规则](SPEC.md)、[黑盒测试说明](../tests/REPORT.md)、[计算器源码](../app/main.qya)和[应用开发记录](../app/DEVELOPMENT.md)。
