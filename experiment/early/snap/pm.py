from loose import MIX
from snap import *
if __name__=="__main__":
    h=dict(m=.003,L=.0005,d=.0002,th=.02)
    with Pool(2) as P:
        for p in(dict(m=.3,L=.04,d=.003,th=.7),dict(m=.15,L=.025,d=.002,th=1.2),dict(m=.5,L=.06,d=.003,th=.3)):
            for nm,seq in(("mix",MIX),("4 tilts",OLD[:4]),("4 tilts+4 more 10deg",OLD[:4]*2)):
                X=[x[0] for x in P.map(run,[("pend",dict(p,**{k:p[k]+s*h[k]}),seq) for k in h for s in(1,-1)])]
                D=np.array([(X[2*i]-X[2*i+1]).ravel()/(2*h[k]) for i,k in enumerate(h)]);C=.01*np.linalg.inv(D@D.T)
                print(p["m"],p["L"],nm,"1-sigma L mm %.2f m g %.2f"%(1000*C[1,1]**.5,1000*C[0,0]**.5))
        for k,v in(("rod len 94+21 vs cube, yaw",None),):pass
