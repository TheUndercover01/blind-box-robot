"""Best impostor per family for each truth: random start, then 6 rounds of local refinement. Score on probes 3-6 (first two only shove it to a known corner)."""
import numpy as np,time
from multiprocessing import Pool
from ident import *
def bins(x):return x.reshape(6,20,10,7).mean(2)
def dp(a,b):return float(np.sqrt((((a-b)[2:])**2).sum())/.0316)
def clip(f,p):
    p["m"]=np.clip(p["m"],.03,1)
    if "r" in p:
        p["r"]=np.clip(p["r"],.008,.036);p["mu"]=np.clip(p["mu"],.05,1);p["l"]=np.clip(p["l"],.005,.055-p["r"] if f=="capsule" else .05)
        e=.02 if f in("ball","shell","cube") else .006;p["x"]=np.clip(p["x"],-e,e);p["y"]=np.clip(p["y"],-e,e)
    if "L" in p:p["L"]=np.clip(p["L"],.01,.068);p["d"]=np.clip(p["d"],1e-4,.03)
    if "h" in p:p["h"]=np.clip(p["h"],.003,.079)
    if "s" in p:p["s"]=np.clip(p["s"],.004,.04)
    return p
if __name__=="__main__":
    t0=time.time();r=np.random.default_rng(3)
    with Pool(4) as P:
        E=sim(("empty",{}))
        T={t:[bins(x-E) for x in P.map(sim,[(f,rnd(f,r,**fx)) for _ in range(8)])] for t,(f,fx) in TR.items()}
        for t in T:
            fl=[dp(T[t][i],T[t][j]) for i in range(8) for j in range(i)];print(f"FLOOR {t:9s} same object, other start: median {np.median(fl):.1f} max {max(fl):.1f}; size of signal {dp(T[t][0],0*T[t][0]):.0f}")
        base=[(f,rnd(f,r)) for f in FAM for _ in range(120)];X=[bins(x-E) for x in P.map(sim,base,chunksize=8)]
        print(round(time.time()-t0),"s",flush=True);res={}
        pop={(t,f):sorted([(min(dp(x,y) for y in T[t]),i,p) for i,((g,p),x) in enumerate(zip(base,X)) if g==f],key=lambda z:z[:2])[:4] for t in T for f in FAM}
        n=10**6
        for g in range(8):
            jobs=[];k=[]
            sc=.25*.72**g
            for key,b in pop.items():
                for _,_,p in b[:3]:
                    for _ in range(4):
                        q=dict(p)
                        for z in q:
                            if r.random()<.6:
                                q[z]=q[z]*np.exp(sc*r.normal()) if z in("m","r","l","mu","L","d","s","h") else q[z]+sc*r.normal()*(.03 if z in "xy" else 1.5)
                        jobs.append((key[1],clip(key[1],q)));k.append(key)
            for key,j,x in zip(k,jobs,P.map(sim,jobs,chunksize=8)):
                x=bins(x-E);n+=1;pop[key].append((min(dp(x,y) for y in T[key[0]]),n,j[1]))
            for key in pop:pop[key]=sorted(pop[key],key=lambda z:z[:2])[:4]
        print(round(time.time()-t0),"s")
    pickle.dump((T,pop),open("fit.pkl","wb"))
    for t in T:
        print("\nTRUTH",t,TR[t][1])
        for f in FAM:
            s,_,p=pop[t,f][0];print(f"  {f:8s} d'={s:6.1f} ",{a:round(float(b),4) for a,b in p.items() if a not in("h0",)})
