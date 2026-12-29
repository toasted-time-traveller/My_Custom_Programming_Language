"""Number theory, matrices and logic."""
import itertools, math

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

def matrix_multiply(a,b):
    if not a or not b or any(len(r)!=len(a[0]) for r in a) or any(len(r)!=len(b[0]) for r in b):raise ValueError('Matrices must be rectangular and dimensions compatible')
    if len(a[0])!=len(b):raise ValueError('Matrix dimensions do not match')
    return [[sum(a[i][k]*b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]

def matrix_transpose(a):
    if not a:return []
    if any(len(r)!=len(a[0]) for r in a):raise ValueError('Matrix must be rectangular')
    return [list(row) for row in zip(*a)]

def matrix_view(matrix):
    if not matrix:return '(empty matrix)'
    if any(len(row)!=len(matrix[0]) for row in matrix):raise ValueError('Matrix must be rectangular')
    cells=[[str(v) for v in row] for row in matrix];widths=[max(len(row[i]) for row in cells) for i in range(len(cells[0]))]
    return '\n'.join('| '+'  '.join(v.rjust(widths[i]) for i,v in enumerate(row))+' |' for row in cells)

def safe_factorial(n):
    n=int(n)
    if not 0<=n<=5000: raise ValueError('factorial input must be between 0 and 5000')
    return math.factorial(n)
