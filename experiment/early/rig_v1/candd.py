"""Candidate runner. A separate process that is never told the truth: it replays probe commands on a guess and returns clean torques.
usage: candd.py PANDA_XML STATE_DIR PORT"""
import sys,json,time,numpy as np
from scene import Sim,parse,check
from rpc import serve
class Srv:
    def __init__(s,xml,sd): s.xml,s.sd,s.empty=xml,sd,{}
    def do(s,q):
        t=time.time(); cmds=[check(c) for c in q["cmds"]]
        if len(cmds)>10: return dict(error="too many probes in one run")
        b,mass=parse(q["xml"]); a,e=Sim(s.xml,b),Sim(s.xml,None); out=[]
        for c in cmds: out.append(np.round(a.probe(c)-e.probe(c),4).tolist())
        open(f"{s.sd}/cand_log.jsonl","a").write(json.dumps(dict(ts=t,code=q.get("code"),op=q.get("op"),cmds=cmds,xml=q["xml"],seconds=round(time.time()-t,2)))+"\n")
        return dict(traces=out,mass=mass,escaped=a.escaped)
if __name__=="__main__": serve(Srv(sys.argv[1],sys.argv[2]),int(sys.argv[3]))
