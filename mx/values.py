"""MX 语言运行时值：矩阵、结构体、函数与格式化工具。"""

import numpy as np


class Matrix:
    """二维数值矩阵，内部由 NumPy 数组承载。"""

    def __init__(self, data, dtype=None):
        arr = np.asarray(data)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        if arr.ndim != 2:
            raise ValueError("矩阵必须是二维")
        if dtype is not None:
            arr = arr.astype(dtype)
        self.data = arr

    @property
    def rows(self):
        return self.data.shape[0]

    @property
    def cols(self):
        return self.data.shape[1]

    def __repr__(self):
        return matrix_str(self)


def matrix_str(m):
    arr = m.data
    lines = []
    for row in arr.tolist():
        if arr.dtype.kind == "b":
            cells = ["true" if v else "false" for v in row]
        else:
            cells = [repr(float(v)) if isinstance(v, float) else str(v) for v in row]
        lines.append(", ".join(cells))
    return "|" + "; ".join(lines) + "|"


class StructType:
    def __init__(self, name, fields):
        self.name = name
        self.fields = list(fields)

    def __repr__(self):
        return f"<struct {self.name}>"


class StructInstance:
    def __init__(self, stype, values):
        self.stype = stype
        self.values = dict(zip(stype.fields, values))

    def get(self, name):
        if name not in self.values:
            raise KeyError(name)
        return self.values[name]

    def set(self, name, value):
        if name not in self.values:
            raise KeyError(name)
        self.values[name] = value

    def __str__(self):
        return f"{self.stype.name}({', '.join(str_value(v) for v in self.values.values())})"


class Function:
    def __init__(self, name, params, body, closure):
        self.name = name
        self.params = params
        self.body = body
        self.closure = closure

    def __repr__(self):
        return f"<fn {self.name}>"


class BuiltinFunction:
    def __init__(self, name, func):
        self.name = name
        self.func = func

    def __repr__(self):
        return f"<builtin {self.name}>"


def str_value(v):
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, Matrix):
        return matrix_str(v)
    if isinstance(v, float):
        return repr(v)
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(str_value(x) for x in v) + "]"
    if isinstance(v, StructInstance):
        return str(v)
    return str(v)


def type_name(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "int"
    if isinstance(v, float):
        return "float"
    if isinstance(v, str):
        return "string"
    if isinstance(v, (list, tuple)):
        return "array"
    if isinstance(v, Matrix):
        return "matrix"
    if isinstance(v, StructInstance):
        return "struct"
    if isinstance(v, (Function, BuiltinFunction)):
        return "fn"
    return "unknown"