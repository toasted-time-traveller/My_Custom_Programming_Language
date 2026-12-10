"""Tree-walking Toast interpreter. No eval/exec and no Python builtins exposed to Toast."""
from __future__ import annotations
import math, random, json, pathlib
from .errors import RuntimeErrorTT, ReturnSignal, BreakSignal, ContinueSignal
from . import stdlib

class Environment:
    def __init__(self,parent=None): self.parent=parent; self.values={}
    def define(self,k,v): self.values[k]=v; return v
    def get(self,k):
        if k in self.values:return self.values[k]
        if self.parent:return self.parent.get(k)
        raise RuntimeErrorTT(f"Unknown name '{k}'")
    def assign(self,k,v):
        if k in self.values:self.values[k]=v; return v
        if self.parent:return self.parent.assign(k,v)
        raise RuntimeErrorTT(f"Cannot assign unknown name '{k}'")

class UserFunction:
    def __init__(self,name,params,body,closure): self.name=name; self.params=params; self.body=body; self.closure=closure
    def call(self,vm,args):
        if len(args)!=len(self.params): raise RuntimeErrorTT(f"{self.name} expects {len(self.params)} arguments, got {len(args)}")
        env=Environment(self.closure)
        for k,v in zip(self.params,args):env.define(k,v)
        try:vm.execute(self.body,env)
        except ReturnSignal as r:return r.value
        return None
    def __repr__(self):return f"<toast-fn {self.name}>"

class ToastModule(dict):
    """A read-only namespace from Toast's point of view."""
    def __init__(self,name,items):super().__init__(items);self.name=name

