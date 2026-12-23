"""Truth server. Draws the hidden contents in memory, prints only their hash, answers probe and submit. The truth is written to disk only by 'reveal', after every attempt has ended.
usage: truthd.py PANDA_XML STATE_DIR PORT KIND,KIND,... ATTEMPTS_PER_BOX"""
import sys,os,re,json,time,hashlib,secrets,threading,numpy as np
from rpc import serve
import scene
from scene import Sim,parse,check,Bad,NOISE,table
from score import score
MAXP,MAXT=10,3   # probes per try, tries per agent
def content(kind,r):
    """Loose odd-shaped objects, uniform density, lying flat, random size, mass, friction, place and heading."""
    if kind=="L": a,b,h=r.uniform(.034,.042),r.uniform(.02,.028),r.uniform(.010,.013); g=[("box",(a,h,h),(0,0,0),(0,0,0),8*a*h*h),("box",(h,b,h),(-a+h,b+h,0),(0,0,0),8*b*h*h)]; z=h
    elif kind=="dumbbell": R,q,d=r.uniform(.020,.025),r.uniform(.012,.017),r.uniform(.026,.032); g=[("sphere",(R,),(-d,0,0),(0,0,0),R**3*4.19),("sphere",(q,),(d,0,0),(0,0,0),q**3*4.19),("capsule",(.005,d),(0,0,0),(0,90,0),np.pi*.005**2*(2*d-R-q))]; z=R
    elif kind=="T": a,b,h=r.uniform(.034,.042),r.uniform(.018,.026),r.uniform(.010,.013); g=[("box",(a,h,h),(0,0,0),(0,0,0),8*a*h*h),("box",(h,b,h),(0,b+h,0),(0,0,0),8*b*h*h)]; z=h
    elif kind=="brick": a,b,h=r.uniform(.032,.042),r.uniform(.017,.023),r.uniform(.010,.014); g=[("box",(a,b,h),(0,0,0),(0,0,0),8*a*b*h)]; z=h
    elif kind=="tripod":   # three arms of different length from one corner, not flat, with a ball on the longest
        h,R=r.uniform(.009,.011),r.uniform(.016,.019); a,b,q=r.uniform(.028,.033),r.uniform(.02,.026),r.uniform(.016,.021); z=R
        g=[("box",(a,h,h),(a,0,0),(0,0,0),8*a*h*h),("box",(h,b,h),(0,b,0),(0,0,0),8*b*h*h),("box",(h,h,q),(0,0,q),(0,0,0),8*q*h*h),("sphere",(R,),(2*a,0,0),(0,0,0),4.19*R**3)]
    else: R,q=r.uniform(.016,.021),r.uniform(.028,.036); g=[("cylinder",(R,q),(0,0,0),(90,0,0),2*np.pi*R*R*q)]; z=R
    v=sum(x[4] for x in g); M=v*r.uniform(7000,9000)   # steel to brass; B03 used an impossible density
    c=sum(np.array(x[2])*x[4] for x in g)/v; f=r.uniform(.2,.5)
    ext=max(np.linalg.norm(np.array(x[2])-c)+np.linalg.norm(x[1]) for x in g); p=r.uniform(-1,1,2)*max(.062-ext,0)
    return f'<content><body pos="{p[0]:.4f} {p[1]:.4f} {z+c[2]+.001:.4f}" euler="0 0 {r.uniform(0,360):.1f}"><freejoint/>'+"".join(f'<geom type="{t}" size="{" ".join(f"{u:.4f}" for u in s)}" pos="{" ".join(f"{u:.4f}" for u in np.array(o)-c)}" euler="{e[0]} {e[1]} {e[2]}" mass="{M*w/v:.4f}" friction="{f:.3f}"/>' for t,s,o,e,w in g)+"</body></content>"
def felt(xml,c):
    """How far the content is from the same mass fixed in place, in units of sensor noise: the largest misfit over three standard probes."""
    a,b=Sim(xml,parse(c)[0]),Sim(xml,parse(re.sub(r"<(freejoint|joint)[^>]*/>","",c))[0]); w=0.
    for p in(["tilt","right",12.],["shake","pitch",2.2,2.],["shake","roll",2.2,2.]):
        d=scene.bins(a.probe(p)-b.probe(p))[0]; w=max(w,float(np.sqrt((d**2).mean())/(NOISE/np.sqrt(10))))
    return w
