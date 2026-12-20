# QYA Calc

在仓库根目录执行 `python -X utf8 qya.py app/main.qya`。启动后直接输入算式，每行按回车执行。Windows 下在新行按 Ctrl+Z 再按回车结束，Linux 或 macOS 下按 Ctrl+D。

| 依次输入 | 输出 |
| --- | --- |
| `let x = 10` | `x = 10` |
| `:tokens 2+3` | `INT(2) PLUS INT(3)` |
| `:ast 2+3*4` | `(+ 2 (* 3 4))` |
| `1/0` | `Error: 除数不能为零` |
| `x+2` | `12` |
| `:history` | 分两行输出 `let x = 10` 和 `x+2` |

## 可以输入什么

- 十进制整数和小数（如 `0.5`）。括号改变运算顺序，一元负号优先于乘、除、取余，最后计算加减。同级二元运算从左到右，除法返回浮点数。
- `let 名称 = 算式` 声明变量。名称以英文字母或下划线开头，后续可含数字。同一会话不能重复声明或占用内置函数名。右侧失败后可以用原名重试。
- `sqrt(x)`、`abs(x)`、`min(a,b)`、`max(a,b)` 支持嵌套。参数之间用英文逗号分隔，例如 `max(abs(-3), x)`。
- `:tokens` 只分词，`:ast` 只解析，所以 `:ast 1/0` 能显示 `(/ 1 0)`。
- `:history` 不接受参数，只列出当前会话中成功的声明和计算。空行、命令和失败输入不计入历史。退出后变量和历史清空。

## 复现验收

在 PowerShell 中运行以下命令。第一条回放[输入](sample.in)，第二条自动对照[预期输出](sample.out)，并测试算术、函数、命令、声明失败、错误恢复和空输入。

```powershell
Get-Content app/sample.in | python -X utf8 qya.py app/main.qya
python -X utf8 -m unittest discover -s tests -p test_calc.py -v
```

## 答辩演示

打开 [main.qya](main.qya)，用 `2+3*4` 跟踪一次执行。先由 `scan` 切出五个词法单元和结束标记。读到加号时，`expr` 调用 `term` 解析右侧，后者把 `3*4` 合成一棵子树。此时加号是根节点，左边是 2，右边是乘法节点。`prefix` 打印这棵树，`calc` 先得到 12，再加 2 得到 14。

Python 实现的 QYA 解释器运行整个应用，应用用 QYA 解析一小部分算术语法。它不能执行完整的 QYA 程序，因此不属于语言自举。
