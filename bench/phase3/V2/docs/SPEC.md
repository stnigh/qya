# QYA 语言规范（v1.0）

> 本文档是 QYA 语言的**单一事实来源（Single Source of Truth）**，同时指导解释器实现、黑盒测试集（`tests/tests.qya`）、人类使用指南（`docs/GUIDE.md`）与 AI Agent 开发指南（`docs/SKILL.md`）编写。文中“必须 / 报错”表示语义要求，“实现可选”表示解释器可自行决定。

---

## 1. 语言概述与设计哲学

**QYA**（源文件后缀 `.qya`）是一门**强动态类型、表达式导向、支持管道数据流、对人类与 Coding Agent 友好**的轻量级通用脚本语言，使用 `{}` 分块，不依赖缩进。

一句话定位：**没有隐式转换、`if` 是表达式、`|>` 让数据顺着管道流动。**

### 设计来源与职责分工
| 来源 | 借鉴内容 |
| :--- | :--- |
| **Python** | 强动态类型边界（无隐式转换）、直观切片、负索引、`for x in ...` 迭代 |
| **JavaScript** | 对象字面量 `{k: v}`、点号访问、大括号代码块 `{}`、一等函数与词法闭包、`let` 块级作用域 |
| **Rust / Ruby** | 表达式导向（`if` 表达式、块与函数隐式返回值） |
| **Elixir / F#** | 数据流管道运算符 `\|>`（左侧结果作为右侧调用的第一个参数） |
| **Lua（工程原则）** | 极简正交内核、清晰词法作用域、无历史包袱 |

QYA 刻意去除的常见“坑”：隐式类型转换、`undefined`、`==`/`===` 之分、truthy/falsy 规则、`this`、原型链。

### 运行方式与退出码
```bash
python qya.py <script.qya>          # 执行脚本
python qya.py tests/tests.qya       # 执行全部测试
```
- 源文件采用 **UTF-8** 编码，换行符 `LF` 或 `CRLF` 均可。
- 退出码：正常结束返回 `0`；存在未捕获运行时错误或 `SyntaxError` 返回 `1`；命令行用法错误或文件不存在返回 `2`。
- `print` 输出到 `stdout`，使用 UTF-8 编码；未捕获错误输出到 `stderr`（格式见 §8）。

---

## 2. 词法规范（Lexical Specification）

### 2.1 编码、空白与注释
- 源文件采用 **UTF-8** 编码，兼容 `LF` 与 `CRLF`。
- 空格、制表符（`\t`）、`\r` 为普通空白；换行（`\n`）作为语句分隔符（规则见 §2.6）。
- 单行注释以 `//` 开头，延续至行尾（字符串字面量内部的 `//` 不是注释；暂不支持块注释；设计理由：与整体 JS 风格协调）。

### 2.2 关键字（14 个）
以下保留关键字不能作为标识符：
```text
let  fn  if  else  while  for  in  return  break  continue  delete  true  false  nil
```

### 2.3 标识符
匹配正则 `[A-Za-z_][A-Za-z0-9_]*`（仅 ASCII），区分大小写，不能与关键字重名。

### 2.4 字面量
- **整数（`int`）**：
  - 十进制数字序列（如 `0`、`42`、`1000000`），不支持 `0x` 进制前缀、`1_000` 下划线分隔或前导 `+`。
  - 64 位有符号整数，范围 `[-2^63, 2^63 - 1]`（即 `[-9223372036854775808, 9223372036854775807]`）。
  - 整数字面量 `9223372036854775808` 仅允许作为一元负号的操作数（即 `-9223372036854775808`），否则报 `OverflowError`。
- **浮点数（`float`）**：
  - 含小数点或科学计数法的十进制数（如 `3.14`、`84.0`、`0.5`、`1e3`、`2.5e-2`）。
  - 小数点两侧必须有数字（`.5`、`5.` 非法，报 `SyntaxError`）；科学计数法字面量（如 `1e3`）类型为 `float`。
- **字符串（`string`）**：
  - 仅双引号包裹 `"..."`，字面量内不能直接换行。
  - 支持的转义序列：`\n`（换行）、`\t`（制表符）、`\r`（回车）、`\"`（双引号）、`\\`（反斜杠）、`\$`（字面量 `$`，禁用插值）、`\0`（空字符）。其他未知 `\x` 转义序列报 `SyntaxError`。
  - 支持字符串插值：`"${ident}"` 或 `"${ident.prop.subprop}"`（详见 §6.5）。
- **布尔值（`bool`）**：`true`、`false`。
- **空值（`nil`）**：`nil`（表示“无值”）。

