class ToastedError(Exception):
    """Base language error."""

class LexError(ToastedError): pass
class ParseError(ToastedError): pass
class RuntimeErrorTT(ToastedError): pass

class ReturnSignal(Exception):
    def __init__(self, value): self.value = value

class BreakSignal(Exception): pass
class ContinueSignal(Exception): pass
