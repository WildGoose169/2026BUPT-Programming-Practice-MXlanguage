# MX 语言开发指南

面向开发者的工程指南。语言本身的语法与语义以 `docs/MX语言语法规则.md` 为唯一规范来源，本文说明如何运行、测试、做性能基准和扩展解释器。

## 1. 运行环境

- Python 3（推荐 3.10+）
- 第三方依赖：`numpy`（矩阵运算）、`Pillow`（图像读写，仅 `imread/imwrite` 使用）
- 无其他依赖

安装依赖：

```bash
pip install numpy Pillow
```

MX 源文件后缀约定为 `.mx`，使用 UTF-8 编码。

## 2. 目录结构

```text
MX语言/
├── docs/
│   ├── MX语言语法规则.md        # 规范性语法与语义参考
│   ├── MX语言开发指南.md        # 本文档
│   └── MX语言给AI使用指南.md    # 供编程 Agent 使用的应用开发说明
├── mx/                          # 解释器源码（Python 包）
│   ├── lexer.py                 # 词法分析
│   ├── parser.py                # 语法分析（元组 AST）
│   ├── interpreter.py           # 树遍历求值、环境、矩阵运算
│   ├── values.py                # 矩阵、结构体、函数等运行时值
│   ├── builtins.py              # 内建函数
│   ├── errors.py                # 运行错误类型
│   ├── test_runner.py           # 黑盒测试运行器
│   └── __main__.py              # 命令行入口
├── tests/cases/                 # 黑盒测试用例
├── benchmarks/                  # 性能基准与对比脚本
├── apps/image_tool/             # 图像处理小工具
├── examples/                    # 示例程序
└── reports/                     # 性能报告、Agent 开发记录
```

## 3. 运行程序

在 `MX语言/` 目录下执行：

```bash
python -m mx examples/hello.mx      # 运行单个 .mx 文件
python -m mx -                      # 从标准输入读取程序
python -m mx test                   # 运行完整黑盒测试集
```

解释器流水线：`lexer.py`（Token）→ `parser.py`（AST）→ `interpreter.py`（求值）→ `builtins.py`（内建）。

## 4. 黑盒测试

测试集位于 `tests/cases/`，采用“黄金文件”方式：

- `NNN_name.mx`：被测程序
- `NNN_name.expected`：期望 stdout（可选，缺省为空）
- `NNN_name.in`：标准输入（可选）
- `NNN_name.err`：期望 stderr（可选）
- `NNN_name.exit`：期望退出码（可选，默认 0）

一个命令运行全部测试：

```bash
python -m mx test                # 黄金文件黑盒测试
python -m mx tests/selftest.mx   # MX 语言自举黑盒测试（用 run_mx 断言）
```

测试覆盖：整数/浮点/字符串/布尔/null、数组、结构体、if/elseif/else、while、for 区间/数组/矩阵行遍历、break/continue、函数/递归/闭包/默认参数、字符串插值、矩阵字面量/乘法/逐元素运算/转置/广播/索引切片/比较逻辑、矩阵内建函数、`run_mx` 自举测试、输入输出与主要错误路径。

## 5. 性能基准

```bash
python benchmarks/compare.py
```

脚本会分别运行等价的 MX 与 Python 实现，先比对校验和，再比较耗时，最后输出倍率。测量方法与结果见 `reports/MX性能测试报告.md`。

## 6. 错误怎么看

错误分词法、语法、运行时三类，输出到 stderr，退出码非 0：

- 正常结束：退出码 0
- 语言错误（词法/语法/运行时）：退出码 2
- 解释器内部错误（兜底缺陷）：退出码 3

运行时错误示例：

```text
运行错误（第 2 行，第 7 列）：矩阵下标越界
print(A[5, 5]);
      ^
```

当前错误信息包含行列号与消息；函数调用栈将在后续版本补充（设计原则见下文）。

## 7. 实现结构

- 矩阵是运行时值 `values.Matrix`，内部用 NumPy 数组承载。
- 矩阵运算集中在 `interpreter.matrix_binary` / `matrix_logic`，直接调用 NumPy 完成，避免逐元素 AST 分派。
- 标量、数组、结构体、函数按树遍历解释器执行。
- 内建函数统一注册在 `builtins.register()`，函数签名约定为 `func(args, interp)`。

## 8. 设计原则

1. **矩阵优先**：矩阵是 MX 的核心身份；标量语法只是支撑，不追求“符号组合独特”。
2. **简单优先，不过度设计**：功能以作业要求和图像应用所需为准，未实现 try/catch、类继承、import、字典等。
3. **诚实记录**：性能报告先对齐正确性再比时间；不伪造数据，不把“慢”说成“快”。
4. **领域扩展独立**：`imread/imwrite` 属于图像处理领域扩展，核心语法规则文档不依赖它们。