import numpy as np,truthd,time; from scene import *; from locate import *
X="/opt/blind/panda/panda.xml"; t0=time.time(); Z=[]; E=[]; MM=[]
CM=[["turn","roll",90.],["turn","pitch",90.],["turn","roll",-90.],["turn","pitch",-75.],["tilt","left",25.],["tilt","forward",12.],["turn","roll",45.]]
for k in("tripod","L","dumbbell","T"):
    for i in range(2):
        r=np.random.default_rng(i); c=truthd.content(k,r); s,e=Sim(X,parse(c)[0]),Sim(X,None); O=[];Q=[]
        for q in CM:
            n0=len(s.states); O.append(s.probe(q)-e.probe(q)+0); O[-1]=O[-1]+r.normal(0,NOISE,O[-1].shape)
            # true centre of weight at the end of the hold, from the saved state
            n=int(motion(q)[0][0][2]*100); st=s.states[n0+n-20]; d=mujoco.MjData(s.m); d.qpos[:]=st[1:1+s.m.nq]; mujoco.mj_forward(s.m,d); b=d.body(s.free[0]); cr=d.body("crate"); p=cr.xmat.reshape(3,3).T@(b.xipos-cr.xpos); Q.append(np.array([p[0],-p[1],FL-p[2]]))
        m,sm,out=locate(CM,O); MM.append(m/parse(c)[1]-1)
        for (j,cc,dr,up,ax),p in zip(out,Q):
            for v,x,sd in ax: E.append((x-v@p)*1000); Z.append((x-v@p)/sd) if dr<=5 else None
        if i==0: print(k); print(text(CM,O)) if k=="tripod" else None
E=np.array(E); print("error mm: median",np.median(abs(E)).round(2),"90%",np.percentile(abs(E),90).round(2),"worst",abs(E).max().round(1)," spread of error/claimed",np.std(Z).round(2)," mass error % worst",(100*np.abs(MM).max()).round(2),time.time()-t0)
