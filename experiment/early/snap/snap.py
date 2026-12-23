"""Fast wrist move with a hard stop ("snap") for the blind-rebuild probe tool, and what it adds.
Ramp up, cruise, brake; peak speed and acceleration kept under the Panda's published joint limits. usage: snap.py size|fisher|stop"""
import sys,numpy as np,mujoco,time
from multiprocessing import Pool
from ident import build,HOME,H,FL,LIE,qz
VMAX=2.4;AMAX={4:13.5,5:18.,6:18.};JN={"pitch":5,"roll":4,"twist":6};LIM={"pitch":25,"roll":25,"twist":60}
def snap(A,a,v=VMAX):
    """angle(t) for a move of A rad: trapezoid (or triangle) speed profile. Returns function and move time."""
    s=np.sign(A);A=abs(A);v=min(v,np.sqrt(A*a));ta=v/a;tc=A/v-ta;D=2*ta+tc
    def w(t):
        if t<ta:return s*a*t*t/2
        if t<ta+tc:return s*(v*ta/2+v*(t-ta))
        if t<D:return s*(A-a*(D-t)**2/2)
        return s*A
    return w,D
def check_snap(axis,deg):
    """Validate a request, message safe to show the agent."""
    if axis not in JN:raise ValueError("axis: pitch, roll or twist")
    deg=float(deg)
    if not 5<=abs(deg)<=LIM[axis]:raise ValueError(f"degrees must be 5 to {LIM[axis]}, either sign")
    return axis,deg
OLD=[("t","pitch",10),("t","roll",10),("t","pitch",-10),("t","roll",-10),("t","pitch",25),("t","roll",25),("s","roll",2.5),("s","pitch",2.5)]
NEW=OLD[:4]+[("n","pitch",25),("n","roll",25),("n","twist",60),("n","twist",-60)]
def run(a):
    """torques (n probes, 200, 7) at 100 Hz, escaped flag, peak joint acceleration and speed reached"""
    f,p,seq=a;m=build(f,p);d=mujoco.MjData(m);d.qpos[:7]=HOME;d.qpos[7:9]=.02;d.ctrl[:7]=HOME;mujoco.mj_forward(m,d);c=d.body("crate")
    loose=f in("ball","shell","cube","cyl","capsule","hex")
    if loose:
        R=c.xmat.reshape(3,3);q=qz(p["h0"])
        if f in("cyl","capsule","hex"):
            r=np.zeros(4);mujoco.mju_mulQuat(r,q,LIE);q=r
        w=np.zeros(4);rq=np.zeros(4);mujoco.mju_mat2Quat(rq,R.ravel().copy());mujoco.mju_mulQuat(w,rq,q)
        a0=m.jnt_qposadr[m.body("c").jntadr[0]];d.qpos[a0:a0+3]=c.xpos+R@np.r_[p["x"],p["y"],FL-p["r"]-.002];d.qpos[a0+3:a0+7]=w
    out=[];esc=False;acc=0.;vel=0.
    def go(j,w,n,rec):
        nonlocal esc,acc,vel
        for k in range(n):
            d.ctrl[:7]=HOME;d.ctrl[j]+=w(k*.001);v0=d.qvel[j];mujoco.mj_step(m,d)
            if rec:   # speed change per step: qacc itself is misleading with the implicit integrator
                acc=max(acc,abs(d.qvel[j]-v0)/.001);vel=max(vel,abs(d.qvel[j]))
                if k%10==0:out.append(d.qfrc_actuator[:7].copy())
        if loose:esc=esc or bool(np.any(np.abs(c.xmat.reshape(3,3).T@(d.body("c").xpos-c.xpos))>np.array(H)))
    go(0,lambda t:0,600,False)
    for k,ax,v in seq:
        j=JN[ax]
        if k=="s":go(j,lambda t:.12*np.sin(2*np.pi*v*t),2000,True);go(j,lambda t:0,1000,False);continue
        A=np.radians(v);w=snap(A,AMAX[j])[0] if k=="n" else (lambda t:A*min(t/.6,1))
        go(j,w,2000,True);go(j,lambda t:A*max(1-t/.6,0),1400,False)
    return np.array(out).reshape(len(seq),200,7),esc,acc,vel
def dp(x,y):return float(np.sqrt(((x-y)**2).sum())/.1)   # white 0.1 Nm noise, best possible detector
FIX=dict(x=0,y=0,h=.03)
if __name__=="__main__":
    t0=time.time()
    with Pool(4) as P:
        if sys.argv[1]=="stop":
            for q in NEW[4:7]:
                (x,e,a,v)=run(("empty",{},[q]));print(q,"move time %.2f s"%snap(np.radians(q[2]),AMAX[JN[q[1]]])[1],"reached: %.1f rad/s2, %.2f rad/s"%(a,v))
        if sys.argv[1]=="size":
            print("fixed 300 g block, same centre, half-size s: detectability against 20 mm half-size (about 5 needed)")
            for nm,seq in [("old 8 probes",OLD),("4 tilts + 4 snaps",NEW),("one twist snap",[NEW[6]]),("one pitch snap",[NEW[4]]),("one 25 deg tilt",[OLD[4]])]:
                X=P.map(run,[("fixed",dict(m=.3,s=s,**FIX),seq) for s in(.02,.01,.03)]);print(f"  {nm:18s} 20mm wide: {dp(X[1][0],X[0][0]):.3f}   60mm wide: {dp(X[2][0],X[0][0]):.3f}")
        if sys.argv[1]=="fisher":
            T=[("pend",dict(m=.3,L=.04,d=.003,th=.7),dict(m=.003,L=.0005,d=.0002,th=.02)),("pend",dict(m=.15,L=.025,d=.002,th=1.2),dict(m=.002,L=.0005,d=.0002,th=.02)),("pend",dict(m=.5,L=.06,d=.003,th=.3),dict(m=.003,L=.0005,d=.0002,th=.02))]
            for f,p,h in T:
                print(f,p)
                for nm,seq in(("old",OLD),("snaps",NEW)):
                    J=[(f,dict(p,**{k:p[k]+s*h[k]}),seq) for k in h for s in(1,-1)];X=[x[0] for x in P.map(run,J)]
                    D=np.array([(X[2*i]-X[2*i+1]).ravel()/(2*h[k]) for i,k in enumerate(h)]);C=.01*np.linalg.inv(D@D.T)
                    print("  ",nm,"best possible 1-sigma:",{k:float("%.2g"%np.sqrt(C[i,i])) for i,k in enumerate(h)})
    print(round(time.time()-t0),"s")
