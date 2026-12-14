# MX 语言语法规范

- 语言名称：MX
- 文档版本：0.1（v1 目标）
- 文档性质：MX 语言的规范性语法与语义参考，是解释器实现、测试用例、性能测试和 AI 开发指南的唯一依据。
- 文件后缀：`.mx`，源文件使用 UTF-8 编码。

---

## 0. 设计定位与特色

MX 是一门**以矩阵为第一公民的解释型通用脚本语言**。与“把主流语言语法重新组合”的思路不同，MX 的核心特色是：

1. **矩阵是内建类型**：拥有专门的矩阵字面量、索引/切片、运算符和广播规则，而不是用“数组的数组”模拟。
2. **矩阵运算向量化**：矩阵运算由解释器的高性能数值后端一次性完成，而不是逐元素解释执行。因此，在矩阵乘法、解线性方程组、批量数值计算等场景，MX 可以比等价的 Python 显式循环更快。
3. **标量循环仍可解释执行**：标量、数组、结构体、函数等通用脚本能力按常规解释器实现，满足作业对“通用脚本语言”的要求。

MX 同时满足课程强制要求：整数/字符串等基本类型、数组与结构体、基本输入输出、分支循环、函数定义与调用。

---

## 1. 源文件与执行模型

- 源文件扩展名为 `.mx`，使用 UTF-8 编码。
- 一个源文件对应一个全局作用域，自上而下执行。
- 执行分两个阶段：
  1. **解析阶段**：词法分析 + 语法分析，生成 AST。此时报告**解析错误**。
  2. **运行阶段**：遍历 AST 求值。此时报告**运行错误**（含行列号与调用栈）。
- 没有自动入口函数；习惯写法是定义 `fn main() { ... }` 并在文件末尾调用 `main();`。
- 语句以分号 `;` 结束；换行不是语句结束符。

```mx
fn main() {
    print("Hello, MX!");
}

main();
```

---

## 2. 词法

### 2.1 空白与注释

- 空白（空格、制表符、换行、回车）用于分隔词法单元；除矩阵字面量内部外，换行无语义。
- 注释：
  - `//` 到行尾。
  - `/* ... */` 跨行块注释，不支持嵌套。

### 2.2 标识符与关键字

- 标识符：`[A-Za-z_][A-Za-z0-9_]*`，区分大小写。
- 关键字（不能作标识符）：

```text
let      const    fn       return
if       elseif   else
while    for      in       break    continue
struct   true     false    null
and      or       not
```

### 2.3 字面量

#### 整数

```mx
42
1_000_000
0x2A        // 十六进制 = 42
0b101010    // 二进制 = 42
0o52        // 八进制 = 42
```

整数为任意精度，不溢出。

#### 浮点数

```mx
3.14
2.0
1e3         // 1000.0
2.5e-2      // 0.025
```

浮点数为 IEEE 754 双精度。

#### 字符串

字符串只能使用双引号 `"..."`。支持转义与插值：

```mx
"hello"
"换行\n制表\t引号\"反斜杠\\"
"\x41"      // "A"
"\u{4E2D}"  // "中"
"#{1 + 2}"  // 插值，结果为 "3"
r"C:\raw\path"   // 原始字符串，不处理转义和插值
```

- 插值 `#{expr}` 对表达式求值后调用 `str()` 插入。
- 单引号 `'` 不是字符串定界符，而是矩阵转置运算符。

#### 布尔与空值

```mx
true
false
null
```

### 2.4 运算符与分隔符

```text
算术：   +  -  *  /  %  .*  ./  ^  .**
比较：   ==  !=  <  <=  >  >=
赋值：   =  +=  -=  *=  /=
逻辑：   and  or  not
分隔：   (  )  [  ]  {  }  |  ,  ;  :  .
转置：   '
```

- `|` 仅用于矩阵字面量定界；逻辑或使用 `or`，因此不会混淆。
- `:` 用于区间与索引切片。

