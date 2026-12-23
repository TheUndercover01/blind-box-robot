"""Weight locator. Uses only the arm's known geometry and the noisy torques already shown. In a steady hold the extra joint torques are linear in the content's mass and mass*position,
so each pose gives the mass and the two position coordinates square to gravity. The coordinate along gravity cannot be felt."""
import math,numpy as np,mujoco
from scene import Sim,HOME,FL,NOISE,motion
_e=None
def _pose(q):
    m,d=_e.m,mujoco.MjData(_e.m); d.qpos[:]=_e.d.qpos; d.qpos[:7]=q; mujoco.mj_forward(m,d); return d
def arm(cmd,y):
    """Pose of the arm in the hold, allowing for its springs giving a little under the load (known gains, measured torques), and the arm's own torque change from that."""
    global _e
    if _e is None: _e=Sim("/opt/blind/panda/panda.xml",None)
    kp=_e.m.actuator_gainprm[:7,0]; u=HOME.copy(); j,w,t=motion(cmd)[0][0]; u[j]+=w(t); q=u.copy()
    for _ in range(6): q=u-_pose(q).qfrc_bias[:7]/kp
    own=_pose(q).qfrc_bias[:7].copy(); d=_pose(q-y/kp); own=d.qfrc_bias[:7]-own
    F=np.diag([1.,-1.,-1.]); c=d.body("crate"); R=c.xmat.reshape(3,3)@F; o=c.xpos+c.xmat.reshape(3,3)@np.array([0,0,FL]); return d.xaxis[:7].copy(),d.xanchor[:7].copy(),R,o,own
def rows(cmd,y):
    """A such that the holding torques less the arm's own change = A @ (m, m*x, m*y, m*z), position in the box frame"""
    ax,an,R,o,own=arm(cmd,y); g=np.array([0,0,9.81]); A=np.zeros((7,4))
    for j in range(7): k=np.cross(g,ax[j]); A[j,0]=k@(o-an[j]); A[j,1:]=k@R   # axis . ((p-anchor) x g) = (g x axis) . (p-anchor)
    return A,R,own
def hold(cmd,tr):
    if cmd[0] not in("turn","tilt","snap"): return None
    n=len(tr); y=tr[int(n*.72):]; h=len(y)//2; drift=np.abs(y[:h].mean(0)-y[h:].mean(0)).max()/(NOISE*math.sqrt(2/h)); return y.mean(0),NOISE/math.sqrt(len(y)),drift
def locate(cmds,obs):
    H=[]
    for i,(c,o) in enumerate(zip(cmds,obs)):
        if c[0] in("turn","tilt","snap"): y,s,dr=hold(c,np.array(o)); A,R,own=rows(c,y); H.append((i,c,y-own,s,dr,A,R))
    if not H: return None,None,[]
    # mass: shared by all poses, each pose with its own position
    n=len(H); M=np.zeros((7*n,1+3*n)); y=np.zeros(7*n)
    for k,(i,c,t,s,dr,A,R) in enumerate(H): M[7*k:7*k+7,0]=A[:,0]/s; M[7*k:7*k+7,1+3*k:4+3*k]=A[:,1:]/s; y[7*k:7*k+7]=t/s
    P=np.linalg.pinv(M,rcond=1e-9); x=P@y; C=P@P.T; m=x[0]; out=[]
    for k,(i,c,t,s,dr,A,R) in enumerate(H):
        up=R.T@np.array([0,0,1.]); mc=x[1+3*k:4+3*k]; Ck=C[1+3*k:4+3*k,1+3*k:4+3*k]; ax=[]
        side=np.array([1.,0,0]) if abs(up[0])<.02 else np.array([0,1.,0]); side=side-up*(side@up); side/=np.linalg.norm(side); other=np.cross(up,side)
        if other[np.argmax(np.abs(other))]<0: other=-other
        for v in(side,other): p=v@mc/m; ax.append((v,p,math.sqrt(max(v@Ck@v,0))/m))
        out.append((i,c,dr,up,ax))
    return m,math.sqrt(C[0,0]),out
def text(cmds,obs):
    m,sm,out=locate(cmds,obs)
    if m is None: return "No holds yet: make a turn, tilt or snap first."
    nm=lambda v:" ".join(f"{a:+.2f}{b}" for a,b in zip(v,"xyz") if abs(a)>.015)
    L=[f"mass {m*1000:.0f} +/- {sm*1000:.0f} g (all holds together)","centre of weight at the end of each hold, mm, box frame. The coordinate along gravity cannot be felt."]
    for i,c,dr,up,ax in out: L.append(f"probe {i+1} ({' '.join(map(str,c))}): "+"; ".join(f"{nm(v)} = {p*1000:.1f} +/- {s*1000:.1f}" for v,p,s in ax)+f"; up is {nm(up)}"+("  STILL MOVING, do not trust" if dr>5 else ""))
    return "\n".join(L)