### 2.5 运算符与分隔符
- 算术：`+` `-` `*` `/` `%`
- 赋值与复合赋值（仅语句）：`=` `+=` `-=` `*=` `/=` `%=`
- 比较：`==` `!=` `<` `<=` `>` `>=`
- 逻辑：`&&` `||` `!`
- 管道：`|>`
- 分隔符：`(` `)` `[` `]` `{` `}` `,` `:` `.` `;`

### 2.6 换行、续行与语句终止规则
- **Lexer 规则**：Lexer 统一输出 `NEWLINE` Token，不在词法层区分 `{}` 是代码块还是对象字面量。
- **Parser 规则**：
  1. **顶层与代码块**：在顶层和代码块 `{ ... }` 内，`NEWLINE` 或 `;` 作为语句分隔符（连续空行与多余分号忽略；同一行可用 `;` 写多条语句）。
  2. **括号内忽略换行**：在 `(...)`、`[...]`、对象字面量 `{...}` 内部，Parser 自动跳过所有 `NEWLINE`。
  3. **后置续行**：当一行以二元运算符（`+ - * / % == != < <= > >= && || |>`）、一元运算符 `!`、赋值运算符（`= += -= *= /= %=`）、`,`、`(`、`[` 或对象字面量内的 `:` 结束时，紧随其后的 `NEWLINE` 自动忽略。
  4. **前置续行**：若下一个非空行（忽略空行和注释）以 `|>` 开头，则上一行末尾的 `NEWLINE` 被忽略，支持多行链式管道写法。
  5. **`else` 换行**：`else` 可与前一个 `}` 同行，也可另起一行。
  6. **`return` 不跨行**：`return` 后紧跟 `NEWLINE`、`;` 或 `}` 时，等价于 `return nil`，不跨行捕获下一行表达式。

---

## 3. 语法规范与运算符优先级（Grammar）

### 3.1 EBNF 概览
```ebnf
program       ::= stmt_sep* (stmt (stmt_sep+ stmt)*)? stmt_sep* EOF
stmt_sep      ::= NEWLINE | ";"

stmt          ::= let_stmt
                | fn_decl
                | return_stmt
                | break_stmt
                | continue_stmt
                | delete_stmt
                | while_stmt
                | for_stmt
                | block
                | assign_stmt
                | expr_stmt

let_stmt      ::= "let" IDENT "=" expr
fn_decl       ::= "fn" IDENT "(" param_list? ")" block
param_list    ::= IDENT ("," IDENT)*
return_stmt   ::= "return" expr?                   // expr 必须与 return 同行
break_stmt    ::= "break"
continue_stmt ::= "continue"
delete_stmt   ::= "delete" postfix_target          // 必须为属性访问 obj.k 或 obj[k]
while_stmt    ::= "while" cond block
for_stmt      ::= "for" IDENT "in" cond block
assign_stmt   ::= lvalue ("=" | "+=" | "-=" | "*=" | "/=" | "%=") expr
lvalue        ::= IDENT | postfix "." IDENT | postfix "[" expr "]"
expr_stmt     ::= expr

block         ::= "{" stmt_sep* (stmt (stmt_sep+ stmt)*)? stmt_sep* "}"
cond          ::= expr                             // 头部条件不允许未加括号的对象字面量

expr          ::= pipe_expr
pipe_expr     ::= or_expr ("|>" pipe_rhs)*
pipe_rhs      ::= IDENT ("." IDENT)* ("(" arg_list? ")")?
or_expr       ::= and_expr ("||" and_expr)*
and_expr      ::= eq_expr ("&&" eq_expr)*
eq_expr       ::= cmp_expr (("==" | "!=") cmp_expr)*
cmp_expr      ::= add_expr (("<" | "<=" | ">" | ">=") add_expr)*
add_expr      ::= mul_expr (("+" | "-") mul_expr)*
mul_expr      ::= unary_expr (("*" | "/" | "%") unary_expr)*
unary_expr    ::= ("-" | "!") unary_expr | postfix_expr
postfix_expr  ::= primary ( "(" arg_list? ")"
                          | "[" expr "]"
                          | "[" expr? ":" expr? "]"
                          | "." IDENT )*
arg_list      ::= expr ("," expr)* ","?

primary       ::= INT | FLOAT | STRING | "true" | "false" | "nil" | IDENT
                | "(" expr ")" | array_lit | object_lit | fn_expr | if_expr
if_expr       ::= "if" cond block ("else" (if_expr | block))?
fn_expr       ::= "fn" "(" param_list? ")" block
array_lit     ::= "[" (expr ("," expr)* ","?)? "]"
object_lit    ::= "{" (obj_entry ("," obj_entry)* ","?)? "}"
obj_entry     ::= (IDENT | STRING) ":" expr
```