---

## 3. 类型系统

| 类型 | `type()` 返回值 | 说明 |
| --- | --- | --- |
| 整数 | `"int"` | 任意精度 |
| 浮点数 | `"float"` | IEEE 754 双精度 |
| 布尔 | `"bool"` | `true` / `false` |
| 字符串 | `"string"` | 不可变 UTF-8 字符串 |
| 空值 | `"null"` | 唯一值 `null` |
| 数组 | `"array"` | 有序、可变的一维动态列表 |
| 结构体 | `"struct"` | 用户定义的记录类型 |
| 矩阵 | `"matrix"` | 二维、元素类型一致的数值表，MX 核心类型 |
| 函数 | `"fn"` | 一等公民函数值 |

### 3.1 真值规则

只有 `false` 和 `null` 为假，其余均为真（包括 `0`、`0.0`、`""`、`[]`）。

- `and` / `or` 短路求值，并且恒返回标量布尔值（标量场景）。
- 矩阵本身**没有真值**；把矩阵直接用于 `if` / `while` 条件会报运行错误。要判断矩阵整体性质，使用 `all(A)`、`any(A)` 或 `isequal(A, B)`。

### 3.2 数值与标量运算

- `/` 对标量恒为浮点除法；`7 / 2 == 3.5`。
- `^` 对标量为幂运算，右结合；`2 ^ 3 ^ 2 == 512`。
- `%` 为取余，结果符号与除数一致；对标量和矩阵均为逐元素运算，支持广播。
- `+ - *` 在 `int` 与 `int` 之间得 `int`；参与 `float` 时得 `float`。

---

## 4. 矩阵（核心类型）

矩阵是 MX 的**一等公民**。矩阵是二维、元素类型一致（全 `int` 或全 `float`）的数值表。

### 4.1 矩阵字面量

矩阵字面量使用 `| ... |` 定界：

- **列**之间用逗号 `,` 或空白分隔。
- **行**之间用分号 `;` 或换行分隔。

```mx
let A = |1, 2, 3; 4, 5, 6|;      // 2 行 3 列
let B = |1 2; 3 4|;              // 2 行 2 列，空白作列分隔
let C = |1, 0;
         0, 1|;                  // 换行作行分隔
```

### 4.2 矩阵构造内建函数

```mx
let Z = zeros(3, 4);      // 3×4 全 0 矩阵
let O = ones(2, 3);       // 2×3 全 1 矩阵
let I = eye(4);           // 4×4 单位矩阵
let R = rand(3, 3);       // 3×3 均匀随机矩阵，元素 ∈ [0, 1)
let L = linspace(0, 1, 5);// 1×5 行向量：[0, 0.25, 0.5, 0.75, 1]
```

### 4.3 索引与切片

矩阵使用**从 0 开始**的索引；区间 `a:b` 为**闭区间**（两端都包含）。

| 形式 | 含义 |
| --- | --- |
| `A[i, j]` | 第 `i` 行第 `j` 列元素（标量） |
| `A[i]` | 第 `i` 行，返回 1×n 行矩阵 |
| `A[:, j]` | 第 `j` 列，返回 n×1 列矩阵 |
| `A[a:b, c:d]` | 子矩阵，行 `a..b`、列 `c..d`，闭区间 |
| `A[:, :]` | 完整矩阵的副本 |

```mx
let A = |1, 2, 3;
         4, 5, 6|;
print(A[1, 2]);       // 6
print(A[0]);          // |1, 2, 3|
print(A[:, 1]);       // |2; 5|
print(A[0:1, 1:2]);   // |2, 3; 5, 6|
```

矩阵元素与子矩阵均可赋值：

```mx
A[1, 2] = 60;
A[0, :] = |7, 8, 9|;
```

### 4.4 矩阵运算符

