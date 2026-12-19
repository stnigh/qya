import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from src.interpreter import Interpreter
from src.lexer import Lexer
from src.parser import Parser


ROOT = Path(__file__).resolve().parents[1]


def run_file(args, text=""):
    return subprocess.run(
        [sys.executable, "qya.py"] + args,
        cwd=ROOT, input=text, capture_output=True, encoding="utf-8", timeout=15,
    )


def run_code(source, text=""):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "sample.qya"
        path.write_text(source, encoding="utf-8")
        return run_file([str(path)], text)


class InterpreterTests(unittest.TestCase):
    def check(self, source, expected, text=""):
        result = run_code(source, text)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.stdout, expected + "\n")

    def test_cli(self):
        result = run_file(["tests/smoke.qya"])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "14\n")
        self.assertEqual(run_file([]).returncode, 2)
        self.assertEqual(run_file(["missing.qya"]).returncode, 2)
        self.check('print(input("名字 "), input())', "名字 小林 nil", "小林\n")

    def test_errors(self):
        for file in ["missing_rhs", "L4_call"]:
            result = run_file([f"tests/syntax_errors/{file}.qya"])
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertRegex(result.stderr, r"^SyntaxError: .* \(line 2\)\n$")
        result = run_code("print(1)\nprint(2 / 0)")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "1\n")
        self.assertRegex(result.stderr, r"^DivisionByZeroError: .* \(line 2\)\n$")

    def test_examples(self):
        for file, output in [
            ("README.md", "小林的成绩为及格"),
            ("docs/SPEC.md", "张三 平均分: 84.0 等级: B\nfalse TypeError"),
        ]:
            doc = (ROOT / file).read_text(encoding="utf-8")
            source = doc.split("```qya")[-1].split("```")[0]
            self.check(source, output)

    def test_math(self):
        self.check("""
            print(2 + 3 * 4, (2+3)*4, 4/2, -7%3, div(-7,3))
            print(true == 1, 1 == 1.0, false && missing, true || missing)
            print(floor(-1.2), abs(-3), min(4, 3.5), max(1,2), sqrt(4))
            print(-9223372036854775808, int(-2.5), float("1e3"))
        """, "14 20 2.0 2 -3\nfalse true false true\n-2 3 3.5 2 2.0\n-9223372036854775808 -2 1000.0")

    def test_runtime_errors(self):
        cases = [
            ("true + 1", "TypeError"), ("if 0 {}", "TypeError"),
            ("1/0", "DivisionByZeroError"), ("pop([])", "IndexError"),
            ("missing", "NameError"), ("let a = {}; a.x", "KeyError"),
            ("let a=1;let a=2", "NameError"), ("let a=[0];a[1]=2", "IndexError"),
            ('let x="a";x[0]="b"', "TypeError"), ("len()", "ArgumentError"),
            ("try(3)", "TypeError"), ('error("x")', "Error"),
            ('int("1_0")', "ValueError"), ("sqrt(-1)", "ValueError"),
            ("9223372036854775807 + 1", "OverflowError"), ("1e309", "OverflowError"),
            ("-(-9223372036854775808)", "OverflowError"),
            ("filter([1],fn(x){x})", "TypeError"), ("[1][true]", "TypeError"),
        ]
        for code, kind in cases:
            with self.subTest(code=code):
                source = "let r = try(fn(){\n" + code + "\n})"
                vm = Interpreter()
                vm.run(Parser(Lexer(source).tokenize()).parse())
                result = vm.env.variables["r"]
                self.assertFalse(result["ok"])
                self.assertEqual(result["error"], kind)
                self.assertEqual(result["line"], 2)
        self.check("print(try(fn(x){x}).error, try(fn(){10}).value)", "ArgumentError 10")

    def test_scope(self):
        self.check("""
            let x = 1
            {let x = 2; print(x)}
            {x += 3}
            fn make() {
                let n = 0
                fn next() { n += 1; n }
                return next
            }
            let f = make()
            let g = make()
            print(x, f(), f(), g(), f == g, f == f)
            fn h(x) { let x = 0 }
            print(try(fn(){h(1)}).error)
            fn empty() { return
                10 }
            print(empty())
        """, "2\n4 1 2 1 false true\nNameError\nnil")

    def test_loops(self):
        self.check("""
            let fs = []
            let xs = [1,2,3]
            for x in xs { push(fs,fn(){x}); push(xs,0) }
            print(fs[0](), fs[1](), fs[2](), len(xs))
            fn find() {
                let i = 0
                while true {
                    i += 1
                    if i < 3 { continue }
                    for j in range(4) { if j == 2 { return i+j } }
                    break
                }
            }
            print(find())
        """, "1 2 3 6\n5")

    def test_pipe_order(self):
        self.check("""
            let obj = {f: fn(x,y){0}}
            fn first() { obj.f = fn(x,y){ x+y }; print(1); 2 }
            fn last() { print(2); obj.f = fn(x,y){-1}; 3 }
            first() |> obj.f(last()) |> print
        """, "1\n2\n5")

    def test_containers(self):
        self.check("""
            let a = [1,2,3]
            let b = a
            let n = 0
            fn index() { n += 1; -1 }
            b[index()] *= 2
            print(n, a, a[1:], a[:-1])
            let o = {x:1, y:nil}
            delete o.x
            o.x = 2
            print(o, keys(o), values(o), has_key(o,"y"))
            print(o == {x:2,y:nil}, contains([true], 1))
            let p = []
            let q = []
            push(p,p)
            push(q,q)
            print(p, p == q)
        """, '1 [1, 2, 6] [2, 6] [1, 2]\n{y: nil, x: 2} ["y", "x"] [nil, 2] true\ntrue false\n[[...]] true')

    def test_builtins(self):
        self.check("""
            let a = [3,1,2]
            print(sort(a) |> filter(fn(x){x>1}) |> map(str) |> join(","), a)
            print(trim(" ab ") |> upper, replace("aba","a","x"), lower("A"))
            print(len("小林"), "小林"[-1], split("a,b",","))
            rand_seed(7)
            let n = rand_int(1,100)
            rand_seed(7)
            print(n == rand_int(1,100), type(clock()), type(print))
        """, '2,3 [3, 1, 2]\nAB xbx a\n2 林 ["a", "b"]\ntrue float function')

    def test_depth(self):
        self.check("""
            fn count(n) { if n == 0 { 0 } else { 1 + count(n-1) } }
            print(count(9999))
            print(try(fn(){ count(10000) }).error)
            print(count(2))
        """, "9999\nRecursionError\n2")