> **语法消歧与静态约束**：
> - **语句与对象消歧**：语句开头的 `{` 一律解析为独立代码块 `block`；对象字面量只能出现在表达式位置（如 `let o = {a: 1}`、`return {a: 1}`、`f({a: 1})`）。
> - **条件头部限制**：在 `if` / `while` / `for` 的头部条件中不允许直接写未加括号的对象字面量（避免与块 `{` 冲突），需要时用括号包裹：`if ({a: 1}) == x { ... }`。
> - **函数声明与匿名函数**：语句位置以 `fn IDENT` 开头解析为具名函数声明，以 `fn (` 开头解析为匿名函数表达式语句。
> - **赋值约束**：赋值目标只能是变量、`a[i]`、`a.k`、`a["k"]`，不能对切片赋值（报 `SyntaxError`）；赋值不是表达式（如 `let y = (x = 1)` 报 `SyntaxError`）。

### 3.2 运算符优先级（从高到低）
| 优先级 | 运算符 / 结构 | 结合性 |
| :---: | :--- | :--- |
| 1（最高） | 字面量、变量、`(expr)`、`if_expr`、`fn_expr` | — |
| 2 | 调用 `f(...)`、下标/切片 `a[i]` / `a[s:e]`、属性 `obj.k` | 左结合 |
| 3 | 一元 `-`、`!` | 右结合 |
| 4 | `*`、`/`、`%` | 左结合 |
| 5 | `+`、`-` | 左结合 |
| 6 | `<`、`<=`、`>`、`>=` | 左结合 |
| 7 | `==`、`!=` | 左结合 |
| 8 | `&&`（短路） | 左结合 |
| 9 | `\|\|`（短路） | 左结合 |
| 10（最低） | `\|>`（管道） | 左结合 |

*(赋值 `=` 与复合赋值 `+=` 等属于语句，不参与表达式优先级。`|>` 优先级低于 `||`，因此 `a + 1 |> f` 等价于 `f(a + 1)`。)*

---

## 4. 类型系统与运算语义

### 4.1 8 种内置类型
`int`、`float`、`string`、`bool`、`nil`、`array`、`object`、`function`

- `type(x)` 返回对应的类型名字符串（`"int"` `"float"` `"string"` `"bool"` `"nil"` `"array"` `"object"` `"function"`）。
- **`bool` 不是数值**：`true + 1` 报 `TypeError`，`true == 1` 为 `false`。
- `string` 不可变；`array`、`object` 是**引用类型**，赋值与传参共享同一底层对象。
- 内置函数与用户函数同属 `function` 类型，均可作为一等值传参、返回、存入数组或对象。

### 4.2 严格类型规则
1. **数值提升**：仅允许 `int` 与 `float` 混合算术/比较，自动提升为 `float`。
2. **64 位整数与浮点溢出**：
   - `int` 的 `+`、`-`、`*` 及一元 `-` 若超出 `[-2^63, 2^63 - 1]`，抛出 `OverflowError`（不回绕）。
   - 浮点运算结果产生 `inf` 或 `nan` 同样抛出 `OverflowError`。
3. **算术、除法与取模**：
   - `+` 仅支持 `number + number`、`string + string`（拼接）、`array + array`（返回新拼接数组）；其他组合（如 `1 + "2"`、`nil + 1`、`bool + int`）均抛出 `TypeError`。
   - `-`、`*`、`%` 仅限 `number`（不支持 `string * int`）。
   - `/` 恒返回 `float`（如 `5 / 2 == 2.5`，`4 / 2 == 2.0`）。
   - `%` 为**向下取整取模**（与 Python 一致，结果符号与除数相同，如 `-7 % 3 == 2`）。
   - 整数整除使用内置函数 `div(a, b)`（向负无穷取整，与 Python `//` 一致）。
   - 除数为 `0` 或 `0.0` 时，`/`、`%`、`div()` 均抛出 `DivisionByZeroError`。
   - 一元 `-` 仅限 `number`；一元 `!` 仅限 `bool`。
4. **逻辑运算与条件**：
   - `&&`、`||`、`!` 的操作数必须是 `bool`（短路时左侧已能决定结果则不对右侧求值，也不做右侧类型检查），否则抛出 `TypeError`。
   - `if` / `while` 条件表达式求值结果必须是 `bool`（`if 0 {}`、`if nil {}`、`if arr {}` 均报 `TypeError`）。
