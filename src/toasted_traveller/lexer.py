from dataclasses import dataclass
from .errors import LexError

@dataclass
class Token:
    kind: str
    value: object
    line: int
    column: int

KEYWORDS = {w.upper(): ('FN' if w == 'bake' else w.upper()) for w in ('let','toast','if','else','while','for','in','fn','bake','return','true','false','null','and','or','not','break','continue')}

class Lexer:
    def __init__(self, source):
        self.source, self.i, self.line, self.col = source, 0, 1, 1
        self.tokens = []

    def peek(self, n=0):
        p = self.i + n
        return self.source[p] if p < len(self.source) else '\0'

    def advance(self):
        c = self.peek(); self.i += 1
        if c == '\n': self.line += 1; self.col = 1
        else: self.col += 1
        return c

    def add(self, kind, value, line, col): self.tokens.append(Token(kind, value, line, col))

    def scan(self):
        while self.peek() != '\0':
            c = self.peek()
            if c in ' \r\t': self.advance(); continue
            if c == '\n':
                line,col=self.line,self.col; self.advance(); self.add('NEWLINE','\n',line,col); continue
            if c == '#':
                while self.peek() not in ('\n','\0'): self.advance()
                continue
            line,col=self.line,self.col
            if c.isdigit(): self.number(line,col); continue
            if c.isalpha() or c == '_': self.identifier(line,col); continue
            if c in ('"', "'"): self.string(line,col); continue
            two=c+self.peek(1)
            if two in ('==','!=','<=','>=','->'):
                self.advance(); self.advance(); self.add(two,two,line,col); continue
            if c in '+-*/%(){}[],;=<>.:':
                self.advance(); self.add(c,c,line,col); continue
            raise LexError(f"Unexpected character {c!r} at {line}:{col}")
        self.add('EOF',None,self.line,self.col)
        return self.tokens

    def number(self,line,col):
        start=self.i
        while self.peek().isdigit(): self.advance()
        if self.peek()=='.' and self.peek(1).isdigit():
            self.advance()
            while self.peek().isdigit(): self.advance()
        raw=self.source[start:self.i]
        self.add('NUMBER', float(raw) if '.' in raw else int(raw),line,col)

    def identifier(self,line,col):
        start=self.i
        while self.peek().isalnum() or self.peek()=='_': self.advance()
        raw=self.source[start:self.i]
        self.add(KEYWORDS.get(raw.upper(),'IDENT'),raw,line,col)

    def string(self,line,col):
        quote=self.advance(); out=[]
        while self.peek() not in (quote,'\0'):
            c=self.advance()
            if c=='\\':
                esc=self.advance(); mapping={'n':'\n','t':'\t','r':'\r','\\':'\\','"':'"',"'":"'"}
                if esc not in mapping: raise LexError(f"Unknown escape \\{esc} at {self.line}:{self.col}")
                out.append(mapping[esc])
            else: out.append(c)
        if self.peek()=='\0': raise LexError(f"Unterminated string at {line}:{col}")
        self.advance(); self.add('STRING',''.join(out),line,col)
