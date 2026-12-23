"""MX 与 Python 性能对比脚本（进程内斜率法）。

方法：
1. 先运行两侧拿到校验和，用相对容差核对一致性；不一致直接失败。
2. MX 侧在同一进程内用斜率法：跑 1 次与 4 次，单次计算时间 = (t4 - t1) / 3。
   词法/语法分析开销在两次测量中抵消，只保留执行开销。
3. Python 侧在进程内计时，best of 3。
"""

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mx.test_runner import run_source  # noqa: E402
import bench  # noqa: E402


BENCH_SRC = (ROOT / "benchmarks" / "bench.mx").read_text(encoding="utf-8")

CASES = [
    ("arith", "arith_loop", None),
    ("matmul", "matmul_loop", "matmul_numpy"),
    ("elementwise", "elementwise_loop", "elementwise_numpy"),
]


def run_mx(case, reps):
    out, err, code = run_source(BENCH_SRC, f"{case}\n{reps}\n")
    if code != 0:
        raise RuntimeError(f"MX 侧运行失败：{err}")
    return float(out.strip())


def timed_mx_total(case, reps):
    best = None
    for _ in range(3):
        t0 = time.perf_counter()
        run_mx(case, reps)
        dt = time.perf_counter() - t0
        best = dt if best is None else min(best, dt)
    return best


def timed_python(func):
    best = None
    for _ in range(3):
        t0 = time.perf_counter()
        func()
        dt = time.perf_counter() - t0
        best = dt if best is None else min(best, dt)
    return best


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def main():
    print(
        f"{'Case':<12} {'MX (ms)':>10} {'Py+NumPy (ms)':>14} "
        f"{'MX/(Py+NumPy)':>14} {'Py loop (ms)':>13} {'MX/Py loop':>12}"
    )
    print("-" * 80)

    for case, loop_name, numpy_name in CASES:
        checksum = run_mx(case, 1)
        loop_func = getattr(bench, loop_name)
        py_loop_checksum = loop_func()
        if not close(checksum, py_loop_checksum):
            raise RuntimeError(f"{case} 校验和与 Python 循环不一致：{checksum} vs {py_loop_checksum}")

        t1 = timed_mx_total(case, 1)
        t4 = timed_mx_total(case, 4)
        mx_ms = (t4 - t1) / 3.0 * 1000.0
        mx_ms = max(mx_ms, 0.0001)

        py_loop_ms = timed_python(loop_func) * 1000.0

        numpy_ms = None
        numpy_ratio = None
        if numpy_name is not None:
            numpy_func = getattr(bench, numpy_name)
            numpy_checksum = numpy_func()
            if not close(checksum, numpy_checksum):
                raise RuntimeError(f"{case} 校验和与 NumPy 不一致：{checksum} vs {numpy_checksum}")
            numpy_ms = timed_python(numpy_func) * 1000.0
            numpy_ratio = mx_ms / numpy_ms

        loop_ratio = mx_ms / py_loop_ms
        numpy_s = f"{numpy_ms:.2f}" if numpy_ms is not None else "-"
        numpy_ratio_s = f"{numpy_ratio:.4g}x" if numpy_ratio is not None else "-"
        loop_ratio_s = f"{loop_ratio:.4g}x"
        print(
            f"{case:<12} {mx_ms:>10.2f} {numpy_s:>14} "
            f"{numpy_ratio_s:>14} {py_loop_ms:>13.2f} {loop_ratio_s:>12}"
        )

    print("\n两列比值均为 MX 耗时除以对应的 Python 耗时。小于 1x 表示本次测量中 MX 更快。")
    print("校验和全部通过容差核对。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
