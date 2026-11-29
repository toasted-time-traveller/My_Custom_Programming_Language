"""Toast standard library. Pure Python implementation; Toast-facing APIs are language-level values."""
from __future__ import annotations
import base64, hashlib, hmac, itertools, math, random, secrets, string, urllib.parse

MORSE = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", [".-","-...","-.-.","-..",".","..-.","--.","....","..",".---","-.-",".-..","--","-.","---",".--.","--.-",".-.","...","-","..-","...-",".--","-..-","-.--","--..","-----",".----","..---","...--","....-",".....","-....","--...","---..","----."]))

# --- Classical cryptography and encodings ---
def rot(text, shift=13):
    shift=int(shift)%26; out=[]
    for c in str(text):
        if c.isascii() and c.isalpha():
            base=65 if c.isupper() else 97; out.append(chr((ord(c)-base+shift)%26+base))
        else: out.append(c)
    return ''.join(out)
def caesar(text, shift=3): return rot(text, shift)
def atbash(text): return ''.join(chr((155-ord(c)) if c.isascii() and c.isupper() else (219-ord(c)) if c.isascii() and c.islower() else c) for c in str(text))
def vigenere(text, key, decrypt=False):
    key=[ord(c.lower())-97 for c in str(key) if c.isascii() and c.isalpha()]
    if not key: raise ValueError('Vigenere key must contain at least one ASCII letter')
    out=[]; j=0
    for c in str(text):
        if c.isascii() and c.isalpha():
            base=65 if c.isupper() else 97; shift=key[j%len(key)]*(-1 if decrypt else 1); out.append(chr((ord(c)-base+shift)%26+base)); j+=1
        else: out.append(c)
    return ''.join(out)
def xor_text(text, key):
    k=str(key).encode(); data=str(text).encode()
    if not k: raise ValueError('XOR key cannot be empty')
    return bytes(b ^ k[i%len(k)] for i,b in enumerate(data)).hex()
def xor_hex(data_hex, key):
    data=bytes.fromhex(str(data_hex)); k=str(key).encode()
    if not k: raise ValueError('XOR key cannot be empty')
    return bytes(b ^ k[i%len(k)] for i,b in enumerate(data)).decode(errors='replace')
def b64encode(s): return base64.b64encode(str(s).encode()).decode()
def b64decode(s): return base64.b64decode(str(s),validate=True).decode()
def b32encode(s): return base64.b32encode(str(s).encode()).decode()
def b32decode(s): return base64.b32decode(str(s),casefold=True).decode()
def url_encode(s): return urllib.parse.quote(str(s), safe='')
def url_decode(s): return urllib.parse.unquote(str(s))
def hex_encode(s): return str(s).encode().hex()
def hex_decode(s): return bytes.fromhex(str(s)).decode()
def binary_encode(s): return ' '.join(format(b,'08b') for b in str(s).encode())
def binary_decode(s): return bytes(int(x,2) for x in str(s).split()).decode()
def frequency(text):
    letters=[c.lower() for c in str(text) if c.isalpha()]
    total=len(letters)
    return {c: round(letters.count(c)/total,4) for c in sorted(set(letters))} if total else {}
def sha256(s): return hashlib.sha256(str(s).encode()).hexdigest()
def sha512(s): return hashlib.sha512(str(s).encode()).hexdigest()
def hmac_sha256(message,key): return hmac.new(str(key).encode(),str(message).encode(),hashlib.sha256).hexdigest()
def secure_token(n=32):
    n=int(n)
    if not 1<=n<=4096: raise ValueError('Token length must be between 1 and 4096 bytes')
    return secrets.token_urlsafe(n)
def hash_compare(a,b): return hmac.compare_digest(str(a),str(b))
def morse(text): return ' / '.join(' '.join(MORSE[c] for c in word if c in MORSE) for word in str(text).upper().split())
def morse_decode(code):
    rev={v:k for k,v in MORSE.items()}; return ' '.join(''.join(rev.get(c,'?') for c in word.split()) for word in str(code).split(' / '))

# --- Mathematics and logic ---
def is_prime(n):
    n=int(n)
    if abs(n)>10**12: raise ValueError('is_prime is limited to absolute values up to 10^12')
    if n<2:return False
    if n%2==0:return n==2
    return all(n%d for d in range(3,math.isqrt(n)+1,2))
