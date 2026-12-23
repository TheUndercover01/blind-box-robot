"""Automatic size tuner: the agent writes a content with {expressions} of named numbers and gives each a start and a range; a plain random-then-local search lowers the misfit against the noisy torques already shown."""
import ast,re,numpy as np
from scene import Sim,parse,bins,Bad,NOISE
OPS={ast.Add:lambda a,b:a+b,ast.Sub:lambda a,b:a-b,ast.Mult:lambda a,b:a*b,ast.Div:lambda a,b:a/b}
def ev(s,p):
    def f(n):
        if isinstance(n,ast.Expression): return f(n.body)
        if isinstance(n,ast.Constant) and type(n.value) in(int,float): return float(n.value)
        if isinstance(n,ast.Name) and n.id in p: return p[n.id]
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub): return -f(n.operand)
        if isinstance(n,ast.BinOp) and type(n.op) in OPS: return OPS[type(n.op)](f(n.left),f(n.right))
        raise Bad("expressions in { } may use your numbers' names, plain numbers, + - * / and brackets")
    if len(s)>200: raise Bad("expression too long")
    try: return f(ast.parse(s.strip(),mode="eval"))
    except (SyntaxError,ZeroDivisionError,RecursionError): raise Bad(f"cannot work out {{{s[:40]}}}")
def fill(t,p): return re.sub(r"\{([^{}]*)\}",lambda m:f"{ev(m[1],p):.6f}",t)
def one(a):
    X,t,names,q,cmds=a
    try: s=Sim(X,parse(fill(t,dict(zip(names,q))))[0]); o=[bins(s.probe(c))[0] for c in cmds]; return None if s.escaped else o
    except (Bad,ValueError): return None
def tune(pool,X,t,params,cmds,obs,n=320,seed=0):
    if len(t)>6000: raise Bad("XML too long")
    if not isinstance(params,dict) or not 1<=len(params)<=12: raise Bad("give 1 to 12 named numbers")
    names=list(params); V=[]
    for k in names:
        v=params[k]
        if not re.fullmatch(r"[A-Za-z]\w{0,15}",k) or not isinstance(v,(list,tuple)) or len(v)!=3 or not all(isinstance(x,(int,float)) and np.isfinite(x) for x in v) or not v[1]<=v[0]<=v[2] or v[1]==v[2]: raise Bad(f"{k[:16]}: needs [start, low, high] with low <= start <= high")
        V.append(v)
    x0,lo,hi=np.array(V,float).T; parse(fill(t,dict(zip(names,x0)))); r=np.random.default_rng(seed)
    e=Sim(X,None); E=[bins(e.probe(c))[0] for c in cmds]; O=[bins(np.array(o))[0] for o in obs]; W=[NOISE/np.sqrt(len(o)/20) for o in obs]
    def run(Q): return [(1e9 if o is None else float(np.sqrt(np.mean([np.mean(((s-b-y)/w)**2) for s,b,y,w in zip(o,E,O,W)]))),list(q)) for o,q in zip(pool.map(one,[(X,t,names,q,cmds) for q in Q],chunksize=1),Q)]
    pop=run([x0]); first=pop[0][0]; k=n*3//8; near=[np.clip(x0+.15*(hi-lo)*r.normal(size=len(lo)),lo,hi) for _ in range(k//2)]; pop=sorted(pop+run(near+[r.uniform(lo,hi) for _ in range(k-k//2)]))[:4]; g=0
    left=n-k-1
    while left>0:
        b=min(16,left); sc=.2*.65**g; pop=sorted(pop+run([np.clip(np.array(pop[i%len(pop)][1])+sc*(hi-lo)*r.normal(size=len(lo))*(r.random(len(lo))<.6),lo,hi) for i in range(b)]))[:4]; left-=b; g+=1
    p=dict(zip(names,map(float,pop[0][1]))); return first,pop[0][0],p,fill(t,p)
