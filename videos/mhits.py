"""real hits of the mug on the box walls -> video frame + where the mug is on screen (top pane)"""
import sys; sys.argv=['x']; from movie import *
from scipy.signal import find_peaks
m,z=replay.load('mug'); d=mujoco.MjData(m); b=[m.jnt_bodyid[j] for j in range(m.njnt) if m.jnt_type[j]==0][0]; r=np.arange(60,2831); rel=[]
for q in r: d.qpos[:]=z[q,1:1+m.nq]; mujoco.mj_forward(m,d); c=d.body('crate'); rel.append(c.xmat.reshape(3,3).T@(d.xpos[b]-c.xpos))
a=np.linalg.norm(np.diff(np.gradient(np.array(rel),.01,axis=0),axis=0),axis=1); p,_=find_peaks(a,height=.1,distance=60); fr=np.interp(r/100,[float(TM(i)) for i in range(481)],np.arange(481)); P=[]
for i in range(481): d.qpos[:]=z[int(TM(i)*100),1:1+m.nq]; mujoco.mj_forward(m,d); P.append(d.body('crate').xpos.copy())
S=smooth(np.array(P)); O=[]
for i in p:
    f=int(round(fr[i])); a_=float(AZ(f)); e=off(a_,.74,.27); d.qpos[:]=z[r[i],1:1+m.nq]; mujoco.mj_forward(m,d); v=d.xpos[b]-S[f]-e; w=-e/np.linalg.norm(e); R=np.cross(w,[0,0,1]); R/=np.linalg.norm(R); U_=np.cross(R,w); k=60/36*675; O.append([f,round(540+k*(v@R)/(v@w)),round(337-k*(v@U_)/(v@w))]); print(round(r[i]/100,2),O[-1],a[i].round(2))
json.dump(O,open('mv_hits.json','w'))
