"""Turn a recorded run into per-frame world poses of every visible geom (MuJoCo forward kinematics only, no physics)."""
import sys,re,json,numpy as np,mujoco
sys.path.insert(0,'data/code')
import scene
from scene import Sim,parse
PX='data/code/panda/panda.xml'
def strip(x): return re.sub(r' rgba="[^"]*"','',x)
def load(kind,tr=1):
    s=Sim(PX,parse(strip(open(f'data/{kind}/real.xml').read()))[0]); z=np.load(f'data/{kind}/motion_try{tr}.npz')['states']
    return s.m,z
if __name__=='__main__':
    m,z=load('mug'); print(m.nq,m.nv,z.shape); d=mujoco.MjData(m); d.qpos[:]=z[100,1:1+m.nq]; mujoco.mj_forward(m,d)
    for g in range(m.ngeom): print(g,m.geom(g).name,m.body(m.geom_bodyid[g]).name,m.geom_type[g],m.geom_group[g],m.geom_matid[g],m.geom_contype[g],np.round(d.geom_xpos[g],3))