def factors(n):
    n=int(n)
    if n==0: raise ValueError('Zero has infinitely many divisors')
    if abs(n)>10**12: raise ValueError('factors is limited to absolute values up to 10^12')
    low=[];high=[]
    for i in range(1,math.isqrt(abs(n))+1):
        if abs(n)%i==0: low.append(i); other=abs(n)//i
        else: continue
        if other!=i: high.append(other)
    return low+high[::-1]
def prime_factors(n):
    n=int(n)
    if n==0: raise ValueError('Zero has no finite prime factorisation')
    if abs(n)>10**12: raise ValueError('prime_factors is limited to absolute values up to 10^12')
    out=[]; d=2
    while d*d<=abs(n):
        while n%d==0: out.append(d); n//=d
        d+=1 if d==2 else 2
    if abs(n)>1: out.append(abs(n))
    return out
def gcd(a,b): return math.gcd(int(a),int(b))
def lcm(a,b): return math.lcm(int(a),int(b))
def fibonacci(n):
    n=int(n)
    if not 0<=n<=10000: raise ValueError('fibonacci(n) supports 0 <= n <= 10000')
    a,b=0,1; out=[]
    for _ in range(n): out.append(a); a,b=b,a+b
    return out
def combinations(n,r):
    n,r=int(n),int(r)
    if n>10000 or r>10000: raise ValueError('combination inputs are limited to 10000')
    return math.comb(n,r)
def permutations(n,r=None):
    n=int(n);r=int(r) if r is not None else n
    if n>5000 or r>5000: raise ValueError('permutation inputs are limited to 5000')
    return math.perm(n,r)
def mod_pow(a,b,m): return pow(int(a),int(b),int(m))
def truth_table(names):
    names=list(names)
    if len(names)>12: raise ValueError('Truth tables are limited to 12 variables')
    return [dict(zip(names,row)) for row in itertools.product([False,True], repeat=len(names))]

# --- Rubik's Cube: real cubie-state move engine (face turns, validation, inverse) ---
# Cubie representation uses standard corner/edge permutation and orientation arrays.
CORNER_NAMES=('URF','UFL','ULB','UBR','DFR','DLF','DBL','DRB')
EDGE_NAMES=('UR','UF','UL','UB','DR','DF','DL','DB','FR','FL','BL','BR')
CP=list(range(8)); CO=[0]*8; EP=list(range(12)); EO=[0]*12
# Kociemba quarter-turn tables. Applying a move maps each destination position to source cubie.
MOVE_TABLES={
'U':([3,0,1,2,4,5,6,7],[0]*8,[3,0,1,2,4,5,6,7,8,9,10,11],[0]*12),
'R':([4,1,2,0,7,5,6,3],[2,0,0,1,1,0,0,2],[8,1,2,3,11,5,6,7,4,9,10,0],[0]*12),
'F':([1,5,2,3,0,4,6,7],[1,2,0,0,2,1,0,0],[0,9,2,3,4,8,6,7,1,5,10,11],[0,1,0,0,0,1,0,0,1,1,0,0]),
'D':([0,1,2,3,5,6,7,4],[0]*8,[0,1,2,3,5,6,7,4,8,9,10,11],[0]*12),
'L':([0,2,6,3,4,1,5,7],[0,1,2,0,0,2,1,0],[0,1,10,3,4,5,9,7,8,2,6,11],[0]*12),
'B':([0,1,3,7,4,5,2,6],[0,0,1,2,0,0,2,1],[0,1,2,11,4,5,6,10,8,9,3,7],[0,0,0,1,0,0,0,1,0,0,1,1]),
}
class Cube:
    def __init__(self, cp=None,co=None,ep=None,eo=None): self.cp=list(cp or CP); self.co=list(co or CO); self.ep=list(ep or EP); self.eo=list(eo or EO)
    def copy(self): return Cube(self.cp,self.co,self.ep,self.eo)
    def turn(self,face,power=1):
        for _ in range(power%4):
            cp,co,ep,eo=MOVE_TABLES[face]
            self.cp=[self.cp[cp[i]] for i in range(8)]; self.co=[(self.co[cp[i]]+co[i])%3 for i in range(8)]
            self.ep=[self.ep[ep[i]] for i in range(12)]; self.eo=[(self.eo[ep[i]]+eo[i])%2 for i in range(12)]
        return self
    def solved(self): return self.cp==CP and self.co==CO and self.ep==EP and self.eo==EO
    def valid(self): return sorted(self.cp)==CP and sorted(self.ep)==EP and sum(self.co)%3==0 and sum(self.eo)%2==0 and (sum(i>j for i in range(8) for j in range(i+1,8) if self.cp[i]>self.cp[j])%2)==(sum(i>j for i in range(12) for j in range(i+1,12) if self.ep[i]>self.ep[j])%2)
    def signature(self): return {'corners':self.cp,'corner_orientation':self.co,'edges':self.ep,'edge_orientation':self.eo,'solved':self.solved(),'valid':self.valid()}
