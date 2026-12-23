import time,re; from score import *; import truthd
from multiprocessing import Pool
X="/opt/blind/panda/panda.xml"
def one(a):
    k,i=a; c=truthd.draw(X,k,np.random.default_rng(i)); t=dict(xml=c,kind=k); T,m=parse(c); v=__import__("shape").cloud(__import__("shape").prims(T[0]))[1]
    s=(v**(1/3))/2; r=(v*3/4/np.pi)**(1/3)
    f=lambda g:f'<content><body pos="0 0 .03"><freejoint/>{g}</body></content>'
    alt=dict(truth=c,cube=f(f'<geom type="box" size="{s} {s} {s}" mass="{m}"/>'),ball=f(f'<geom type="sphere" size="{r}" mass="{m}"/>'),
      slab=f(f'<geom type="box" size="{s*1.8} {s*.9} {s/1.62}" mass="{m}"/>'),bar=f(f'<geom type="box" size="{s*1.6} {s/1.265} {s/1.265}" mass="{m}"/>'),
      bigger10=re.sub(r'size="([^"]+)"',lambda q:'size="'+" ".join(str(float(u)*1.1) for u in q[1].split())+'"',re.sub(r'(<geom[^>]*pos=")([^"]+)"',lambda q:q[1]+" ".join(str(float(u)*1.1) for u in q[2].split())+'"',c)),fixed=c.replace("<freejoint/>",""),heavy=re.sub(r'mass="([\d.]+)"',lambda q:f'mass="{float(q[1])*1.15:.4f}"',c))
    s0=Sim(X,T); esc=s0.escaped or any((s0.probe(p),s0.escaped)[1] for p in(["turn","roll",90.],["turn","pitch",-75.]))
    return k,i,esc,{n:(q["overlap"],q["passed"],q["heldout"]) for n,x in alt.items() for q in [score(X,t,x,[["tilt","left",10.]],i)]}
if __name__=="__main__":
    t=time.time()
    with Pool(4) as p:
        for r in p.map(one,[(k,i) for k in("tripod","T","brick","L","dumbbell","can") for i in range(2)],chunksize=1): print(r[0],r[1],"escaped" if r[2] else "",r[3])
    print(time.time()-t)
