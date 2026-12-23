import numpy as np,time; from objects import *; from scene import *; from score import score,named; from multiprocessing import Pool
X_="/opt/blind/panda/panda.xml"; P=[["turn","roll",160.],["turn","pitch",90.],["turn","roll",-90.],["tilt","left",10.],["shake","pitch",2.,2.],["turn","pitch",-75.]]
def f(a):
    k,i=a; s=Sim(X_,parse(content(k,np.random.default_rng(i)))[0]); e=Sim(X_,None); return k,i,[bins(s.probe(c)-e.probe(c))[0]*np.sqrt(len(motion(c)[0])*motion(c)[0][0][2]*100/20)/NOISE for c in P],s.escaped
def g(k):
    c=content(k,np.random.default_rng(1)); T=dict(xml=c,kind=k); r=score(X_,T,c,[],1,k); m=parse(c)[1]; b=score(X_,T,f'<content><body pos="0 0 .025"><freejoint/><geom type="box" size=".03 .02 .02" mass="{m}"/></body></content>',[],1,"box"); return k,r["passed"],r["overlap"],r["hull"],"block:",b["passed"],b["overlap"],b["hull"],b["heldout"]
if __name__=="__main__":
    t=time.time()
    with Pool(4) as p: R=p.map(f,[(k,i) for k in OB for i in(0,1)],chunksize=1); S=p.map(g,list(OB))
    d=lambda a,b:np.sqrt(np.mean([np.mean((x-y)**2) for x,y in zip(a,b)])); print("escaped",[r[:2] for r in R if r[3]])
    for r in R[::2]: o=sorted((d(r[2],q[2]),q[0]) for q in R[::2] if q[0]!=r[0]); print(f"{r[0]:9s} nearest other object {o[0][1]} at {o[0][0]:.1f} times noise")
    for s in S: print(s)
    print([named("mug",x) for x in("coffee mug","cupboard","teacup")],time.time()-t)