def parse_moves(sequence):
    import re
    s=str(sequence).strip()
    if not s:return []
    tokens=s.split(); out=[]
    for token in tokens:
        if not re.fullmatch(r"[URFDLB](2|')?",token): raise ValueError(f'Invalid face-turn notation: {token}')
        face=token[0]; suffix=token[1:]; power=2 if suffix=='2' else 3 if suffix=="'" else 1; out.append((face,power,token))
    return out
def cube_apply(sequence,cube=None):
    cube=cube.copy() if cube else Cube()
    moves=parse_moves(sequence)
    for face,power,_ in moves: cube.turn(face,power)
    return {'moves':[x[2] for x in moves],**cube.signature()}
def cube_inverse(sequence):
    return ' '.join(face+('' if p==3 else "'" if p==1 else '2') for face,p,_ in reversed(parse_moves(sequence)))
def cube_simplify(sequence):
    stack=[]
    for face,p,_ in parse_moves(sequence):
        if stack and stack[-1][0]==face:
            total=(stack[-1][1]+p)%4; stack.pop()
            if total: stack.append((face,total))
        else: stack.append((face,p))
    return ' '.join(f+('' if p==1 else '2' if p==2 else "'") for f,p in stack)
def cube_scramble(n=20,seed=None):
    n=int(n)
    if not 1<=n<=500: raise ValueError('Scramble length must be 1..500')
    rng=random.Random(seed); faces='URFDLB'; prev=''; out=[]
    for _ in range(n):
        choices=[f for f in faces if f!=prev]; f=rng.choice(choices); prev=f; out.append(f+rng.choice(['',"'",'2']))
    return ' '.join(out)

# --- Deliberately simulated security lab: never sends packets or executes payloads ---
LAB_TARGETS={
 'training-web':{'address':'192.0.2.10','ports':{22:'open',80:'open',443:'open',8080:'filtered',3306:'closed'},'services':{22:'OpenSSH (simulated)',80:'nginx (simulated)',443:'nginx TLS (simulated)'},'findings':['Directory listing enabled on /assets/','Verbose server banner disclosed','/admin requires authentication']},
 'training-linux':{'address':'198.51.100.20','ports':{22:'open',111:'open',2049:'open',445:'closed'},'services':{22:'OpenSSH (simulated)',111:'rpcbind (simulated)',2049:'NFS (simulated)'},'findings':['NFS export permits read-only access to training share','SSH password authentication enabled (simulated)']},
}
def lab_scan(target='training-web'):
    key=str(target)
    if key not in LAB_TARGETS: raise ValueError('Unknown sandbox target. Try training-web or training-linux.')
    t=LAB_TARGETS[key]
    return {'target':key,'address':t['address'],'mode':'SIMULATION ONLY','ports':{str(p):s for p,s in t['ports'].items()},'services':t['services'],'note':'No network packets were sent.'}
def lab_port(target,port):
    if str(target) not in LAB_TARGETS: raise ValueError('Unknown sandbox target')
    return LAB_TARGETS[str(target)]['ports'].get(int(port),'closed')
def lab_findings(target='training-web'):
    if str(target) not in LAB_TARGETS: raise ValueError('Unknown sandbox target')
    return LAB_TARGETS[str(target)]['findings'][:]
def challenge_list():
    return [{'id':'web-01','title':'The Forgotten Directory','topic':'web','difficulty':'beginner','hint':'Look for exposed static paths.'},{'id':'linux-01','title':'NFS Footprints','topic':'linux','difficulty':'intermediate','hint':'Think about what a read-only export still reveals.'},{'id':'crypto-01','title':'Backwards Baker','topic':'crypto','difficulty':'beginner','hint':'The message is reversed, not encrypted.'}]

