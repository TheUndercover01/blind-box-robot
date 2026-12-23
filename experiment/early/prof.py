from fit import *
S=dict(x=.01,y=-.008,h0=.5,mu=.3,l=.03)
C=[("fixed",dict(m=.3,x=0,y=0,h=.02,s=s)) for s in(.02,.01,.03)]+[("fixed",dict(m=.3,x=.005,y=0,h=.02,s=.02)),("fixed",dict(m=.3,x=0,y=0,h=.03,s=.02)),("fixed",dict(m=.31,x=0,y=0,h=.02,s=.02))]
B=[("ball",dict(S,m=.3,r=r)) for r in(.022,.021,.020,.024,.03)]+[("shell",dict(S,m=.3,r=.022)),("ball",dict(S,m=.3,r=.022,mu=.6)),("ball",dict(S,m=.31,r=.022))]
Q=[("cube",dict(S,m=.3,r=r)) for r in(.02,.018,.025,.03)]+[("cube",dict(S,m=.3,r=.02,mu=.35)),("cube",dict(S,m=.3,r=.02,mu=.6)),("fixed",dict(m=.3,x=.01,y=-.008,h=.02,s=.02))]
with Pool(4) as P:
    E=sim(("empty",{}))
    for L in(C,B,Q):
        X=[bins(x-E) for x in P.map(sim,L)]
        for (f,p),x in zip(L,X):print(f,{k:v for k,v in p.items() if k in("m","r","s","x","h","mu")},"d' all 6 probes vs first: %.1f"%(np.sqrt(((x-X[0])**2).sum())/.0316), " probes 3-6 %.1f"%dp(x,X[0]))
