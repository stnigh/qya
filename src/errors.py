class QyaError(Exception):
    def __init__(self, kind, message, line):
        self.kind = kind
        self.message = message
        self.line = line
        super().__init__(f"{kind}: {message} (line {line})")


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass
