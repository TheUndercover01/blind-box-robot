"""Fair test for impostors: every family starts from the TRUE mass, position and heading, with a random shape. If a wrong shape still can't fit, the torques carry shape."""
import sys; from fitshape import *
def search2(pool,E,O,f,q0,rng,n0=40,rounds=6,k=12):
    lo=np.array([.6,-.045,-.045,0,.1]+LO[f]); hi=np.array([1.6,.045,.045,360,.7]+HI[f]); sd=np.array([.01,.004,.004,6,.05]+list((hi-lo)[5:]*.3))
    def ev(Q): return [(1e9 if o is None else float(np.sqrt(np.mean([np.mean(((s-e-t)/w)**2) for s,e,t,w in zip(o,E,O,W)]))),list(map(float,q))) for o,q in zip(pool.map(run,[xml(f,q) for q in Q],chunksize=1),Q)]
    I=[]
    for _ in range(n0): q=np.r_[np.array(q0[:5])+sd[:5]*rng.normal(size=5)*.7,rng.uniform(LO[f],HI[f])]; I.append(np.clip(q,lo,hi))
    pop=sorted(ev(I))[:4]
    for g in range(rounds):
        sc=.8*.6**g; pop=sorted(pop+ev([np.clip(np.array(pop[i%4][1])+sc*sd*rng.normal(size=len(lo))*(rng.random(len(lo))<.6),lo,hi) for i in range(k)]))[:4]
    return pop[0]
if __name__=="__main__":
    n=sys.argv[1]; f,sh=TR[n]; rng=np.random.default_rng(5); q=[1.1,.012,-.015,33.,.35]+sh
    with Pool(1) as pool:
        E=run(None); t=raw(xml(f,q)); s=Sim(X,None); em=[s.probe(c) for c in P]; O=[bins(a-b+rng.normal(0,NOISE,a.shape))[0] for a,b in zip(t,em)]; print("==",n,flush=True)
        for g in LO:
            m,b=search2(pool,E,O,g,q,rng); print(f"  {g:5s} misfit {m:5.2f} overlap {iou(f,sh,g,b[5:],10):.2f} mass {b[0]:.3f} shape(mm) {[round(v*1000,1) for v in b[5:]]}",flush=True)
        print("END")
