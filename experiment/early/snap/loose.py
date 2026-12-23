"""Loose contents: pin one geometric value to a wrong number, let everything else re-fit, see how well the wrong object can hide.
Score is d' on clean torques (0.1 Nm noise, 8 probes, all samples). The 'control' row pins the TRUE value: it is the search's own floor."""
import sys,numpy as np,time
from multiprocessing import Pool
from snap import *
MIX=OLD[:4]+[OLD[6],OLD[7],NEW[6],NEW[4]]
SETS={"old":OLD,"snaps":NEW,"mix":MIX}
B=dict(m=.3,r=.022,mu=.3,x=.01,y=-.008,h0=.5);R=dict(m=.3,r=.0105,l=.047,mu=.3,x=.004,y=-.003,h0=.5);S=dict(m=.02,r=.004,l=.008,mu=.08,x=.01,y=.01,h0=.4)
CASES=[("rod","capsule",R,"l",[.047,.035,.020]),("ball","shell",B,"r",[.020,.022,.025]),("ball","ball",B,"r",[.022,.020,.025])]
def ok(f,p):
    p["m"]=np.clip(p["m"],.05,1);p["mu"]=np.clip(p["mu"],.05,1);p["r"]=np.clip(p["r"],.006,.036)
    e=.03 if f in("ball","shell") else .008;p["x"]=np.clip(p["x"],-e,e);p["y"]=np.clip(p["y"],-e,e);return p
if __name__=="__main__":
    t0=time.time();rg=np.random.default_rng(1);N0,NR,NG=48,32,9
    with Pool(4) as P:
        truth={(t,s):run((dict(ball="ball",rod="capsule")[t],b,q))[0] for t,b in(("ball",B),("rod",R)) for s,q in SETS.items()}
        for t in("ball","rod"):
            for s,q in SETS.items():
                f,b=("ball",B) if t=="ball" else ("capsule",R)
                X=P.map(run,[(f,ok(f,dict(b,x=rg.normal()*S["x"],y=rg.normal()*S["y"],h0=rg.uniform(0,6.28))),q) for _ in range(12)]);print(f"same {t}, other start, {s}: median d' {np.median([dp(x[0],truth[t,s]) for x in X]):.0f}; left the box: {sum(x[1] for x in X)}/12",flush=True)
        for t,f,b,k,vals in CASES:
            for s,q in SETS.items():
                if f=="ball" and s!="mix":continue   # old and snaps were done in the first run
                row=[]
                for v in vals:
                    free=[z for z in b if z!=k and not(z=="h0" and f in("ball","shell"))]
                    prop=lambda p,sc:ok(f,dict(p,**{k:v},**{z:p[z]+sc*rg.normal()*S[z] for z in free if rg.random()<.7}))
                    J=[prop(b,1.) for _ in range(N0)];pop=[]
                    for g in range(NG+1):
                        pop+=[(dp(x[0],truth[t,s]),i+1000*g,p) for i,(p,x) in enumerate(zip(J,P.map(run,[(f,p,q) for p in J])))];pop=sorted(pop,key=lambda z:z[:2])[:5]
                        J=[prop(pop[i%5][2],.6*.68**g) for i in range(NR)]
                    row.append((v,pop[0][0],pop[0][2]))
                print(f"truth {t}, fitted as {f}, {k} pinned, {s:5s}: "+"  ".join(f"{1000*v:.0f}mm d'={d:.1f} (m {p['m']:.3f} r {1000*p['r']:.1f})" for v,d,p in row),f"[{time.time()-t0:.0f}s]",flush=True)
