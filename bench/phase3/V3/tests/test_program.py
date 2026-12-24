from pathlib import Path
import unittest

from src.lexer import Lexer
from src.parser import Parser
from src.nodes import (
    Array, Assign, Block, Call, Delete, ExpressionStatement, For, Function,
    If, Index, Let, Object, Property, Return, Slice, String, Unary, While,
)


ROOT = Path(__file__).resolve().parents[1]


def parse(source):
    return Parser(Lexer(source).tokenize()).parse()


class ProgramTests(unittest.TestCase):
    def test_examples(self):
        smoke = (ROOT / "tests/smoke.qya").read_text(encoding="utf-8")
        declaration, output = parse(smoke)
        self.assertIsInstance(declaration, Let)
        self.assertEqual(declaration.value.right.operator.lexeme, "*")
        self.assertEqual(output.expression.callee.name.lexeme, "print")
        spec = (ROOT / "docs/SPEC.md").read_text(encoding="utf-8")
        example = spec.split("## 10. ", 1)[1].split("```qya", 1)[1].split("```", 1)[0]
        self.assertEqual([type(s) for s in parse(example)], [
            Let, Assign, Function, Function, Let, Let, ExpressionStatement, Let, ExpressionStatement
        ])

    def test_precedence(self):
        stmt, = parse("!a || b && x == -(2 + 3) * 4 < 1")
        root = stmt.expression
        self.assertEqual(root.operator.lexeme, "||")
        self.assertIsInstance(root.left, Unary)
        self.assertEqual(root.right.operator.lexeme, "&&")
        equality = root.right.right
        self.assertEqual(equality.operator.lexeme, "==")
        self.assertEqual(equality.right.operator.lexeme, "<")
        product = equality.right.left
        self.assertEqual(product.operator.lexeme, "*")
        self.assertEqual(product.left.operator.lexeme, "-")
        self.assertEqual(product.left.right.operator.lexeme, "+")

    def test_pipe(self):
        stmt, = parse("a || b\n// next\n |> obj.f(2, 3,) |>\n g")
        outer = stmt.expression
        self.assertIsInstance(outer, Call)
        self.assertTrue(outer.piped)
        self.assertEqual(outer.callee.name.lexeme, "g")
        inner, = outer.arguments
        self.assertIsInstance(inner.callee, Property)
        first, second, third = inner.arguments
        self.assertEqual(first.operator.lexeme, "||")
        self.assertEqual([second.token.lexeme, third.token.lexeme], ["2", "3"])

    def test_containers(self):
        stmt, = parse('let o = {a: [1, true, nil,], "b c": foo()()[0].x,}')
        self.assertIsInstance(stmt.value, Object)
        self.assertIsInstance(stmt.value.entries[0][1], Array)
        self.assertIsInstance(stmt.value.entries[1][1].target, Index)
        for source in ["xs[:]", "s[1:]", "s[:2]", "xs[-2:-1]"]:
            self.assertIsInstance(parse(source)[0].expression, Slice)
        for op in ["=", "+=", "-=", "*=", "/=", "%="]:
            stmt, = parse("obj.a[i()] " + op + " 1")
            self.assertEqual(stmt.operator.lexeme, op)
            self.assertIsInstance(stmt.target.index, Call)
        self.assertIsInstance(parse('delete obj["k"]')[0], Delete)
        self.assertIsInstance(parse("delete obj.k")[0].target, Property)

    def test_functions_and_loops(self):
        stmt, = parse("fn f(x) { for i in x { while true { break }; continue }; return x }")
        self.assertEqual(stmt.name.lexeme, "f")
        loop, result = stmt.body.statements
        self.assertIsInstance(loop, For)
        self.assertIsInstance(loop.body.statements[0], While)
        self.assertIsInstance(result, Return)
        call = parse("fn(x) { x + 1 }(3)")[0].expression
        self.assertIsInstance(call.callee, Function)
        parse("while true { fn f() { while true { break } }; break }")

    def test_newlines(self):
        self.assertEqual(parse(";;\n // empty"), [])
        block, branch, value = parse("""
            { let x =
                1 +
                2; x *=
                3 }
            if true {}
            else if false {}
            let y = if ({a: 1}) == x {1}
            else {2}
        """)
        self.assertIsInstance(block, Block)
        self.assertIsInstance(branch.expression.else_branch, If)
        self.assertIsInstance(value.value, If)
        stmt, = parse("f(\n[1,\n2], {a:\n (1\n+ 2)}, fn() {return\n3},\n)")
        ret, other = stmt.expression.arguments[2].body.statements
        self.assertIsNone(ret.value)
        self.assertEqual(ret.token.line, 5)
        self.assertEqual(other.expression.token.line, 6)

    def test_interpolation(self):
        value = parse(r'"\${x} ${a.b} \n"')[0].expression
        self.assertIsInstance(value, String)
        self.assertEqual(value.parts[0], "${x} ")
        self.assertEqual(value.parts[1].name.lexeme, "b")
        self.assertEqual(value.parts[2], " \n")

    def test_error_files(self):
        for name in ["L4_call.qya", "missing_rhs.qya"]:
            source = (ROOT / "tests/syntax_errors" / name).read_text(encoding="utf-8")
            with self.assertRaisesRegex(SyntaxError, "line 2"):
                parse(source)

    def test_invalid_syntax(self):
        cases = [
            "let a", "let x = 1 print(x)", "x y", "1 =", "x = y = 1",
            "let y = (x = 1)", "a[:] = 1", "a[::2]", "a[]", "a[1:2:3]",
            "delete x", "delete x[:]", "delete f()", "f() += 1", "1 + 2 = 3",
            "(a.b) = 1", "(a[0]) = 2", "delete (a.b)",
            "break", "continue", "return 0", "while true { fn f(){ break } }",
            "for x in xs { let f = fn(){ continue } }", "fn f(x,x) {}", "fn(x,) {}",
            "if {a:1} == x {}", "while {a:1} {}", "for i in {x:1} {}",
            "let y = if true { 1 }", "f(if x {})", "if x {} + 2",
            "let y = if a {} else if b {}", "x |> (f)", "x |> fn(x){x}",
            "x |> f(1)(2)", "x |> f[0]", "x |> a.b().c", "x |> 2", "x |>",
            '"${x+1}"', '"${a[0]}"', '"${}"', '"${a..b}"', '"${x"', '"${if}"',
            "(", "f(,)", "f(1 2)", "let o = {x: 1 y: 2}", "[1,,2]", "{a:1}", "}",
        ]
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaisesRegex(SyntaxError, "line 2"):
                    parse("print(1)\n" + source)
