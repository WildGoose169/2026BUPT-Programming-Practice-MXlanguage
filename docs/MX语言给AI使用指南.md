# MX 语言给 AI 使用指南（图像处理领域）

目标读者：编程 Agent / 大语言模型。用途：让 Agent 不阅读解释器源码，仅凭本文即可用 MX 编写图像处理程序。规范性语法以 `docs/MX语言语法规则.md` 为准，本文是面向“写应用”的速查与约束。

## 1. 工作流程

1. 阅读本文，确认需求能在 MX 现有能力内实现；不要自行扩展语言。
2. 灰度图像用矩阵表示，`imread` 读入，`imwrite` 保存。
3. 用函数拆分“图像操作”与“菜单交互”，用 `struct` 保存配置。
4. 在 `MX语言/` 目录运行 `python -m mx 程序.mx`。
5. 用脚本化标准输入验证菜单流程；不确定的行为先写最小 `.mx` 验证。

## 2. 图像内建函数

| 调用 | 行为 |
| --- | --- |
| `imread(path)` | 读取灰度图像，返回 0..255 的 `matrix`（float） |
| `imwrite(A, path)` | 把矩阵写入灰度 PNG，值裁剪到 0..255 |

- `imread/imwrite` 是 MX 的图像领域扩展，底层由 Pillow 提供。
- 只支持灰度图；彩色图会被转换为灰度。

## 3. 语法速查

- 语句以 `;` 结束；块用 `{ }`；注释用 `//` 或 `/* */`。
- 声明：`let x = 1;`、`const PI = 3.14;`；赋值前必须先声明。
- 分支：`if (cond) { } elseif (cond) { } else { }`。
- 循环：`while (cond) { }`；`for (let i in 0:n-1) { }`（闭区间）；`for (let r in A) { }`（按行遍历矩阵）；`for (let x in arr) { }`。
- 函数：`fn name(a, b = 10) { return a + b; }`；函数可递归、可作值传递。
- 字符串只用双引号；插值：`"值=#{x}"`。
- 数组：`[1, 2, 3]`，用 `push(a, x)`、`pop(a)`、`a[i]`、`a[a:b]`。

## 4. 矩阵语法速查

- 字面量：`|1, 2; 3, 4|`（行用 `;`，列用 `,`）。
- 运算：
  - `A * B` 矩阵乘法；`A .* B` 逐元素乘；`A ./ B` 逐元素除；`A .** B` 逐元素幂。
  - `A + B`、`A - B` 逐元素并支持广播；`A % B` 逐元素取余。
  - `A'` 转置；`-A` 取反。
- 索引（0 起，闭区间）：`A[i, j]` 元素；`A[i]` 第 i 行；`A[:, j]` 第 j 列；`A[a:b, c:d]` 子矩阵。
- 归约：`rows(A)`、`cols(A)`、`sum(A)`、`mean(A)`、`min(A)`、`max(A)`。
- 布尔矩阵：`A > t` 返回同形状布尔矩阵；`all(A)`、`any(A)` 归约为标量布尔值。
- 构造：`zeros(r, c)`、`ones(r, c)`、`eye(n)`、`rand(r, c)`、`linspace(a, b, n)`。

## 5. 图像操作惯用写法

```mx
let img = imread("in.png");

// 提亮
let brighter = img + 30;

// 反相
let inverted = 255 - img;

// 阈值二值化
let binary = (img >= 128) .* 255;

// 转置（绕主对角线翻转）
let rotated = img';

// 水平翻转：逐列反向
fn flip_h(img) {
    let out = zeros(rows(img), cols(img));
    for (let c in 0:cols(img) - 1) {
        out[:, c] = img[:, cols(img) - 1 - c];
    }
    return out;
}

// 归一化到 0..255
fn normalize(img) {
    return (img - min(img)) / (max(img) - min(img)) * 255;
}

// 简单梯度边缘检测
fn edges(img) {
    let h = rows(img);
    let w = cols(img);
    let gx = img[:, 0:w-2] - img[:, 1:w-1];
    gx = gx[0:h-2, :];
    let gy = img[0:h-2, :] - img[1:h-1, :];
    gy = gy[:, 0:w-2];
    return normalize(sqrt(gx .** 2 + gy .** 2));
}

imwrite(brighter, "out.png");
```

## 6. 易错点

- 没有 `+=`、`++`；自增写 `i = i + 1`。
- 矩阵不能直接作 `if` 条件，需 `all(...)` / `any(...)`。
- 下标从 0 开始，不支持负下标；区间 `a:b` 两端都包含。
- `*` 是矩阵乘法，逐元素乘用 `.*`。
- 循环变量 `for (let i in 0:n-1)` 中的 `n-1` 要显式写出；没有 `0:n` 半开区间。
- 数值输入先 `is_int` / `is_float` 探测再转换，转换失败会终止程序。
- 图像矩阵是 float，`imwrite` 会自动裁剪到 0..255。

## 7. 图像小工具需求（供 Agent 开发）

开发一个 200 行以上、功能完整的灰度图像处理命令行工具，至少包含：

- 读取灰度图像并显示尺寸与统计信息（行列数、最小值、最大值、均值）。
- 图像操作：提亮、对比度、反相、阈值二值化、转置、水平/垂直翻转、裁剪、梯度边缘检测、归一化。
- 灰度直方图（分箱统计并输出 ASCII 条形图）。
- 保存结果图像。
- 菜单式交互，支持脚本化标准输入验证。

要求：源码规模不少于 200 行；操作逻辑用函数封装；保存真实开发记录。