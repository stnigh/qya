from .errors import QyaError


class Environment:
    def __init__(self, parent=None):
        self.parent = parent
        self.variables = {}

    def define(self, token, value):
        name = token.lexeme
        if name in self.variables:
            raise QyaError("NameError", f"{name} 已经声明", token.line)
        self.variables[name] = value

    def find(self, token):
        env = self
        while env is not None:
            if token.lexeme in env.variables:
                return env
            env = env.parent
        raise QyaError("NameError", f"{token.lexeme} 未声明", token.line)

    def get(self, token):
        env = self.find(token)
        return env.variables[token.lexeme]

    def assign(self, token, value):
        env = self.find(token)
        env.variables[token.lexeme] = value
