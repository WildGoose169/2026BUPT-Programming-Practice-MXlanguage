"""MX 语言树遍历解释器。"""

import sys

import numpy as np

from .builtins import register
from .errors import RuntimeErr
from .values import (
    BuiltinFunction,
    Function,
    Matrix,
    StructInstance,
    StructType,
)


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class Environment:
    def __init__(self, parent=None):
        self.parent = parent
        self.vars = {}
        self.const = set()

    def define(self, name, value, const=False):
        if name in self.vars:
            raise RuntimeErr(f"重复声明 {name}")
        self.vars[name] = value
        if const:
            self.const.add(name)

    def get(self, name):
        if name in self.vars:
            return self.vars[name]
        if self.parent is not None:
            return self.parent.get(name)
        raise RuntimeErr(f"未定义的变量 {name}")

    def assign(self, name, value):
        if name in self.vars:
            if name in self.const:
                raise RuntimeErr(f"不能给常量 {name} 赋值")
            self.vars[name] = value
            return
        if self.parent is not None:
            self.parent.assign(name, value)
            return
        raise RuntimeErr(f"未定义的变量 {name}")


class Interpreter:
    def __init__(self, stdin=None, stdout=None):
        self.stdin = stdin if stdin is not None else sys.stdin
        self.stdout = stdout if stdout is not None else sys.stdout
        self.global_env = Environment()
        self.builtin_env = Environment()
        self.global_env.parent = self.builtin_env
        register(self.builtin_env)

    def write(self, text):
        self.stdout.write(text)

    def flush(self):
        try:
            self.stdout.flush()
        except Exception:
            pass

    def read_line(self):
        line = self.stdin.readline()
        if line == "":
            return None
        return line

    def run(self, program):
        try:
            self.execute_block(program[1], self.global_env)
        except ReturnSignal:
            pass

    def execute_block(self, stmts, env):
        child = Environment(env)
        for stmt in stmts:
            if stmt[0] == "func":
                child.define(stmt[1], Function(stmt[1], stmt[2], stmt[3], child))
            elif stmt[0] == "struct":
                child.define(stmt[1], StructType(stmt[1], stmt[2]), const=True)
        for stmt in stmts:
            if stmt[0] in ("func", "struct"):
                continue
            self.exec_stmt(stmt, child)
        return child

    def exec_stmt(self, stmt, env):
        kind = stmt[0]
        if kind == "block":
            self.execute_block(stmt[1], env)
        elif kind == "empty":
            pass
        elif kind == "let":
            value = self.eval(stmt[2], env) if stmt[2] is not None else None
            env.define(stmt[1], value, stmt[3])
        elif kind == "assign":
            self.exec_assign(stmt, env)
        elif kind == "if":
            if self.is_truthy(self.eval(stmt[1], env)):
                self.exec_stmt(stmt[2], env)
            else:
                matched = False
                for cond, block in stmt[3]:
                    if self.is_truthy(self.eval(cond, env)):
                        self.exec_stmt(block, env)
                        matched = True
                        break
                if not matched and stmt[4] is not None:
                    self.exec_stmt(stmt[4], env)
        elif kind == "while":
            while self.is_truthy(self.eval(stmt[1], env)):
                try:
                    self.exec_stmt(stmt[2], env)
                except BreakSignal:
                    break
                except ContinueSignal:
                    continue
        elif kind == "for":
            self.exec_for(stmt, env)
        elif kind == "break":
            raise BreakSignal()
        elif kind == "continue":
            raise ContinueSignal()
        elif kind == "return":
            value = self.eval(stmt[1], env) if stmt[1] is not None else None
            raise ReturnSignal(value)
        elif kind == "exprstmt":
            self.eval(stmt[1], env)

    def exec_for(self, stmt, env):
        name = stmt[1]
        has_let = stmt[2]
        source = stmt[3]
        body = stmt[4]

        def iterate(iterable):
            for value in iterable:
                if has_let:
                    loop_env = Environment(env)
                    loop_env.define(name, value)
                    try:
                        self.exec_stmt(body, loop_env)
                    except ContinueSignal:
                        continue
                else:
                    env.assign(name, value)
                    try:
                        self.exec_stmt(body, env)
                    except ContinueSignal:
                        continue
                # BreakSignal propagates out of this loop.

        if source[0] == "range":
            lo = self.eval(source[1], env)
            hi = self.eval(source[2], env)
            if not isinstance(lo, int) or isinstance(lo, bool) or not isinstance(hi, int) or isinstance(hi, bool):
                raise RuntimeErr("区间端点必须是整数")
            values = range(lo, hi + 1)
        else:
            value = self.eval(source[1], env)
            if isinstance(value, Matrix):
                values = (Matrix(value.data[i:i + 1, :]) for i in range(value.rows))
            elif isinstance(value, (list, tuple)):
                values = value
            elif isinstance(value, str):
                raise RuntimeErr("字符串不能用于 for-in")
            else:
                raise RuntimeErr("for-in 需要数组或矩阵")

        try:
            iterate(values)
        except BreakSignal:
            pass

    def exec_assign(self, stmt, env):
        target, op, rhs = stmt[1], stmt[2], stmt[3]
        value = self.eval(rhs, env)
        if op != "=":
            cur = self.eval(target, env)
            value = self.apply_binary(op[0], cur, value)
        self.set_target(target, value, env)

    def set_target(self, target, value, env):
        kind = target[0]
        if kind == "ident":
            env.assign(target[1], value)
        elif kind == "member":
            obj = self.eval(target[1], env)
            self.set_member(obj, target[2], value)
        elif kind == "index":
            obj = self.eval(target[1], env)
            args = [self.eval(a, env) for a in target[2]]
            self.set_index(obj, args, value)
        else:
            raise RuntimeErr("赋值目标无效")

    def set_member(self, obj, name, value):
        if isinstance(obj, StructInstance):
            try:
                obj.set(name, value)
            except KeyError:
                raise RuntimeErr(f"结构体没有字段 {name}")
        else:
            raise RuntimeErr("成员赋值仅适用于结构体")

    def get_member(self, obj, name):
        if isinstance(obj, StructInstance):
            try:
                return obj.get(name)
            except KeyError:
                raise RuntimeErr(f"结构体没有字段 {name}")
        raise RuntimeErr("成员访问仅适用于结构体")

    def set_index(self, obj, args, value):
        if isinstance(obj, Matrix):
            self.set_matrix_index(obj, args, value)
        elif isinstance(obj, list):
            if len(args) != 1:
                raise RuntimeErr("数组只支持单下标赋值")
            idx = args[0]
            if isinstance(idx, slice):
                obj[self.to_python_slice(idx)] = value
            else:
                i = self.ensure_index(idx)
                if i >= len(obj):
                    raise RuntimeErr("数组下标越界")
                obj[i] = value
        else:
            raise RuntimeErr("该类型不支持下标赋值")

    def set_matrix_index(self, obj, args, value):
        if len(args) not in (1, 2):
            raise RuntimeErr("矩阵索引需要 1 或 2 个下标")

        def selector(x):
            if isinstance(x, slice):
                return self.to_python_slice(x)
            return slice(self.ensure_index(x), self.ensure_index(x) + 1)

        if len(args) == 1:
            sel = selector(args[0])
            obj.data[sel, :] = self.matrix_data(value)
        else:
            sel0 = selector(args[0])
            sel1 = selector(args[1])
            obj.data[sel0, sel1] = self.matrix_data(value)

    def matrix_data(self, value):
        if isinstance(value, Matrix):
            return value.data
        return value

    def eval(self, node, env):
        kind = node[0]
        if kind == "num":
            return node[1]
        if kind == "str":
            return node[1]
        if kind == "bool":
            return node[1]
        if kind == "null":
            return None
        if kind == "ident":
            return env.get(node[1])
        if kind == "array":
            return [self.eval(e, env) for e in node[1]]
        if kind == "matrix":
            return self.eval_matrix(node[1], env)
        if kind == "unary":
            return self.apply_unary(node[1], self.eval(node[2], env))
        if kind == "bin":
            return self.eval_bin(node, env)
        if kind == "call":
            return self.eval_call(node, env)
        if kind == "index":
            obj = self.eval(node[1], env)
            args = [self.eval(a, env) for a in node[2]]
            return self.index_value(obj, args)
        if kind == "member":
            return self.get_member(self.eval(node[1], env), node[2])
        if kind == "transpose":
            return self.apply_transpose(self.eval(node[1], env))
        if kind == "slice":
            lo = self.eval(node[1], env) if node[1] is not None else None
            hi = self.eval(node[2], env) if node[2] is not None else None
            return slice(lo, hi, None)
        if kind == "interp":
            parts = []
            for seg in node[1]:
                if seg[0] == "str":
                    parts.append(seg[1])
                else:
                    parts.append(self.str_value(self.eval(seg[1], env)))
            return "".join(parts)
        raise RuntimeErr(f"未知 AST 节点 {kind}")

    def eval_matrix(self, rows, env):
        data = []
        width = None
        for row in rows:
            values = [self.eval(e, env) for e in row]
            for v in values:
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    raise RuntimeErr("矩阵元素必须是数值")
            if width is None:
                width = len(values)
            elif len(values) != width:
                raise RuntimeErr("矩阵每行列数必须相同")
            data.append(values)
        try:
            return Matrix(data)
        except Exception as exc:
            raise RuntimeErr(f"矩阵字面量无效：{exc}")

    def eval_bin(self, node, env):
        op = node[1]
        if op == "and":
            left = self.eval(node[2], env)
            if isinstance(left, Matrix):
                right = self.eval(node[3], env)
                return self.matrix_logic("and", left, right)
            if not self.is_truthy(left):
                return False
            return self.is_truthy(self.eval(node[3], env))
        if op == "or":
            left = self.eval(node[2], env)
            if isinstance(left, Matrix):
                right = self.eval(node[3], env)
                return self.matrix_logic("or", left, right)
            if self.is_truthy(left):
                return True
            return self.is_truthy(self.eval(node[3], env))
        left = self.eval(node[2], env)
        right = self.eval(node[3], env)
        return self.apply_binary(op, left, right)

    def apply_binary(self, op, left, right):
        if isinstance(left, Matrix) or isinstance(right, Matrix):
            return self.matrix_binary(op, left, right)
        try:
            if op == "+":
                return left + right
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if op == "/":
                return left / right
            if op == "%":
                return left % right
            if op == "==":
                return left == right
            if op == "!=":
                return left != right
            if op == "<":
                return left < right
            if op == "<=":
                return left <= right
            if op == ">":
                return left > right
            if op == ">=":
                return left >= right
            if op == "^":
                return left ** right
            if op == ".**":
                return left ** right
        except ZeroDivisionError:
            raise RuntimeErr("除数为零")
        except TypeError:
            raise RuntimeErr(f"运算符 {op} 不适用于 {self.type_name(left)} 与 {self.type_name(right)}")
        except Exception as exc:
            raise RuntimeErr(str(exc))
        raise RuntimeErr(f"未知运算符 {op}")

    def matrix_binary(self, op, left, right):
        A = left.data if isinstance(left, Matrix) else left
        B = right.data if isinstance(right, Matrix) else right
        lm = isinstance(left, Matrix)
        rm = isinstance(right, Matrix)
        try:
            if op == "+":
                return Matrix(A + B)
            if op == "-":
                return Matrix(A - B)
            if op == "%":
                return Matrix(np.mod(A, B))
            if op == ".*":
                return Matrix(A * B)
            if op == "./":
                return Matrix(A / B)
            if op == ".**":
                return Matrix(np.power(A, B))
            if op == "*":
                if lm and rm:
                    return Matrix(A @ B)
                return Matrix(A * B)
            if op == "/":
                if lm and rm:
                    return Matrix(A @ np.linalg.inv(_float(A)))
                if lm:
                    return Matrix(A / B)
                return Matrix(A * np.linalg.inv(_float(B)))
            if op == "^":
                if lm and not rm:
                    if not isinstance(right, int) or isinstance(right, bool) or right < 0:
                        raise RuntimeErr("矩阵幂需要非负整数指数")
                    return Matrix(np.linalg.matrix_power(_float(A), right))
                return Matrix(np.power(A, B))
            if op in ("==", "!=", "<", "<=", ">", ">="):
                return Matrix(self.compare(op, A, B))
        except RuntimeErr:
            raise
        except np.linalg.LinAlgError:
            raise RuntimeErr("矩阵不可逆或形状不匹配")
        except ValueError as exc:
            raise RuntimeErr(f"矩阵运算形状不兼容：{exc}")
        except Exception as exc:
            raise RuntimeErr(f"矩阵运算错误：{exc}")
        raise RuntimeErr(f"矩阵不支持运算符 {op}")

    def compare(self, op, A, B):
        if op == "==":
            return A == B
        if op == "!=":
            return A != B
        if op == "<":
            return A < B
        if op == "<=":
            return A <= B
        if op == ">":
            return A > B
        if op == ">=":
            return A >= B
        raise RuntimeErr(f"未知比较运算符 {op}")

    def matrix_logic(self, op, left, right):
        A = left.data if isinstance(left, Matrix) else left
        B = right.data if isinstance(right, Matrix) else right
        if op == "and":
            return Matrix(np.logical_and(A, B))
        if op == "or":
            return Matrix(np.logical_or(A, B))
        raise RuntimeErr(f"未知逻辑运算符 {op}")

    def apply_unary(self, op, value):
        if op == "not":
            if isinstance(value, Matrix):
                return Matrix(np.logical_not(value.data))
            return not self.is_truthy(value)
        if isinstance(value, Matrix):
            if op == "-":
                return Matrix(-value.data)
            if op == "+":
                return value
            raise RuntimeErr("矩阵不支持该一元运算")
        try:
            if op == "-":
                return -value
            if op == "+":
                return +value
        except TypeError:
            raise RuntimeErr(f"一元运算 {op} 不适用于该类型")
        raise RuntimeErr(f"未知一元运算 {op}")

    def apply_transpose(self, value):
        if isinstance(value, Matrix):
            return Matrix(value.data.T)
        raise RuntimeErr("转置运算符 ' 仅适用于矩阵")

    def eval_call(self, node, env):
        callee = self.eval(node[1], env)
        args = [self.eval(a, env) for a in node[2]]
        if isinstance(callee, BuiltinFunction):
            return callee.func(args, self)
        if isinstance(callee, Function):
            return self.call_function(callee, args)
        if isinstance(callee, StructType):
            if len(args) != len(callee.fields):
                raise RuntimeErr(f"{callee.name} 需要 {len(callee.fields)} 个实参")
            return StructInstance(callee, args)
        raise RuntimeErr(f"{self.str_value(callee)} 不是可调用对象")

    def call_function(self, func, args):
        if len(args) > len(func.params):
            raise RuntimeErr(f"{func.name} 实参过多")
        env = Environment(func.closure)
        for i, (name, default) in enumerate(func.params):
            if i < len(args):
                env.define(name, args[i])
            else:
                if default is None:
                    raise RuntimeErr(f"{func.name} 缺少实参 {name}")
                env.define(name, self.eval(default, env))
        try:
            self.execute_block(func.body[1], env)
        except ReturnSignal as signal:
            return signal.value
        return None

    def index_value(self, obj, args):
        if isinstance(obj, Matrix):
            return self.index_matrix(obj, args)
        if isinstance(obj, (list, tuple)):
            if len(args) != 1:
                raise RuntimeErr("数组只支持单下标")
            return self.index_list(list(obj), args[0])
        if isinstance(obj, str):
            if len(args) != 1:
                raise RuntimeErr("字符串只支持单下标")
            return self.index_string(obj, args[0])
        raise RuntimeErr("该类型不支持索引")

    def index_list(self, obj, idx):
        if isinstance(idx, slice):
            return obj[self.to_python_slice(idx)]
        i = self.ensure_index(idx)
        if i >= len(obj):
            raise RuntimeErr("数组下标越界")
        return obj[i]

    def index_string(self, obj, idx):
        if isinstance(idx, slice):
            return obj[self.to_python_slice(idx)]
        i = self.ensure_index(idx)
        if i >= len(obj):
            raise RuntimeErr("字符串下标越界")
        return obj[i]

    def index_matrix(self, obj, args):
        if len(args) not in (1, 2):
            raise RuntimeErr("矩阵索引需要 1 或 2 个下标")

        def selector(x):
            if isinstance(x, slice):
                return self.to_python_slice(x)
            return slice(self.ensure_index(x), self.ensure_index(x) + 1)

        if len(args) == 1:
            return Matrix(obj.data[selector(args[0]), :])
        if isinstance(args[0], slice) or isinstance(args[1], slice):
            return Matrix(obj.data[selector(args[0]), selector(args[1])])
        r = self.ensure_index(args[0])
        c = self.ensure_index(args[1])
        if r >= obj.rows or c >= obj.cols:
            raise RuntimeErr("矩阵下标越界")
        return obj.data[r, c].item()

    def ensure_index(self, idx):
        if isinstance(idx, bool) or not isinstance(idx, int):
            raise RuntimeErr("下标必须是整数")
        if idx < 0:
            raise RuntimeErr("不支持负下标")
        return idx

    def to_python_slice(self, s):
        start = None if s.start is None else self.ensure_index(s.start)
        stop = None if s.stop is None else self.ensure_index(s.stop) + 1
        return slice(start, stop, None)

    def is_truthy(self, value):
        if isinstance(value, Matrix):
            raise RuntimeErr("矩阵不能直接作为条件")
        return value is not False and value is not None

    def type_name(self, value):
        from .values import type_name
        return type_name(value)

    def str_value(self, value):
        from .values import str_value
        return str_value(value)


def _float(a):
    return np.asarray(a, dtype=float)