class QyaFunction:
    def __init__(self, node, env):
        self.node = node
        self.closure = env

    def __str__(self):
        if self.node.name is None:
            return "<fn>"
        return f"<fn {self.node.name.lexeme}>"


class Builtin:
    def __init__(self, name):
        self.name = name

    def __str__(self):
        return f"<builtin {self.name}>"