| 运算符 | 名称 | 语义 |
| --- | --- | --- |
| `A + B` | 加法 | 逐元素，支持广播 |
| `A - B` | 减法 | 逐元素，支持广播 |
| `A * B` | **矩阵乘法** | 内维必须匹配：m×k 乘 k×n 得 m×n |
| `A .* B` | 逐元素乘法 | Hadamard 积，支持广播 |
| `A % B` | 逐元素取余 | 支持广播，结果符号与除数一致 |
| `A / B` | 右除 | 标量间为浮点除法；`A / B`（B 为方阵）为 `A * inv(B)`；`A / s` 为逐元素除标量 |
| `A ./ B` | 逐元素除法 | 支持广播 |
| `A ^ n` | 矩阵幂 | A 为方阵、n 为非负整数，连乘 n 次 |
| `A .** B` | 逐元素幂 | 支持广播 |
| `-A` | 取反 | 逐元素 |
| `A'` | **转置** | m×n 转 n×m |

```mx
let A = |1, 2; 3, 4|;
let B = |5, 6; 7, 8|;
print(A * B);      // |19, 22; 43, 50|
print(A .* B);     // |5, 12; 21, 32|
print(A');         // |1, 3; 2, 4|
print(A ^ 2);      // A * A = |7, 10; 15, 22|
```

### 4.5 广播规则

逐元素运算（`+ - .* ./ .**`）中，两个矩阵的形状按以下规则对齐：

1. 标量可与任意形状矩阵广播。
2. 形状完全相同直接逐元素运算。
3. 1×n 行矩阵可沿行方向广播到 m×n。
4. n×1 列矩阵可沿列方向广播到 n×m。
5. 其余不匹配情况报运行错误“形状不兼容”。

```mx
let A = |1, 2, 3;
         4, 5, 6|;
print(A + 10);            // |11, 12, 13; 14, 15, 16|
print(A .* |10; 100|);    // 列广播：|10, 20, 30; 400, 500, 600|
```

### 4.6 矩阵的比较与逻辑运算

- 比较运算 `==  !=  <  <=  >  >=` 对矩阵**逐元素**执行，返回同形状的布尔矩阵。
- `and` / `or` / `not` 对布尔矩阵**逐元素**执行（对标量则返回标量布尔值）。
- 矩阵不能直接作为条件；用 `all()` / `any()` 归约为标量布尔值。

```mx
let A = |1, 5; 3, 4|;
let mask = A > 2;         // |false, true; true, true|
print(all(mask));         // false
print(any(A == 5));       // true
```

### 4.7 矩阵内建函数

| 函数 | 说明 |
| --- | --- |
| `transpose(A)` | 转置，等价于 `A'` |
| `det(A)` | 行列式，A 须为方阵 |
| `inv(A)` | 逆矩阵，A 须为方阵且可逆 |
| `solve(A, B)` | 解线性方程组 `A * X = B` |
| `rank(A)` | 秩 |
| `trace(A)` | 迹，方阵主对角线和 |
| `norm(A)` | Frobenius 范数 |
| `sum(A)` | 所有元素和 |
| `mean(A)` | 所有元素平均值 |
| `min(A)` / `max(A)` | 最小 / 最大元素 |
| `all(A)` / `any(A)` | 布尔矩阵归约：全真 / 存在真 |
| `isequal(A, B)` | 形状和元素完全相同 |
| `reshape(A, r, c)` | 改变形状，元素总数必须相同 |
| `flatten(A)` | 展平为 1×n 行矩阵 |
| `diag(A)` | 取主对角线为 1×n 行矩阵 |
| `rows(A)` / `cols(A)` | 行数 / 列数 |

---

## 5. 数组与字符串

### 5.1 数组

数组是一维动态列表，元素类型可以不同。

```mx
let a = [1, 2, 3];
push(a, 4);        // 返回新长度
pop(a);            // 返回并移除末元素
a[0] = 10;
print(a);         // [10, 2, 3]
print(a[1:2]);    // 闭区间切片：[2, 3]
```

