---
name: qya
description: 编写、修改、运行或调试 .qya 脚本时使用。
---

# QYA 脚本开发

从仓库根目录运行 `python -X utf8 qya.py 文件.qya`，源码保存为 UTF-8。Linux / macOS 若没有 `python` 命令，改用 `python3`。
需要更多细节时，查看仓库根目录下的 `docs/SPEC.md`（若存在）。第 1 节列出退出码，第 7 节列出内置函数，第 8 节说明错误。

## 语法速查

用换行或分号分隔语句。行尾是二元运算符或逗号时自动续行。

### 变量与作用域

- 用 `let x = 1` 声明，`x = 2` 更新。支持 `+= -= *= /= %=`。每个块有自己的作用域，同一作用域不能重复声明。
- 避免用 `len`、`max`、`min`、`str`、`type`、`keys`、`values`、`input`、`range` 等内置函数名命名变量。写 `let names = keys(obj)`，因为 `let keys = keys(obj)` 会遮蔽函数，之后调用 `keys(obj)` 会报 `TypeError`。

### 函数

- 具名函数执行到定义语句才生效，提前调用未定义的函数会报 `NameError`。互递归时，首次调用前定义好两个函数即可。
- 具名函数写成 `fn add(a, b) { return a + b }`。调用时实参数量要匹配形参。`return` 后立即换行会返回 `nil`，返回表达式要从同一行开始。
- 形参和函数体共用一个作用域。更新形参用 `n = n * 2`，在函数体同一层写 `let n = n * 2` 会报 `NameError`。
- 函数体或分支块以表达式结尾时，隐式返回该值，如匿名函数 `fn(x) { x * 2 }`。空块或末尾是赋值时返回 `nil`。
- 对象字段可以存函数，用 `obj.f(x)` 调用。QYA 不会自动绑定 `this` 或 `self`。需要保存状态时，用闭包按引用捕获外层变量，如先用 `n += 1` 更新计数，再写 `return n`。

### 控制流与数据

- 分支写成 `if x < 0 { print(-1) } else if x == 0 { print(0) } else { print(1) }`。`else` 可以另起一行。用作表达式的 `if` 必须带 `else`。
- 循环用 `while i < len(s) { i += 1 }` 或 `for x in items { print(x) }`。`break` 退出循环，`continue` 跳到下一轮。
- `int` 是 64 位有符号整数，溢出报 `OverflowError`。
- `==` 不会因类型不同而报错。`1 == "1"` 为 `false`，但数值按值比较，`1 == 1.0` 为 `true`。
- `< <= > >=` 只支持两个数值或两个字符串。`1 < 1.5` 合法，`1 < "1"` 报 `TypeError`。
- 数组和字符串从 0 开始，`s[-1]` 取末项，切片 `s[i:j]` 不含 j。访问字符前先检查边界。
- 用 `let obj = {}` 建表，`obj[key] = v` 写入字符串键，`has_key(obj, key)` 检查键。固定字段用 `obj.name`，删除用 `delete obj.name`。

## 字符串插值

字符串用双引号。插值只接受变量名和属性路径，如 `"${name}"`、`"${student.score}"`。
`"${a + 1}"`、`"${f(x)}"`、`"${arr[0]}"` 都会触发 `SyntaxError`。先把表达式存到变量里。

```qya
let scores = [85, 90]
let first = scores[0]
print("第一项是${first}")
```

## 与 Python / JS 不同的写法

| 常见误写 | QYA 写法 |
| --- | --- |
| `# 注释` | `// 注释`，用 `#` 开头会报 `SyntaxError` |
| `and`、`or`、`not` | `&&`、`\|\|`、`!` |
| `None`、`null`、`True`、`False` | 空值用 `nil`，布尔值用 `true`、`false` |
| `def`、`function`、`lambda`、`=>`、`const`、`var` | 函数用 `fn`，变量声明用 `let` |
| `cond ? a : b` | `if cond { a } else { b }` |
| `s[0] = "x"` | 字符串不可变。替换非空字符串的首字符用 `s = "x" + s[1:]` |
| `s.upper()`、`arr.length`、`arr.append(x)` | `upper(s)`、`len(arr)`、`push(arr, x)` |
| `elif`、`i++`、`++i` | `else if`、`i += 1` |
| `x ** 2`、`a // b` | 平方用 `x * x`，整数向下整除用 `div(a, b)`。`//` 会注释掉余下的行 |
| 把 `6 / 3` 当作整数 | `/` 总返回浮点数，此处为 `2.0` |
| `for x in obj` | `for k in keys(obj) { print(k, obj[k]) }` |
| `"a" + 1` | `"a" + str(1)` |
| `if arr` 或用数字作条件 | 条件必须是 bool，写 `if len(arr) > 0` 或 `if x != 0` |
| 语句开头写 `{a: 1}` | 行首独立语句的 `{` 会开始代码块。对象放在表达式位置，如 `let obj = {a: 1}` |

## 全部内置函数

以下是全部 34 个内置函数。`print(...)` 接受零个或多个参数。缺少的功能用已有函数组合或自行定义。