5. **相等比较（`==` / `!=`）**：永不因类型不同而报错。
   - 数值按数学值统一比较：`1 == 1.0` 为 `true`。
   - 非数值跨类型：`==` 返回 `false`，`!=` 返回 `true`（如 `1 == "1"`、`true == 1`、`nil == false` 均为 `false`）。
   - `string` 按内容比较；`nil == nil` 为 `true`。
   - `array` 与 `object`：**递归值比较**，内部维护 `visited` 对象对集合，遇到已访问的循环引用对直接返回 `true` 防止无限递归；两个 `object` 键集合相同且对应值递归相等即为 `true`（**与键顺序无关**）。
   - `function`：按**引用身份**比较。
6. **大小比较（`<` `<=` `>` `>=`）**：仅支持数值之间或字符串之间（Unicode 码点字典序），其他组合（含跨类型、`array`、`object`）抛出 `TypeError`。

---

## 5. 作用域、函数与闭包语义

1. **全块级词法作用域**：
   - 顶层全局以及所有 `{}` 块（函数体、`if`/`else`、`while`、`for`、独立代码块）均创建独立词法作用域。
   - 函数的形参与函数体**同属一个作用域**（因此在函数体内 `let` 一个与形参同名的变量报 `NameError`）。
   - 内置函数位于最外层“内置作用域”，全局 `let` 可以遮蔽它们（如 `let len = 1`）。
2. **变量声明与修改**：
   - `let x = expr`：在当前作用域声明并初始化 `x`（必须带初始值）。同一作用域重复 `let` 抛出 `NameError`；子作用域允许遮蔽外层变量。
   - **不做变量提升**：变量在执行到 `let` 之前不可访问（报 `NameError`）。
   - `x = expr`（含复合赋值 `+= -= *= /= %=`）：沿词法作用域链向外查找最近的 `x` 并修改；找不到则抛出 `NameError`。
   - 复合赋值 `target op= expr` 等价于 `target = target op expr`，但 `target` 中的子表达式**只求值一次**。
3. **函数、递归与调用**：
   - 具名函数 `fn f(a, b) { ... }` 等价于在当前作用域声明 `let f = fn(a, b) { ... }`，并在函数体创建闭包前完成环境绑定，天然支持递归；互递归只需在调用时两者均已定义。
   - 形参不支持默认值与可变参数；形参重名报 `SyntaxError`。
   - 实参数量与形参数量不一致时，抛出 `ArgumentError`（内置函数同理，除非明确允许可选参数）；对非函数值调用抛出 `TypeError`。
   - **递归深度**：实现**必须**支持至少 `10000` 层调用；超过实现限制时抛出 `RecursionError`（可被 `try` 捕获）。
4. **闭包**：函数按引用捕获定义时的词法环境，多次调用可读写共享的外层变量并保持状态。
5. **返回值规则**：
   - 显式 `return expr` 立即结束函数并返回 `expr`；`return` 后紧跟换行/`;`/`}` 返回 `nil`。
   - `return` 只能出现在函数体内，否则报 `SyntaxError`。
   - 无显式 `return` 时，返回函数体最后一条语句的值：若为表达式语句则返回其值；若函数体为空或最后一条是普通语句（`let`、赋值、循环、`delete` 等），返回 `nil`。

---

## 6. 控制流与特色语义

### 6.1 `if` 表达式
- `if` 可作为语句（行首位置，`else` 可选；无 `else` 且条件为假时整体值为 `nil`），也可作为表达式（赋值右侧、实参、操作数、`return` 值等位置，**必须带 `else`**，否则报 `SyntaxError`）。
- `else` 后可接另一个 `if`（`else if cond { ... }`），且 `else` 可与前一个 `}` 同行或另起一行。
- 分支块的值等于块内最后一条表达式语句的值；空块或末条为普通语句则结果为 `nil`。

### 6.2 循环与 `break` / `continue`
- `while cond { ... }`：`cond` 必须为 `bool`。
- `for x in expr { ... }`：
  - `expr` 支持：
    - **`array`**：按顺序遍历；遍历开始时固定长度，循环内 `push` 追加的元素不会被遍历到（若 `expr` 为 `range(...)` 形式，解释器可直接特化为零分配计数循环，只要可观察行为一致）。
    - **`string`**：按 Unicode 字符逐个遍历，每次迭代绑定长度为 1 的 `string`。
    - **`object` 及其他类型**：**不可直接遍历**，抛出 `TypeError`（遍历对象请使用 `for k in keys(obj)`）。
  - 每次迭代创建独立的循环作用域并自动绑定局部变量 `x`（不修改外部同名变量，且循环内闭包正确捕获当次迭代值）。
- `while` / `for` 语句本身求值结果为 `nil`。
- `break` / `continue` 作用于最内层循环；出现在循环外，或试图穿过函数边界（在循环内的函数体中写 `break`/`continue`），均报 `SyntaxError`。

