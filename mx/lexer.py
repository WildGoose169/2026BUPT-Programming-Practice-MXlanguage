"""MX 语言词法分析器。

负责把 .mx 源文件转换成 Token 列表。矩阵字面量 |...| 内部的空白与换行会作为
行/列分隔符保留为 SEP token，其余位置空白与换行被忽略。
"""

KEYWORDS = {
    "let", "const", "fn", "return", "if", "elseif", "else",
    "while", "for", "in", "break", "continue",
    "struct", "true", "false", "null", "and", "or", "not",
}

MULTI_OPS = [".**", ".*", "./", "==", "!=", "<=", ">=", "+=", "-=", "*=", "/="]


class Token:
    def __init__(self, kind, value, line, col):
        self.kind = kind
        self.value = value
        self.line = line
        self.col = col

    def __repr__(self):
        return f"Token({self.kind!r}, {self.value!r}, line={self.line}, col={self.col})"


class LexError(Exception):
    def __init__(self, message, line, col):
        super().__init__(f"语法错误（第 {line} 行，第 {col} 列）：{message}")
        self.message = message
        self.line = line
        self.col = col


class Lexer:
    def __init__(self, source):
        self.source = source
        self.pos = 0
        self.line = 1
        self.col = 1
        self.tokens = []
        self._in_matrix = False

    def error(self, message, line=None, col=None):
        raise LexError(message, line if line is not None else self.line,
                       col if col is not None else self.col)

    def peek(self, offset=0):
        idx = self.pos + offset
        if idx >= len(self.source):
            return None
        return self.source[idx]

    def advance(self):
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def emit(self, kind, value, line, col):
        self.tokens.append(Token(kind, value, line, col))

    def tokenize(self):
        while True:
            ch = self.peek()
            if ch is None:
                self.emit("EOF", None, self.line, self.col)
                return self.tokens

            if self._in_matrix:
                if ch in " \t":
                    line, col = self.line, self.col
                    while self.peek() in " \t":
                        self.advance()
                    self.emit("SEP", "space", line, col)
                    continue
                if ch == "\n":
                    line, col = self.line, self.col
                    self.advance()
                    self.emit("SEP", "newline", line, col)
                    continue
            else:
                if ch in " \t\r\n":
                    self.advance()
                    continue

            if ch == "/" and self.peek(1) == "/":
                while self.peek() is not None and self.peek() != "\n":
                    self.advance()
                continue

            if ch == "/" and self.peek(1) == "*":
                line, col = self.line, self.col
                self.advance()
                self.advance()
                while not (self.peek() == "*" and self.peek(1) == "/"):
                    if self.peek() is None:
                        self.error("未终止的块注释", line, col)
                    self.advance()
                self.advance()
                self.advance()
                continue

            if ch == '"' or (ch in ("r", "R") and self.peek(1) == '"'):
                self.scan_string()
                continue

            if ch == "|":
                line, col = self.line, self.col
                self.advance()
                self._in_matrix = not self._in_matrix
                self.emit("PIPE", "|", line, col)
                continue

            if self._in_matrix and ch in ";,":
                line, col = self.line, self.col
                self.advance()
                self.emit("SEP", "semicolon" if ch == ";" else "comma", line, col)
                continue

            self.tokens.append(self.scan_other())

    def scan_other(self):
        line, col = self.line, self.col
        ch = self.peek()

        if ch.isdigit():
            return self.scan_number(line, col)

        if ch.isalpha() or ch == "_":
            return self.scan_ident(line, col)

        three = (self.peek() or "") + (self.peek(1) or "") + (self.peek(2) or "")
        two = (self.peek() or "") + (self.peek(1) or "")
        if three == ".**":
            for _ in range(3):
                self.advance()
            return Token(".**", ".**", line, col)
        for op in MULTI_OPS:
            if two == op:
                self.advance()
                self.advance()
                return Token(op, op, line, col)

        if ch in "+-*/%^=<>()[]{};,:'":
            self.advance()
            return Token(ch, ch, line, col)
        if ch == ".":
            self.advance()
            return Token(".", ".", line, col)
        self.error(f"无法识别的字符 {ch!r}", line, col)

    def scan_ident(self, line, col):
        s = ""
        while self.peek() is not None and (self.peek().isalnum() or self.peek() == "_"):
            s += self.advance()
        if s in KEYWORDS:
            return Token("KEYWORD", s, line, col)
        return Token("IDENT", s, line, col)

    def scan_number(self, line, col):
        s = ""
        if self.peek() == "0" and self.peek(1) in ("x", "X", "b", "B", "o", "O"):
            prefix = self.peek(1).lower()
            self.advance()
            self.advance()
            base = {"x": 16, "b": 2, "o": 8}[prefix]
            while self.peek() is not None and (
                self.peek().isdigit() or self.peek() in "abcdefABCDEF" or self.peek() == "_"
            ):
                s += self.advance()
            if not s:
                self.error("无效的数字字面量", line, col)
            return Token("INT", int(s.replace("_", ""), base), line, col)

        while self.peek() is not None and (self.peek().isdigit() or self.peek() == "_"):
            s += self.advance()

        is_float = False
        if self.peek() == "." and self.peek(1) is not None and self.peek(1).isdigit():
            is_float = True
            s += self.advance()
            while self.peek() is not None and (self.peek().isdigit() or self.peek() == "_"):
                s += self.advance()

        if self.peek() in ("e", "E"):
            nxt = self.peek(1)
            if nxt is not None and (
                nxt.isdigit() or (nxt in "+-" and self.peek(2) is not None and self.peek(2).isdigit())
            ):
                is_float = True
                s += self.advance()
                if self.peek() in "+-":
                    s += self.advance()
                while self.peek() is not None and self.peek().isdigit():
                    s += self.advance()

        text = s.replace("_", "")
        if is_float:
            return Token("FLOAT", float(text), line, col)
        return Token("INT", int(text), line, col)

    def scan_escape(self):
        ch = self.peek()
        if ch is None:
            self.error("无效的转义")
        self.advance()
        simple = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", "\\": "\\", '"': '"', "'": "'", "/": "/"}
        if ch in simple:
            return simple[ch]
        if ch == "x":
            h = ""
            for _ in range(2):
                if self.peek() is not None and self.peek() in "0123456789abcdefABCDEF":
                    h += self.advance()
                else:
                    self.error("无效的 \\x 转义")
            return chr(int(h, 16))
        if ch == "u":
            if self.peek() != "{":
                self.error("无效的 \\u 转义")
            self.advance()
            h = ""
            while self.peek() is not None and self.peek() != "}":
                h += self.advance()
            if self.peek() != "}":
                self.error("无效的 \\u 转义")
            self.advance()
            return chr(int(h, 16))
        self.error(f"未知的转义 \\{ch}")

    def scan_string(self):
        line, col = self.line, self.col
        raw = False
        if self.peek() in ("r", "R"):
            raw = True
            self.advance()
        self.advance()  # 跳过开头的引号

        buf = []
        while True:
            ch = self.peek()
            if ch is None:
                self.error("未终止的字符串", line, col)
            if ch == '"':
                self.advance()
                self.emit("STRING", "".join(buf), line, col)
                return
            if raw:
                buf.append(self.advance())
                continue
            if ch == "\\":
                self.advance()
                buf.append(self.scan_escape())
                continue
            if ch == "#" and self.peek(1) == "{":
                self.advance()
                self.advance()
                self.emit("STRING", "".join(buf), line, col)
                buf = []
                self.emit("INTERP_START", "#{", line, col)
                depth = 1
                while depth > 0:
                    self.skip_inner_ws_comments(line, col)
                    c = self.peek()
                    if c is None:
                        self.error("未终止的字符串插值", line, col)
                    if c == "}":
                        self.advance()
                        depth -= 1
                        self.emit("INTERP_END", "}", self.line, self.col)
                    elif c == "{":
                        self.advance()
                        depth += 1
                        self.emit("{", "{", self.line, self.col)
                    elif c == '"' or (c in ("r", "R") and self.peek(1) == '"'):
                        self.scan_string()
                    else:
                        self.tokens.append(self.scan_other())
                continue
            buf.append(self.advance())

    def skip_inner_ws_comments(self, line, col):
        while True:
            ch = self.peek()
            if ch in " \t\r\n":
                self.advance()
                continue
            if ch == "/" and self.peek(1) == "/":
                while self.peek() is not None and self.peek() != "\n":
                    self.advance()
                continue
            if ch == "/" and self.peek(1) == "*":
                self.advance()
                self.advance()
                while not (self.peek() == "*" and self.peek(1) == "/"):
                    if self.peek() is None:
                        self.error("未终止的块注释", line, col)
                    self.advance()
                self.advance()
                self.advance()
                continue
            return