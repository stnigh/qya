from dataclasses import dataclass

from .token import Token


@dataclass
class Number:
    token: Token


@dataclass
class Literal:
    token: Token


@dataclass
class String:
    token: Token
    parts: list


@dataclass
class Variable:
    name: Token


@dataclass
class Binary:
    left: object
    operator: Token
    right: object


@dataclass
class Unary:
    operator: Token
    right: object


@dataclass
class Array:
    token: Token
    items: list


@dataclass
class Object:
    token: Token
    entries: list


@dataclass
class Property:
    target: object
    name: Token


@dataclass
class Index:
    target: object
    token: Token
    index: object


@dataclass
class Slice:
    target: object
    token: Token
    start: object
    end: object


@dataclass
class Call:
    callee: object
    token: Token
    arguments: list
    piped: bool = False


@dataclass
class Block:
    token: Token
    statements: list


@dataclass
class Let:
    name: Token
    value: object


@dataclass
class Assign:
    target: object
    operator: Token
    value: object


@dataclass
class Delete:
    token: Token
    target: object


@dataclass
class Function:
    token: Token
    name: Token | None
    params: list[Token]
    body: Block


@dataclass
class Return:
    token: Token
    value: object


@dataclass
class If:
    token: Token
    condition: object
    then_branch: Block
    else_branch: object


@dataclass
class While:
    token: Token
    condition: object
    body: Block


@dataclass
class For:
    token: Token
    name: Token
    iterable: object
    body: Block


@dataclass
class Break:
    token: Token


@dataclass
class Continue:
    token: Token


@dataclass
class ExpressionStatement:
    expression: object