### 6.3 管道运算符 `|>`
- **脱糖规则（Parser 阶段）**：
  | 写法 | 等价于 |
  | :--- | :--- |
  | `a \|> f` | `f(a)` |
  | `a \|> f(b, c)` | `f(a, b, c)` |
  | `a \|> obj.f` | `obj.f(a)` |
  | `a \|> obj.f(b)` | `obj.f(a, b)` |
- **允许的右侧形式**：仅限标识符或属性路径（`f`、`a.b.c`），以及在其后带一对调用括号（`f(...)`、`obj.f(...)`）。右侧为匿名函数字面量、括号表达式、多重调用（`f(1)(2)`）、下标等一律报 `SyntaxError`（需要匿名函数时可先 `let g = fn(x) { ... }` 再 `a |> g`）。
- **求值顺序**（以 `lhs |> callee(arg1, arg2)` 为例）：
  1. 先求值 `lhs`（保证只求值一次）；
  2. 求值 `callee`；
  3. 从左到右求值 `arg1`、`arg2`；
  4. 以 `(lhs_val, arg1_val, arg2_val)` 调用 `callee`。
- `|>` 左结合，支持链式调用：`a |> f |> g(1)` 等价于 `g(f(a), 1)`。

### 6.4 数组、字符串与对象操作
- **数组**：
  - 字面量 `[1, 2, 3]`，允许末尾逗号，元素类型可混合，0 索引。
  - `arr[i]` 下标 `i` 必须是 `int`（否则报 `TypeError`）；支持负索引（`arr[-1]` 为末尾元素），越界（含空数组）报 `IndexError`。
  - **不会自动扩容**：`arr[len(arr)] = v` 报 `IndexError`，追加请用 `push`。
  - 切片 `arr[s:e]` 返回新数组，左闭右开，支持省略起止（`arr[:3]`、`arr[2:]`、`arr[:]`）与负索引；`s`/`e` 必须是 `int`（否则报 `TypeError`）；负数先加 `len(arr)` 后截断到 `[0, len]`，越界不报错，`s >= e` 返回 `[]`；不支持步长（`arr[::2]` 报 `SyntaxError`）。
- **字符串**：
  - `len(s)`、索引 `s[i]`（返回长度为 1 的 `string`）、切片 `s[s:e]` 全部按 **Unicode 字符（码点）** 计算，规则与数组一致。
  - 字符串不可变，对下标赋值（如 `s[0] = "x"`）报 `TypeError`。
- **对象**：
  - 字面量 `{name: "张三", "my key": 1}`，键可为标识符或字符串字面量（一律存为字符串键），允许末尾逗号，重复键以后者为准。
  - 访问：`obj.key` 与 `obj["key"]` 等价；`obj[expr]` 中 `expr` 必须是 `string`（否则报 `TypeError`）。对非对象（如 `array`、`string`）使用 `.key` 报 `TypeError`。
  - 写入与删除：读取或 `delete` 不存在的键报 `KeyError`（对非对象 `delete` 报 `TypeError`）；赋值不存在的键自动新增；赋 `nil` 保留该键。
  - **键插入顺序**：`keys`、`values`、`str`、`print` 严格保持插入顺序；对已存在键重新赋值不改变其位置；删除后重新添加排到最后。

### 6.5 字符串插值
- `"Hello, ${name}"`、`"${student.name} 分数: ${student.score}"` 自动对 `${...}` 内的变量名或点号属性路径求值，并经 `str(...)` 转为字符串拼接。
- 第一版仅支持变量名与属性路径（`ident` 或 `ident.a.b`），不支持任意表达式、下标或调用；写法不合法（如 `${a + 1}`、`${}`）报 `SyntaxError`。
- 路径中变量不存在报 `NameError`，属性不存在报 `KeyError`。
- 转义 `\$` 输出字面量 `$`（禁用插值）。

---

## 7. 内置函数库（Built-in Library）

所有内置函数均为 `function` 类型值，可作为一等函数传参（如 `map(arr, str)`）。

### 7.1 I/O、类型与运行控制
| 函数签名 | 说明 |
| :--- | :--- |
| `print(v1, ...)` | 接受 0 个或多个参数，以空格分隔输出到 stdout 并换行；顶层 `string` 原样输出，其他值按 `str()` 格式；返回 `nil` |
| `input(prompt?)` | 可选提示语（不换行输出），读取一行输入（去除末尾换行）返回 `string`；遇到 EOF 返回 `nil`（设计理由：可选参数使用更灵活，减少冗余） |
| `type(x)` | 返回类型名字符串（`"int"` / `"float"` / `"string"` / `"bool"` / `"nil"` / `"array"` / `"object"` / `"function"`） |
| `str(x)` | 转为 `string`（输出格式见 §7.6） |
| `int(x)` | `int` 原样返回；`float` 向零截断（超 64 位范围报 `OverflowError`）；`string` 按十进制整数解析，非法报 `ValueError`；其他类型报 `TypeError` |
| `float(x)` | `float` 原样返回；`int` 转为 `float`；`string` 解析十进制或科学计数法，非法报 `ValueError`；其他类型报 `TypeError` |
| `try(f)` | 无参调用函数 `f`（详述见 §8.1） |
| `error(msg)` | `msg` 必须是 `string`（否则报 `TypeError`）；抛出类别为 `Error` 的运行时错误 |
| `clock()` | 返回单调时钟秒数（`float`），用于性能计时 |

