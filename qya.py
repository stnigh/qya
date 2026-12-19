import sys
from pathlib import Path

from src.errors import QyaError
from src.interpreter import Interpreter
from src.lexer import Lexer
from src.parser import Parser


def main():
    if len(sys.argv) != 2:
        print("用法: python qya.py script.qya", file=sys.stderr)
        return 2
    try:
        source = Path(sys.argv[1]).read_text(encoding="utf-8-sig")
    except OSError as error:
        print(error, file=sys.stderr)
        return 2
    except UnicodeDecodeError as error:
        line = error.object[:error.start].count(b"\n") + 1
        print(f"SyntaxError: 源文件需要 UTF-8 编码 (line {line})", file=sys.stderr)
        return 1

    try:
        tokens = Lexer(source).tokenize()
        statements = Parser(tokens).parse()
        interpreter = Interpreter()
        interpreter.run(statements)
    except SyntaxError as error:
        print(f"SyntaxError: {error}", file=sys.stderr)
        return 1
    except QyaError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