class Interpreter:
    def __init__(self,output=print,max_steps=100000,trace=False):
        self.output=output;self.max_steps=max_steps;self.steps=0;self.trace=trace;self.globals=Environment();self.journal=[];self.achievements=set();self.challenge_score=0;self.completed_challenges=set();self.nightmare_mode=False;self.journal_path=__import__('pathlib').Path('.toast-journal.json');self._load_journal();self._builtins()
    def tick(self,node=None):
        self.steps+=1
        if self.steps>self.max_steps:raise RuntimeErrorTT('Execution limit reached; possible infinite loop.')
        if self.trace and node is not None:self.output(f"[trace] {node.kind} @ {node.line}:{node.column}")
    def _load_journal(self):
        try:
            data=json.loads(self.journal_path.read_text(encoding='utf-8'));self.journal=list(data.get('journal',[]));self.achievements=set(data.get('achievements',[]))
        except (OSError,ValueError,TypeError):pass
    def _builtins(self):
        def normal_print(*values):self.output(' '.join(self.stringify(v) for v in values));return None
        def backwards_print(*values):
            text=' '.join(self.stringify(v) for v in values);self.output(text[::-1]);self.achievements.add('backwards-baker');return None
        def unwrap(value):return str(value)[::-1]
        def secret(key=''):
            key=str(key).lower()
            secrets_map={'crumb':'A crumb is never just a crumb. Follow the trail.','42':'The answer is 42. The question is still buffering.','tea':'Tea.exe loaded. Problems temporarily deferred.','traveller':'You are not lost. You are between checkpoints.','toast':'The toast was sentient. It chose the butter.'}
            if key in secrets_map:self.achievements.add('secret-finder');return secrets_map[key]
            return 'No secret crumb here. Keep exploring.'
        def remember(entry):self.journal.append(str(entry));return len(self.journal)
        def journal():return self.journal[:]
        def save_journal():
            try:self.journal_path.write_text(json.dumps({'journal':self.journal,'achievements':sorted(self.achievements)},indent=2),encoding='utf-8');return 'Journal saved.'
            except OSError as e:raise RuntimeErrorTT(f'Could not save journal: {e}')
        def award(name):self.achievements.add(str(name));return sorted(self.achievements)
        def taste(value):return self.type_name(value)
        def crumbs():return self.journal[:]
        def discard(name):
            if str(name) in self.globals.values:del self.globals.values[str(name)];return True
            return False
        def trace_toggle():self.trace=not self.trace;return self.trace
        def help_text():return 'Toast language: toast/let, fn, if/else, while, for/in, return, break, continue, lists, maps, indexing, modules. Modules: security, recon, web, password, exploit, privilege, forensics, network, stego, opsec, pentest, crypto, math, cube, logic, string, binary. Easter eggs: tnirp(), unwrap(), secret(), tea().'
        builtins={
          'print':normal_print,'tnirp':backwards_print,'unwrap':unwrap,'decode':unwrap,'encode':lambda s:str(s)[::-1],
          'str':self.stringify,'int':self.to_int,'float':self.to_float,'bool':self.truthy,'type':self.type_name,
          'len':self.safe_len,'range':self.safe_range,'abs':abs,'min':min,'max':max,'sum':sum,'round':round,
          'sqrt':math.sqrt,'factorial':stdlib.safe_factorial,'is_prime':stdlib.is_prime,'factors':stdlib.factors,
          'rot':stdlib.rot,'caesar':stdlib.caesar,'hash':stdlib.sha256,'to_hex':stdlib.hex_encode,'from_hex':stdlib.hex_decode,
          'to_binary':stdlib.binary_encode,'from_binary':stdlib.binary_decode,'morse':stdlib.morse,'morse_decode':stdlib.morse_decode,
          'cube_check':lambda s:stdlib.cube_apply(s),'cube_apply':stdlib.cube_apply,'scan_lab':stdlib.lab_scan,'port_status':lambda p:stdlib.lab_port('training-web',p),
          'hint':self.hint,'help':help_text,'random_int':self.random_int,'join':lambda xs,sep='':str(sep).join(map(self.stringify,xs)),
          'split':lambda s,sep=None:str(s).split(sep),'contains':lambda a,b:b in a,'easter_egg':secret,'secret':secret,'tea':lambda:'Tea.exe loaded. Problems temporarily deferred.',
          'crumb':remember,'crumbs':crumbs,'journal':journal,'save_journal':save_journal,'award':award,'achievements':lambda:sorted(self.achievements),'taste':taste,'discard':discard,'trace':trace_toggle,
          'assert':self.assertion,'assert_equal':self.assert_equal,
        }
        for name,items in stdlib.standard_library().items():
            if name=='pentest':
                items=dict(items)
                def submit_challenge(challenge_id,answer):
                    result=stdlib.lab_submit(challenge_id,answer)
                    if result['correct'] and challenge_id not in self.completed_challenges:
                        self.completed_challenges.add(challenge_id);result['points_awarded'] *= (2 if self.nightmare_mode else 1);self.challenge_score+=result['points_awarded'];self.achievements.add('lab-graduate')
                    elif result['correct']:
                        result['points_awarded']=0;result['message']='Already completed — no extra points.'
                    result['total_score']=self.challenge_score;result['completed']=sorted(self.completed_challenges)
                    return result
                items['submit']=submit_challenge;items['score']=lambda:self.challenge_score;items['completed']=lambda:sorted(self.completed_challenges)
                items['oracle']=stdlib.oracle_hint
                items['labyrinth']=lambda:[x for x in stdlib.labyrinth_order() if x not in self.completed_challenges]
                def nightmare():
                    self.nightmare_mode=True;self.achievements.add('nightmare-awakened');return 'Nightmare mode enabled. Advanced challenge rewards are doubled.'
                items['nightmare']=nightmare
            builtins[name]=ToastModule(name,items)
        # Toast 0.5.0 reconnaissance and web-security namespaces.
        from .security_core import recon as recon_tools
        recon_items = dict(stdlib.standard_library()['recon'])
        recon_items.update({
            'dns_lookup': recon_tools.dns_lookup,
            'tls_inspect': recon_tools.tls_inspect,
            'parse_nmap_xml': __import__('toasted_traveller.security_core.legacy', fromlist=['parse_nmap_xml']).parse_nmap_xml,
        })
        builtins['recon'] = ToastModule('recon', recon_items)
        builtins['web'] = ToastModule('web', {
            'headers': stdlib.standard_library()['web']['headers'],
            'review': stdlib.standard_library()['web']['review'],
            'url_review': recon_tools.url_review,
            'cookie_review': recon_tools.cookie_review,
            'openapi_review': recon_tools.openapi_review,
            'parse_burp_xml': stdlib.standard_library()['web']['parse_burp_xml'],
        })
        for k,v in builtins.items():self.globals.define(k,v)
    @staticmethod
    def stringify(v):
        if v is None:return 'null'
        if v is True:return 'true'
        if v is False:return 'false'
        if isinstance(v,dict):return '{'+', '.join(f'{k}: {Interpreter.stringify(x)}' for k,x in v.items())+'}'
        if isinstance(v,list):return '['+', '.join(Interpreter.stringify(x) for x in v)+']'
        return str(v)
    @staticmethod
    def type_name(v):
        if v is None:return 'null'
        if isinstance(v,bool):return 'boolean'
        if isinstance(v,(int,float)):return 'number'
        if isinstance(v,str):return 'string'
        if isinstance(v,list):return 'list'
        if isinstance(v,dict):return 'map'
        if isinstance(v,UserFunction):return 'function'
        return 'native'
    @staticmethod
    def to_int(v):
        if isinstance(v,bool):return int(v)
        try:return int(v)
        except (ValueError,TypeError):raise RuntimeErrorTT(f'Cannot convert {v!r} to number')
    @staticmethod
    def to_float(v):
        try:return float(v)
        except (ValueError,TypeError):raise RuntimeErrorTT(f'Cannot convert {v!r} to number')
    @staticmethod
    def truthy(v):return not (v is None or v is False or v==0 or v=='')
    @staticmethod
    def safe_len(v):
        if not isinstance(v,(str,list,dict)):raise RuntimeErrorTT('len() expects a string, list or map')
        return len(v)
    @staticmethod
    def safe_range(*args):
        if not 1<=len(args)<=3:raise RuntimeErrorTT('range() expects 1 to 3 arguments')
        vals=[Interpreter.to_int(x) for x in args]
        r=range(*vals)
        if len(r)>100000:raise RuntimeErrorTT('range() is limited to 100,000 items')
        return list(r)
    @staticmethod
    def random_int(a,b):
        a,b=int(a),int(b)
        if b-a>10**9:raise RuntimeErrorTT('Random range is too large')
        return random.randint(a,b)
    @staticmethod
    def hint(topic=''):
        return {'cube':'Use face turns U R F D L B. A turn followed by its inverse cancels.','crypto':'ROT13 is its own inverse. Try crypto.rot(text, 13).','logic':'Split a complicated condition into named boolean values.','pentest':'Use pentest.scan("training-web"); this is a local simulation and sends no packets.'}.get(str(topic).lower(),'Try help() or inspect the module names.')
    @staticmethod
    def assertion(value,message='Assertion failed'):
        if not Interpreter.truthy(value):raise RuntimeErrorTT(str(message))
        return True
    @staticmethod
    def assert_equal(a,b,message='Values are not equal'):
        if a!=b:raise RuntimeErrorTT(f'{message}: {a!r} != {b!r}')
        return True
    def run(self,tree):
        self.steps=0
        try:self.execute(tree,self.globals)
        except (ReturnSignal,BreakSignal,ContinueSignal):raise RuntimeErrorTT('Control statement used outside its valid context.')
    def execute(self,node,env):
        self.tick(node);k=node.kind
        if k=='block':
            for s in node.children:self.execute(s,env)
        elif k=='let':env.define(node.value,self.evaluate(node.children[0],env))
        elif k=='expr':self.evaluate(node.children[0],env)
        elif k=='if':
            if self.truthy(self.evaluate(node.children[0],env)):self.execute(node.children[1],Environment(env))
            elif node.children[2]:self.execute(node.children[2],Environment(env))
        elif k=='while':
            while self.truthy(self.evaluate(node.children[0],env)):
                self.tick(node)
                try:self.execute(node.children[1],Environment(env))
                except ContinueSignal:continue
                except BreakSignal:break
        elif k=='for':
            iterable=self.evaluate(node.children[0],env)
            if not isinstance(iterable,(list,str,dict)):raise RuntimeErrorTT('for/in expects a list, string or map')
            for item in (iterable.keys() if isinstance(iterable,dict) else iterable):
                self.tick(node);loop_env=Environment(env);loop_env.define(node.value,item)
                try:self.execute(node.children[1],loop_env)
                except ContinueSignal:continue
                except BreakSignal:break
        elif k=='security_decl':
            from . import security as sec
            declaration=node.value; name=node.children[0]
            properties={key:self.evaluate(value,env) for key,value in node.children[1]}
            if declaration=='target':
                if 'address' not in properties: raise RuntimeErrorTT(f"Target {name!r} requires an address property")
                try: record=sec.target(name,properties['address'],properties.get('description',''))
                except Exception as exc: raise RuntimeErrorTT(str(exc)) from exc
                env.define(name,record); env.define(f'target_{name}',record)
                self.output(f"[toast] Target registered: {name} ({record['address']})")
            elif declaration=='scope':
                allowed=properties.get('allow',properties.get('allowed',[]))
                try: record=sec.scope(name,allowed,properties.get('authorised',False),properties.get('notes',''),properties.get('deny',properties.get('denied',[])))
                except Exception as exc: raise RuntimeErrorTT(str(exc)) from exc
                env.define(name,record); env.define(f'scope_{name}',record)
                self.output(f"[toast] Scope registered: {name} ({len(record['allowed'])} allow entries, {len(record.get('denied',[]))} deny entries)")
            elif declaration=='assessment':
                target_name=properties.get('target'); scope_name=properties.get('scope')
                if not isinstance(target_name,str) or not isinstance(scope_name,str): raise RuntimeErrorTT('Assessment requires quoted target and scope names')
                try: target_record=env.get(target_name); scope_record=env.get(scope_name)
                except RuntimeErrorTT as exc: raise RuntimeErrorTT(f'Assessment references an unknown target or scope: {exc}') from exc
                try: record=sec.create_assessment(name,target_record,scope_record,properties.get('notes',''))
                except Exception as exc: raise RuntimeErrorTT(str(exc)) from exc
                env.define(f'assessment_{name}',record); env.define('last_assessment',record)
                self.output(f"[toast] Assessment created: {name} [{record['id']}]")
        elif k=='fn':env.define(node.value,UserFunction(node.value,node.children[0],node.children[1],env))
        elif k=='return':raise ReturnSignal(self.evaluate(node.children[0],env) if node.children[0] else None)
        elif k=='break':raise BreakSignal()
        elif k=='continue':raise ContinueSignal()
    def evaluate(self,node,env):
        self.tick(node);k=node.kind
        if k=='literal':return node.value
        if k=='var':return env.get(node.value)
        if k=='list':return [self.evaluate(x,env) for x in node.children]
        if k=='map':
            out={}
            for key,val in node.children:
                k1=self.evaluate(key,env)
                if not isinstance(k1,(str,int,float,bool)):raise RuntimeErrorTT('Map keys must be strings or numbers')
                out[k1]=self.evaluate(val,env)
            return out
        if k=='member':
            obj=self.evaluate(node.children[0],env)
            if not isinstance(obj,ToastModule):raise RuntimeErrorTT('Properties are available only on Toast standard-library modules')
            if node.value not in obj:raise RuntimeErrorTT(f"Module {obj.name} has no member '{node.value}'")
            return obj[node.value]
        if k=='index':
            obj=self.evaluate(node.children[0],env);idx=self.evaluate(node.children[1],env)
            try:return obj[idx]
            except (KeyError,IndexError,TypeError) as e:raise RuntimeErrorTT(f'Index error: {e}')
        if k=='assign':
            value=self.evaluate(node.children[-1],env)
            if node.children[0].kind=='index':
                obj=self.evaluate(node.children[0].children[0],env);idx=self.evaluate(node.children[0].children[1],env)
                if not isinstance(obj,(list,dict)):raise RuntimeErrorTT('Only lists and maps can be indexed for assignment')
                try:obj[idx]=value
                except (KeyError,IndexError,TypeError) as e:raise RuntimeErrorTT(f'Assignment error: {e}')
                return value
            return env.assign(node.value,value)
        if k=='unary':
            v=self.evaluate(node.children[0],env)
            if node.value=='-':
                if not isinstance(v,(int,float)) or isinstance(v,bool):raise RuntimeErrorTT('Unary - expects a number')
                return -v
            return not self.truthy(v)
        if k=='binary':
            a=self.evaluate(node.children[0],env);op=node.value
            if op=='AND':return self.truthy(a) and self.truthy(self.evaluate(node.children[1],env))
            if op=='OR':return self.truthy(a) or self.truthy(self.evaluate(node.children[1],env))
            b=self.evaluate(node.children[1],env)
            try:
                if op=='+':
                    if type(a) is type(b) and isinstance(a,(str,list)):return a+b
                    if isinstance(a,(int,float)) and not isinstance(a,bool) and isinstance(b,(int,float)) and not isinstance(b,bool):return a+b
                    raise RuntimeErrorTT('+ expects two numbers, two strings or two lists')
                if op in ('-','*','/','%'):
                    if not all(isinstance(x,(int,float)) and not isinstance(x,bool) for x in (a,b)):raise RuntimeErrorTT(f'{op} expects numbers')
                    return {'-':lambda:a-b,'*':lambda:a*b,'/':lambda:a/b,'%':lambda:a%b}[op]()
                return {'==':lambda:a==b,'!=':lambda:a!=b,'<':lambda:a<b,'>':lambda:a>b,'<=':lambda:a<=b,'>=':lambda:a>=b}[op]()
            except (TypeError,ZeroDivisionError) as e:raise RuntimeErrorTT(str(e))
        if k=='call':
            fn=self.evaluate(node.children[0],env);args=[self.evaluate(x,env) for x in node.children[1:]]
            if isinstance(fn,UserFunction):return fn.call(self,args)
            if callable(fn):
                try:return fn(*args)
                except RuntimeErrorTT:raise
                except Exception as e:raise RuntimeErrorTT(f'Built-in error: {e}')
            raise RuntimeErrorTT('That value cannot be called')
        raise RuntimeErrorTT(f'Unknown expression node: {k}')
