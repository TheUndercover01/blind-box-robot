"""The scorer must pass the truth and fail impostors."""
import json,sys; from score import *; from truthd import content; from multiprocessing import Pool; import re
X="/opt/blind/panda/panda.xml"
CM=[["tilt","forward",10.],["shake","roll",2.,2.]]
def one(a):
    k,i,name=a; x=content(k,np.random.default_rng(i)); y=x
    if name=="cube": s=re.search(r'size="([\d.]+)"',x)[1]; y=x.replace('type="sphere" size="%s"'%s,'type="box" size="%s %s %s"'%(s,s,s))
    if name=="fixed": y=re.sub(r"<(freejoint|joint)[^>]*/>","",x)
    if name=="mass+15%": y=re.sub(r'mass="([\d.]+)"',lambda m:'mass="%.4f"'%(float(m[1])*1.15),x)
    if name=="mass+5%": y=re.sub(r'mass="([\d.]+)"',lambda m:'mass="%.4f"'%(float(m[1])*1.05),x)
    if name=="stuck hinge": y=re.sub(r'damping="[\d.]+"','damping="5"',x)
    if name=="half length": y=re.sub(r'pos="0 0 -([\d.]+)"',lambda m:'pos="0 0 -%.4f"'%(float(m[1])/2),x)
    if name=="loose ball": y=content("ball",np.random.default_rng(i))
    r=score(X,dict(xml=x,kind=k),y,CM,i); return k,name,i,r["motion"],r["mass_ok"],r["passed"],r["heldout"],r["why"]
if __name__=="__main__":
    J=[(k,i,n) for k,N in(("ball",["truth","cube","fixed","mass+15%","mass+5%"]),("pendulum",["truth","fixed","stuck hinge","half length","loose ball"])) for n in N for i in range(6)]
    with Pool(4) as P: R=P.map(one,J,chunksize=1)
    for k,n in dict.fromkeys((r[0],r[1]) for r in R):
        q=[r for r in R if r[:2]==(k,n)]; print(f"{k:9s}{n:12s} passed {sum(r[5] for r in q)}/6  motion {sum(r[3] for r in q)}/6  held-out {[r[6] for r in q]}  e.g. {q[0][7]}")
