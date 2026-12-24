import unittest
from pathlib import Path

from src.lexer import Lexer


class LexerTests(unittest.TestCase):
    def check_tokens(self, source, names):
        tokens = Lexer(source).tokenize()
        self.assertEqual([t.type.name for t in tokens], names.split() + ["EOF"])
        self.assertEqual(tokens[-1].lexeme, "")
        return tokens

    def test_keywords(self):
        words = "let fn if else while for in return break continue delete true false nil"
        self.check_tokens(words + " letter _x2 Let", words.upper() + " IDENT IDENT IDENT")

    def test_symbols(self):
        source = "+ - * / % = += -= *= /= %= == != < <= > >= && || ! |> ( ) [ ] { } , : . ;"
        tokens = self.check_tokens(source,
            "PLUS MINUS STAR SLASH PERCENT ASSIGN PLUS_ASSIGN MINUS_ASSIGN STAR_ASSIGN "
            "SLASH_ASSIGN PERCENT_ASSIGN EQ NE LT LE GT GE AND OR NOT PIPE LPAREN "
            "RPAREN LBRACKET RBRACKET LBRACE RBRACE COMMA COLON DOT SEMICOLON")
        self.assertEqual([t.lexeme for t in tokens[:-1]], source.split())

    def test_numbers(self):
        tokens = self.check_tokens("123+0.50-2.5e-2 1e3", "INT PLUS FLOAT MINUS FLOAT FLOAT")
        self.assertEqual([t.lexeme for t in tokens[:-1]], ["123", "+", "0.50", "-", "2.5e-2", "1e3"])

    def test_strings(self):
        source = r'"你好//${name}\n\t\r\"\\\$\0"'
        self.assertEqual(self.check_tokens(source, "STRING")[0].lexeme, source)

    def test_lines(self):
        tokens = self.check_tokens("x// abc\r\n\t/\n// end", "IDENT NEWLINE SLASH NEWLINE")
        self.assertEqual([t.line for t in tokens], [1, 1, 2, 2, 3])
        self.check_tokens("", "")

    def test_smoke(self):
        source = Path(__file__).with_name("smoke.qya").read_text(encoding="utf-8")
        self.check_tokens(source.rstrip("\n"), "NEWLINE LET IDENT ASSIGN INT PLUS INT STAR INT NEWLINE IDENT LPAREN IDENT RPAREN")

    def test_invalid(self):
        for source in ["@", "#", "&", "|", "中文", "１", "5.", ".5", "1.2.3", "1e", "2e-",
                       "0xFF", "1_000", '"abc', '"a\nb"', r'"\q"', '"abc\\']:
            with self.subTest(source=source):
                with self.assertRaisesRegex(SyntaxError, r"\(line 2\)"):
                    Lexer("print(1)\n" + source).tokenize()
