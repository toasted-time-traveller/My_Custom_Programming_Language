"""Recursive-descent parser: tokens in, syntax tree out."""
from . import nodes as N
from .errors import ParseError
from .lexer import Lexer

DECLARATIONS = ("target", "scope", "assessment", "finding")
AUGMENTED = ("+=", "-=", "*=", "/=", "%=", "**=", "//=", "<<=", ">>=")
PIPE, FALLBACK, OR, AND, NOT, COMPARE = 1, 2, 3, 4, 5, 6
PRECEDENCE = {
    "|>": PIPE, "??": FALLBACK, "OR": OR, "AND": AND,
    "==": COMPARE, "!=": COMPARE, "<": COMPARE, ">": COMPARE, "<=": COMPARE, ">=": COMPARE,
    "IN": COMPARE, "IS": COMPARE, "NOT": COMPARE,
    "|": 7, "^": 8, "&": 9, "<<": 10, ">>": 10, "..": 11,
    "+": 12, "-": 12, "*": 13, "/": 13, "%": 13, "//": 13, "**": 15,
}
UNARY = 14
STARTERS = ("STRING", "FSTRING", "IDENT", "NUMBER", "{")
READABLE = {"NEWLINE": "end of line", "EOF": "end of file", "IDENT": "a name", "STRING": "a string",
            "FSTRING": "a string", "NUMBER": "a number"}


def describe(token):
    return READABLE.get(token.kind, repr(token.value))


