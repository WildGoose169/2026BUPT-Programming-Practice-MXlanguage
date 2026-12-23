"""MX 语言黑盒测试运行器。"""

import io
from pathlib import Path

from .errors import RuntimeErr
from .interpreter import Interpreter
from .lexer import Lexer, LexError
from .parser import Parser, ParseError

def execute_source(source, stdin, stdout, stderr):
    interp = Interpreter(stdin=stdin, stdout=stdout)
    try:
        tokens = Lexer(source).tokenize()
        ast = Parser(tokens).parse()
        interp.run(ast)
    except (LexError, ParseError, RuntimeErr) as exc:
        stderr.write(str(exc))
        return 2
    except Exception as exc:
        stderr.write(f"内部错误：{type(exc).__name__}: {exc}")
        return 3
    return 0


def run_source(source, stdin_text=""):
    out = io.StringIO()
    err = io.StringIO()
    code = execute_source(source, io.StringIO(stdin_text), out, err)
    return out.getvalue(), err.getvalue(), code


def run_tests():
    root = Path(__file__).resolve().parent.parent
    cases_dir = root / "tests" / "cases"
    if not cases_dir.exists():
        print("找不到测试目录：", cases_dir)
        return 1

    cases = sorted(cases_dir.glob("*.mx"))
    passed = 0
    failed = 0
    for mx_file in cases:
        name = mx_file.stem
        source = mx_file.read_text(encoding="utf-8")
        stdin_text = ""
        in_file = mx_file.with_suffix(".in")
        if in_file.exists():
            stdin_text = in_file.read_text(encoding="utf-8")

        expected_out = ""
        exp_file = mx_file.with_suffix(".expected")
        if exp_file.exists():
            expected_out = exp_file.read_text(encoding="utf-8")

        expected_err = None
        err_file = mx_file.with_suffix(".err")
        if err_file.exists():
            expected_err = err_file.read_text(encoding="utf-8")

        expected_exit = 0
        exit_file = mx_file.with_suffix(".exit")
        if exit_file.exists():
            expected_exit = int(exit_file.read_text(encoding="utf-8").strip())

        out, err, code = run_source(source, stdin_text)

        ok = out == expected_out and code == expected_exit
        if expected_err is not None and err != expected_err:
            ok = False

        if ok:
            passed += 1
            print(f"PASS {name}")
        else:
            failed += 1
            print(f"FAIL {name}")
            print(f"  退出码：期望 {expected_exit}，实际 {code}")
            print(f"  期望输出：{expected_out!r}")
            print(f"  实际输出：{out!r}")
            print(f"  期望错误：{expected_err!r}")
            print(f"  实际错误：{err!r}")

    print(f"\n共 {len(cases)} 个用例：通过 {passed}，失败 {failed}")
    return 0 if failed == 0 else 1