### 7.2 数值与随机
| 函数签名 | 说明 |
| :--- | :--- |
| `abs(x)` | 绝对值，保持 `int` / `float` 类型（`-2^63` 取绝对值溢出报 `OverflowError`） |
| `min(a, b)` / `max(a, b)` | 两个 `number` 取小 / 大，保持被选中值的原始类型 |
| `div(a, b)` | 两个 `int` 的向负无穷整除（返回 `int`）；非 `int` 报 `TypeError`；`b == 0` 报 `DivisionByZeroError` |
| `floor(x)` | `number` 向下取整，返回 `int`（超 64 位范围报 `OverflowError`） |
| `sqrt(x)` | 非负 `number` 的平方根，返回 `float`；负数报 `ValueError` |
| `rand_int(lo, hi)` | 返回 `[lo, hi]` 闭区间随机 `int`；参数须为 `int`，`lo > hi` 报 `ValueError` |
| `rand_seed(n)` | 设置随机数种子（`int`），使同一实现内 `rand_int` 序列可复现；返回 `nil` |

### 7.3 集合与数组
| 函数签名 | 说明 |
| :--- | :--- |
| `len(x)` | 返回 `array` 元素数、`string` Unicode 字符数或 `object` 键数；其他类型报 `TypeError` |
| `range(n)` / `range(a, b)` | 返回 `int` 数组 `[0..n-1]` / `[a..b-1]`；参数须为 `int`，`n <= 0` 或 `a >= b` 返回 `[]`，无步长（在 `for x in range(...)` 中支持零分配特化） |
| `push(arr, v)` | 尾部追加元素，**返回 `arr` 本身**（设计理由：支持管道链式调用） |
| `pop(arr)` | 删除并返回末尾元素，空数组报 `IndexError`（设计理由：符合索引错误语义） |
| `map(arr, f)` | 返回新数组，每项为 `f(item)` |
| `filter(arr, f)` | 返回新数组，保留 `f(item)` 为 `true` 的项；`f` 返回非 `bool` 报 `TypeError` |
| `sort(arr)` | 返回升序新数组（不修改原数组，排序稳定；元素须全为 `number` 或全为 `string`，否则报 `TypeError`） |
| `contains(x, item)` | `x` 为 `string` 时判断子串（`item` 须为 `string`）；`x` 为 `array` 时用 `==` 判断成员；其他类型报 `TypeError` |

### 7.4 字符串
| 函数签名 | 说明 |
| :--- | :--- |
| `split(s, sep)` | 按分隔符 `sep` 切分，返回 `string` 数组；`sep` 为空串报 `ValueError` |
| `join(arr, sep)` | 用 `sep` 连接；`arr` 元素必须全为 `string`，否则报 `TypeError` |
| `trim(s)` | 去除首尾空白（空格、`\t`、`\n`、`\r`） |
| `upper(s)` / `lower(s)` | 大小写转换 |
| `replace(s, old, new)` | 替换所有 `old`；`old` 为空串报 `ValueError` |

### 7.5 对象
| 函数签名 | 说明 |
| :--- | :--- |
| `has_key(obj, k)` | `k` 为 `string`，判断键是否存在，返回 `bool` |
| `keys(obj)` | 按插入顺序返回键名 `string` 数组 |
| `values(obj)` | 按插入顺序返回值数组 |

### 7.6 `str` 与 `print` 的输出格式
| 值类型 | 输出格式 |
| :--- | :--- |
| `int` | 十进制表示：`42`、`-7` |
| `float` | 最短往返表示，整数值保留 `.0`：`84.0`、`3.5`、`0.1`；绝对值很大或很小时使用科学计数法（与 Python `repr(float)` 一致，如 `1e+20`、`1e-07`） |
| `string` | 顶层 `print` / `str` 原样输出；**嵌套在 `array` / `object` 内时**加双引号并转义 `\"`、`\\`、`\n`，如 `["a", "b"]` |
| `bool` / `nil` | `true`、`false`、`nil` |
| `array` | `[1, 2, "a"]`（元素以 `, ` 分隔，空数组为 `[]`） |
| `object` | `{name: "张三", age: 20}`（键按插入顺序；键不是合法标识符时加双引号如 `"my key"`；空对象为 `{}`） |
| `function` | 具名函数 `<fn name>`，匿名函数 `<fn>`，内置函数 `<builtin name>` |
| 循环引用 | 重复出现的容器输出为 `[...]` 或 `{...}` |