class Parser:
    def __init__(self, tokens):
        self.t, self.i = tokens, 0
        self.nesting = 0          # inside () [] or a map: newlines are insignificant
        self.no_lambda = False    # a match guard is followed by =>
        self.no_ternary = False   # a comprehension source is followed by if
        self.in_function = False

    # --- token helpers -----------------------------------------------------
    def cur(self):
        if self.nesting:
            while self.t[self.i].kind == "NEWLINE":
                self.i += 1
        return self.t[self.i]

    def ahead(self, n=1):
        """The nth token after the current one, ignoring newlines when nested."""
        self.cur()
        i = self.i
        while n and i < len(self.t) - 1:
            i += 1
            if not (self.nesting and self.t[i].kind == "NEWLINE"):
                n -= 1
        return self.t[i]

    def check(self, *kinds):
        return self.cur().kind in kinds

    def word(self, *words):
        token = self.cur()
        return token.kind == "IDENT" and token.value in words

    def advance(self):
        token = self.cur()
        if token.kind != "EOF":
            self.i += 1
        return token

    def match(self, *kinds):
        return self.advance() if self.check(*kinds) else None

    def error(self, message, token=None, hint=None):
        token = token or self.cur()
        return ParseError(message, token.line, token.column, hint)

    def expect(self, kind, what=None, hint=None):
        if not self.check(kind):
            what = what or READABLE.get(kind, repr(kind))
            raise self.error(f"Expected {what}, got {describe(self.cur())}", hint=hint)
        return self.advance()

    def name(self, what="a name"):
        if self.check("IDENT"):
            return self.advance()
        token = self.cur()
        hint = f"'{token.value}' is a reserved word." if token.kind.isalpha() and isinstance(token.value, str) and token.value.isalpha() else None
        raise self.error(f"Expected {what}, got {describe(token)}", hint=hint)

    def member_name(self):
        token = self.cur()
        if isinstance(token.value, str) and token.kind not in ("STRING", "FSTRING") and token.value.replace("_", "a").isalnum():
            return self.advance()
        raise self.error(f"Expected a property name after '.', got {describe(token)}")

    def skip_lines(self):
        while self.t[self.i].kind in ("NEWLINE", ";"):
            self.i += 1

    def skip_newlines(self):
        while self.t[self.i].kind == "NEWLINE":
            self.i += 1

    def sequence(self, close, item):
        """Comma-separated items up to `close`; a trailing comma is allowed."""
        out = []
        while not self.check(close):
            out.append(item())
            if not self.match(","):
                break
        self.expect(close, f"',' or '{close}'")
        return out

    def nested(self, parse):
        """Parse inside brackets. The caller has just consumed the opening one."""
        saved = self.no_lambda, self.no_ternary
        self.no_lambda = self.no_ternary = False
        self.nesting += 1
        result = parse()
        self.nesting -= 1
        self.no_lambda, self.no_ternary = saved
        return result

    # --- statements --------------------------------------------------------
    def parse(self):
        body = self.statements("EOF")
        return N.Block(1, 1, body)

    def statements(self, close):
        out = []
        self.skip_lines()
        while not self.check(close, "EOF"):
            statement = self.statement()
            out.append(statement)
            if self.check("NEWLINE", ";", "EOF", close):
                self.skip_lines()
            elif not isinstance(statement, (N.Block, N.If, N.While, N.For, N.Fn, N.Try, N.Within, N.Record, N.Declare, N.Test)):
                previous = self.t[self.i - 1]
                hint = "Statements need a new line or ';' between them."
                if previous.kind == "IDENT" and previous.value in ("elif", "elsif", "elseif"):
                    hint = "Toast spells it 'else if'."
                elif self.check("="):
                    hint = "Only names, items like xs[0], and properties can be assigned to."
                raise self.error(f"Expected the statement to end, got {describe(self.cur())}", hint=hint)
        return out

    def block(self):
        """A braced block. Newlines matter again, even inside a call's brackets."""
        opening = self.expect("{", "'{' to begin a block")
        saved = self.nesting, self.no_lambda, self.no_ternary
        self.nesting, self.no_lambda, self.no_ternary = 0, False, False
        body = self.statements("}")
        if not self.check("}"):
            raise self.error("This block is never closed", opening, "Add the missing '}'.")
        self.nesting, self.no_lambda, self.no_ternary = saved
        self.i += 1
        return N.Block(opening.line, opening.column, body)

    def statement(self):
        token = self.cur()
        at = (token.line, token.column)
        handler = getattr(self, "stmt_" + token.kind.lower(), None) if token.kind.isalpha() else None
        if handler:
            self.advance()
            return handler(at)
        if token.kind == "{" and not self.map_follows():
            return self.block()
        if token.kind == "IDENT":
            following = self.ahead().kind
            if token.value in DECLARATIONS and following in STARTERS:
                return self.declaration(at)
            if token.value == "within" and following == "IDENT" and self.ahead().value == "scope":
                self.advance(), self.advance()
                scope = self.expression()
                return N.Within(*at, scope, self.block())
            if token.value == "record" and following == "IDENT":
                self.advance()
                return self.record(at)
            if token.value == "test" and following == "STRING":
                self.advance()
                return N.Test(*at, self.advance().value, self.block())
            if token.value == "burnt" and following == "IDENT":
                self.advance()
                return self.stmt_const(at)
            if token.value == "burn" and following in STARTERS:
                self.advance()
                return self.stmt_throw(at)
        return N.ExprStmt(*at, self.expression())

    def map_follows(self):
        """Does this '{' open a map? No statement starts with `name:` or `...`."""
        tokens = [t for t in self.t[self.i + 1:self.i + 12] if t.kind != "NEWLINE"][:2]
        return tokens[0].kind == "..." or (len(tokens) == 2 and tokens[1].kind == ":" and tokens[0].kind in ("IDENT", "STRING", "NUMBER"))

    def binding(self):
        if self.check("[", "{"):
            pattern = self.pattern()
            self.require_binding(pattern)
            return pattern
        token = self.name("a variable name")
        return N.PName(token.line, token.column, token.value, None)

    def require_binding(self, pattern):
        """let/for patterns may only take values apart, not test them."""
        if isinstance(pattern, N.PList):
            children = pattern.items
        elif isinstance(pattern, N.PMap) and pattern.type_name is None:
            children = [p for _, p in pattern.pairs]
        elif isinstance(pattern, N.PName) and pattern.type_name is None:
            children = ()
        else:
            raise ParseError("Only names, lists and maps can be unpacked here", pattern.line, pattern.column,
                             "Use match for patterns that test a value.")
        for child in children:
            self.require_binding(child)

    def stmt_let(self, at, const=False):
        target = self.binding()
        self.expect("=")
        self.skip_newlines()
        return N.Let(*at, target, self.expression(), const)

    stmt_toast = stmt_let

    def stmt_const(self, at):
        return self.stmt_let(at, True)

    def stmt_if(self, at):
        test = self.expression()
        yes, no = self.block(), None
        mark = self.i
        self.skip_lines()
        if self.match("ELSE"):
            token = self.match("IF")
            no = self.stmt_if((token.line, token.column)) if token else self.block()
        else:
            self.i = mark
        return N.If(*at, test, yes, no)

    def stmt_else(self, at):
        raise ParseError("'else' without a matching 'if'", *at,
                         "In the REPL, put 'else' on the same line as the closing '}'.")

    def stmt_while(self, at):
        return N.While(*at, self.expression(), self.block())

    def loop_names(self):
        names = [self.binding()]
        while self.match(","):
            names.append(self.binding())
        return names

    def stmt_for(self, at):
        names = self.loop_names()
        self.expect("IN", "'in'")
        return N.For(*at, names, self.expression(), self.block())

    def stmt_fn(self, at):
        if self.check("("):           # an anonymous function used as a statement
            self.i -= 1
            return N.ExprStmt(*at, self.expression())
        name = self.name("a function name").value
        return self.function(at, name)

    def function(self, at, name):
        self.expect("(")
        params = self.nested(lambda: self.parameters(")"))
        return N.Fn(*at, name, params, self.function_body())

    def function_body(self):
        saved, self.in_function = self.in_function, True
        body = self.block()
        self.in_function = saved
        return body

    def parameters(self, close):
        params = self.sequence(close, self.parameter)
        seen = set()
        for i, param in enumerate(params):
            if param.name in seen:
                raise self.error(f"Parameter '{param.name}' appears twice")
            seen.add(param.name)
            if param.rest and i != len(params) - 1:
                raise self.error("A ...rest parameter must come last")
            if i and params[i - 1].default is not None and param.default is None and not param.rest:
                raise self.error(f"Parameter '{param.name}' needs a default, because the one before it has one")
        return params

    def parameter(self):
        rest = bool(self.match("..."))
        name = self.name("a parameter name").value
        default = self.expression() if not rest and self.match("=") else None
        return N.Param(name, default, rest)

    def record(self, at):
        name = self.name("a record name").value
        self.expect("{")
        fields, methods = [], []
        self.nesting += 1
        while not self.check("}"):
            if self.check("FN"):
                token = self.advance()
                method = self.function((token.line, token.column), self.member_name().value)
                method.params = [N.Param("self"), *method.params]
                methods.append(method)
            else:
                param = self.parameter()
                if param.rest or any(f.name == param.name for f in fields):
                    raise self.error(f"Bad or repeated field '{param.name}'")
                if fields and fields[-1].default is not None and param.default is None:
                    raise self.error(f"Field '{param.name}' needs a default, because the one before it has one")
                fields.append(param)
            self.match(",")
        self.nesting -= 1
        self.i += 1
        return N.Record(*at, name, fields, methods)

    def stmt_return(self, at):
        if not self.in_function:
            raise ParseError("'return' outside a function", *at)
        return N.Return(*at, None if self.check("NEWLINE", ";", "}", "EOF") else self.expression())

    def stmt_yield(self, at):
        if not self.in_function:
            raise ParseError("'yield' outside a function", *at)
        return N.Yield(*at, None if self.check("NEWLINE", ";", "}", "EOF") else self.expression())

    def stmt_break(self, at):
        return N.Break(*at)

    def stmt_continue(self, at):
        return N.Continue(*at)

    def stmt_throw(self, at):
        return N.Throw(*at, self.expression())

    def stmt_try(self, at):
        body, name, handler, final = self.block(), None, None, None
        mark = self.i
        self.skip_lines()
        if self.match("CATCH"):
            if self.check("IDENT"):
                name = self.advance().value
            handler = self.block()
            mark = self.i
            self.skip_lines()
        if self.match("FINALLY"):
            final = self.block()
        else:
            self.i = mark
        if handler is None and final is None:
            raise ParseError("'try' needs a 'catch' or 'finally'", *at)
        return N.Try(*at, body, name, handler, final)

    def stmt_import(self, at):
        names = alias = None
        if self.match("{"):
            names = self.nested(lambda: self.sequence("}", lambda: self.name().value))
            if not self.word("from"):
                raise self.error("Expected 'from' and a file name", hint='import { helper } from "tools.toast"')
            self.advance()
        path = self.expect("STRING", "a quoted .toast file name").value
        if names is None and self.word("as"):
            self.advance()
            alias = self.name().value
        return N.Import(*at, path, alias, names)

    def declaration(self, at):
        kind = self.advance().value
        name = self.expect("STRING", f"a quoted {kind} name").value
        self.expect("{", f"'{{' after the {kind} name")
        properties = []
        self.nesting += 1
        while not self.check("}"):
            key = self.name("a property name").value
            self.expect(":", f"':' after property '{key}'")
            if any(k == key for k, _ in properties):
                raise self.error(f"Property '{key}' appears twice")
            properties.append((key, self.expression()))
            self.match(",")
        self.nesting -= 1
        self.i += 1
        return N.Declare(*at, kind, name, properties)

    # --- expressions -------------------------------------------------------
    def expression(self):
        """Assignment is the loosest-binding expression and is right-associative."""
        left = self.ternary()
        token = self.cur()
        if token.kind == "=" or token.kind in AUGMENTED:
            if token.kind == "=" and isinstance(left, N.ListLit):
                left = self.unpack_target(left)
            elif not isinstance(left, (N.Name, N.Index, N.Member)) or getattr(left, "safe", False):
                raise self.error("That cannot be assigned to", hint="Use '==' to compare." if token.kind == "=" else None)
            self.advance()
            self.skip_newlines()
            value = self.expression()
            return N.Assign(left.line, left.column, left, None if token.kind == "=" else token.kind[:-1], value)
        return left

    def unpack_target(self, literal):
        for item in literal.items:
            if not isinstance(item, (N.Name, N.Index, N.Member)):
                raise ParseError("Only names, items and properties can be unpacked into", item.line, item.column)
        return literal

    def ternary(self):
        value = self.binary(0)
        if not self.no_ternary and self.check("IF"):
            token = self.advance()
            test = self.binary(0)
            self.expect("ELSE", "'else' to finish 'value if test else other'")
            return N.Ternary(token.line, token.column, test, value, self.ternary())
        return value

    def binary(self, minimum):
        left = self.unary()
        while True:
            mark = self.i
            if not self.nesting:             # a line may start with |>
                self.skip_newlines()
                if not self.check("|>"):
                    self.i = mark
            token = self.cur()
            op = token.kind
            precedence = PRECEDENCE.get(op, -1)
            if precedence < max(minimum, 1):
                self.i = mark
                return left
            if op == "NOT" and self.ahead().kind != "IN":
                return left
            at = (token.line, token.column)
            self.advance()
            if op == "IS":
                negate = bool(self.match("NOT"))
                type_name = self.advance().value if self.check("NULL", "FN") else self.name("a type name").value
                left = N.TypeTest(*at, left, type_name, negate)
                continue
            if op == "NOT":
                self.advance()
            self.skip_newlines()
            right = self.binary(precedence + (op != "**"))
            if op == "|>":
                left = self.pipe(at, left, right)
            elif op in ("AND", "OR", "??"):
                left = N.Logic(*at, op, left, right)
            elif op == "NOT":
                left = N.Unary(*at, "NOT", N.Binary(*at, "IN", left, right))
            else:
                if precedence == COMPARE and isinstance(left, N.Binary) and PRECEDENCE.get(left.op) == COMPARE and not getattr(self, "_grouped", None) is left:
                    raise ParseError("Comparisons cannot be chained", *at, "Write 'a < b and b < c'.")
                left = N.Binary(*at, op, left, right)

    def pipe(self, at, value, stage):
        if isinstance(stage, N.Call):
            return N.Call(stage.line, stage.column, stage.fn, [value, *stage.args], stage.kwargs)
        if isinstance(stage, N.MethodCall):
            return N.MethodCall(stage.line, stage.column, stage.obj, stage.name, [value, *stage.args], stage.kwargs, stage.safe)
        if isinstance(stage, (N.Name, N.Lambda, N.Member)):
            return N.Call(stage.line, stage.column, stage, [value], [])
        raise ParseError("'|>' needs a function on its right", *at, "For example: hosts |> filter(is_open) |> len")

    def unary(self):
        token = self.cur()
        at = (token.line, token.column)
        if token.kind == "NOT":
            self.advance()
            return N.Unary(*at, "NOT", self.binary(NOT))
        if token.kind in ("-", "~"):
            self.advance()
            value = self.binary(UNARY)
            if token.kind == "-" and isinstance(value, N.Literal) and type(value.value) in (int, float):
                return N.Literal(*at, -value.value)
            return N.Unary(*at, token.kind, value)
        return self.postfix(self.primary())

    def postfix(self, left):
        while True:
            mark = self.i
            if not self.nesting:             # a line may start with .method
                self.skip_newlines()
                if not self.check(".", "?."):
                    self.i = mark
            token = self.cur()
            at = (token.line, token.column)
            if token.kind == "(":
                self.advance()
                args, kwargs = self.arguments()
                left = N.Call(left.line, left.column, left, args, kwargs)
            elif token.kind == "[":
                self.advance()
                left = self.nested(lambda: self.subscript(at, left))
            elif token.kind in (".", "?."):
                self.advance()
                name = self.member_name()
                at, safe = (name.line, name.column), token.kind == "?."
                if self.match("("):
                    args, kwargs = self.arguments()
                    left = N.MethodCall(*at, left, name.value, args, kwargs, safe)
                else:
                    left = N.Member(*at, left, name.value, safe)
            else:
                return left

    def subscript(self, at, obj):
        start = None if self.check(":") else self.expression()
        if self.match(":"):
            stop = None if self.check("]") else self.expression()
            self.expect("]")
            return N.Slice(*at, obj, start, stop)
        self.expect("]")
        return N.Index(*at, obj, start)

    def arguments(self):
        args, kwargs = [], []

        def argument():
            token = self.cur()
            if token.kind == "IDENT" and self.ahead().kind == ":":
                self.advance(), self.advance()
                if any(k == token.value for k, _ in kwargs):
                    raise self.error(f"Argument '{token.value}' appears twice", token)
                kwargs.append((token.value, self.expression()))
            elif kwargs:
                raise self.error("Positional arguments must come before named ones")
            else:
                args.append(self.item())

        self.nested(lambda: self.sequence(")", argument))
        return args, kwargs

    def item(self):
        token = self.match("...")
        value = self.expression()
        return N.Spread(token.line, token.column, value) if token else value

    def primary(self):
        token = self.advance()
        at, kind = (token.line, token.column), token.kind
        if kind in ("NUMBER", "STRING"):
            return N.Literal(*at, token.value)
        if kind in ("TRUE", "FALSE", "NULL"):
            return N.Literal(*at, {"TRUE": True, "FALSE": False, "NULL": None}[kind])
        if kind == "FSTRING":
            return self.fstring(at, token.value)
        if kind == "IDENT":
            if not self.no_lambda and self.check("=>"):
                self.advance()
                return self.arrow(at, [N.Param(token.value)])
            return N.Name(*at, token.value)
        if kind == "(":
            if not self.no_lambda and self.arrow_follows():
                params = self.nested(lambda: self.parameters(")"))
                self.expect("=>")
                return self.arrow(at, params)

            def group():
                inner = self.expression()
                self.expect(")")
                return inner
            inner = self.nested(group)
            self._grouped = inner
            return inner
        if kind == "[":
            return self.nested(lambda: self.list_literal(at))
        if kind == "{":
            return self.nested(lambda: self.map_literal(at))
        if kind == "FN":
            self.expect("(")
            params = self.nested(lambda: self.parameters(")"))
            return N.Lambda(*at, "<anonymous>", params, self.function_body(), True)
        if kind == "MATCH":
            return self.match_expression(at)
        hint = "Toast has no ++ or +x; use x += 1." if kind == "+" else None
        raise self.error(f"Expected an expression, got {describe(token)}", token, hint)

    def arrow_follows(self):
        """After '(' : is this a parameter list, i.e. does '=>' follow its ')'?"""
        depth, i = 1, self.i
        while depth and self.t[i].kind != "EOF":
            depth += (self.t[i].kind in ("(", "[", "{")) - (self.t[i].kind in (")", "]", "}"))
            i += 1
        return self.t[i].kind == "=>" if not depth else False

    def arrow(self, at, params):
        self.skip_newlines()
        if self.check("{"):
            return N.Lambda(*at, "<anonymous>", params, self.function_body(), True)
        return N.Lambda(*at, "<anonymous>", params, self.expression(), False)

    def fstring(self, at, parts):
        out = []
        for part in parts:
            if isinstance(part, str):
                out.append(part)
                continue
            source, line, column, spec = part
            inner = Parser(Lexer(source, line, column).scan())
            inner.nesting, inner.in_function = 1, self.in_function
            value = inner.expression()
            if not inner.check("EOF"):
                raise inner.error(f"Unexpected {describe(inner.cur())} in an f-string")
            out.append((value, spec))
        return N.FString(*at, out)

    def comprehension(self):
        """`for names in iterable [if test]`; the FOR is already consumed."""
        names = self.loop_names()
        self.expect("IN", "'in'")
        saved, self.no_ternary = self.no_ternary, True
        iterable = self.expression()
        self.no_ternary = saved
        return names, iterable, self.expression() if self.match("IF") else None

    def list_literal(self, at):
        if self.match("]"):
            return N.ListLit(*at, [])
        first = self.item()
        if self.match("FOR"):
            parts = self.comprehension()
            self.expect("]")
            return N.ListComp(*at, first, *parts)
        items = [first]
        if self.match(","):
            items += self.sequence("]", self.item)
        else:
            self.expect("]", "',' or ']'")
        return N.ListLit(*at, items)

    def map_pair(self):
        token = self.cur()
        at = (token.line, token.column)
        if self.match("..."):
            return None, self.expression()
        following = self.ahead().kind
        if token.kind == "IDENT" and following in (",", "}"):       # {host} is {host: host}
            self.advance()
            return N.Literal(*at, token.value), N.Name(*at, token.value)
        if self.match("["):                                       # {[expression]: value}
            key = self.expression()
            self.expect("]")
        elif following == ":" and isinstance(token.value, str) and token.kind not in ("STRING", "FSTRING"):
            key = N.Literal(*at, self.advance().value)
        else:
            key = self.binary(0)
        self.expect(":", "':' after a map key")
        return key, self.expression()

    def map_literal(self, at):
        if self.match("}"):
            return N.MapLit(*at, [])
        first = self.map_pair()
        if first[0] is not None and self.match("FOR"):
            parts = self.comprehension()
            self.expect("}")
            return N.MapComp(*at, *first, *parts)
        pairs = [first]
        if self.match(","):
            pairs += self.sequence("}", self.map_pair)
        else:
            self.expect("}", "',' or '}'")
        return N.MapLit(*at, pairs)

    # --- match and patterns ------------------------------------------------
    def match_expression(self, at):
        subject = self.expression()
        self.expect("{", "'{' to begin the match arms")
        saved = self.nesting
        self.nesting = 0
        arms = []
        self.skip_lines()
        while not self.check("}"):
            pattern, guard = self.pattern(), None
            if self.match("IF"):
                flags = self.no_lambda, self.no_ternary
                self.no_lambda = self.no_ternary = True
                guard = self.expression()
                self.no_lambda, self.no_ternary = flags
            self.expect("=>", "'=>' after the pattern")
            self.skip_newlines()
            if self.check("{"):
                body = self.block()
            elif self.check("RETURN", "BREAK", "CONTINUE", "THROW") or self.word("burn"):
                token = self.cur()
                body = N.Block(token.line, token.column, [self.statement()])
            else:
                body = self.expression()
            arms.append((pattern, guard, body))
            if not self.check("}"):
                if not self.match(",", "NEWLINE", ";") and not isinstance(body, N.Block):
                    raise self.error(f"Expected a new line or ',' after a match arm, got {describe(self.cur())}")
                while self.match(",", "NEWLINE", ";"):
                    pass
        self.nesting = saved
        self.i += 1
        if not arms:
            raise ParseError("A match needs at least one arm", *at)
        return N.Match(*at, subject, arms)

    def pattern(self):
        first = self.simple_pattern()
        if not self.check("|"):
            return first
        options = [first]
        while self.match("|"):
            self.skip_newlines()
            options.append(self.simple_pattern())
        for option in options:
            if any(True for _ in bound_names(option)):
                raise ParseError("Alternatives joined with '|' cannot bind names", option.line, option.column)
        return N.POr(first.line, first.column, options)

    def simple_pattern(self):
        token = self.cur()
        at = (token.line, token.column)
        if token.kind in ("NUMBER", "STRING", "TRUE", "FALSE", "NULL", "-"):
            value = self.unary()
            if not isinstance(value, N.Literal):
                raise self.error("Patterns can only contain plain values", token)
            if self.match(".."):
                high = self.unary()
                if not (isinstance(high, N.Literal) and type(high.value) in (int, float) and type(value.value) in (int, float)):
                    raise self.error("A range pattern needs a number on both sides", token)
                return N.PRange(*at, value.value, high.value)
            return N.PLiteral(*at, value.value)
        if self.match("["):
            return self.nested(lambda: self.list_pattern(at))
        if self.match("{"):
            return self.nested(lambda: self.map_pattern(at, None))
        name = self.name("a pattern").value
        if self.check("{"):
            self.advance()
            return self.nested(lambda: self.map_pattern(at, name))
        type_name = None
        if self.match("IS"):
            type_name = self.advance().value if self.check("NULL") else self.name("a type name").value
        return N.PName(*at, None if name == "_" else name, type_name)

    def list_pattern(self, at):
        items, rest = [], None
        while not self.check("]"):
            if self.match("..."):
                rest = self.advance().value if self.check("IDENT") else ""
                rest = "" if rest == "_" else rest
                self.match(",")
                break
            items.append(self.pattern())
            if not self.match(","):
                break
        self.expect("]", "',' or ']' (a ...rest must come last)")
        return N.PList(*at, items, rest)

    def map_pattern(self, at, type_name):
        def pair():
            token = self.advance()
            if not isinstance(token.value, (str, int)) or token.kind in ("FSTRING", "NEWLINE") or not (token.kind in ("STRING", "NUMBER") or token.value.isidentifier()):
                raise self.error(f"Expected a key, got {describe(token)}", token)
            if self.match(":"):
                return token.value, self.pattern()
            if token.kind != "IDENT":
                raise self.error("Expected ':' and a pattern after this key", token)
            return token.value, N.PName(token.line, token.column, token.value, None)
        return N.PMap(*at, type_name, self.sequence("}", pair))


def bound_names(pattern):
    """Names a pattern introduces, in the order the matcher produces their values."""
    if isinstance(pattern, N.PName):
        if pattern.name is not None:
            yield pattern.name
    elif isinstance(pattern, N.PList):
        for item in pattern.items:
            yield from bound_names(item)
        if pattern.rest:
            yield pattern.rest
    elif isinstance(pattern, N.PMap):
        for _, item in pattern.pairs:
            yield from bound_names(item)
