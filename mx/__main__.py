"""MX 语言命令行入口。"""

import sys


def _setup_stdio():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def main(argv=None):
    _setup_stdio()
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("--help", "-h"):
        print("用法：python -m mx <文件.mx>")
        print("      python -m mx -           # 从标准输入读取程序")
        print("      python -m mx test       # 运行黑盒测试集")
        return 0

    if argv[0] == "test":
        from .test_runner import run_tests
        return run_tests()

    from .test_runner import run_source
    if argv[0] == "-":
        source = sys.stdin.buffer.read().decode("utf-8")
        stdin_text = ""
    else:
        path = argv[0]
        try:
            source = open(path, "r", encoding="utf-8").read()
        except OSError as exc:
            print(f"无法读取文件 {path}: {exc}", file=sys.stderr)
            return 1
        stdin_text = sys.stdin.buffer.read().decode("utf-8")

    out, err, code = run_source(source, stdin_text)
    sys.stdout.write(out)
    sys.stderr.write(err)
    return code


if __name__ == "__main__":
    sys.exit(main())