def draw(xml,kind,r):
    """Redraw contents whose motion the arm could not feel at all (under 3 times the noise). In a check, 7 of 60 random draws were like that, and no guesser could get it right."""
    while 1:
        c=content(kind,r)
        if felt(xml,c)>=3: return c
class Srv:
    def __init__(s,xml,sd,kinds,k):
        s.xml,s.sd=xml,sd; s.lock=threading.Lock(); r=np.random.default_rng(secrets.randbits(128)); rows=[]
        kinds=kinds.split(","); r.shuffle(kinds)
        for i,kd in enumerate(kinds):
            c=draw(xml,str(kd),r); seed=int(r.integers(1,2**40))
            rows+=[dict(code="".join(r.choice(list("ABCDEFGHJKLMNPQRSTUVWXYZ23456789"),6)),box=i,kind=str(kd),xml=c,seed=seed) for _ in range(k)]
        r.shuffle(rows); s.blob=json.dumps(dict(salt=secrets.token_hex(16),rows=rows)); s.live={x["code"]:dict(t=x,sim=None,n=0,cmds=[],tr=1,tot=0,done=False,l=threading.Lock()) for x in rows}
        s.hash=hashlib.sha256(s.blob.encode()).hexdigest(); open(f"{sd}/public.json","w").write(json.dumps(dict(sha256=s.hash,codes=[[x["code"] for x in rows if x["box"]==b] for b in r.permutation(len(kinds)).tolist()])))
    def log(s,**k):
        with s.lock: open(f"{s.sd}/truth_log.jsonl","a").write(json.dumps(dict(ts=time.time(),**k))+"\n")
    def do(s,q):
        if q["op"]=="reveal":
            if not all(a["done"] for a in s.live.values()): return dict(error="attempts still open")
            open(f"{s.sd}/truth.json","w").write(s.blob); return dict(text=s.hash)
        a=s.live.get(q.get("code"))
        if not a: return dict(error="unknown attempt code")
        with a["l"]:
            if a["done"]: return dict(error="this attempt has ended")
            if q["op"]=="submit":
                if not parse(q["xml"])[1]: raise Bad("the candidate is empty; it needs at least one geom with a mass")
                # the scorer's rules are fixed; the agent hears only right or not yet, never which part was wrong
                r=score(s.xml,a["t"],q["xml"],a["cmds"],a["t"]["seed"]); T=a["tr"]
                if a["sim"]: np.savez_compressed(f"{s.sd}/traj_{q['code']}_try{T}.npz",states=np.array(a["sim"][0].states))
                s.log(code=q["code"],**{"try":T},submit=q["xml"],score=r,note=q.get("note","")[:4000],confidence=q.get("confidence"),probes=a["n"],escaped=bool(a["sim"] and a["sim"][0].escaped))
                if r["passed"]: a["done"]=True; return dict(text="Correct. The attempt is over.",state="done")
                if T>=MAXT: a["done"]=True; return dict(text="Not a match. That was the last try, so the attempt is over.",state="done")
                a.update(tr=T+1,sim=None,n=0,cmds=[]); return dict(text=f"Not a match yet. This was try {T} of {MAXT}. The box has been put back as it was at the start. You have {MAXP} new probes and 30 new candidate runs for try {T+1}.",state="next")
            if q["op"]!="probe": return dict(error="unknown request")
            if a["n"]>=MAXP: return dict(error=f"no probes left in this try (limit {MAXP})")
            c=check(q["cmd"])
            if not a["sim"]: a["sim"]=(Sim(s.xml,parse(a["t"]["xml"])[0]),Sim(s.xml,None))
            clean=a["sim"][0].probe(c)-a["sim"][1].probe(c); a["n"]+=1; a["tot"]+=1; a["cmds"].append(c)
            tr=clean+np.random.default_rng([a["t"]["seed"],a["tot"]]).normal(0,NOISE,clean.shape)
            s.log(code=q["code"],**{"try":a["tr"]},probe=a["n"],cmd=c,noisy=np.round(tr,4).tolist(),clean=np.round(clean,4).tolist())
            return dict(n=a["n"],max=MAXP,tr=a["tr"],cmd=c,trace=np.round(tr,4).tolist())
if __name__=="__main__":
    S=Srv(sys.argv[1],sys.argv[2],sys.argv[4],int(sys.argv[5])); print("sha256",S.hash,flush=True); serve(S,int(sys.argv[3]))