| 用途 | 签名 |
| --- | --- |
| 输入输出和控制 | `print(...)`、`input()`、`input(prompt)`、`try(f)`、`error(msg)`、`clock()` |
| 类型与转换 | `type(x)`、`str(x)`、`int(x)`、`float(x)` |
| 数值与随机 | `abs(x)`、`min(a,b)`、`max(a,b)`、`div(a,b)`、`floor(x)`、`sqrt(x)`、`rand_int(lo,hi)`、`rand_seed(n)` |
| 序列 | `len(x)`、`range(n)`、`range(a,b)`、`push(arr,v)`、`pop(arr)`、`map(arr,f)`、`filter(arr,f)`、`sort(arr)`、`contains(x,item)` |
| 字符串 | `split(s,sep)`、`join(arr,sep)`、`trim(s)`、`upper(s)`、`lower(s)`、`replace(s,old,new)` |
| 对象 | `has_key(obj,k)`、`keys(obj)`、`values(obj)` |

- `int` 解析字符串时只接受十进制整数字符串，`int("3.5")` 报 `ValueError`。小数字符串先转浮点数，再向零截断，`int(float("3.5"))` 得到 `3`，`int(float("-3.5"))` 得到 `-3`。
- `range(a,b)` 不含 b，`rand_int(lo,hi)` 包含两个端点。没有 `enumerate`，需要下标时写 `for i in range(len(arr)) { print(i, arr[i]) }`。
- `map` 和 `filter` 只给回调传一个元素，不传下标。`filter` 回调必须返回 `bool`，否则报 `TypeError`。
- `sort(arr)` 只接受全为数值或全为字符串的数组，返回升序新数组，不接受比较函数。按对象字段排序可自行写插入排序。`join` 只接受字符串数组。
- `min` 和 `max` 各接收两个数值。求数组最值时先处理空数组，再逐项比较。
- 没有 `round` 或 `format`。`floor(x * 100) / 100` 向下取到百分位，如 `-1.239` 得到 `-1.24`。它不做四舍五入，也不补末尾的零。
- 没有 `pow`、`sum` 或 `exit`。非负整数次幂可循环累乘，求和可循环累加。交互程序用 `break` 退出主循环。
- 没有 `ord`、`chr`、`isdigit` 或 `isalpha`。单个字符 `c` 用 `contains("0123456789", c)` 判断 ASCII 数字，用 `(c >= "a" && c <= "z") || (c >= "A" && c <= "Z")` 判断英文字母。
- 没有 `str.length`、`char_at`、`substr` 或 `index_of`。用 `len(s)` 取长度、`s[i]` 取字符、`s[i:j]` 取子串，用循环查找位置。
- 没有 `starts_with`、`reverse` 或 `reduce`。可用切片比较前缀，用循环逆序或累积。

## 读入和管道

`input()` 不输出提示，`input("分数> ")` 先显示提示。空行返回 `""`，输入结束返回 `nil`。先判断 EOF，再调用 `trim`。

管道把左侧的值作为第一个参数传入。右侧只能写函数名或属性路径，最多带一组调用参数，如 `x |> f`、`x |> f(1)`、`x |> obj.f(1)`。
`x |> (f)`、`x |> f(1)(2)` 和 `x |> fn(y) { y + 1 }` 都会报 `SyntaxError`。可先写 `let g = fn(y) { y + 1 }`，再用 `x |> g`。
下一个非空、非注释行以 `|>` 开头时自动续行。下面的程序输入 `75 59 90 60` 时输出 `[60, 75, 90]`。

```qya
let line = input()
if line != nil {
    let scores = split(trim(line), " ")
        |> filter(fn(s) { s != "" })
        |> map(fn(s) { int(s) })
        |> filter(fn(x) { x >= 60 })
        |> sort()
    print(scores)
}
```

## 捕获错误

用 `let r = try(fn() { int(line) })` 包住可能失败的操作。先判断 `r.ok`，再读取对应字段。

- 成功返回 `{ok: true, value: 42}` 这样的对象。
- 失败返回 `{ok: false, error: "ValueError", message: "...", line: 3}` 这样的对象。
- `r.error` 是错误类别字符串，可能为 `TypeError`、`NameError`、`IndexError`、`KeyError`、`DivisionByZeroError`、`ArgumentError`、`ValueError`、`OverflowError`、`RecursionError` 或 `Error`。
- 用 `let r = try(fn() { error("msg") })` 捕获主动抛出的错误时，`r.error == "Error"`，`r.message == "msg"`。
- `try` 只能捕获运行时错误。脚本自身的 `SyntaxError` 会在执行前终止程序。

## 运行和排查

1. 在仓库根目录运行 `python -X utf8 qya.py demo.qya`，按实际文件名替换 `demo.qya`。
2. 查看标准错误 stderr，按错误类别和行号定位问题。遇到语法错误，先检查插值和前一行的括号。
3. 测试逐行解析时，确认遇到 bad 后仍处理 7，EOF 后退出。
   - PowerShell 用 `"42","bad","7" | python -X utf8 qya.py demo.qya`。
   - Linux / macOS 用 `printf '42\nbad\n7\n' | python3 -X utf8 qya.py demo.qya`。
4. 在 PowerShell 查看 `$LASTEXITCODE`，在 Bash 或 Zsh 运行 `echo $?`。QYA 只定义三个退出码。正常结束为 0，语法错误或未捕获的运行时错误为 1，命令用法错误或文件读取失败为 2。
5. 若没有任何输出且退出码不在 0、1、2 中，先用 `python --version` 或 `python3 --version` 检查命令能否启动。若命令可用，再检查进程是否被中断。
