from contextlib import contextmanager

from .token import KEYWORDS, Token, Tokentype
from .nodes import (
    Array, Assign, Binary, Block, Break, Call, Continue, Delete,
    ExpressionStatement, For, Function, If, Index, Let, Literal,
    Number, Object, Property, Return, Slice, String, Unary, Variable, While,
)


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.ignore_newlines = False
        self.in_condition = False
        self.in_function = False
        self.in_loop = False
        self.statement_start = None

    def peek(self):
        if self.ignore_newlines:
            self.skip_newlines()
        return self.tokens[self.pos]

    def is_at_end(self):
        return self.peek().type == Tokentype.EOF

    def advance(self):
        t = self.peek()
        if t.type != Tokentype.EOF:
            self.pos += 1
        return t

    def error(self, message, token=None):
        if token is None:
            token = self.peek()
        raise SyntaxError(f"{message} (line {token.line})")

    def expect(self, token_type):
        if self.peek().type != token_type:
            self.error(f"需要 {token_type.name}，遇到 {self.peek().type.name}")
        return self.advance()

    def skip_newlines(self):
        while self.tokens[self.pos].type == Tokentype.NEWLINE:
            self.pos += 1

    def follows(self, token_type):
        pos = self.pos
        self.skip_newlines()
        if self.peek().type == token_type:
            return True
        self.pos = pos
        return False

    @contextmanager
    def context(self, ignore_newlines, in_condition=False):
        old_newlines = self.ignore_newlines
        old_condition = self.in_condition
        self.ignore_newlines = ignore_newlines
        self.in_condition = in_condition
        try:
            yield
        finally:
            self.ignore_newlines = old_newlines
            self.in_condition = old_condition

    def parse(self):
        return self.statements(Tokentype.EOF)

    def statements(self, end):
        result = []
        separators = (Tokentype.NEWLINE, Tokentype.SEMICOLON)
        while True:
            while self.peek().type in separators:
                self.advance()
            if self.peek().type == end or self.is_at_end():
                return result
            result.append(self.statement())
            if self.peek().type not in separators and self.peek().type != end and not self.is_at_end():
                self.error("语句之间需要换行或分号")

    def block(self):
        token = self.expect(Tokentype.LBRACE)
        with self.context(False):
            body = self.statements(Tokentype.RBRACE)
            self.expect(Tokentype.RBRACE)
        return Block(token, body)

    def statement(self):
        t = self.peek()
        if t.type == Tokentype.LBRACE:
            return self.block()
        elif t.type == Tokentype.LET:
            self.advance()
            name = self.expect(Tokentype.IDENT)
            self.expect(Tokentype.ASSIGN)
            self.skip_newlines()
            return Let(name, self.expression())
        elif t.type == Tokentype.FN and self.tokens[self.pos + 1].type == Tokentype.IDENT:
            return self.function(True)
        elif t.type == Tokentype.RETURN:
            if not self.in_function:
                self.error("return 只能出现在函数内")
            self.advance()
            if self.peek().type in (Tokentype.NEWLINE, Tokentype.SEMICOLON, Tokentype.RBRACE):
                return Return(t, None)
            return Return(t, self.expression())
        elif t.type in (Tokentype.BREAK, Tokentype.CONTINUE):
            if not self.in_loop:
                self.error(f"{t.lexeme} 只能出现在当前函数的循环内")
            self.advance()
            if t.type == Tokentype.BREAK:
                return Break(t)
            return Continue(t)
        elif t.type == Tokentype.WHILE:
            self.advance()
            condition = self.condition()
            return While(t, condition, self.loop_body())
        elif t.type == Tokentype.FOR:
            self.advance()
            name = self.expect(Tokentype.IDENT)
            self.expect(Tokentype.IN)
            iterable = self.condition()
            return For(t, name, iterable, self.loop_body())
        elif t.type == Tokentype.DELETE:
            self.advance()
            target = self.postfix()
            if not isinstance(target, (Property, Index)) or self.tokens[self.pos - 1].type == Tokentype.RPAREN:
                self.error("delete 需要属性或下标", t)
            return Delete(t, target)

        self.statement_start = t
        left = self.expression()
        if self.peek().type in (
            Tokentype.ASSIGN, Tokentype.PLUS_ASSIGN, Tokentype.MINUS_ASSIGN,
            Tokentype.STAR_ASSIGN, Tokentype.SLASH_ASSIGN, Tokentype.PERCENT_ASSIGN,
        ):
            if not isinstance(left, (Variable, Property, Index)):
                self.error("无效的赋值目标")
            if self.tokens[self.pos - 1].type == Tokentype.RPAREN:
                self.error("赋值目标不能整体带括号")
            operator = self.advance()
            self.skip_newlines()
            return Assign(left, operator, self.expression())
        return ExpressionStatement(left)

    def loop_body(self):
        old_loop = self.in_loop
        self.in_loop = True
        try:
            return self.block()
        finally:
            self.in_loop = old_loop

    def function(self, named):
        token = self.expect(Tokentype.FN)
        name = None
        if named:
            name = self.expect(Tokentype.IDENT)
        self.expect(Tokentype.LPAREN)
        params = []
        names = set()
        with self.context(True):
            if self.peek().type != Tokentype.RPAREN:
                while True:
                    param = self.expect(Tokentype.IDENT)
                    if param.lexeme in names:
                        self.error("形参重名", param)
                    names.add(param.lexeme)
                    params.append(param)
                    if self.peek().type != Tokentype.COMMA:
                        break
                    self.advance()
            self.expect(Tokentype.RPAREN)

        old_function = self.in_function
        old_loop = self.in_loop
        self.in_function = True
        self.in_loop = False
        try:
            body = self.block()
        finally:
            self.in_function = old_function
            self.in_loop = old_loop
        return Function(token, name, params, body)

    def condition(self):
        with self.context(self.ignore_newlines, True):
            return self.expression()

    def if_expression(self, require_else):
        token = self.expect(Tokentype.IF)
        condition = self.condition()
        then_branch = self.block()
        else_branch = None
        if self.follows(Tokentype.ELSE):
            self.advance()
            if self.peek().type == Tokentype.IF:
                else_branch = self.if_expression(require_else)
            else:
                else_branch = self.block()
        elif require_else or self.peek().type not in (
            Tokentype.NEWLINE, Tokentype.SEMICOLON, Tokentype.RBRACE, Tokentype.EOF
        ) or self.follows(Tokentype.PIPE):
            self.error("if 表达式需要 else", token)
        return If(token, condition, then_branch, else_branch)

    def expression(self):
        left = self.logical_or()
        while self.follows(Tokentype.PIPE):
            operator = self.advance()
            self.skip_newlines()
            callee = Variable(self.expect(Tokentype.IDENT))
            while self.peek().type == Tokentype.DOT:
                self.advance()
                callee = Property(callee, self.expect(Tokentype.IDENT))
            args = [left]
            if self.peek().type == Tokentype.LPAREN:
                self.advance()
                args.extend(self.items(Tokentype.RPAREN))
            if self.peek().type in (Tokentype.LPAREN, Tokentype.LBRACKET, Tokentype.DOT):
                self.error("管道右侧只允许函数路径和一次调用")
            left = Call(callee, operator, args, piped=True)
        return left

    def logical_or(self):
        left = self.logical_and()
        while self.peek().type == Tokentype.OR:
            operator = self.advance()
            self.skip_newlines()
            right = self.logical_and()
            left = Binary(left, operator, right)
        return left

    def logical_and(self):
        left = self.equality()
        while self.peek().type == Tokentype.AND:
            operator = self.advance()
            self.skip_newlines()
            right = self.equality()
            left = Binary(left, operator, right)
        return left

    def equality(self):
        left = self.comparison()
        while self.peek().type in (Tokentype.EQ, Tokentype.NE):
            operator = self.advance()
            self.skip_newlines()
            right = self.comparison()
            left = Binary(left, operator, right)
        return left

    def comparison(self):
        left = self.addition()
        while self.peek().type in (Tokentype.LT, Tokentype.LE, Tokentype.GT, Tokentype.GE):
            operator = self.advance()
            self.skip_newlines()
            right = self.addition()
            left = Binary(left, operator, right)
        return left

    def addition(self):
        left = self.term()
        while self.peek().type in (Tokentype.PLUS, Tokentype.MINUS):
            operator = self.advance()
            self.skip_newlines()
            right = self.term()
            left = Binary(left, operator, right)
        return left

    def term(self):
        left = self.unary()
        while self.peek().type in (Tokentype.STAR, Tokentype.SLASH, Tokentype.PERCENT):
            operator = self.advance()
            self.skip_newlines()
            right = self.unary()
            left = Binary(left, operator, right)
        return left

    def unary(self):
        if self.peek().type in (Tokentype.MINUS, Tokentype.NOT):
            operator = self.advance()
            if operator.type == Tokentype.NOT:
                self.skip_newlines()
            return Unary(operator, self.unary())
        return self.postfix()

    def postfix(self):
        left = self.primary()
        while True:
            if self.peek().type == Tokentype.LPAREN:
                token = self.advance()
                args = self.items(Tokentype.RPAREN)
                left = Call(left, token, args)
            elif self.peek().type == Tokentype.DOT:
                self.advance()
                left = Property(left, self.expect(Tokentype.IDENT))
            elif self.peek().type == Tokentype.LBRACKET:
                left = self.subscript(left)
            else:
                return left

    def subscript(self, left):
        token = self.advance()
        with self.context(True):
            start = None
            end = None
            if self.peek().type != Tokentype.COLON:
                start = self.expression()
            if self.peek().type == Tokentype.COLON:
                self.advance()
                if self.peek().type != Tokentype.RBRACKET:
                    end = self.expression()
                result = Slice(left, token, start, end)
            else:
                result = Index(left, token, start)
            self.expect(Tokentype.RBRACKET)
        return result

    def items(self, end):
        items = []
        with self.context(True):
            while self.peek().type != end:
                if end == Tokentype.RBRACE:
                    key = self.peek()
                    if key.type not in (Tokentype.IDENT, Tokentype.STRING):
                        self.error("对象键需要标识符或字符串")
                    self.advance()
                    if key.type == Tokentype.STRING:
                        key = self.string(key)
                    self.expect(Tokentype.COLON)
                    items.append((key, self.expression()))
                else:
                    items.append(self.expression())
                if self.peek().type != Tokentype.COMMA:
                    break
                self.advance()
            self.expect(end)
        return items

    def primary(self):
        t = self.peek()
        if t.type in (Tokentype.INT, Tokentype.FLOAT):
            return Number(self.advance())
        elif t.type in (Tokentype.TRUE, Tokentype.FALSE, Tokentype.NIL):
            return Literal(self.advance())
        elif t.type == Tokentype.STRING:
            return self.string(self.advance())
        elif t.type == Tokentype.IDENT:
            return Variable(self.advance())
        elif t.type == Tokentype.LPAREN:
            self.advance()
            with self.context(True):
                value = self.expression()
                self.expect(Tokentype.RPAREN)
            return value
        elif t.type == Tokentype.LBRACKET:
            self.advance()
            return Array(t, self.items(Tokentype.RBRACKET))
        elif t.type == Tokentype.LBRACE:
            if self.in_condition:
                self.error("条件中的对象字面量需要括号")
            self.advance()
            return Object(t, self.items(Tokentype.RBRACE))
        elif t.type == Tokentype.FN:
            return self.function(False)
        elif t.type == Tokentype.IF:
            return self.if_expression(t is not self.statement_start)
        self.error("需要表达式")

    def string(self, token):
        text = token.lexeme[1:-1]
        escapes = {"n": "\n", "r": "\r", "t": "\t", "0": "\0",
                   '"': '"', "\\": "\\", "$": "$"}
        parts = []
        plain = []
        pos = 0
        while pos < len(text):
            if text[pos] == "\\":
                plain.append(escapes[text[pos + 1]])
                pos += 2
            elif text.startswith("${", pos):
                if plain:
                    parts.append("".join(plain))
                    plain = []
                end = text.find("}", pos + 2)
                if end == -1:
                    self.error("插值缺少右花括号", token)
                names = text[pos + 2:end].split(".")
                path = None
                for name in names:
                    if not name.isascii() or not name.isidentifier() or name in KEYWORDS:
                        self.error("插值仅允许变量或属性路径", token)
                    ident = Token(Tokentype.IDENT, name, token.line)
                    if path is None:
                        path = Variable(ident)
                    else:
                        path = Property(path, ident)
                parts.append(path)
                pos = end + 1
            else:
                plain.append(text[pos])
                pos += 1
        if plain:
            parts.append("".join(plain))
        return String(token, parts)


if __name__ == "__main__":
    from .lexer import Lexer

    tokens = Lexer("2 + 3 * 4").tokenize()
    parser = Parser(tokens)
    print(parser.expression())
