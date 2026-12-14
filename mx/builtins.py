"""MX 语言内建函数。"""

import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

from .errors import RuntimeErr
from .values import (
    BuiltinFunction,
    Matrix,
    StructInstance,
    StructType,
    str_value,
    type_name,
)


def _truthy(v):
    if isinstance(v, Matrix):
        raise RuntimeErr("矩阵不能直接作为条件")
    return v is not False and v is not None


def _matrix(v):
    return v.data if isinstance(v, Matrix) else v


def _require_matrix(v, name):
    if not isinstance(v, Matrix):
        raise RuntimeErr(f"{name} 需要一个矩阵")
    return v.data


def _num(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise RuntimeErr("期望数值")
    return v


def _as_int(v):
    if isinstance(v, bool) or not isinstance(v, int):
        raise RuntimeErr("期望整数")
    return v


def _to_float_array(a):
    return np.asarray(a, dtype=float)


def _result(stdout, stderr, code):
    st = StructType("RunResult", ["stdout", "stderr", "exit_code"])
    return StructInstance(st, [stdout, stderr, code])


def _print(args, interp):
    interp.write(" ".join(str_value(a) for a in args) + "\n")
    return None


def _write(args, interp):
    interp.write(" ".join(str_value(a) for a in args))
    return None


def _input(args, interp):
    if args and args[0] is not None:
        interp.write(str_value(args[0]))
        interp.flush()
    line = interp.read_line()
    if line is None:
        return None
    return line.rstrip("\r\n")


def _len(args, interp):
    v = args[0]
    if isinstance(v, (str, list, tuple)):
        return len(v)
    raise RuntimeErr("len 只适用于字符串或数组")


def _to_int(args, interp):
    v = args[0]
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return int(v)
    if isinstance(v, str):
        s = v.strip()
        try:
            return int(s)
        except ValueError:
            raise RuntimeErr(f"无法把 {v!r} 转换为整数")
    raise RuntimeErr("int 不接受该类型")


def _to_float(args, interp):
    v = args[0]
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        s = v.strip()
        try:
            return float(s)
        except ValueError:
            raise RuntimeErr(f"无法把 {v!r} 转换为浮点数")
    raise RuntimeErr("float 不接受该类型")


def _to_str(args, interp):
    return str_value(args[0])


def _to_bool(args, interp):
    return _truthy(args[0])


def _type(args, interp):
    return type_name(args[0])


def _assert(args, interp):
    cond = args[0]
    if not _truthy(cond):
        msg = args[1] if len(args) > 1 and args[1] is not None else "断言失败"
        raise RuntimeErr(str_value(msg))
    return None


def _is_int(args, interp):
    try:
        _to_int(args, interp)
        return True
    except RuntimeErr:
        return False


def _is_float(args, interp):
    try:
        _to_float(args, interp)
        return True
    except RuntimeErr:
        return False


def _unary_math(name, func):
    def run(args, interp):
        v = args[0]
        if isinstance(v, Matrix):
            return Matrix(func(v.data))
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise RuntimeErr(f"{name} 需要数值")
        return func(v)
    return run


def _abs(args, interp):
    v = args[0]
    if isinstance(v, Matrix):
        return Matrix(np.abs(v.data))
    return abs(_num(v))


def _sqrt(args, interp):
    v = args[0]
    if isinstance(v, Matrix):
        return Matrix(np.sqrt(v.data))
    x = _num(v)
    if x < 0:
        raise RuntimeErr("sqrt 不接受负数")
    return math.sqrt(x)


def _floor(args, interp):
    v = args[0]
    if isinstance(v, Matrix):
        return Matrix(np.floor(v.data))
    return math.floor(_num(v))


def _ceil(args, interp):
    v = args[0]
    if isinstance(v, Matrix):
        return Matrix(np.ceil(v.data))
    return math.ceil(_num(v))


def _round(args, interp):
    v = args[0]
    if isinstance(v, Matrix):
        return Matrix(np.round(v.data))
    return round(_num(v))


def _min(args, interp):
    if len(args) == 1 and isinstance(args[0], Matrix):
        return np.min(args[0].data).item()
    return min(args)


def _max(args, interp):
    if len(args) == 1 and isinstance(args[0], Matrix):
        return np.max(args[0].data).item()
    return max(args)


def _push(args, interp):
    a, x = args
    if not isinstance(a, list):
        raise RuntimeErr("push 需要数组")
    a.append(x)
    return len(a)


def _pop(args, interp):
    a = args[0]
    if not isinstance(a, list) or not a:
        raise RuntimeErr("pop 需要非空数组")
    return a.pop()


def _sort(args, interp):
    a = args[0]
    if not isinstance(a, list):
        raise RuntimeErr("sort 需要数组")
    a.sort()
    return None


def _reverse(args, interp):
    a = args[0]
    if not isinstance(a, list):
        raise RuntimeErr("reverse 需要数组")
    a.reverse()
    return None


def _contains(args, interp):
    a, x = args
    if not isinstance(a, list):
        raise RuntimeErr("contains 需要数组")
    return x in a


def _split(args, interp):
    s, sep = args
    if not isinstance(s, str) or not isinstance(sep, str):
        raise RuntimeErr("split 需要字符串")
    return s.split(sep)


def _join(args, interp):
    a, sep = args
    if not isinstance(a, list) or not isinstance(sep, str):
        raise RuntimeErr("join 需要数组和字符串分隔符")
    return sep.join(str_value(x) for x in a)


def _substring(args, interp):
    s, a, b = args
    if not isinstance(s, str):
        raise RuntimeErr("substring 需要字符串")
    a = _as_int(a)
    b = _as_int(b)
    if a < 0 or b < a or b >= len(s):
        raise RuntimeErr("substring 下标越界")
    return s[a:b + 1]


def _zeros(args, interp):
    r, c = args
    return Matrix(np.zeros((_as_int(r), _as_int(c)), dtype=float))


def _ones(args, interp):
    r, c = args
    return Matrix(np.ones((_as_int(r), _as_int(c)), dtype=float))


def _eye(args, interp):
    n = _as_int(args[0])
    return Matrix(np.eye(n, dtype=float))


def _rand(args, interp):
    r, c = args
    return Matrix(np.random.rand(_as_int(r), _as_int(c)))


def _linspace(args, interp):
    a, b, n = args
    return Matrix(np.linspace(_num(a), _num(b), _as_int(n)).reshape(1, -1))


def _transpose(args, interp):
    return Matrix(_require_matrix(args[0], "transpose").T)


def _det(args, interp):
    a = _require_matrix(args[0], "det")
    if a.shape[0] != a.shape[1]:
        raise RuntimeErr("det 需要方阵")
    return round(float(np.linalg.det(_to_float_array(a))), 10)


def _inv(args, interp):
    a = _require_matrix(args[0], "inv")
    if a.shape[0] != a.shape[1]:
        raise RuntimeErr("inv 需要方阵")
    try:
        return Matrix(np.linalg.inv(_to_float_array(a)))
    except np.linalg.LinAlgError:
        raise RuntimeErr("矩阵不可逆")


def _solve(args, interp):
    a = _require_matrix(args[0], "solve")
    b = _require_matrix(args[1], "solve")
    try:
        return Matrix(np.linalg.solve(_to_float_array(a), _to_float_array(b)))
    except np.linalg.LinAlgError:
        raise RuntimeErr("线性方程组无唯一解")


def _rank(args, interp):
    a = _require_matrix(args[0], "rank")
    return int(np.linalg.matrix_rank(_to_float_array(a)))


def _trace(args, interp):
    a = _require_matrix(args[0], "trace")
    return float(np.trace(_to_float_array(a)))


def _norm(args, interp):
    a = _require_matrix(args[0], "norm")
    return float(np.linalg.norm(_to_float_array(a)))


def _sum(args, interp):
    a = _require_matrix(args[0], "sum")
    return float(np.sum(_to_float_array(a)))


def _mean(args, interp):
    a = _require_matrix(args[0], "mean")
    return float(np.mean(_to_float_array(a)))


def _all(args, interp):
    a = _require_matrix(args[0], "all")
    return bool(np.all(a))


def _any(args, interp):
    a = _require_matrix(args[0], "any")
    return bool(np.any(a))


def _isequal(args, interp):
    a = _require_matrix(args[0], "isequal")
    b = _require_matrix(args[1], "isequal")
    return bool(np.array_equal(a, b))


def _reshape(args, interp):
    a = _require_matrix(args[0], "reshape")
    r, c = _as_int(args[1]), _as_int(args[2])
    return Matrix(a.reshape(r, c))


def _flatten(args, interp):
    a = _require_matrix(args[0], "flatten")
    return Matrix(a.reshape(1, -1))


def _diag(args, interp):
    a = _require_matrix(args[0], "diag")
    return Matrix(np.diag(a).reshape(1, -1))


def _rows(args, interp):
    return _require_matrix(args[0], "rows").shape[0]


def _cols(args, interp):
    return _require_matrix(args[0], "cols").shape[1]


def _imread(args, interp):
    from PIL import Image
    path = args[0]
    if not isinstance(path, str):
        raise RuntimeErr("imread 需要文件路径字符串")
    try:
        img = Image.open(path).convert("L")
    except Exception as exc:
        raise RuntimeErr(f"无法读取图像 {path}: {exc}")
    return Matrix(np.asarray(img, dtype=float))


def _imwrite(args, interp):
    from PIL import Image
    a = _require_matrix(args[0], "imwrite")
    path = args[1]
    if not isinstance(path, str):
        raise RuntimeErr("imwrite 需要文件路径字符串")
    arr = np.clip(a, 0, 255).astype(np.uint8)
    Image.fromarray(arr, mode="L").save(path)
    return None


def _run_mx(args, interp):
    if not args or not isinstance(args[0], str):
        raise RuntimeErr("run_mx 需要源码字符串")
    source = args[0]
    stdin = args[1] if len(args) > 1 and args[1] is not None else ""
    if not isinstance(stdin, str):
        raise RuntimeErr("run_mx 的 stdin 必须是字符串")
    root = Path(__file__).resolve().parent.parent
    cmd = [sys.executable, "-m", "mx", "-"]
    env = os.environ.copy()
    try:
        proc = subprocess.run(
            cmd,
            input=source,
            text=True,
            encoding="utf-8",
            capture_output=True,
            cwd=str(root),
            env=env,
            timeout=5,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeErr("run_mx 子进程超时")
    return _result(proc.stdout, proc.stderr, proc.returncode)


def register(global_parent):
    builtins = {
        "print": _print,
        "write": _write,
        "input": _input,
        "len": _len,
        "int": _to_int,
        "float": _to_float,
        "str": _to_str,
        "bool": _to_bool,
        "type": _type,
        "assert": _assert,
        "is_int": _is_int,
        "is_float": _is_float,
        "abs": _abs,
        "sqrt": _sqrt,
        "floor": _floor,
        "ceil": _ceil,
        "round": _round,
        "min": _min,
        "max": _max,
        "push": _push,
        "pop": _pop,
        "sort": _sort,
        "reverse": _reverse,
        "contains": _contains,
        "split": _split,
        "join": _join,
        "substring": _substring,
        "zeros": _zeros,
        "ones": _ones,
        "eye": _eye,
        "rand": _rand,
        "linspace": _linspace,
        "transpose": _transpose,
        "det": _det,
        "inv": _inv,
        "solve": _solve,
        "rank": _rank,
        "trace": _trace,
        "norm": _norm,
        "sum": _sum,
        "mean": _mean,
        "all": _all,
        "any": _any,
        "isequal": _isequal,
        "reshape": _reshape,
        "flatten": _flatten,
        "diag": _diag,
        "rows": _rows,
        "cols": _cols,
        "imread": _imread,
        "imwrite": _imwrite,
        "run_mx": _run_mx,
    }
    for name, func in builtins.items():
        global_parent.define(name, BuiltinFunction(name, func))