---

## 8. 错误体系与退出规范

所有错误均携带源码行号，分为**静态错误**（执行前发现，不可捕获）与**运行时错误**（可被 `try` 捕获）。

### 错误类型（11 种）
| 错误名 | 阶段 | 典型触发条件 |
| :--- | :--- | :--- |
| `SyntaxError` | 词法/语法 | 非法字符、未知转义、非法插值、括号不匹配、`if` 表达式缺 `else`、循环外或跨函数 `break`/`continue`、函数外 `return`、形参重名、切片带步长、管道右侧非法、对切片赋值、赋值作为表达式 |
| `TypeError` | 运行时 | 非法跨类型运算、非 `bool` 条件/逻辑操作数、调用非函数对象、数组/字符串下标非 `int`、对象下标非 `string`、对非对象使用 `.key`、字符串下标赋值、遍历 `object` |
| `NameError` | 运行时 | 读取或修改未声明变量、同作用域重复 `let`、函数体内 `let` 与形参重名、`let` 前访问变量 |
| `IndexError` | 运行时 | 数组或字符串索引越界、数组越界赋值、空数组 `pop()` |
| `KeyError` | 运行时 | 读取或 `delete` 对象中不存在的键、插值属性路径缺失键 |
| `DivisionByZeroError` | 运行时 | `/`、`%`、`div()` 除数为 `0` 或 `0.0` |
| `ArgumentError` | 运行时 | 函数调用实参数量与形参数量不匹配 |
| `OverflowError` | 运行时 | 64 位整数算术/转换溢出、浮点运算结果为 `inf` 或 `nan` |
| `ValueError` | 运行时 | `int("abc")` / `float("abc")` 转换失败、`rand_int(5, 1)`、`sqrt(-1)`、`split(s, "")`、`replace(s, "", "x")` |
| `RecursionError` | 运行时 | 函数调用深度超过实现限制 |
| `Error` | 运行时 | 由用户调用 `error(msg)` 主动抛出 |

### 8.1 `try(f)` 错误捕获语义
```qya
let r = try(fn() { 1 + "2" })
// r = {ok: false, error: "TypeError", message: "...", line: 1}

let r2 = try(fn() { 10 })
// r2 = {ok: true, value: 10}
```
- `try(f)` 以无参方式调用 `f`：
  - 成功时返回 `{ok: true, value: <返回值>}`。
  - 执行期间发生运行时错误时返回 `{ok: false, error: "<ErrorType>", message: "<消息>", line: <行号>}`。
- `f` 不是函数时直接抛出 `TypeError`；`f` 是函数但需要参数时，`ArgumentError` 由 `try` 捕获并返回 `ok: false`。
- `try` 仅捕获运行时错误，`SyntaxError` 在执行前已终止程序。

### 8.2 未捕获错误输出格式
统一输出到 `stderr` 并以退出码 `1` 终止进程：
```text
<ErrorType>: <message> (line <N>)
```
例如：`TypeError: cannot add int and string (line 3)`。**错误类别与行号是规范内容，消息文字不做强制规定。**

---

## 9. 实现限制与约定

- 内部 `int` 必须严格保证 64 位有符号语义（`OverflowError`），即使宿主语言（如 Python）的整数为无限精度。
- `str(float)` 的输出格式必须稳定，测试集会直接依赖该格式。
- 随机数：`rand_int` 的具体随机序列不做规定，仅规定范围；调用 `rand_seed` 后同一实现内序列必须可复现。
- 未在本规范中列出的行为（如超出 §7 的扩展内置函数、`print` 缓冲策略）不属于规范，测试集不应依赖。

---

## 10. 完整示例

```qya
// QYA：if 表达式 + 管道 + 字符串插值
let student = {name: "张三", age: 20}
student.scores = [90, 85, 77]            // 动态新增属性

fn average(xs) {
    let total = 0
    for s in xs { total += s }
    total / len(xs)
}

fn grade(avg) {
    if avg >= 90 { "A" } else if avg >= 60 { "B" } else { "C" }
}

let avg = student.scores |> average()
let level = avg |> grade()
print("${student.name} 平均分: ${avg} 等级: ${level}")
// -> 张三 平均分: 84.0 等级: B

let r = try(fn() { 1 + "2" })
print(r.ok, r.error)                     // -> false TypeError
```

---

