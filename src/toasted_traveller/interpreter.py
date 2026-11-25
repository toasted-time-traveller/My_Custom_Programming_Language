import hashlib, math, random, string
from .errors import RuntimeErrorTT, ReturnSignal, BreakSignal, ContinueSignal

class Environment:
    def __init__(self,parent=None): self.parent=parent; self.values={}
    def define(self,k,v): self.values[k]=v; return v
    def get(self,k):
        if k in self.values: return self.values[k]
        if self.parent: return self.parent.get(k)
        raise RuntimeErrorTT(f"Unknown name: {k}")
    def assign(self,k,v):
        if k in self.values: self.values[k]=v; return v
        if self.parent: return self.parent.assign(k,v)
        raise RuntimeErrorTT(f"Cannot assign unknown name: {k}")

class UserFunction:
    def __init__(self,name,params,body,closure): self.name=name; self.params=params; self.body=body; self.closure=closure
    def call(self,vm,args):
        if len(args)!=len(self.params): raise RuntimeErrorTT(f"{self.name} expects {len(self.params)} arguments, got {len(args)}")
        env=Environment(self.closure)
        for k,v in zip(self.params,args): env.define(k,v)
        try: vm.execute(self.body,env)
        except ReturnSignal as r: return r.value
        return None
    def __repr__(self): return f"<fn {self.name}>"

