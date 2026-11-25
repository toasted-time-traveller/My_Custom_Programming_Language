from dataclasses import dataclass
from .errors import ParseError

@dataclass
class Node:
    kind: str
    value: object = None
    children: list = None
    line: int = 0

class Parser:
    def __init__(self,tokens): self.t=tokens; self.i=0
    def cur(self): return self.t[self.i]
    def check(self,*k): return self.cur().kind in k
    def advance(self): tok=self.cur(); self.i+=1; return tok
    def match(self,*k):
        if self.check(*k): return self.advance()
        return None
    def expect(self,k,msg=None):
        if not self.check(k):
            t=self.cur(); raise ParseError(msg or f"Expected {k}, got {t.kind} at {t.line}:{t.column}")
        return self.advance()
    def skip_lines(self):
        while self.match('NEWLINE',';'): pass
    def parse(self):
        out=[]; self.skip_lines()
        while not self.check('EOF'):
            out.append(self.statement()); self.skip_lines()
        return Node('block',children=out)
    def statement(self):
        if self.match('LET'):
            name=self.expect('IDENT','Expected variable name').value; self.expect('='); e=self.expression(); return Node('let',name,[e])
        if self.match('IF'):
            cond=self.expression(); yes=self.block(); no=None
            self.skip_lines()
            if self.match('ELSE'):
                if self.match('IF'):
                    c=self.expression(); b=self.block(); no=Node('if',children=[c,b,None])
                else: no=self.block()
            return Node('if',children=[cond,yes,no])
        if self.match('WHILE'):
            cond=self.expression(); return Node('while',children=[cond,self.block()])
        if self.match('FN'):
            name=self.expect('IDENT').value; self.expect('('); params=[]
            if not self.check(')'):
                params.append(self.expect('IDENT').value)
                while self.match(','): params.append(self.expect('IDENT').value)
            self.expect(')'); body=self.block(); return Node('fn',name,[params,body])
        if self.match('RETURN'):
            return Node('return',children=[None if self.check('NEWLINE',';','}') else self.expression()])
        if self.match('BREAK'): return Node('break')
        if self.match('CONTINUE'): return Node('continue')
        if self.check('{'): return self.block()
        expr=self.expression(); return Node('expr',children=[expr])
    def block(self):
        self.expect('{','Expected { to begin block'); out=[]; self.skip_lines()
        while not self.check('}','EOF'):
            out.append(self.statement()); self.skip_lines()
        self.expect('}','Expected } to close block'); return Node('block',children=out)
    PRECEDENCE={'OR':1,'AND':2,'==':3,'!=':3,'<':4,'>':4,'<=':4,'>=':4,'+':5,'-':5,'*':6,'/':6,'%':6}
    def expression(self,minp=0):
        tok=self.advance()
        if tok.kind in ('NUMBER','STRING'): left=Node('literal',tok.value,line=tok.line)
        elif tok.kind in ('TRUE','FALSE','NULL'): left=Node('literal',{'TRUE':True,'FALSE':False,'NULL':None}[tok.kind])
        elif tok.kind=='IDENT': left=Node('var',tok.value)
        elif tok.kind in ('-','NOT'): left=Node('unary',tok.kind,[self.expression(7)])
        elif tok.kind=='(': left=self.expression(); self.expect(')')
        elif tok.kind=='[':
            vals=[]
            if not self.check(']'):
                vals.append(self.expression())
                while self.match(','): vals.append(self.expression())
            self.expect(']'); left=Node('list',children=vals)
        else: raise ParseError(f"Expected expression, got {tok.kind} at {tok.line}:{tok.column}")
        while True:
            if self.check('['):
                self.advance(); index=self.expression(); self.expect(']'); left=Node('index',children=[left,index]); continue
            if self.check('('):
                self.advance(); args=[]
                if not self.check(')'):
                    args.append(self.expression())
                    while self.match(','): args.append(self.expression())
                self.expect(')'); left=Node('call',children=[left,*args]); continue
            if self.check('=') and minp<=0 and left.kind=='var':
                self.advance(); left=Node('assign',left.value,[self.expression()]); continue
            op=self.cur().kind; prec=self.PRECEDENCE.get(op,-1)
            if prec<minp: break
            self.advance(); right=self.expression(prec+1); left=Node('binary',op,[left,right])
        return left
