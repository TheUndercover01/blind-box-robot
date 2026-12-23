"""Claude's shapes as distance fields in the box frame, so one can melt smoothly into the next."""
import json,pickle,os,numpy as np,mujoco; import replay; from replay import Sim,parse,strip,PX
from skimage.measure import marching_cubes
U=lambda k,i=0: json.load(open(f'data/{k}/submits.json'))[i]['xml']
class Idea:
    """One of Claude's models, replayed through the same moves as the real object"""
    def __init__(s,kind,xml,tr,solid=False):
        key=f'cache_{kind}_{abs(hash_(xml))}_{tr}.pkl'; sm=Sim(PX,parse(strip(xml))[0]); s.m=sm.m; s.solid=solid
        if os.path.exists(key): s.z=pickle.load(open(key,'rb'))
        else:
            for p in json.load(open(f'data/{kind}/probes.json')):
                if p['try_']==tr: sm.probe(p['cmd'])
            s.z=np.array(sm.states); pickle.dump(s.z,open(key,'wb'))
        s.d=mujoco.MjData(s.m); m=s.m; s.b=[m.jnt_bodyid[j] for j in range(m.njnt) if m.jnt_type[j]==0][0]; s.g=[g for g in range(m.ngeom) if m.geom_bodyid[g]>=s.b]
    def prims(s,t):
        z=s.z; a=min(max(int(round(t*100)),0),len(z)-1); s.d.qpos[:]=z[a,1:1+s.m.nq]; mujoco.mj_forward(s.m,s.d); d=s.d; c=d.body('crate'); R=c.xmat.reshape(3,3); out=[]
        for g in s.g: out.append((int(s.m.geom_type[g]),s.m.geom_size[g].copy(),R.T@(d.geom_xpos[g]-c.xpos),R.T@d.geom_xmat[g].reshape(3,3)))
        if s.solid: Rb=d.xmat[s.b].reshape(3,3); out.append((5,np.array([.0295,.031,0]),R.T@(d.xpos[s.b]+Rb@[0,0,.031]-c.xpos),R.T@Rb))
        return out
def hash_(x):
    import zlib; return zlib.crc32(x.encode())
class Grid:
    def __init__(s,h=.0015):
        s.h=h; s.lo=np.array([-.078,-.078,-.05]); ax=[np.arange(l,-l+h,h) for l in s.lo]; s.X=np.stack(np.meshgrid(*ax,indexing='ij'),-1).astype(np.float32); s.n=0
    def field(s,P):
        D=None
        for t,z,p,R in P:
            q=(s.X-p.astype(np.float32))@R.astype(np.float32); r=.0012
            if t==2: d=np.linalg.norm(q,axis=-1)-z[0]
            elif t==3: q[...,2]-=np.clip(q[...,2],-z[1],z[1]); d=np.linalg.norm(q,axis=-1)-z[0]
            elif t==4: k0=np.linalg.norm(q/z,axis=-1); k1=np.linalg.norm(q/z**2,axis=-1); d=k0*(k0-1)/np.maximum(k1,1e-6)
            elif t==5: a=np.hypot(q[...,0],q[...,1])-z[0]+r; b=np.abs(q[...,2])-z[1]+r; d=np.minimum(np.maximum(a,b),0)+np.hypot(np.maximum(a,0),np.maximum(b,0))-r
            else: e=np.abs(q)-z+r; d=np.minimum(e.max(-1),0)+np.linalg.norm(np.maximum(e,0),axis=-1)-r
            D=d if D is None else np.minimum(D,d)
        return D
    def blob(s,p,t,rad=.03):
        q=s.X-np.asarray(p,np.float32); w=1/.011
        return np.linalg.norm(q,axis=-1)-rad+.0035*(np.sin(q[...,0]*w+t*2.1)*np.sin(q[...,1]*w+t*1.7)*np.sin(q[...,2]*w-t*2.6)+.5*np.sin(q[...,0]*w*.6-t*1.3))
    def mesh(s,D):
        if D.min()>=0 : return None
        D=np.pad(D,1,constant_values=.01); v,f,n,_=marching_cubes(D,0.,spacing=(s.h,)*3); return v+s.lo-s.h,f[:,::-1],-n
