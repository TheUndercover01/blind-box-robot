"""real impacts (jump in the mug's speed inside the box) -> ripple frame, screen position, strength"""
import json,numpy as np,mujoco,sys; sys.path.insert(0,'.'); import replay
m,z=replay.load('mug',1); d=mujoco.MjData(m); b=[m.jnt_bodyid[j] for j in range(m.njnt) if m.jnt_type[j]==0][0]; O={}
for s,t0,sp,n,hh in(('n2',14.35,.7,84,1350),('pa',4.2,1.45,57,675),('pb',14.5,1.4,57,675),('pc',20.4,1.3,57,675),('pd',25.6,1.4,57,675)):
    r=[]; i0=int(t0*100)
    for q in range(i0,int((t0+n/30*sp)*100)): d.qpos[:]=z[q,1:1+m.nq]; mujoco.mj_forward(m,d); c=d.body('crate'); r.append(c.xmat.reshape(3,3).T@(d.xpos[b]-c.xpos))
    a=np.linalg.norm(np.diff(np.gradient(np.array(r),.01,axis=0),axis=0),axis=1); T=[]; J=json.load(open(f'proj_{s}.json'))
    for i in np.argsort(-a)[:30]:
        if a[i]>.12 and all(abs(i-x)>22*sp for x,_ in T): T.append((i,a[i]))
    O[s]=[]
    for i,v in sorted(T): f=int(round(i/100/sp*30)); x,y=J[min(f,n-1)][1]; O[s].append([f,round(x*1080),round((1-y)*hh),round(float(min(1,.35+v)),2)])
    print(s,O[s])
json.dump(O,open('hits.json','w'))
