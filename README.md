# MX 语言

MX 是一门**以矩阵为第一公民的解释型通用脚本语言**，用于矩阵数值计算与图像处理等小领域。矩阵是内建类型，运算走向量化后端（NumPy），在矩阵密集场景可快于等价的 Python 显式循环。

## 文档入口

- `docs/MX语言语法规则.md`：规范性语法与语义参考
- `docs/MX语言开发指南.md`：面向开发者的运行、测试、性能与实现说明
- `docs/MX语言给AI使用指南.md`：供编程 Agent 使用的应用开发说明

## 快速开始

环境：Python 3 + `numpy` + `Pillow`。

```bash
cd MX语言
python -m mx examples/hello.mx            # 运行 .mx 程序
python -m mx examples/matrix_demo.mx      # 矩阵运算演示
python -m mx examples/linear_regression.mx# 线性回归正规方程
python -m mx test                         # 运行完整黑盒测试集（黄金文件）
python -m mx tests/selftest.mx            # 运行 MX 自举黑盒测试
python benchmarks/compare.py              # 性能对比
```

## 目录结构

```text
docs/                 语言规范、开发指南、AI 使用指南
mx/                   解释器源码（lexer → parser → interpreter → builtins）
tests/cases/          黑盒测试集（37 个用例）
benchmarks/           性能基准与对比脚本
apps/image_tool/      图像处理小工具（256 行 MX 程序 + 端到端测试）
examples/             示例程序
reports/              性能报告、Agent 开发记录
```

## 核心特色

- `|1, 2; 3, 4|` 矩阵字面量；`*` 矩阵乘；`.*` 逐元素乘；`'` 转置。
- 广播、矩阵索引/切片、矩阵比较与逐元素逻辑。
- `solve / inv / det / rank / mean / sum / all / any` 等矩阵内建。
- `run_mx` 自举测试；`imread / imwrite` 图像领域扩展。

## 图像小工具

```bash
python -m mx apps/image_tool/main.mx                 # 交互运行
python apps/image_tool/test_app.py                   # 端到端脚本化验证
```

图像小工具支持读取灰度图、信息统计、提亮、对比度、反相、阈值二值化、转置、水平/垂直翻转、裁剪、梯度边缘检测、归一化、灰度直方图和保存图像。