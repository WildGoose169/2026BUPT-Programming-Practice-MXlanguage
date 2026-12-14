"""MX 语言通用错误类型。"""


class RuntimeErr(Exception):
    def __init__(self, message, line=None, col=None):
        if line is not None and col is not None:
            message = f"运行错误（第 {line} 行，第 {col} 列）：{message}"
        elif line is not None:
            message = f"运行错误（第 {line} 行）：{message}"
        else:
            message = f"运行错误：{message}"
        super().__init__(message)
        self.message = message
        self.line = line
        self.col = col