数组内建函数：

| 函数/方法 | 说明 |
| --- | --- |
| `len(a)` | 元素个数 |
| `push(a, x)` | 末尾追加，返回新长度 |
| `pop(a)` | 删除并返回末元素 |
| `sort(a)` | 原地升序排序 |
| `reverse(a)` | 原地反转 |
| `contains(a, x)` | 是否包含 |

数组与字符串索引、切片均为 0 起闭区间；`a[:]` 表示完整副本。

### 5.2 字符串

字符串不可变，支持索引与切片：

```mx
let s = "hello";
print(s[1]);       // "e"
print(s[0:3]);     // "hell"（闭区间）
print(s[:]);       // "hello"
```

字符串内建函数：

| 函数 | 说明 |
| --- | --- |
| `len(s)` | Unicode 码点数 |
| `split(s, sep)` | 按分隔符切分为数组 |
| `join(a, sep)` | 用分隔符连接数组元素 |
| `substring(s, a, b)` | 取闭区间子串 |

---

## 6. 结构体

结构体是纯数据记录类型，字段固定。

```mx
struct Point {
    x,
    y,
}

let p = Point(3, 4);
print(p.x);      // 3
p.y = 5;
```

- 构造器按字段声明顺序传参，实参数量必须与字段数一致。
- 结构体按引用语义传递；相等性按实例身份比较。

---

## 7. 变量、作用域与赋值

### 7.1 声明

```mx
let x = 1;        // 可变变量，初值可省略（省略时为 null）
const PI = 3.14;  // 常量，必须给定初值，不可再赋值
```

- `let` / `const` 为块级作用域，支持遮蔽。
- 赋值前必须先声明；未声明变量报运行错误。

### 7.2 赋值

```mx
x = 10;
x += 1;
A[0, 0] = 2;
p.x = 9;
```

- 复合赋值：`+= -= *= /=`。
- 赋值目标是变量、字段、数组元素、矩阵元素或子矩阵。
- 对 `const` 或不可变子串赋值报错。

---

## 8. 控制流

### 8.1 分支

```mx
if (x > 0) {
    print("正数");
} elseif (x < 0) {
    print("负数");
} else {
    print("零");
}
```

### 8.2 循环

```mx
let i = 0;
while (i < 5) {
    print(i);
    i += 1;
}
```

`for` 支持区间、数组和矩阵行遍历：

```mx
// 闭区间：0, 1, 2, 3, 4
for (let i in 0:4) {
    print(i);
}

// 数组遍历
for (let x in [10, 20, 30]) {
    print(x);
}

// 矩阵按行遍历，每行是 1×n 矩阵
for (let row in A) {
    print(row);
}
```

- 循环变量若使用 `let`，为循环专用变量，循环外不可见；省略 `let` 则写入外层已声明变量。
- `break;` 退出最近循环；`continue;` 跳过本轮剩余语句。

---

## 9. 函数

```mx
fn add(a, b) {
    return a + b;
}

fn hypot(a, b = 0) {       // 默认参数
    return sqrt(a ^ 2 + b ^ 2);
}

let f = add;               // 函数是一等值
print(f(1, 2));
```

- 函数声明提升：同一作用域内可前向调用、递归与相互递归。
- 闭包按引用捕获定义处环境。
- 函数是一等值：可赋值给变量、作实参传递、作返回值。
- 未写 `return` 时函数返回 `null`。

---

## 10. 输入输出与内建函数

### 10.1 输入输出

| 函数 | 说明 |
| --- | --- |
| `print(...)` | 任意个参数，空格分隔，末尾换行 |
| `write(...)` | 同 `print` 但不换行 |
| `input(prompt?)` | 读取一行并去掉行尾换行；EOF 返回 `null` |

### 10.2 转换与探测

