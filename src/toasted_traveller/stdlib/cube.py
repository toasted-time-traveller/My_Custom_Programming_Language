"""A real cubie-state model of the 3x3 cube: turns, validation and inverses."""
import random, re

CORNER_NAMES=('URF','UFL','ULB','UBR','DFR','DLF','DBL','DRB')
EDGE_NAMES=('UR','UF','UL','UB','DR','DF','DL','DB','FR','FL','BL','BR')
CP=list(range(8)); CO=[0]*8; EP=list(range(12)); EO=[0]*12
# Kociemba quarter-turn tables: each destination position maps to its source cubie.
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

def cube_solve_scramble(sequence):
    """Solve a cube produced from a solved state by reversing its known scramble."""
    solution=cube_inverse(sequence); check=cube_apply(sequence+' '+solution)
    return {'solution':solution,'steps':solution.split() if solution else [],'verified':check['solved'],'note':'This solves a known scramble sequence, not an arbitrary photographed or unknown cube state.'}