class Interpreter:
    def __init__(self, output=print, max_steps=100000):
        self.output=output; self.max_steps=max_steps; self.steps=0; self.globals=Environment(); self._builtins()
    def tick(self):
        self.steps+=1
        if self.steps>self.max_steps: raise RuntimeErrorTT('Execution limit reached (possible infinite loop).')
    def _builtins(self):
        b={
          'decode':lambda s: str(s)[::-1], 'encode':lambda s: str(s)[::-1],
          'rot':lambda s,n=13: self._rot(str(s),int(n)),
          'caesar':lambda s,n=3: self._caesar(str(s),int(n)),
          'hash':lambda s: hashlib.sha256(str(s).encode()).hexdigest(),
          'len':len,'str':str,'int':int,'float':float,'abs':abs,'min':min,'max':max,'sum':sum,
          'round':round,'sqrt':math.sqrt,'factorial':math.factorial,'is_prime':self._prime,
          'factors':self._factors,'range':lambda *a:list(range(*map(int,a))),
          'cube_check':self._cube_check,'cube_apply':self._cube_apply,
          'scan_lab':self._scan_lab,'port_status':self._port_status,
          'hint':self._hint,'help':self._help,'type':lambda x: type(x).__name__,
          'random_int':lambda a,b:random.randint(int(a),int(b)),
          'join':lambda xs,sep='':str(sep).join(map(str,xs)),
          'split':lambda s,sep=None:str(s).split(sep),
          'contains':lambda a,b:b in a,
          'to_hex':lambda s:str(s).encode().hex(),
          'from_hex':lambda s:bytes.fromhex(str(s)).decode(),
          'to_binary':lambda n:format(int(n),'b'),
          'from_binary':lambda s:int(str(s),2),
          'morse':self._morse,
          'easter_egg':self._easter_egg,
          'tea':lambda:'Tea.exe loaded. Problems temporarily deferred.',
        }
        for k,v in b.items(): self.globals.define(k,v)
    @staticmethod
    def _rot(s,n):
        n%=26; out=''
        for c in s:
            if c.isalpha():
                base=ord('A') if c.isupper() else ord('a'); out+=chr((ord(c)-base+n)%26+base)
            else: out+=c
        return out
    @staticmethod
    def _caesar(s,n): return Interpreter._rot(s,n)
    @staticmethod
    def _prime(n):
        n=int(n)
        if n<2:return False
        return all(n%d for d in range(2,int(math.sqrt(n))+1))
    @staticmethod
    def _factors(n):
        n=int(n)
        if n==0: raise RuntimeErrorTT('Zero has infinitely many divisors.')
        out=[]
        for i in range(1,abs(n)+1):
            if n%i==0: out.append(i)
        return out
    @staticmethod
    def _morse(text):
        table={'A':'.-','B':'-...','C':'-.-.','D':'-..','E':'.','F':'..-.','G':'--.','H':'....','I':'..','J':'.---','K':'-.-','L':'.-..','M':'--','N':'-.','O':'---','P':'.--.','Q':'--.-','R':'.-.','S':'...','T':'-','U':'..-','V':'...-','W':'.--','X':'-..-','Y':'-.--','Z':'--..','0':'-----','1':'.----','2':'..---','3':'...--','4':'....-','5':'.....','6':'-....','7':'--...','8':'---..','9':'----.'}
        return ' / '.join(' '.join(table[c] for c in word if c in table) for word in str(text).upper().split())
    @staticmethod
    def _easter_egg(key):
        if str(key).lower()=='crumb': return 'You found the crumb trail. The real treasure was the bugs we fixed along the way.'
        return 'No secret crumb here. Keep exploring.'
    @staticmethod
    def _cube_check(moves):
        # A move followed by its inverse cancels; this checks sequence syntax and net identity only.
        tokens=str(moves).upper().split(); valid={'R','L','U','D','F','B','M','E','S','X','Y','Z'}
        for m in tokens:
            if not m.rstrip("2'") in valid or len(m)>2: return {'valid':False,'reason':f'Unknown move: {m}'}
        stack=[]
        for m in tokens:
            face=m[0]; suffix=m[1:] if len(m)>1 else ''
            inverse=face+("'" if suffix=='' else '' if suffix=="'" else '2')
            if stack and stack[-1]==inverse: stack.pop()
            else: stack.append(m)
        return {'valid':True,'moves':len(tokens),'reduced':stack,'solved_by_cancellation':not stack}
    @staticmethod
    def _cube_apply(moves): return Interpreter._cube_check(moves)
    @staticmethod
    def _scan_lab(target='192.0.2.10'):
        # Documentation-only RFC 5737 lab target; no packets are sent.
        return {'target':str(target),'mode':'SIMULATION','open':[22,80,443], 'filtered':[8080], 'closed':[21,23], 'note':'Illustrative result only; no network activity occurred.'}
    @staticmethod
    def _port_status(port):
        p=int(port); return {22:'open (simulated SSH)',80:'open (simulated HTTP)',443:'open (simulated HTTPS)',8080:'filtered (simulated)'}.get(p,'closed (simulated)')
    @staticmethod
    def _hint(topic=''):
        hints={'cube':'A move followed by its inverse cancels: R R\'','crypto':'ROT13 is its own inverse. Try decode(rot(text, 13)).','logic':'Break a large condition into named boolean variables.','pentest':'Use scan_lab() for a deliberately simulated scan; it never touches a network.'}
        return hints.get(str(topic).lower(),'Try help() for the built-in function list.')
    @staticmethod
    def _help():
        return 'Built-ins: decode, encode, rot, caesar, hash, to_hex, from_hex, to_binary, from_binary, morse, len, str, int, float, abs, min, max, sum, round, sqrt, factorial, is_prime, factors, range, cube_check, cube_apply, scan_lab, port_status, hint, easter_egg, tea, type, random_int, join, split, contains. Output: tnirp(value) [the name is reversed print].'
    def run(self,tree):
        self.steps=0
        try: self.execute(tree,self.globals)
        except (ReturnSignal,BreakSignal,ContinueSignal): raise RuntimeErrorTT('Control statement used outside its valid context.')
    def execute(self,node,env):
        self.tick(); k=node.kind
        if k=='block':
            for s in node.children: self.execute(s,env)
        elif k=='let': env.define(node.value,self.evaluate(node.children[0],env))
        elif k=='expr': self.evaluate(node.children[0],env)
        elif k=='if':
            if self.evaluate(node.children[0],env): self.execute(node.children[1],Environment(env))
            elif node.children[2]: self.execute(node.children[2],Environment(env))
        elif k=='while':
            while self.evaluate(node.children[0],env):
                self.tick()
                try:self.execute(node.children[1],Environment(env))
                except ContinueSignal:continue
                except BreakSignal:break
        elif k=='fn': env.define(node.value,UserFunction(node.value,node.children[0],node.children[1],env))
        elif k=='return': raise ReturnSignal(self.evaluate(node.children[0],env) if node.children[0] else None)
        elif k=='break': raise BreakSignal()
        elif k=='continue': raise ContinueSignal()
    def evaluate(self,node,env):
        self.tick(); k=node.kind
        if k=='literal': return node.value
        if k=='var':
            # The deliberately scrambled output function resolves only at runtime.
            if node.value=='tnirp': return self.output
            return env.get(node.value)
        if k=='list': return [self.evaluate(x,env) for x in node.children]
        if k=='index':
            obj=self.evaluate(node.children[0],env); idx=self.evaluate(node.children[1],env)
            try: return obj[idx]
            except (KeyError,IndexError,TypeError) as e: raise RuntimeErrorTT(f'Index error: {e}')
        if k=='assign': return env.assign(node.value,self.evaluate(node.children[0],env))
        if k=='unary':
            v=self.evaluate(node.children[0],env)
            if node.value=='-': return -v
            return not v
        if k=='binary':
            a=self.evaluate(node.children[0],env)
            if node.value=='AND': return bool(a) and bool(self.evaluate(node.children[1],env))
            if node.value=='OR': return bool(a) or bool(self.evaluate(node.children[1],env))
            b=self.evaluate(node.children[1],env); op=node.value
            try:
                return {'+':lambda:a+b,'-':lambda:a-b,'*':lambda:a*b,'/':lambda:a/b,'%':lambda:a%b,
                  '==':lambda:a==b,'!=':lambda:a!=b,'<':lambda:a<b,'>':lambda:a>b,'<=':lambda:a<=b,'>=':lambda:a>=b}[op]()
            except (TypeError,ZeroDivisionError) as e: raise RuntimeErrorTT(str(e))
        if k=='call':
            fn=self.evaluate(node.children[0],env); args=[self.evaluate(x,env) for x in node.children[1:]]
            if isinstance(fn,UserFunction): return fn.call(self,args)
            if callable(fn):
                try:return fn(*args)
                except RuntimeErrorTT: raise
                except Exception as e: raise RuntimeErrorTT(f'Built-in error: {e}')
            raise RuntimeErrorTT('That value cannot be called.')
        raise RuntimeErrorTT(f'Unknown expression node: {k}')
