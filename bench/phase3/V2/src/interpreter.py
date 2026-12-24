import random
import sys

from . import nodes
from . import builtins_qya
from .environment import Environment
from .errors import QyaError, ReturnSignal, BreakSignal, ContinueSignal
from .functions import QyaFunction, Builtin
from .token import Tokentype
from .values import calculate, check_bool, check_number, read_int, show


class Interpreter:
    def __init__(self):
        builtins = Environment()
        for name in builtins_qya.names:
            builtins.variables[name] = Builtin(name)
        self.env = Environment(builtins)
        self.depth = 0
        self.random = random.Random()

    def run(self, statements):
        old_limit = sys.getrecursionlimit()
        try:
            sys.setrecursionlimit(max(old_limit, 200000))
            for statement in statements:
                self.execute(statement)
        finally:
            sys.setrecursionlimit(old_limit)

    def evaluate(self, node):
        if isinstance(node, nodes.Number):
            token = node.token
            if token.type == Tokentype.INT:
                return read_int(token.lexeme, token.line)
            return check_number(float(token.lexeme), token.line)

        elif isinstance(node, nodes.Binary):
            return self.binary(node)

        elif isinstance(node, nodes.Unary):
            return self.unary(node)

        elif isinstance(node, nodes.Variable):
            return self.env.get(node.name)

        elif isinstance(node, nodes.Literal):
            if node.token.type == Tokentype.TRUE:
                return True
            if node.token.type == Tokentype.FALSE:
                return False
            return None

        elif isinstance(node, nodes.String):
            text = ""
            for part in node.parts:
                if type(part) == str:
                    text += part
                else:
                    text += show(self.evaluate(part))
            return text

        elif isinstance(node, nodes.Array):
            items = []
            for item in node.items:
                items.append(self.evaluate(item))
            return items

        elif isinstance(node, nodes.Object):
            obj = {}
            for key, item in node.entries:
                if isinstance(key, nodes.String):
                    name = self.evaluate(key)
                else:
                    name = key.lexeme
                obj[name] = self.evaluate(item)
            return obj

        elif isinstance(node, (nodes.Index, nodes.Property)):
            obj, key, line = self.location(node)
            return self.read(obj, key, line)

        elif isinstance(node, nodes.Slice):
            return self.slice(node)

        elif isinstance(node, nodes.If):
            condition = self.evaluate(node.condition)
            if check_bool(condition, node.token.line):
                return self.block(node.then_branch)
            if isinstance(node.else_branch, nodes.If):
                return self.evaluate(node.else_branch)
            if node.else_branch is not None:
                return self.block(node.else_branch)
            return None

        elif isinstance(node, nodes.Function):
            return QyaFunction(node, self.env)

        elif isinstance(node, nodes.Call):
            return self.call_node(node)

        raise TypeError(f"未知表达式 {node}")

    def binary(self, node):
        left = self.evaluate(node.left)
        op = node.operator.lexeme
        line = node.operator.line

        if op == "&&":
            if not check_bool(left, line):
                return False
            return check_bool(self.evaluate(node.right), line)

        if op == "||":
            if check_bool(left, line):
                return True
            return check_bool(self.evaluate(node.right), line)

        right = self.evaluate(node.right)
        return calculate(left, op, right, line)

    def unary(self, node):
        line = node.operator.line
        if node.operator.lexeme == "!":
            return not check_bool(self.evaluate(node.right), line)

        if isinstance(node.right, nodes.Number):
            token = node.right.token
            if token.type == Tokentype.INT:
                return read_int("-" + token.lexeme, line)

        value = self.evaluate(node.right)
        check_number(value, line)
        return check_number(-value, line)

    def execute(self, node):
        if isinstance(node, nodes.ExpressionStatement):
            return self.evaluate(node.expression)

        elif isinstance(node, nodes.Let):
            value = self.evaluate(node.value)
            self.env.define(node.name, value)

        elif isinstance(node, nodes.Assign):
            self.assign(node)

        elif isinstance(node, nodes.Delete):
            obj, key, line = self.location(node.target)
            if type(obj) != dict:
                raise QyaError("TypeError", "只能删除对象的键", line)
            if key not in obj:
                raise QyaError("KeyError", f"找不到键 {key}", line)
            del obj[key]

        elif isinstance(node, nodes.Function):
            function = QyaFunction(node, self.env)
            self.env.define(node.name, function)

        elif isinstance(node, nodes.Block):
            self.block(node)

        elif isinstance(node, nodes.While):
            self.while_loop(node)

        elif isinstance(node, nodes.For):
            self.for_loop(node)

        elif isinstance(node, nodes.Return):
            value = None
            if node.value is not None:
                value = self.evaluate(node.value)
            raise ReturnSignal(value)

        elif isinstance(node, nodes.Break):
            raise BreakSignal()

        elif isinstance(node, nodes.Continue):
            raise ContinueSignal()

        else:
            raise TypeError(f"未知语句 {node}")

    def block(self, node, env=None):
        old_env = self.env
        if env is None:
            env = Environment(old_env)
        self.env = env
        result = None
        try:
            for statement in node.statements:
                result = self.execute(statement)
            return result
        finally:
            self.env = old_env

    def while_loop(self, node):
        while True:
            condition = self.evaluate(node.condition)
            if not check_bool(condition, node.token.line):
                break
            try:
                self.block(node.body)
            except BreakSignal:
                break
            except ContinueSignal:
                continue

    def for_loop(self, node):
        items = self.evaluate(node.iterable)
        line = node.token.line
        if type(items) not in (str, list):
            raise QyaError("TypeError", "只能遍历字符串或数组", line)
        for i in range(len(items)):
            value = self.read(items, i, line)
            env = Environment(self.env)
            env.define(node.name, value)
            try:
                self.block(node.body, env)
            except BreakSignal:
                break
            except ContinueSignal:
                continue

    def location(self, node):
        obj = self.evaluate(node.target)
        if isinstance(node, nodes.Property):
            line = node.name.line
            if type(obj) != dict:
                raise QyaError("TypeError", "只有对象可以访问属性", line)
            return obj, node.name.lexeme, line

        key = self.evaluate(node.index)
        line = node.token.line
        if type(obj) == dict:
            if type(key) != str:
                raise QyaError("TypeError", "对象的键必须是字符串", line)
        elif type(obj) in (list, str):
            if type(key) != int:
                raise QyaError("TypeError", "下标必须是整数", line)
        else:
            raise QyaError("TypeError", "该值不支持下标访问", line)
        return obj, key, line

    def read(self, obj, key, line):
        if type(obj) == dict:
            if key not in obj:
                raise QyaError("KeyError", f"找不到键 {key}", line)
        elif key < -len(obj) or key >= len(obj):
            raise QyaError("IndexError", "下标越界", line)
        return obj[key]

    def slice(self, node):
        obj = self.evaluate(node.target)
        line = node.token.line
        if type(obj) not in (str, list):
            raise QyaError("TypeError", "只有字符串和数组可以切片", line)
        start = None
        end = None
        if node.start is not None:
            start = self.evaluate(node.start)
            if type(start) != int:
                raise QyaError("TypeError", "切片起点必须是整数", line)
        if node.end is not None:
            end = self.evaluate(node.end)
            if type(end) != int:
                raise QyaError("TypeError", "切片终点必须是整数", line)
        return obj[start:end]

    def assign(self, node):
        target = node.target
        op = node.operator.lexeme
        line = node.operator.line
        if isinstance(target, nodes.Variable):
            if op == "=":
                self.env.assign(target.name, self.evaluate(node.value))
            else:
                owner = self.env.find(target.name)
                name = target.name.lexeme
                old = owner.variables[name]
                right = self.evaluate(node.value)
                # Read before the RHS; only publish after a successful calculation.
                owner.variables[name] = calculate(old, op[0], right, line)
            return

        obj, key, line = self.location(target)
        if type(obj) == str:
            raise QyaError("TypeError", "字符串不能修改", line)
        if op == "=":
            value = self.evaluate(node.value)
        else:
            old = self.read(obj, key, line)
            right = self.evaluate(node.value)
            value = calculate(old, op[0], right, node.operator.line)
        if type(obj) == list:
            self.read(obj, key, line)
        obj[key] = value

    def call_node(self, node):
        args = []
        start = 0
        if node.piped:
            args.append(self.evaluate(node.arguments[0]))
            start = 1
        function = self.evaluate(node.callee)
        for i in range(start, len(node.arguments)):
            args.append(self.evaluate(node.arguments[i]))
        return self.call(function, args, node.token.line)

    def call(self, function, args, line):
        if isinstance(function, Builtin):
            return builtins_qya.call(self, function.name, args, line)
        if not isinstance(function, QyaFunction):
            raise QyaError("TypeError", "该值不能调用", line)

        node = function.node
        if len(args) != len(node.params):
            raise QyaError("ArgumentError", "函数参数数量不符", line)
        if self.depth >= 10000:
            raise QyaError("RecursionError", "超过函数调用深度限制", line)

        env = Environment(function.closure)
        for i in range(len(args)):
            env.define(node.params[i], args[i])

        self.depth += 1
        try:
            return self.block(node.body, env)
        except ReturnSignal as signal:
            return signal.value
        except RecursionError:
            raise QyaError("RecursionError", "超过解释器递归限制", line)
        finally:
            self.depth -= 1
