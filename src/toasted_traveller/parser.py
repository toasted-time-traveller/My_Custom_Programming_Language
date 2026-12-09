from dataclasses import dataclass
from .errors import ParseError

@dataclass
class Node:
    kind: str
    value: object = None
    children: list = None
    line: int = 0
    column: int = 0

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
        if self.check('IDENT') and str(self.cur().value).lower() in ('target','scope','assessment'):
            declaration=self.advance(); declaration_kind=str(declaration.value).lower(); name=self.expect('STRING',f'Expected a quoted {declaration_kind} name')
            self.expect('{',f'Expected {{ after {declaration_kind} name')
            properties=[]; self.skip_lines()
            while not self.check('}','EOF'):
                key=self.cur()
                if key.kind != 'IDENT':
                    raise ParseError(f'Expected a property name at {key.line}:{key.column}')
                self.advance()
                self.expect(':',f'Expected : after property {key.value!r}')
                value=self.expression(); properties.append((key.value,value))
                if self.match(','): pass
                self.skip_lines()
            self.expect('}',f'Expected }} to close {declaration_kind} declaration')
            return Node('security_decl',declaration_kind,[name.value,properties],declaration.line,declaration.column)
        if self.match('LET','TOAST'):
            tok=self.expect('IDENT','Expected variable name'); name=tok.value
            self.expect('='); return Node('let',name,[self.expression()],tok.line,tok.column)
        if self.match('IF'):
            cond=self.expression(); yes=self.block(); no=None; self.skip_lines()
            if self.match('ELSE'):
                if self.match('IF'):
                    c=self.expression(); b=self.block(); no=Node('if',children=[c,b,None])
                else: no=self.block()
            return Node('if',children=[cond,yes,no])
        if self.match('WHILE'):
            cond=self.expression(); return Node('while',children=[cond,self.block()])
        if self.match('FOR'):
            name=self.expect('IDENT','Expected loop variable').value; self.expect('IN'); iterable=self.expression(); return Node('for',name,[iterable,self.block()])
        if self.match('FN'):
            name=self.expect('IDENT').value; self.expect('('); params=[]
            if not self.check(')'):
                params.append(self.expect('IDENT').value)
                while self.match(','): params.append(self.expect('IDENT').value)
            self.expect(')'); return Node('fn',name,[params,self.block()])
        if self.match('RETURN'):
            return Node('return',children=[None if self.check('NEWLINE',';','}') else self.expression()])
        if self.match('BREAK'): return Node('break')
        if self.match('CONTINUE'): return Node('continue')
        if self.check('{'): return self.block()
        return Node('expr',children=[self.expression()])
    def block(self):
        self.expect('{','Expected { to begin block'); out=[]; self.skip_lines()
        while not self.check('}','EOF'):
            out.append(self.statement()); self.skip_lines()
        self.expect('}','Expected } to close block'); return Node('block',children=out)
    PRECEDENCE={'OR':1,'AND':2,'==':3,'!=':3,'<':4,'>':4,'<=':4,'>=':4,'+':5,'-':5,'*':6,'/':6,'%':6}
    def expression(self,minp=0):
        tok=self.advance()
        if tok.kind in ('NUMBER','STRING'): left=Node('literal',tok.value,line=tok.line,column=tok.column)
        elif tok.kind in ('TRUE','FALSE','NULL'): left=Node('literal',{'TRUE':True,'FALSE':False,'NULL':None}[tok.kind],line=tok.line,column=tok.column)
        elif tok.kind=='IDENT': left=Node('var',tok.value,line=tok.line,column=tok.column)
        elif tok.kind in ('-','NOT'): left=Node('unary',tok.kind,[self.expression(7)],tok.line,tok.column)
        elif tok.kind=='(': left=self.expression(); self.expect(')')
        elif tok.kind=='[':
            vals=[]
            if not self.check(']'):
                vals.append(self.expression())
                while self.match(','): vals.append(self.expression())
            self.expect(']'); left=Node('list',children=vals,line=tok.line,column=tok.column)
        elif tok.kind=='{':
            pairs=[]
            if not self.check('}'):
                while True:
                    key=self.expression(); self.expect(':'); val=self.expression(); pairs.append((key,val))
                    if not self.match(','): break
            self.expect('}'); left=Node('map',children=pairs,line=tok.line,column=tok.column)
        else: raise ParseError(f"Expected expression, got {tok.kind} at {tok.line}:{tok.column}")
        while True:
            if self.check('['):
                self.advance(); index=self.expression(); self.expect(']'); left=Node('index',children=[left,index]); continue
            if self.check('.'):
                self.advance(); name=self.cur()
                if name.kind != 'IDENT':
                    raise ParseError(f'Expected property name after . at {name.line}:{name.column}')
                self.advance(); left=Node('member',name.value,[left],name.line,name.column); continue
            if self.check('('):
                self.advance(); args=[]
                if not self.check(')'):
                    args.append(self.expression())
                    while self.match(','): args.append(self.expression())
                self.expect(')'); left=Node('call',children=[left,*args]); continue
            if self.check('=') and minp<=0 and left.kind in ('var','index'):
                self.advance(); left=Node('assign',left.value,[left,self.expression()]) if left.kind=='index' else Node('assign',left.value,[self.expression()]); continue
            op=self.cur().kind; prec=self.PRECEDENCE.get(op,-1)
            if prec<minp: break
            self.advance(); right=self.expression(prec+1); left=Node('binary',op,[left,right])
        return left