## 附录 A：特性清单（测试集覆盖对照表）

`tests/tests.qya` 中每项测试名应与下列编号对应，**缺一项即不算完整覆盖**。

| 编号 | 特性 | 对应章节 |
| :--- | :--- | :--- |
| L1 | 注释、空白、`;` 分隔 | §2.1, §2.6 |
| L2 | 整数 / 浮点 / 字符串 / bool / nil 字面量 | §2.4 |
| L3 | 字符串转义与 `\$` | §2.4 |
| L4 | 字符串插值（变量、属性路径、错误情形） | §6.5 |
| T1 | `type()` 与 8 种类型 | §4.1 |
| T2 | 算术、数值提升、`/` 恒 float、`%` 取模、`div` | §4.2 |
| T3 | 64 位溢出与浮点 inf/nan `OverflowError` | §4.2 |
| T4 | `+` 的合法 / 非法组合、严格类型 `TypeError` | §4.2 |
| T5 | `==` / `!=` 全部规则（跨类型、深比较、循环引用、函数身份） | §4.2 |
| T6 | 有序比较及其 `TypeError` | §4.2 |
| T7 | `&&` `\|\|` `!`：bool 限定与短路 | §4.2 |
| T8 | 条件必须为 bool | §4.2 |
| A1 | 数组：字面量、下标、负索引、越界、赋值、不自动扩容 | §6.4 |
| A2 | 切片：各形式、越界截断、字符串切片 | §6.4 |
| A3 | 字符串下标、`len` 按 Unicode 字符、不可变 | §6.4 |
| O1 | 对象：字面量、点号、`["k"]`、动态新增 | §6.4 |
| O2 | `KeyError`、`has_key`、赋 `nil` 保留键、`delete` | §6.4 |
| O3 | 键插入顺序（`keys`、`values`、`str`） | §6.4, §7.6 |
| V1 | `let`、赋值、复合赋值、`NameError` | §5 |
| V2 | 块级作用域与遮蔽、重复 `let` 报错、形参同名报错 | §5 |
| F1 | 具名 / 匿名函数、递归、互递归、深递归 `RecursionError` | §5 |
| F2 | 闭包捕获与状态保持 | §5 |
| F3 | `return`、隐式返回、`return` 后换行返回 `nil` | §5 |
| F4 | `ArgumentError`、对非函数调用 `TypeError` | §5 |
| F5 | 一等函数：传参、返回、存入数组 / 对象 | §4.1 |
| C1 | `if` / `else if` 语句 | §6.1 |
| C2 | `if` 表达式与缺少 `else` 的 `SyntaxError`（独立脚本验证） | §6.1 |
| C3 | `while`、`for in`（array、string、object 报错）、迭代独立绑定 | §6.2 |
| C4 | `break` / `continue` | §6.2 |
| P1 | 管道：`a \|> f`、`a \|> f(b,c)`、`a \|> obj.f(b)`、链式 | §6.3 |
| P2 | 管道优先级与求值顺序、跨行 `\|>` | §3.2, §6.3, §2.6 |
| N1 | 续行规则（运算符、逗号、括号内） | §2.6 |
| E1 | `try` 的成功 / 失败结构（含 `line` 字段） | §8.1 |
| E2 | 各类运行时错误的类别（逐个用 `try` 断言） | §8 |
| E3 | 未捕获错误：stderr 格式与退出码（外部脚本验证） | §1, §8.2 |
| B1 | I/O：`print` 格式、`input`、`str` 各类型格式 | §7.1, §7.6 |
| B2 | 数值内置：`abs min max div floor sqrt` | §7.2 |
| B3 | 随机：`rand_int` 范围、`rand_seed` 可复现 | §7.2 |
| B4 | 集合内置：`len range push pop map filter sort contains` | §7.3 |
| B5 | 字符串内置：`split join trim upper lower replace` | §7.4 |
| B6 | 对象内置：`has_key keys values` | §7.5 |
| B7 | 转换：`int float str` 的各种合法 / 非法输入 | §7.1 |
| B8 | `error()`、`clock()` | §7.1 |
| S1 | 静态错误：`SyntaxError`、循环外 `break`、函数外 `return`、管道右侧非法 | §3.1, §5, §6, §8 |

> **关于不能在 QYA 脚本内直接测试的项**：`SyntaxError` 会导致整个脚本无法执行，`E3`（stderr 格式与退出码）也无法在脚本内自行断言。这两类由一个轻量级外部驱动脚本（如 `tests/run_all.py`，对 `tests/syntax_errors/*.qya` 逐个运行并检查退出码为 `1` 且 stderr 含预期类别与行号）补充验证，并与 `tests/tests.qya` 的结果汇总输出。