| 函数 | 说明 |
| --- | --- |
| `int(x)` | 数值截断为整数，或解析整数字符串 |
| `float(x)` | 数值转浮点，或解析数值字符串 |
| `str(x)` | 转为字符串 |
| `bool(x)` | 转为布尔值 |
| `type(x)` | 返回类型名 |
| `is_int(x)` / `is_float(x)` | 探测 `int(x)` / `float(x)` 是否可成功转换，不抛错 |
| `assert(cond, msg?)` | 条件为假时终止程序并报运行错误 |

### 10.3 数学函数

`abs(x)`、`sqrt(x)`、`floor(x)`、`ceil(x)`、`round(x)`、`min(...)`、`max(...)`。

### 10.4 自举测试内建

`run_mx(source, stdin?)` 在独立解释器进程中执行 `.mx` 源码字符串，返回含 `stdout`、`stderr`、`exit_code` 的结果实例。它让黑盒测试可以用 MX 语言自身编写，一个命令执行全部测试。

```mx
let r = run_mx("print(1 + 1);");
assert(r.stdout == "2\n" and r.exit_code == 0);
```

---

## 11. 错误处理

- **解析错误**：词法/语法错误，报告 `文件:行:列` 与错误信息。
- **运行错误**：类型错误、形状不兼容、越界、除零、断言失败等，报告位置与调用栈，退出码非 0。
- v1 不提供 `try/catch`。

---

## 12. 完整语法（EBNF）

```text
program        = { statement } ;

statement      = block
               | declaration
               | assignment
               | if_statement
               | while_statement
               | for_statement
               | break_statement
               | continue_statement
               | return_statement
               | function_decl
               | struct_decl
               | expression_statement
               | ";" ;

block          = "{" { statement } "}" ;

declaration    = ("let" | "const") IDENT [ "=" expr ] ";" ;

assignment     = lvalue assign_op expr ";" ;
lvalue         = IDENT
               | lvalue "." IDENT
               | lvalue "[" index_arg ("," index_arg)? "]" ;
assign_op      = "=" | "+=" | "-=" | "*=" | "/=" ;

if_statement   = "if" "(" expr ")" block
                 { "elseif" "(" expr ")" block }
                 [ "else" block ] ;

while_statement = "while" "(" expr ")" block ;

for_statement  = "for" "(" [ "let" ] IDENT "in" for_source ")" block ;
for_source     = expr [ ":" expr ] ;

break_statement    = "break" ";" ;
continue_statement = "continue" ";" ;
return_statement   = "return" [ expr ] ";" ;

function_decl  = "fn" IDENT "(" [ params ] ")" block ;
params         = param { "," param } ;
param          = IDENT [ "=" expr ] ;

struct_decl    = "struct" IDENT "{" IDENT { "," IDENT } [ "," ] "}" ;

expression_statement = expr ";" ;

expr           = or_expr ;
or_expr        = and_expr { "or" and_expr } ;
and_expr       = not_expr { "and" not_expr } ;
not_expr       = "not" not_expr | equality ;
equality       = comparison { ("==" | "!=") comparison } ;
comparison     = additive { ("<" | "<=" | ">" | ">=") additive } ;
additive       = multiplicative { ("+" | "-") multiplicative } ;
multiplicative = unary { ("*" | "/" | "%" | ".*" | "./") unary } ;
unary          = ("-" | "+") unary | power ;
power          = postfix [ ("^" | ".**") unary ] ;
postfix        = primary { call | index | member | transpose } ;

call           = "(" [ args ] ")" ;
index          = "[" index_arg ("," index_arg)? "]" ;
index_arg      = expr | expr ":" [ expr ] | ":" [ expr ] ;
member         = "." IDENT ;
transpose      = "'" ;
args           = expr { "," expr } ;

primary        = literal
               | IDENT
               | "(" expr ")"
               | array_literal
               | matrix_literal ;

array_literal  = "[" [ args ] "]" ;

matrix_literal = "|" matrix_rows "|" ;
matrix_rows    = matrix_row { (";" | NEWLINE) matrix_row } [ (";" | NEWLINE) ] ;
matrix_row     = expr { ("," | SPACE) expr } ;

literal        = INT | FLOAT | STRING | "true" | "false" | "null" ;
```

