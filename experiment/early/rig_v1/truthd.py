"""Truth server. Draws the hidden contents in memory, prints only their hash, answers probe and submit. The truth is written to disk only by 'reveal', after every attempt has ended.
usage: truthd.py PANDA_XML STATE_DIR PORT N_BALL N_PENDULUM ATTEMPTS_PER_BOX"""
import sys,os,re,json,time,hashlib,secrets,threading,numpy as np
from rpc import serve
import scene
from scene import Sim,parse,check,Bad,NOISE,table
MAXP=8
def content(kind,r):
    m=r.uniform(.1,.6)
    if kind=="ball":
        R=r.uniform(.015,.028); x,y=r.uniform(-.035,.035,2)
        return f'<content><body pos="{x:.4f} {y:.4f} {R+.001:.4f}"><freejoint/><geom type="sphere" size="{R:.4f}" mass="{m:.4f}" friction="{r.uniform(.15,.5):.3f}"/></body></content>'
    L=r.uniform(.03,.052); R=r.uniform(.012,min(.02,L-.006)); x,y=r.uniform(-.015,.015,2); h=r.uniform(0,np.pi); d=np.exp(r.uniform(np.log(.0015),np.log(.006)))
    return f'<content><body pos="{x:.4f} {y:.4f} {2*scene.FL:.4f}"><joint type="hinge" axis="{np.cos(h):.4f} {np.sin(h):.4f} 0" damping="{d:.5f}"/><geom type="sphere" pos="0 0 {-L:.4f}" size="{R:.4f}" mass="{m:.4f}" friction="0.3"/></body></content>'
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
    def __init__(s,xml,sd,nb,np_,k):
        s.xml,s.sd=xml,sd; s.lock=threading.Lock(); r=np.random.default_rng(secrets.randbits(128)); rows=[]
        kinds=["ball"]*nb+["pendulum"]*np_; r.shuffle(kinds)
        for i,kd in enumerate(kinds):
            c=draw(xml,str(kd),r); seed=int(r.integers(1,2**40))
            rows+=[dict(code="".join(r.choice(list("ABCDEFGHJKLMNPQRSTUVWXYZ23456789"),6)),box=i,kind=str(kd),xml=c,seed=seed) for _ in range(k)]
        r.shuffle(rows); s.blob=json.dumps(dict(salt=secrets.token_hex(16),rows=rows)); s.live={x["code"]:dict(t=x,sim=None,n=0,cmds=[],done=False,l=threading.Lock()) for x in rows}
        s.hash=hashlib.sha256(s.blob.encode()).hexdigest(); open(f"{sd}/public.json","w").write(json.dumps(dict(sha256=s.hash,codes=[x["code"] for x in rows])))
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
                parse(q["xml"]); a["done"]=True
                if a["sim"]: np.savez_compressed(f"{s.sd}/traj_{q['code']}.npz",states=np.array(a["sim"][0].states))
                s.log(code=q["code"],submit=q["xml"],note=q.get("note","")[:4000],confidence=q.get("confidence"),probes=a["n"],escaped=bool(a["sim"] and a["sim"][0].escaped)); return dict(text="Submitted. The attempt is over.")
            if q["op"]!="probe": return dict(error="unknown request")
            if a["n"]>=MAXP: return dict(error=f"no probes left (limit {MAXP})")
            c=check(q["cmd"])
            if not a["sim"]: a["sim"]=(Sim(s.xml,parse(a["t"]["xml"])[0]),Sim(s.xml,None))
            clean=a["sim"][0].probe(c)-a["sim"][1].probe(c); a["n"]+=1; a["cmds"].append(c)
            tr=clean+np.random.default_rng([a["t"]["seed"],a["n"]]).normal(0,NOISE,clean.shape)
            s.log(code=q["code"],probe=a["n"],cmd=c,noisy=np.round(tr,4).tolist(),clean=np.round(clean,4).tolist())
            return dict(n=a["n"],max=MAXP,cmd=c,trace=np.round(tr,4).tolist())
if __name__=="__main__":
    S=Srv(sys.argv[1],sys.argv[2],*map(int,sys.argv[4:7])); print("sha256",S.hash,flush=True); serve(S,int(sys.argv[3]))
