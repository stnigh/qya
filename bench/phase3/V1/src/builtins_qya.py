import math
import re
import time

from .errors import QyaError
from .functions import Builtin, QyaFunction
from .values import (
    calculate, check_bool, check_number, equal, is_number,
    read_int, show, type_name,
)


names = {
    "print": None, "input": (0, 1), "clock": (0,),
    "type": (1,), "str": (1,), "int": (1,), "float": (1,),
    "try": (1,), "error": (1,), "abs": (1,), "min": (2,),
    "max": (2,), "div": (2,), "floor": (1,), "sqrt": (1,),
    "rand_seed": (1,), "rand_int": (2,), "len": (1,), "range": (1, 2),
    "push": (2,), "pop": (1,), "map": (2,), "filter": (2,),
    "sort": (1,), "contains": (2,), "split": (2,), "join": (2,),
    "trim": (1,), "upper": (1,), "lower": (1,), "replace": (3,),
    "has_key": (2,), "keys": (1,), "values": (1,),
}


def check(value, kind, line):
    if type_name(value) != kind:
        raise QyaError("TypeError", f"需要 {kind} 类型", line)


def to_int(value, line):
    if is_number(value):
        return check_number(int(value), line)
    check(value, "string", line)
    if not re.fullmatch(r"[+-]?[0-9]+", value):
        raise QyaError("ValueError", "无效的整数", line)
    return read_int(value, line)


def to_float(value, line):
    if is_number(value):
        return float(value)
    check(value, "string", line)
    if not re.fullmatch(r"[+-]?[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?", value):
        raise QyaError("ValueError", "无效的浮点数", line)
    return check_number(float(value), line)


def try_call(interpreter, function, line):
    if not isinstance(function, (QyaFunction, Builtin)):
        raise QyaError("TypeError", "try 需要一个函数", line)
    try:
        value = interpreter.call(function, [], line)
        return {"ok": True, "value": value}
    except QyaError as error:
        return {
            "ok": False,
            "error": error.kind,
            "message": error.message,
            "line": error.line,
        }


def call(interpreter, name, args, line):
    counts = names[name]
    if counts is not None and len(args) not in counts:
        raise QyaError("ArgumentError", f"{name} 的参数数量不符", line)

    if name == "print":
        parts = []
        for value in args:
            parts.append(show(value))
        print(" ".join(parts))
        return None

    if name == "input":
        prompt = ""
        if args:
            check(args[0], "string", line)
            prompt = args[0]
        try:
            return input(prompt)
        except EOFError:
            return None

    if name == "clock":
        return time.monotonic()

    x = args[0]
    if name == "type":
        return type_name(x)
    elif name == "str":
        return show(x)
    elif name == "int":
        return to_int(x, line)
    elif name == "float":
        return to_float(x, line)
    elif name == "try":
        return try_call(interpreter, x, line)
    elif name == "error":
        check(x, "string", line)
        raise QyaError("Error", x, line)

    if name in ("abs", "min", "max", "div", "floor", "sqrt", "rand_seed", "rand_int"):
        return math_call(interpreter, name, args, line)
    if name in ("len", "range", "push", "pop", "map", "filter", "sort", "contains"):
        return array_call(interpreter, name, args, line)
    if name in ("join", "split", "replace", "trim", "upper", "lower"):
        return string_call(name, args, line)
    return object_call(name, args, line)


def math_call(interpreter, name, args, line):
    x = args[0]
    if name == "abs":
        check_number(x, line)
        return check_number(abs(x), line)
    elif name == "min" or name == "max":
        y = args[1]
        check_number(x, line)
        check_number(y, line)
        if name == "min":
            return min(x, y)
        return max(x, y)
    elif name == "div":
        check(x, "int", line)
        check(args[1], "int", line)
        return calculate(x, "div", args[1], line)
    elif name == "floor":
        check_number(x, line)
        return check_number(math.floor(x), line)
    elif name == "sqrt":
        check_number(x, line)
        if x < 0:
            raise QyaError("ValueError", "不能对负数开平方", line)
        return math.sqrt(x)
    elif name == "rand_seed":
        check(x, "int", line)
        interpreter.random.seed(x)
        return None
    elif name == "rand_int":
        y = args[1]
        check(x, "int", line)
        check(y, "int", line)
        if x > y:
            raise QyaError("ValueError", "随机数下限大于上限", line)
        return interpreter.random.randint(x, y)


def array_call(interpreter, name, args, line):
    x = args[0]
    if name == "len":
        if type(x) not in (list, str, dict):
            raise QyaError("TypeError", "需要数组、字符串或对象", line)
        return len(x)
    elif name == "range":
        for value in args:
            check(value, "int", line)
        try:
            if len(args) == 1:
                return list(range(x))
            return list(range(x, args[1]))
        except (OverflowError, MemoryError):
            raise QyaError("OverflowError", "数组长度过大", line)
    elif name == "push":
        check(x, "array", line)
        x.append(args[1])
        return x
    elif name == "pop":
        check(x, "array", line)
        if not x:
            raise QyaError("IndexError", "空数组不能弹出元素", line)
        return x.pop()
    elif name == "map" or name == "filter":
        check(x, "array", line)
        function = args[1]
        check(function, "function", line)
        result = []
        for item in x.copy():
            value = interpreter.call(function, [item], line)
            if name == "map":
                result.append(value)
            elif check_bool(value, line):
                result.append(item)
        return result
    elif name == "sort":
        check(x, "array", line)
        if not x:
            return []
        for item in x:
            if type(x[0]) == str:
                check(item, "string", line)
            else:
                check_number(item, line)
        return sorted(x)
    elif name == "contains":
        if type(x) == str:
            check(args[1], "string", line)
            return args[1] in x
        check(x, "array", line)
        for item in x:
            if equal(item, args[1]):
                return True
        return False


def string_call(name, args, line):
    x = args[0]
    if name == "join":
        check(x, "array", line)
        check(args[1], "string", line)
        for item in x:
            check(item, "string", line)
        return args[1].join(x)
    elif name == "split" or name == "replace":
        for value in args:
            check(value, "string", line)
        if args[1] == "":
            raise QyaError("ValueError", "匹配文本不能为空", line)
        if name == "split":
            return x.split(args[1])
        return x.replace(args[1], args[2])
    elif name == "trim":
        check(x, "string", line)
        return x.strip(" \t\n\r")
    elif name == "upper":
        check(x, "string", line)
        return x.upper()
    elif name == "lower":
        check(x, "string", line)
        return x.lower()


def object_call(name, args, line):
    x = args[0]
    check(x, "object", line)
    if name == "keys":
        return list(x.keys())
    elif name == "values":
        return list(x.values())
    elif name == "has_key":
        check(args[1], "string", line)
        return args[1] in x
