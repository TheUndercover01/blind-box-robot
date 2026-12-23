"""Can the arm turn the box 90 degrees each way, and do the resting torques then separate odd shapes?"""
import sys,math,re,numpy as np,mujoco,json
from multiprocessing import Pool
import scene
from scene import *
X="/opt/blind/panda/panda.xml"
def turn(axis,deg):
    j={"pitch":5,"roll":4}[axis]; a=math.radians(deg); up=1.5
    f=lambda t:a*(.5-.5*math.cos(math.pi*min(t/up,1)))
    return [(j,f,3.)],[(j,lambda t:a-f(t),2.5)]
_m=scene.motion
scene.motion=lambda c: turn(c[1],c[2]) if c[0]=="turn" else _m(c)
def g(t,s,p,m,e="0 0 0"): return f'<geom type="{t}" size="{s}" pos="{p}" euler="{e}" mass="{m:.4f}" friction="0.3"/>'
def body(gs,pos="0 0 0.03",e="0 0 20"): return f'<content><body pos="{pos}" euler="{e}"><freejoint/>{gs}</body></content>'
M=.3
S={
"cube 40":body(g("box",".02 .02 .02","0 0 0",M)),
"cube 30":body(g("box",".015 .015 .015","0 0 0",M)),
"brick 70x40x20":body(g("box",".035 .02 .01","0 0 0",M)),
"plate 60x60x12":body(g("box",".03 .03 .006","0 0 0",M)),
"can 40x50":body(g("cylinder",".02 .025","0 0 0",M)),
"ball 44":body(g("sphere",".022","0 0 0",M)),
"L":body(g("box",".035 .01 .01","0 0 0",M*.6)+g("box",".01 .02 .01","-0.025 0.03 0",M*.4)),
"T":body(g("box",".035 .01 .01","0 0 0",M*.6)+g("box",".01 .02 .01","0 0.03 0",M*.4)),
"dumbbell":body(g("sphere",".018","-.025 0 0",M*.45)+g("sphere",".018",".025 0 0",M*.45)+g("capsule",".005 .02","0 0 0",M*.1,"0 90 0")),
"lopsided dumbbell":body(g("sphere",".022","-.02 0 0",M*.7)+g("sphere",".012",".035 0 0",M*.2)+g("capsule",".005 .02","0 0 0",M*.1,"0 90 0")),
"cross":body(g("box",".035 .008 .008","0 0 0",M/2)+g("box",".008 .035 .008","0 0 0",M/2)),
"two balls":'<content><body pos="-.03 0 .02"><freejoint/>'+g("sphere",".018","0 0 0",M/2)+'</body><body pos=".03 .01 .02"><freejoint/>'+g("sphere",".018","0 0 0",M/2)+'</body></content>',
}
P=[["turn","pitch",90.],["turn","pitch",-90.],["turn","roll",90.],["turn","roll",-90.],["tilt","forward",12.],["tilt","left",12.],["tilt","right",20.],["shake","roll",2.,2.]]
def run(a):
    n,x,seedpos=a
    s,e=Sim(X,parse(x)[0]),Sim(X,None); o=[]
    for c in P: o.append(s.probe(c)-e.probe(c))
    return n,[bins(t)[0] for t in o],s.escaped
if __name__=="__main__":
    e=Sim(X,None); m=e.m
    for c in P[:4]:
        q0=len(e.states); e.probe(c); q=np.array(e.states[q0:])[:,1:8]; j=5 if c[1]=="pitch" else 4; print(c,"joint reached",np.degrees(q[:,j].min()-HOME[j]).round(1),np.degrees(q[:,j].max()-HOME[j]).round(1),"contacts/limits",e.d.warning.number.any(), "sat", m.actuator_forcerange[j])
    # hand/crate collisions with arm
    with Pool(4) as p: R=p.map(run,[(n,x,0) for n,x in S.items()],chunksize=1)
    n=len(R); D=np.zeros((n,n)); W=[NOISE/np.sqrt((300 if c[0]=="turn" else 200)/20) for c in P]
    for i in range(n):
        for k in range(n): D[i,k]=np.sqrt(np.mean([np.mean(((a-b)/w)**2) for a,b,w in zip(R[i][1],R[k][1],W)]))
    Dt=np.zeros((n,n))
    for i in range(n):
        for k in range(n): Dt[i,k]=np.sqrt(np.mean([np.mean(((R[i][1][q]-R[k][1][q])/W[q])**2) for q in range(4)]))
    print("escaped",[r[0] for r in R if r[2]]); print("difference in units of noise, turns only / all")
    for i in range(n): k=min((k for k in range(n) if k!=i),key=lambda k:Dt[i,k]); print(f"{R[i][0]:20s} nearest on turns: {R[k][0]:20s} {Dt[i,k]:.1f}   nearest on all: {R[min((k for k in range(n) if k!=i),key=lambda k:D[i,k])][0]:20s} {min(D[i,k] for k in range(n) if k!=i):.1f}")
