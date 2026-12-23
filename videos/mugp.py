import numpy as np,mujoco,json,beats,replay,re
from sdf import Idea
T=open('data/mug/reasoning.txt').read(); C=[json.loads(l[l.index('{'):])['candidate'] for l in T.splitlines() if 'CALL compare' in l]
tm=beats.times('mug'); print(tm[4])
_,c,a,e,f=tm[4]; m,z=replay.load('mug')
W={'real':(m,z)}; 
for k in(0,1): I=Idea('mug',C[k],1); W['can' if k==0 else 'handle']=(I.m,I.z)
for k,(m,z) in W.items():
    d=mujoco.MjData(m); b=m.jnt_bodyid[[j for j in range(m.njnt) if m.jnt_type[j]==0][0]]; o=[]
    for t in np.arange(a,e,.2):
        d.qpos[:]=z[int(t*100),1:1+m.nq]; mujoco.mj_forward(m,d); cr=d.body('crate'); r=cr.xmat.reshape(3,3).T; o.append((r@(d.xipos[b]-cr.xpos)*1000).round().astype(int).tolist())
    print(k,len(z),o)
I=Idea('mug',C[0],1); m,z=I.m,I.z; d=mujoco.MjData(m)
def P(t): d.qpos[:]=z[int(t*100),1:1+m.nq]; mujoco.mj_forward(m,d); return d.xipos[b].copy(),d.body('crate').xpos.copy(),d.body('hand').xpos.copy()
u,v=P(14.2+1.4),P(14.2+2.8); print('move',(v[0]-u[0]).round(3),'crate-hand',(v[1]-v[2]).round(3),'crate',v[1].round(3))
