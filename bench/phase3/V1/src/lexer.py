from .token import KEYWORDS, Token, Tokentype


class Lexer:
    def __init__(self, inputtext):
        self.source = inputtext
        self.pos = 0
        self.line = 1
        self.tokens = []

    def is_at_end(self):
        return self.pos >= len(self.source)

    def peek(self):
        if self.is_at_end():
            return ""

        return self.source[self.pos]

    def advance(self):
        if self.is_at_end():
            return ""

        c = self.source[self.pos]
        self.pos += 1

        if c == "\n":
            self.line += 1

        return c

    def add_token(self, token_type, lexeme):
        t = token_type
        text = lexeme
        self.tokens.append(Token(t, text, self.line))

    def tokenize(self):
        while not self.is_at_end():
            c = self.advance()
            if c == "+":
                if self.peek() == "=":
                    self.advance()
                    self.add_token(Tokentype.PLUS_ASSIGN, "+=")
                else:
                    self.add_token(Tokentype.PLUS, c)
            elif c == "-":
                if self.peek() == "=":
                    self.advance()
                    self.add_token(Tokentype.MINUS_ASSIGN, "-=")
                else:
                    self.add_token(Tokentype.MINUS, c)
            elif c == "*":
                if self.peek() == "=":
                    self.advance()
                    self.add_token(Tokentype.STAR_ASSIGN, "*=")
                else:
                    self.add_token(Tokentype.STAR, c)
            elif c == "/":
                if self.peek() == "/":
                    while not self.is_at_end() and self.peek() != "\n":
                        self.advance()
                elif self.peek() == "=":
                    self.advance()
                    self.add_token(Tokentype.SLASH_ASSIGN, "/=")
                else:
                    self.add_token(Tokentype.SLASH, c)
            elif c == "%":
                if self.peek() == "=":
                    self.advance()
                    self.add_token(Tokentype.PERCENT_ASSIGN, "%=")
                else:
                    self.add_token(Tokentype.PERCENT, c)
            elif c == "=":
                if self.peek() == "=":
                    self.advance()
                    self.add_token(Tokentype.EQ, "==")
                else:
                    self.add_token(Tokentype.ASSIGN, c)
            elif c == "!":
                if self.peek() == "=":
                    self.advance()
                    self.add_token(Tokentype.NE, "!=")
                else:
                    self.add_token(Tokentype.NOT, c)
            elif c == "<":
                if self.peek() == "=":
                    self.advance()
                    self.add_token(Tokentype.LE, "<=")
                else:
                    self.add_token(Tokentype.LT, c)
            elif c == ">":
                if self.peek() == "=":
                    self.advance()
                    self.add_token(Tokentype.GE, ">=")
                else:
                    self.add_token(Tokentype.GT, c)
            elif c == "(":
                self.add_token(Tokentype.LPAREN, c)
            elif c == ")":
                self.add_token(Tokentype.RPAREN, c)
            elif c == "[":
                self.add_token(Tokentype.LBRACKET, c)
            elif c == "]":
                self.add_token(Tokentype.RBRACKET, c)
            elif c == "{":
                self.add_token(Tokentype.LBRACE, c)
            elif c == "}":
                self.add_token(Tokentype.RBRACE, c)
            elif c == ",":
                self.add_token(Tokentype.COMMA, c)
            elif c == ".":
                if "0" <= self.peek() <= "9":
                    raise SyntaxError(f"小数点前缺少数字 (line {self.line})")
                self.add_token(Tokentype.DOT, c)
            elif c == ":":
                self.add_token(Tokentype.COLON, c)
            elif c == ";":
                self.add_token(Tokentype.SEMICOLON, c)
            elif c == "&" and self.peek() == "&":
                self.advance()
                self.add_token(Tokentype.AND, "&&")
            elif c == "|" and self.peek() == "|":
                self.advance()
                self.add_token(Tokentype.OR, "||")
            elif c == "|" and self.peek() == ">":
                self.advance()
                self.add_token(Tokentype.PIPE, "|>")
            elif c == "\n":
                self.tokens.append(Token(Tokentype.NEWLINE, c, self.line - 1))
            elif c == '"':
                self.read_string()
            elif c == "_" or (c.isascii() and c.isalpha()):
                self.read_identifier()
            elif "0" <= c <= "9":
                self.read_number()
            elif c not in " \t\r":
                raise SyntaxError(f"unexpected character {c!r} (line {self.line})")

        self.add_token(Tokentype.EOF, "")
        return self.tokens

    def read_identifier(self):
        start = self.pos - 1
        while self.peek() == "_" or (self.peek().isascii() and self.peek().isalnum()):
            self.advance()

        text = self.source[start:self.pos]
        t = KEYWORDS.get(text, Tokentype.IDENT)
        self.add_token(t, text)

    def read_string(self):
        start = self.pos - 1
        escapes = ["n", "t", "r", '"', "\\", "$", "0"]
        while not self.is_at_end():
            if self.peek() in ("\n", "\r"):
                raise SyntaxError(f"字符串不能直接换行 (line {self.line})")
            c = self.advance()
            if c == '"':
                text = self.source[start:self.pos]
                self.add_token(Tokentype.STRING, text)
                return
            elif c == "\\":
                if self.peek() not in escapes:
                    raise SyntaxError(f"非法转义字符 (line {self.line})")
                self.advance()

        raise SyntaxError(f"字符串未闭合 (line {self.line})")

    def read_number(self):
        start = self.pos - 1
        t = Tokentype.INT

        while "0" <= self.peek() <= "9":
            self.advance()

        if self.peek() == ".":
            self.advance()
            if not ("0" <= self.peek() <= "9"):
                raise SyntaxError(f"小数点后缺少数字 (line {self.line})")

            while "0" <= self.peek() <= "9":
                self.advance()

            t = Tokentype.FLOAT

        if self.peek() in ("e", "E"):
            self.advance()
            if self.peek() in ("+", "-"):
                self.advance()
            if not ("0" <= self.peek() <= "9"):
                raise SyntaxError(f"指数部分缺少数字 (line {self.line})")
            while "0" <= self.peek() <= "9":
                self.advance()
            t = Tokentype.FLOAT

        if self.peek() == "_" or self.peek().isalpha():
            raise SyntaxError(f"非法数字 (line {self.line})")

        text = self.source[start:self.pos]
        self.add_token(t, text)


if __name__ == "__main__":
    for token in Lexer("+-*/=()").tokenize():
        print(token)
