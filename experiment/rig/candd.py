"""Candidate runner. A separate process that is never told the truth: it replays probe commands on a guess and returns clean torques.
usage: candd.py PANDA_XML STATE_DIR PORT"""
import sys,json,time,numpy as np
from scene import Sim,parse,check
from rpc import serve
from multiprocessing import get_context
import threading
import tune as TU
import mujoco
from scene import FL
GN={2:'sphere',3:'capsule',4:'ellipsoid',5:'cylinder',6:'box'}
class Srv:
    def __init__(s,xml,sd): s.xml,s.sd,s.empty=xml,sd,{}; s.tl=threading.Lock(); s.pool=get_context('forkserver').Pool(4)
    def poses(s,a,k):
        """the guess's shapes in the box frame, and which way is up, at saved instant k"""
        m=a.m; d=mujoco.MjData(m); st=a.states[k]; d.qpos[:]=st[1:1+m.nq]; mujoco.mj_forward(m,d); c=d.body("crate"); C=c.xmat.reshape(3,3); F=np.diag([1.,-1.,-1.]); G=[]
        for i in range(m.ngeom):
            if m.geom(i).name.startswith("g") and m.geom(i).name[1:].isdigit(): t=GN[int(m.geom_type[i])]; G.append((t,m.geom_size[i][:{"sphere":1,"capsule":2,"cylinder":2}.get(t,3)].round(5).tolist(),(F@(C.T@(d.geom_xpos[i]-c.xpos))+[0,0,FL]).round(5).tolist(),(F@C.T@d.geom_xmat[i].reshape(3,3)).round(5).ravel().tolist()))
        return ((C@F).T@[0,0,1.]).round(3).tolist(),G
    def do(s,q):
        if q["op"]=="tune":
            with s.tl: f,b,p,x=TU.tune(s.pool,s.xml,q["xml"],q["params"],[check(c) for c in q["cmds"]],q["obs"])
            open(f"{s.sd}/tune_log.jsonl","a").write(json.dumps(dict(ts=time.time(),code=q.get("code"),template=q["xml"],params=q["params"],first=f,best=b,out=p,xml=x))+"\n"); return dict(first=f,best=b,params=p,xml=x)
        t=time.time(); cmds=[check(c) for c in q["cmds"]]
        if len(cmds)>10: return dict(error="too many probes in one run")
        b,mass=parse(q["xml"]); a,e=Sim(s.xml,b),Sim(s.xml,None); out=[]; P=None
        for i,c in enumerate(cmds):
            n0=len(a.states); out.append(np.round(a.probe(c)-e.probe(c),4).tolist())
            if q['op']=='look' and i==len(cmds)-1: P=[(w,*s.poses(a,k)) for w,k in(('before the move',max(n0-1,0)),('at the end of the hold',n0+len(out[-1])-1),('after it is level again',len(a.states)-1))]
        open(f"{s.sd}/cand_log.jsonl","a").write(json.dumps(dict(ts=t,code=q.get("code"),op=q.get("op"),cmds=cmds,xml=q["xml"],seconds=round(time.time()-t,2)))+"\n")
        return dict(poses=P,traces=out,mass=mass,escaped=a.escaped)
if __name__=="__main__": serve(Srv(sys.argv[1],sys.argv[2]),int(sys.argv[3]))
