"""MX 语言语法分析器：Token 流 -> 元组 AST。"""


class ParseError(Exception):
    def __init__(self, message, token):
        loc = f"第 {token.line} 行，第 {token.col} 列"
        if token.kind == "EOF":
            loc += "，文件末尾"
        super().__init__(f"语法错误（{loc}）：{message}")
        self.message = message
        self.token = token


ASSIGN_OPS = {"=", "+=", "-=", "*=", "/="}


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos]

    def advance(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def check(self, kind, value=None):
        tok = self.peek()
        if tok.kind != kind:
            return False
        if value is not None and tok.value != value:
            return False
        return True

    def match(self, kind, value=None):
        if self.check(kind, value):
            self.advance()
            return True
        return False

    def match_keyword(self, value):
        return self.match("KEYWORD", value)

    def expect(self, kind, value=None, message=None):
        if not self.check(kind, value):
            tok = self.peek()
            found = tok.value if tok.kind == "KEYWORD" else tok.kind
            raise ParseError(message or f"期望 {value or kind}，实际为 {found!r}", tok)
        return self.advance()

    def expect_ident(self):
        tok = self.peek()
        if tok.kind != "IDENT":
            raise ParseError("期望标识符", tok)
        return self.advance().value

    def parse(self):
        stmts = []
        while not self.check("EOF"):
            stmts.append(self.parse_statement())
        return ("program", stmts)

    def parse_statement(self):
        tok = self.peek()
        if tok.kind == "{":
            return self.parse_block()
        if tok.kind == "KEYWORD":
            kw = tok.value
            if kw == "let" or kw == "const":
                return self.parse_declaration()
            if kw == "fn":
                return self.parse_function()
            if kw == "struct":
                return self.parse_struct()
            if kw == "if":
                return self.parse_if()
            if kw == "while":
                return self.parse_while()
            if kw == "for":
                return self.parse_for()
            if kw == "break":
                self.advance()
                self.expect(";")
                return ("break",)
            if kw == "continue":
                self.advance()
                self.expect(";")
                return ("continue",)
            if kw == "return":
                return self.parse_return()
        if tok.kind == ";":
            self.advance()
            return ("empty",)
        return self.parse_expression_statement()

    def parse_block(self):
        self.expect("{")
        stmts = []
        while not self.check("}"):
            if self.check("EOF"):
                raise ParseError("未终止的块", self.peek())
            stmts.append(self.parse_statement())
        self.expect("}")
        return ("block", stmts)

    def parse_declaration(self):
        kind = self.advance().value
        name = self.expect_ident()
        expr = None
        if self.match("="):
            expr = self.parse_expression()
        self.expect(";")
        return ("let", name, expr, kind == "const")

    def parse_function(self):
        self.advance()
        name = self.expect_ident()
        self.expect("(")
        params = []
        if not self.check(")"):
            while True:
                pname = self.expect_ident()
                default = None
                if self.match("="):
                    default = self.parse_expression()
                params.append((pname, default))
                if not self.match(","):
                    break
        self.expect(")")
        body = self.parse_block()
        return ("func", name, params, body)

    def parse_struct(self):
        self.advance()
        name = self.expect_ident()
        self.expect("{")
        fields = []
        if not self.check("}"):
            while True:
                fields.append(self.expect_ident())
                if not self.match(","):
                    break
        self.expect("}")
        return ("struct", name, fields)

    def parse_if(self):
        self.advance()
        self.expect("(")
        cond = self.parse_expression()
        self.expect(")")
        then = self.parse_block()
        elseifs = []
        else_block = None
        while self.match_keyword("elseif"):
            self.expect("(")
            c = self.parse_expression()
            self.expect(")")
            elseifs.append((c, self.parse_block()))
        if self.match_keyword("else"):
            else_block = self.parse_block()
        return ("if", cond, then, elseifs, else_block)

    def parse_while(self):
        self.advance()
        self.expect("(")
        cond = self.parse_expression()
        self.expect(")")
        return ("while", cond, self.parse_block())

    def parse_for(self):
        self.advance()
        self.expect("(")
        has_let = self.match_keyword("let")
        name = self.expect_ident()
        self.expect_keyword("in")
        first = self.parse_expression()
        if self.match(":"):
            hi = self.parse_expression()
            source = ("range", first, hi)
        else:
            source = ("iter", first)
        self.expect(")")
        return ("for", name, has_let, source, self.parse_block())

    def expect_keyword(self, value):
        if not self.match_keyword(value):
            tok = self.peek()
            raise ParseError(f"期望关键字 {value}", tok)

    def parse_return(self):
        self.advance()
        if self.match(";"):
            return ("return", None)
        expr = self.parse_expression()
        self.expect(";")
        return ("return", expr)

    def parse_expression_statement(self):
        expr = self.parse_expression()
        if self.peek().kind in ASSIGN_OPS:
            op = self.advance().kind
            rhs = self.parse_expression()
            self.expect(";")
            target = self.as_lvalue(expr)
            return ("assign", target, op, rhs)
        self.expect(";")
        return ("exprstmt", expr)

    def as_lvalue(self, expr):
        if expr[0] in ("ident", "index", "member"):
            return expr
        raise ParseError("赋值目标无效", self.peek())

    def parse_expression(self):
        return self.parse_or()

    def parse_or(self):
        left = self.parse_and()
        while self.match_keyword("or"):
            left = ("bin", "or", left, self.parse_and())
        return left

    def parse_and(self):
        left = self.parse_not()
        while self.match_keyword("and"):
            left = ("bin", "and", left, self.parse_not())
        return left

    def parse_not(self):
        if self.match_keyword("not"):
            return ("unary", "not", self.parse_not())
        return self.parse_equality()

    def parse_equality(self):
        left = self.parse_comparison()
        while self.check("==") or self.check("!="):
            op = self.advance().kind
            left = ("bin", op, left, self.parse_comparison())
        return left

    def parse_comparison(self):
        left = self.parse_additive()
        while self.peek().kind in ("<", "<=", ">", ">="):
            op = self.advance().kind
            left = ("bin", op, left, self.parse_additive())
        return left

    def parse_additive(self):
        left = self.parse_multiplicative()
        while self.check("+") or self.check("-"):
            op = self.advance().kind
            left = ("bin", op, left, self.parse_multiplicative())
        return left

    def parse_multiplicative(self):
        left = self.parse_unary()
        while self.peek().kind in ("*", "/", "%", ".*", "./"):
            op = self.advance().kind
            left = ("bin", op, left, self.parse_unary())
        return left

    def parse_unary(self):
        if self.check("-") or self.check("+"):
            op = self.advance().kind
            return ("unary", op, self.parse_unary())
        return self.parse_power()

    def parse_power(self):
        left = self.parse_postfix()
        if self.check("^") or self.check(".**"):
            op = self.advance().kind
            return ("bin", op, left, self.parse_unary())
        return left

    def parse_postfix(self):
        expr = self.parse_primary()
        while True:
            if self.check("("):
                expr = ("call", expr, self.parse_call_args())
            elif self.check("["):
                expr = self.parse_index(expr)
            elif self.check("."):
                self.advance()
                expr = ("member", expr, self.expect_ident())
            elif self.check("'"):
                self.advance()
                expr = ("transpose", expr)
            else:
                break
        return expr

    def parse_call_args(self):
        self.expect("(")
        args = []
        if not self.check(")"):
            while True:
                args.append(self.parse_expression())
                if not self.match(","):
                    break
        self.expect(")")
        return args

    def parse_index(self, obj):
        self.expect("[")
        args = []
        while True:
            args.append(self.parse_index_arg())
            if not self.match(","):
                break
        self.expect("]")
        return ("index", obj, args)

    def parse_index_arg(self):
        if self.check(":"):
            self.advance()
            if self.check(",") or self.check("]"):
                return ("slice", None, None)
            return ("slice", None, self.parse_expression())
        lo = self.parse_expression()
        if self.match(":"):
            if self.check(",") or self.check("]"):
                return ("slice", lo, None)
            return ("slice", lo, self.parse_expression())
        return lo

    def parse_primary(self):
        tok = self.peek()
        if tok.kind == "INT":
            self.advance()
            return ("num", tok.value)
        if tok.kind == "FLOAT":
            self.advance()
            return ("num", tok.value)
        if tok.kind == "STRING":
            return self.parse_string_or_interp()
        if tok.kind == "KEYWORD":
            if tok.value == "true":
                self.advance()
                return ("bool", True)
            if tok.value == "false":
                self.advance()
                return ("bool", False)
            if tok.value == "null":
                self.advance()
                return ("null",)
        if tok.kind == "IDENT":
            self.advance()
            return ("ident", tok.value)
        if tok.kind == "(":
            self.advance()
            expr = self.parse_expression()
            self.expect(")")
            return expr
        if tok.kind == "[":
            return self.parse_array()
        if tok.kind == "PIPE":
            return self.parse_matrix()
        raise ParseError("期望表达式", tok)

    def parse_string_or_interp(self):
        first = self.advance()
        if not self.check("INTERP_START"):
            return ("str", first.value)
        segments = [("str", first.value)]
        while self.check("INTERP_START"):
            self.advance()
            segments.append(("expr", self.parse_expression()))
            self.expect("INTERP_END")
            if self.check("STRING"):
                segments.append(("str", self.advance().value))
            else:
                break
        return ("interp", segments)

    def parse_array(self):
        self.expect("[")
        args = []
        if not self.check("]"):
            while True:
                args.append(self.parse_expression())
                if not self.match(","):
                    break
        self.expect("]")
        return ("array", args)

    def parse_matrix(self):
        self.expect("PIPE")
        rows = []
        row = []
        while True:
            tok = self.peek()
            if tok.kind == "PIPE":
                self.advance()
                if row:
                    rows.append(row)
                break
            if tok.kind == "SEP":
                self.advance()
                if tok.value in ("semicolon", "newline"):
                    if row:
                        rows.append(row)
                        row = []
                continue
            row.append(self.parse_expression())
        if not rows:
            raise ParseError("矩阵字面量不能为空", tok)
        return ("matrix", rows)