说明：

- `IDENT`、`INT`、`FLOAT`、`STRING` 是词法终结符。
- `NEWLINE` 与 `SPACE` 仅在矩阵字面量内部作为行 / 列分隔符使用；矩阵字面量外换行与空格无语义。
- `A[i, j]` 的第二个索引仅矩阵支持；数组、字符串只使用单索引，语义由运行时检查。
- `IDENT(args)` 既用于函数调用，也用于结构体构造；当 `IDENT` 绑定到结构体类型时构造结构体。

---

## 13. 示例程序

### 13.1 矩阵乘法与转置

```mx
let A = |1, 2, 3;
         4, 5, 6|;
let B = |1, 0;
         0, 1;
         1, 1|;
print(A * B);      // |4, 5; 10, 11|
print((A * B)');   // |4, 10; 5, 11|
```

### 13.2 解线性方程组

```mx
let A = |2, 1;
         1, -1|;
let b = |5; 1|;
let x = solve(A, b);
print(x);          // |2; 1|
```

### 13.3 数据统计

```mx
let scores = |85, 92, 78;
              90, 88, 95;
              70, 60, 80|;
print("总人数：", rows(scores) * cols(scores));
print("平均分：", mean(scores));
print("最高分：", max(scores));
print("及格矩阵：", scores >= 60);
print("全部及格：", all(scores >= 60));
```

### 13.4 学生成绩管理（结构体 + 数组 + 函数）

```mx
struct Student {
    id,
    name,
    score,
}

fn passed(s) {
    return s.score >= 60;
}

fn main() {
    let students = [];
    push(students, Student(1, "小明", 85));
    push(students, Student(2, "小红", 59));

    for (let s in students) {
        if (passed(s)) {
            print(s.name, s.score);
        }
    }
}

main();
```

---

## 14. 性能模型（实现提示）

- 标量、数组、结构体与函数调用按树遍历解释器实现，性能与一般教学解释器相当。
- **矩阵运算走向量化后端**：参考实现可使用 Python 的数值库（如 NumPy）直接完成 `*`、`inv`、`solve`、广播等运算，避免逐元素 AST 分派。
- 性能测试应包含矩阵密集型场景（大矩阵乘法、解方程组、批量统计），并与等价的 Python **显式循环**实现对比，验证 MX 在这些场景下可以更快。
- 性能报告需记录环境、轮次、取最小耗时的方法，并先比较两侧输出校验和一致再比较时间。

---

## 15. 与现有语言的主要差异

- **矩阵是一等类型**：有 `| ... |` 字面量、专用 `*` 矩阵乘法、`'` 转置、`.* ./ .**` 逐元素运算和广播规则，这是 MX 的核心身份。
- **区间为闭区间**：`a:b` 两端都包含，索引、切片与 `for` 语义一致。
- **逻辑运算矩阵化**：`and/or/not` 对标量为布尔归约，对布尔矩阵为逐元素运算；矩阵不能直接作条件。
- **字符串只用双引号**，单引号专用于矩阵转置。
- 语法细节（`fn`、`elseif`、`let/const`）只是支撑语法，不作为语言特色；MX 的独特性来自矩阵语义与性能模型。

---

## 附录 A：保留字完整列表

```text
let       const     fn        return
if        elseif    else
while     for       in        break     continue
struct    true      false     null
and       or        not
```

## 附录 B：运算符优先级（低 → 高）

1. `or`
2. `and`
3. `not`
4. `==  !=`
5. `<  <=  >  >=`
6. `+  -`
7. `*  /  %  .*  ./`
8. 一元 `-  +`
9. `^  .**`（右结合）
10. 调用 / 索引 / 成员 / 转置（后缀）
