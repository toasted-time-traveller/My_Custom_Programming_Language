"""Every error a Toast program can produce."""


class ToastedError(Exception):
    """Base language error. Carries a source position and an optional hint."""

    def __init__(self, message="", line=0, column=0, hint=None):
        super().__init__(message)
        self.message = str(message)
        self.line, self.column, self.hint = line, column, hint

    def locate(self, line, column):
        """Record the innermost position; outer positions never overwrite it."""
        if not self.line and line:
            self.line, self.column = line, column

    def __str__(self):
        return f"{self.message} at {self.line}:{self.column}" if self.line else self.message


class LexError(ToastedError):
    pass


class ParseError(ToastedError):
    pass


class RuntimeErrorTT(ToastedError):
    """A runtime failure.

    kind   short category that Toast code can match on in `catch`
    value  the thrown value, for `throw`
    fatal  cannot be caught (budget exhaustion, exit)
    """

    def __init__(self, message="", kind="runtime", value=None, hint=None, fatal=False):
        super().__init__(message, hint=hint)
        self.kind, self.value, self.fatal = kind, value, fatal
        self.trace = []


class ExitProgram(BaseException):
    """Raised by exit(); not an error."""

    def __init__(self, code=0):
        super().__init__(code)
        self.code = code
