import json
import math

from .errors import QyaError
from .token import KEYWORDS


def type_name(value):
    if value is None:
        return "nil"
    if type(value) == bool:
        return "bool"
    if type(value) == int:
        return "int"
    if type(value) == float:
        return "float"
    if type(value) == str:
        return "string"
    if type(value) == list:
        return "array"
    if type(value) == dict:
        return "object"
    return "function"


def is_number(value):
    return type(value) in (int, float)


def check_number(value, line):
    if not is_number(value):
        raise QyaError("TypeError", "需要数字", line)
    if type(value) == int:
        if value < -(2 ** 63) or value >= 2 ** 63:
            raise QyaError("OverflowError", "整数超出 64 位范围", line)
    elif not math.isfinite(value):
        raise QyaError("OverflowError", "浮点数溢出", line)
    return value


def read_int(text, line):
    digits = text.lstrip("+-").lstrip("0")
    if len(digits) > 19:
        raise QyaError("OverflowError", "整数超出 64 位范围", line)
    if digits == "":
        return 0
    value = int(digits)
    if text.startswith("-"):
        value = -value
    return check_number(value, line)


def check_bool(value, line):
    if type(value) != bool:
        raise QyaError("TypeError", "需要布尔值", line)
    return value


def equal(a, b, seen=None):
    if is_number(a) and is_number(b):
        return a == b
    if type(a) != type(b):
        return False
    if type(a) not in (list, dict):
        return a == b
    if len(a) != len(b):
        return False

    if seen is None:
        seen = set()
    pair = (id(a), id(b))
    if pair in seen:
        return True
    seen.add(pair)

    if type(a) == list:
        for i in range(len(a)):
            if not equal(a[i], b[i], seen):
                return False
    else:
        for key in a:
            if key not in b:
                return False
            if not equal(a[key], b[key], seen):
                return False
    return True


_INT_MIN = -(1 << 63)
_INT_MAX = (1 << 63) - 1


def calculate(a, op, b, line):
    if type(a) is int and type(b) is int and op in ("+", "-", "*"):
        # Match the generic numeric path for both operands and the result.
        if not (_INT_MIN <= a <= _INT_MAX and _INT_MIN <= b <= _INT_MAX):
            raise QyaError("OverflowError", "整数超出 64 位范围", line)
        if op == "+":
            result = a + b
        elif op == "-":
            result = a - b
        else:
            result = a * b
        if not _INT_MIN <= result <= _INT_MAX:
            raise QyaError("OverflowError", "整数超出 64 位范围", line)
        return result

    if op == "==":
        return equal(a, b)
    if op == "!=":
        return not equal(a, b)

    if op == "+" and type(a) == type(b):
        if type(a) in (str, list):
            return a + b

    if op in ("<", "<=", ">", ">="):
        if type(a) != str or type(b) != str:
            check_number(a, line)
            check_number(b, line)
        if op == "<":
            return a < b
        if op == "<=":
            return a <= b
        if op == ">":
            return a > b
        return a >= b

    check_number(a, line)
    check_number(b, line)
    if op in ("/", "%", "div") and b == 0:
        raise QyaError("DivisionByZeroError", "除数不能为零", line)

    if op == "+":
        result = a + b
    elif op == "-":
        result = a - b
    elif op == "*":
        result = a * b
    elif op == "/":
        result = a / b
    elif op == "%":
        result = a % b
    elif op == "div":
        result = a // b
    else:
        raise QyaError("TypeError", f"未知运算符 {op}", line)
    return check_number(result, line)


def show(value, seen=None):
    if value is None:
        return "nil"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if type(value) == str:
        if seen is None:
            return value
        return json.dumps(value, ensure_ascii=False)
    if type(value) not in (list, dict):
        return str(value)

    if seen is None:
        seen = set()
    if id(value) in seen:
        if type(value) == list:
            return "[...]"
        return "{...}"

    seen.add(id(value))
    parts = []
    if type(value) == list:
        for item in value:
            parts.append(show(item, seen))
        result = "[" + ", ".join(parts) + "]"
    else:
        for key, item in value.items():
            name = key
            if not key.isascii() or not key.isidentifier() or key in KEYWORDS:
                name = json.dumps(key, ensure_ascii=False)
            parts.append(name + ": " + show(item, seen))
        result = "{" + ", ".join(parts) + "}"
    seen.remove(id(value))
    return result
