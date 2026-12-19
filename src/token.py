from enum import Enum,auto
from dataclasses import dataclass
class Tokentype(Enum):
    INT=auto()
    FLOAT=auto()
    STRING=auto()
    LET=auto()
    IDENT=auto()
    PLUS=auto()
    MINUS=auto()
    STAR=auto()
    SLASH=auto()
    ASSIGN=auto()
    LPAREN=auto()
    RPAREN=auto()
    NEWLINE=auto()
    EOF=auto()
    FN=auto()
    IF=auto()
    ELSE=auto()
    WHILE=auto()
    FOR=auto()
    IN=auto()
    RETURN=auto()
    BREAK=auto()
    CONTINUE=auto()
    DELETE=auto()
    TRUE=auto()
    FALSE=auto()
    NIL=auto()
    PERCENT=auto()
    NOT=auto()
    LT=auto()
    GT=auto()
    LBRACKET=auto()
    RBRACKET=auto()
    LBRACE=auto()
    RBRACE=auto()
    COMMA=auto()
    DOT=auto()
    COLON=auto()
    SEMICOLON=auto()
    PLUS_ASSIGN=auto()
    MINUS_ASSIGN=auto()
    STAR_ASSIGN=auto()
    SLASH_ASSIGN=auto()
    PERCENT_ASSIGN=auto()
    EQ=auto()
    NE=auto()
    LE=auto()
    GE=auto()
    AND=auto()
    OR=auto()
    PIPE=auto()


KEYWORDS = {
    "let": Tokentype.LET,
    "fn": Tokentype.FN,
    "if": Tokentype.IF,
    "else": Tokentype.ELSE,
    "while": Tokentype.WHILE,
    "for": Tokentype.FOR,
    "in": Tokentype.IN,
    "return": Tokentype.RETURN,
    "break": Tokentype.BREAK,
    "continue": Tokentype.CONTINUE,
    "delete": Tokentype.DELETE,
    "true": Tokentype.TRUE,
    "false": Tokentype.FALSE,
    "nil": Tokentype.NIL,
}


@dataclass
class Token:
    type:Tokentype
    lexeme:str
    line:int
