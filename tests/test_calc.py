import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"


class CalcTests(unittest.TestCase):
    def replay(self, source, expected):
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "qya.py", "app/main.qya"],
            cwd=ROOT, input=source, encoding="utf-8", capture_output=True, timeout=15
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.stdout, expected)

    def test_sample(self):
        self.replay(
            (APP / "sample.in").read_text(encoding="utf-8"),
            (APP / "sample.out").read_text(encoding="utf-8")
        )

    def test_arithmetic(self):
        self.replay(
            "10-3-2\n-(2+3)*4\n8/2/2\n2*-3\n5.5%2\n2+3*4\n--5\n-9223372036854775808",
            "5\n-20\n2.0\n-6\n1.5\n14\n5\n-9223372036854775808\n"
        )

    def test_functions(self):
        self.replay(
            "let _a1 = 10\nmax(abs(-3), _a1)\nmin(sqrt(16), 5)\n",
            "_a1 = 10\n10\n4.0\n"
        )

    def test_inspection_has_no_side_effects(self):
        self.replay(
            ":ast 1/0\n:ast let x = max(2,3)\nx\n:tokens let _x2=3.50\n"
            ":ast -a*2-3-4\n:history\n",
            "(/ 1 0)\n(let x (max 2 3))\nError: 未定义变量 x\n"
            "LET IDENT(_x2) ASSIGN FLOAT(3.50)\n(- (- (* (- a) 2) 3) 4)\n"
        )

    def test_failed_declarations(self):
        self.replay(
            "let a = 3%0\na\nlet a = 4\nlet a = 5\nlet abs = 1\na\n:history\n",
            "Error: 除数不能为零\nError: 未定义变量 a\na = 4\n"
            "Error: 名称已占用 a\nError: 名称已占用 abs\n4\nlet a = 4\na\n"
        )

    def test_recovery(self):
        self.replay(
            "2@\n(2\n2 3\n1.\nsqrt(-1)\nmax(2)\nf(2)\n:bad\n:ast\n4/0.0\n7\n:history",
            "Error: 非法字符 @\nError: 缺少右括号\nError: 多余的符号 3\n"
            "Error: 小数点后需要数字\nError: 负数不能开平方\nError: max 需要 2 个参数\n"
            "Error: 未知函数 f\nError: 未知命令 :bad\nError: 命令后需要表达式\n"
            "Error: 除数不能为零\n7\n7\n"
        )

    def test_empty(self):
        self.replay("\n\t \n:history\n", "")

    def test_history_rejects_arguments(self):
        self.replay(
            "1\n:history 1\n:history\tx\n2\n:history\n",
            "1\nError: :history 不接受参数\nError: :history 不接受参数\n2\n1\n2\n"
        )

    def test_argument_separators(self):
        self.replay(
            "max(1 2)\nmin(,2)\nmax(2,)\nmax(1,,2)\nmax(1,2\nmax(1,2)\n:history\n",
            "Error: 参数之间缺少逗号\nError: 缺少函数参数\nError: 缺少函数参数\n"
            "Error: 缺少函数参数\nError: 缺少右括号\n2\nmax(1,2)\n"
        )

    def test_overflow_and_recovery(self):
        self.replay(
            "let n = 9223372036854775808\nlet n = -9223372036854775808\n"
            "-n\nabs(n)\nn%-1\n1/-0.0\n:history\n",
            "Error: 整数超出 64 位范围\nn = -9223372036854775808\n"
            "Error: 整数超出 64 位范围\nError: 整数超出 64 位范围\n"
            "0\nError: 除数不能为零\nlet n = -9223372036854775808\nn%-1\n"
        )
