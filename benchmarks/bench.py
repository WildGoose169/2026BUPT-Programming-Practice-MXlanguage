"""与 MX 基准等价的 Python 实现。

每个用例提供两种实现：
- *_loop：纯 Python 显式循环（作为“现有语言”的朴素写法）
- *_numpy：NumPy 惯用写法（作为“现有语言”的高性能写法）
返回值为校验和，供 compare.py 与 MX 侧核对。
"""

import numpy as np


def arith_loop(n=100000):
    total = 0
    for i in range(1, n + 1):
        total += i
    return total


def matmul_loop(n=150):
    a = [[1.0] * n for _ in range(n)]
    for i in range(n):
        a[i][i] += 1.0
    b = [[0.0] * n for _ in range(n)]
    for i in range(n):
        b[i][i] = 1.0
    c = [[0.0] * n for _ in range(n)]
    for i in range(n):
        ai = a[i]
        ci = c[i]
        for k in range(n):
            aik = ai[k]
            bk = b[k]
            for j in range(n):
                ci[j] += aik * bk[j]
    return sum(sum(row) for row in c)


def matmul_numpy(n=150):
    a = np.ones((n, n)) + np.eye(n)
    b = np.eye(n)
    return float((a @ b).sum())


def elementwise_loop(n=300):
    total = 0.0
    for i in range(n):
        for j in range(n):
            aij = 1.0 + (1.0 if i == j else 0.0)
            total += aij * 2.0 + 1.0
    return total


def elementwise_numpy(n=300):
    a = np.ones((n, n)) + np.eye(n)
    return float((a * 2.0 + 1.0).sum())