def standard_library():
    return {
      'math':{'sqrt':math.sqrt,'factorial':math.factorial,'is_prime':is_prime,'factors':factors,'prime_factors':prime_factors,'gcd':gcd,'lcm':lcm,'fibonacci':fibonacci,'comb':combinations,'perm':permutations,'mod_pow':mod_pow,'pi':math.pi,'e':math.e},
      'crypto':{'rot':rot,'caesar':caesar,'atbash':atbash,'vigenere':vigenere,'xor_text':xor_text,'xor_hex':xor_hex,'base64_encode':b64encode,'base64_decode':b64decode,'base32_encode':b32encode,'base32_decode':b32decode,'url_encode':url_encode,'url_decode':url_decode,'hex_encode':hex_encode,'hex_decode':hex_decode,'binary_encode':binary_encode,'binary_decode':binary_decode,'frequency':frequency,'sha256':sha256,'sha512':sha512,'hmac_sha256':hmac_sha256,'secure_token':secure_token,'compare':hash_compare,'morse':morse,'morse_decode':morse_decode},
      'cube':{'apply':cube_apply,'inverse':cube_inverse,'simplify':cube_simplify,'scramble':cube_scramble,'solved':lambda:cube_apply('')['solved'],'parse':lambda s:[x[2] for x in parse_moves(s)]},
      'pentest':{'scan':lab_scan,'port':lab_port,'findings':lab_findings,'challenges':challenge_list},
      'logic':{'truth_table':truth_table},
      'string':{'len':len,'upper':lambda s:str(s).upper(),'lower':lambda s:str(s).lower(),'split':lambda s,sep=None:str(s).split(sep),'join':lambda xs,sep='':str(sep).join(map(str,xs)),'contains':lambda a,b:b in a},
      'binary':{'to_hex':hex_encode,'from_hex':hex_decode,'to_binary':binary_encode,'from_binary':binary_decode},
    }

def caesar_crack(text):
    """Return all 26 Caesar candidates; scoring is intentionally transparent and heuristic."""
    common=set('etaoinshrdlu')
    rows=[]
    for shift in range(26):
        candidate=rot(text,-shift); letters=[c.lower() for c in candidate if c.isalpha()]
        score=sum(c in common for c in letters)/max(1,len(letters))
        rows.append({'shift':shift,'text':candidate,'score':round(score,4)})
    return sorted(rows,key=lambda x:x['score'],reverse=True)
def decode_layers(text,max_layers=6):
    """Try common reversible text encodings without guessing arbitrary binary payloads."""
    current=str(text); layers=[{'layer':'input','text':current}]
    for _ in range(min(int(max_layers),12)):
        candidates=[]
        try:
            decoded=base64.b64decode(current,validate=True).decode('utf-8')
            if decoded!=current:candidates.append(('base64',decoded))
        except Exception:pass
        try:
            decoded=bytes.fromhex(current).decode('utf-8')
            if decoded!=current:candidates.append(('hex',decoded))
        except Exception:pass
        decoded=urllib.parse.unquote(current)
        if decoded!=current:candidates.append(('url',decoded))
        if not candidates:break
        kind,current=candidates[0];layers.append({'layer':kind,'text':current})
    return layers
