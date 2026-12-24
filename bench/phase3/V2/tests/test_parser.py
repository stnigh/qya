import unittest

from src.lexer import Lexer
from src.nodes import Binary, Number
from src.parser import Parser
from src.token import Tokentype


def shape(node):
    if isinstance(node, Number):
        return node.token.lexeme
    if isinstance(node, Binary):
        return f"({shape(node.left)} {node.operator.lexeme} {shape(node.right)})"
    raise AssertionError(node)


class ParserTests(unittest.TestCase):
    def test_expressions(self):
        cases = {
            "2 + 3": "(2 + 3)",
            "2 + 3 * 4": "(2 + (3 * 4))",
            "2 * 3 + 4": "((2 * 3) + 4)",
            "2 * 3 + 4 * 5": "((2 * 3) + (4 * 5))",
            "10 - 3 - 2": "((10 - 3) - 2)",
            "12 / 3 % 2": "((12 / 3) % 2)",
            "3.14": "3.14",
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                parser = Parser(Lexer(source).tokenize())
                self.assertEqual(shape(parser.expression()), expected)
                self.assertTrue(parser.is_at_end())

    def test_cursor(self):
        parser = Parser(Lexer("2\n").tokenize())
        self.assertIs(parser.peek(), parser.advance())
        self.assertFalse(parser.is_at_end())
        self.assertEqual(parser.advance().type, Tokentype.NEWLINE)
        self.assertEqual(parser.advance().type, Tokentype.EOF)
        self.assertEqual(parser.pos, 2)

    def test_missing_operand(self):
        for source in ["", "2 +", "3 * / 4"]:
            with self.subTest(source=source):
                with self.assertRaisesRegex(SyntaxError, "line 1"):
                    Parser(Lexer(source).tokenize()).expression()