def matrix_multiply(a,b):
    if not a or not b or any(len(r)!=len(a[0]) for r in a) or any(len(r)!=len(b[0]) for r in b):raise ValueError('Matrices must be rectangular and dimensions compatible')
    if len(a[0])!=len(b):raise ValueError('Matrix dimensions do not match')
    return [[sum(a[i][k]*b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]
def matrix_transpose(a):
    if not a:return []
    if any(len(r)!=len(a[0]) for r in a):raise ValueError('Matrix must be rectangular')
    return [list(row) for row in zip(*a)]
def cube_solve_scramble(sequence):
    """Solve a cube produced from a solved state by reversing its known scramble."""
    solution=cube_inverse(sequence); check=cube_apply(sequence+' '+solution)
    return {'solution':solution,'steps':solution.split() if solution else [],'verified':check['solved'],'note':'This solves a known scramble sequence, not an arbitrary photographed or unknown cube state.'}
# Add the extended functions to the relevant namespaces without importing third-party packages.
_LIB=standard_library

def standard_library():
    lib=_LIB()
    lib['crypto'].update({'caesar_crack':caesar_crack,'decode_layers':decode_layers})
    lib['math'].update({'matrix_multiply':matrix_multiply,'transpose':matrix_transpose})
    lib['cube'].update({'solve':cube_solve_scramble,'solve_scramble':cube_solve_scramble,'state':cube_apply})
    lib['pentest'].update({'scan':lab_scan,'port':lab_port,'findings':lab_findings,'challenges':challenge_list})
    return lib

# Curated challenge cards: fictional, offline exercises with feedback and remediation.
CHALLENGES={
 'web-01':{'title':'The Forgotten Directory','topic':'web reconnaissance','difficulty':'beginner','points':10,'scenario':'A fictional web server exposes a static directory index at /assets/. Which common web misconfiguration is demonstrated?','hints':['Think about what happens when a directory has no index document.','The answer is a two-word web-server setting.'],'answers':['directory listing','directory listing enabled'],'explanation':'Directory listing can disclose filenames, backups and accidentally published files. Disable auto-indexing and review exposed content.'},
 'linux-01':{'title':'NFS Footprints','topic':'Linux services','difficulty':'intermediate','points':20,'scenario':'The training host exposes NFS on TCP/2049. Which service should an assessor investigate next?','hints':['NFS is a network file system.','Look for exported shares and their access controls.'],'answers':['nfs','nfs exports','exports'],'explanation':'Review exported paths, client restrictions, UID/GID mapping and whether sensitive data is exposed. The exercise uses static fictional data.'},
 'crypto-01':{'title':'Backwards Baker','topic':'cryptography','difficulty':'beginner','points':10,'scenario':'A note reads .noom eht ta kcab emoc. It has not been encrypted; what simple transformation restores it?','hints':['The alphabet has not changed.','Read the characters in the opposite direction.'],'answers':['reverse','reversal','reversed text'],'explanation':'Reversal is encoding/obfuscation, not encryption. It provides no confidentiality.'},
 'forensics-01':{'title':'The Last Timestamp','topic':'digital forensics','difficulty':'intermediate','points':20,'scenario':'A file has a creation time, modification time and access time. Which timestamp is most directly changed by editing file contents?','hints':['Think of the letter M in the timestamp name.'],'answers':['modified','mtime','modification time'],'explanation':'Modification time (mtime) records content modification, but timestamps can be altered and must be corroborated with other evidence.'},
 'password-01':{'title':'Password Policy Smell Test','topic':'password auditing','difficulty':'beginner','points':10,'scenario':'A policy requires a 4-character password drawn only from lowercase letters. Is this a strong password policy?','hints':['Estimate the search space: 26 choices for each of four positions.'],'answers':['no','false','weak'],'explanation':'The search space is only 26^4. Prefer long unique passwords/passphrases, rate limiting and MFA; do not rely on arbitrary complexity rules alone.'},
 'logic-01':{'title':'The Missing Number','topic':'logic','difficulty':'beginner','points':10,'scenario':'What number completes this sequence: 2, 6, 12, 20, 30, ?','hints':['Look at the differences between consecutive terms.'],'answers':['42'],'explanation':'The differences are 4, 6, 8, 10, then 12. The next term is 42.'},
 'web-02':{'title':'The Admin Door','topic':'web security','difficulty':'advanced','points':30,'scenario':'A login page is protected, but a backup file named config.php.bak is publicly downloadable. What broad class of issue is this?','hints':['The weakness is about sensitive information being exposed.'],'answers':['information disclosure','sensitive information disclosure','data exposure'],'explanation':'Backups can reveal credentials and application secrets. Remove them from web roots, rotate exposed secrets and add deployment checks.'},
 'linux-02':{'title':'Writable Path','topic':'Linux privilege review','difficulty':'advanced','points':30,'scenario':'A privileged scheduled script loads an executable from a directory writable by an unprivileged user. What security property has failed?','hints':['The script trusts a path an untrusted user can change.'],'answers':['integrity','path integrity','trusted path'],'explanation':'Privileged execution must use trusted, non-writable paths and explicit absolute executable locations.'},
}
def lab_challenge(challenge_id):
    c=CHALLENGES.get(str(challenge_id))
    if not c: raise ValueError('Unknown challenge ID')
    return {k:v for k,v in c.items() if k!='answers'}
def lab_challenge_hint(challenge_id,level=1):
    c=CHALLENGES.get(str(challenge_id))
    if not c: raise ValueError('Unknown challenge ID')
    hints=c['hints'];i=max(1,min(int(level),len(hints)))-1
    return hints[i]
def lab_submit(challenge_id,answer):
    c=CHALLENGES.get(str(challenge_id))
    if not c: raise ValueError('Unknown challenge ID')
    normal=' '.join(str(answer).strip().lower().split())
    correct=normal in c['answers']
    return {'challenge':challenge_id,'correct':correct,'points_awarded':c['points'] if correct else 0,'explanation':c['explanation'],'message':'Correct — crumb secured.' if correct else 'Not quite. Revisit the scenario and try a hint.'}
def lab_report(target='training-web'):
    key=str(target)
    if key not in LAB_TARGETS:raise ValueError('Unknown sandbox target')
    findings=[]
    for i,item in enumerate(LAB_TARGETS[key]['findings']):
        findings.append({'id':f'{key}-F{i+1:02d}','finding':item,'severity':'medium' if i==0 else 'low','remediation':'Validate exposure, restrict access and document the expected security boundary.'})
    return {'target':key,'mode':'SIMULATION ONLY','findings':findings,'limitations':'Static fictional training data; no network activity or real vulnerability assessment.'}
# Extend the module namespace with the challenge and report workflow.
_PREVIOUS_STANDARD_LIBRARY=standard_library
def standard_library():
    lib=_PREVIOUS_STANDARD_LIBRARY()
    lib['pentest'].update({'challenge':lab_challenge,'hint':lab_challenge_hint,'submit':lab_submit,'report':lab_report})
    return lib

def challenge_list():
    return [{'id':key,'title':value['title'],'topic':value['topic'],'difficulty':value['difficulty'],'points':value['points']} for key,value in CHALLENGES.items()]
_PREVIOUS_STANDARD_LIBRARY_2=standard_library
def standard_library():
    lib=_PREVIOUS_STANDARD_LIBRARY_2()
    lib['pentest']['challenges']=challenge_list
    return lib

def matrix_view(matrix):
    if not matrix:return '(empty matrix)'
    if any(len(row)!=len(matrix[0]) for row in matrix):raise ValueError('Matrix must be rectangular')
    cells=[[str(v) for v in row] for row in matrix];widths=[max(len(row[i]) for row in cells) for i in range(len(cells[0]))]
    return '\n'.join('| '+'  '.join(v.rjust(widths[i]) for i,v in enumerate(row))+' |' for row in cells)
def oracle_hint(challenge_id,level=1):
    c=CHALLENGES.get(str(challenge_id))
    if not c:raise ValueError('The Oracle cannot see that challenge ID')
    hints=c['hints'];level=int(level)
    if level<1:level=1
    if level>len(hints):return c['explanation']
    return hints[level-1]
def nightmare_challenges():
    return [{'id':k,'title':v['title'],'points':v['points']*2,'difficulty':v['difficulty']} for k,v in CHALLENGES.items() if v['difficulty']=='advanced']
def labyrinth_order():
    return ['web-01','crypto-01','linux-01','forensics-01','password-01','logic-01','web-02','linux-02']
# Enrich the namespaces one final time.
_PREVIOUS_STANDARD_LIBRARY_3=standard_library
def standard_library():
    lib=_PREVIOUS_STANDARD_LIBRARY_3()
    lib['math'].update({'matrix_view':matrix_view})
    lib['puzzle']={'challenges':challenge_list,'challenge':lab_challenge,'hint':oracle_hint,'scramble':cube_scramble,'cube_solve':cube_solve_scramble}
    lib['forensics']={'sample_report':lambda:{'case':'TT-TRAINING-01','mode':'FICTIONAL','events':[{'time':'09:00','event':'archive created'},{'time':'09:14','event':'file modified'},{'time':'09:20','event':'access denied'}]},'hash':sha256}
    return lib


def safe_factorial(n):
    n=int(n)
    if not 0<=n<=5000: raise ValueError('factorial input must be between 0 and 5000')
    return math.factorial(n)
_PREVIOUS_STANDARD_LIBRARY_4=standard_library
def standard_library():
    lib=_PREVIOUS_STANDARD_LIBRARY_4()
    lib['math']['factorial']=safe_factorial
    return lib

# Security-first domain modules. Kept separate from the core language runtime so
# adapters and analyzers can be tested independently.
from .security import standard_security_library
_previous_standard_library = standard_library
def standard_library():
    library = _previous_standard_library()
    for module_name, members in standard_security_library().items():
        library.setdefault(module_name, {}).update(members)
    return library
