"""Scripted check of the whole path with the four tools' own code. No Claude attempts."""
import json,os,sys,time; D=sys.argv[1]; os.environ["BLIND_DIR"]=D+"/mcp"
import blindmcp as B
codes=json.load(open(D+"/truth/public.json"))["codes"]; n=[0,0]
def bad(f,*a):
    try: r=f(*a); print("  NOT REFUSED:",a[-1][:70] if isinstance(a[-1],str) else a,r[:80]); n[1]+=1
    except Exception as x: print("  refused:",str(x)[:110]); n[0]+=1
c=codes[0]; ok='<content><body pos="0 0 0.02"><geom type="box" size="0.02 0.02 0.02" mass="0.3"/></body></content>'
print(B.probe(c,"tilt forward 5")[:400])
print("hostile candidates and commands")
for x in ['<content><include file="/opt/blind/t/truthd.py"/></content>','<!DOCTYPE a [<!ENTITY e SYSTEM "file:///etc/passwd">]><content>&e;</content>','<mujoco><asset><mesh file="x.stl"/></mujoco>',
 '<content><body><geom type="mesh" mesh="g1" mass="1"/></body></content>','<content><body><geom type="sphere" size="0.02" mass="nan"/></body></content>','<content><plugin/></content>',
 '<content><body><geom type="sphere" size="0.02"/></body></content>','<content><body childclass="panda"><geom type="sphere" size="0.02" mass="1"/></body></content>','<content><body name="x"><freejoint/></body></content>',
 '<content><body><joint type="hinge" axis="0 0 0"/><geom type="sphere" size="0.02" mass="1"/></body></content>','<content>'+'<body><geom type="sphere" size="0.01" mass="0.1"/></body>'*9+'</content>']: bad(B.compare,c,x)
bad(B.probe,c,"tilt forward 90"); bad(B.probe,c,"tilt forward nan"); bad(B.probe,c,"snap twist 61"); bad(B.probe,c,"snap roll nan"); bad(B.probe,c,"reveal"); bad(B.probe,"../truth","tilt left 5"); bad(B.probe,"AAAAAA","tilt left 5")
bad(lambda: B.call(B.TRUTH,op="reveal")); bad(lambda: B.call(B.TRUTH,op="probe",code=c,cmd=["tilt"]))
print("candidate runs used after refusals:",B.load(c)["runs"],"(refusals should cost none)")
for i in range(7): B.probe(c,"tilt left 10" if i%2 else "tilt right 10")
bad(B.probe,c,"tilt left 5"); print(B.compare(c,ok,3)[:700])
for i in range(24): t=time.time(); B.simulate(c,ok,["tilt left 5"])
bad(B.compare,c,ok); print("submit:",B.submit(c,ok,"test",.1)); bad(B.probe,c,"tilt left 5"); bad(B.submit,c,ok,"x",.5)
P=["tilt forward 5","tilt left 5","tilt back 12","tilt right 12","shake roll 2.5 2","shake pitch 1.5 2","snap twist -60","snap pitch 25"]
for c in codes[1:]:
    for p in P: B.probe(c,p)
    B.compare(c,ok); B.submit(c,ok,"test",.1)
print("reveal hash",B.call(B.TRUTH,op="reveal")["text"]); print("refused",n[0],"slipped",n[1])
T={r["code"]:r for r in json.load(open(D+"/truth/truth.json"))["rows"]}
print("misfit of the true content and of a plain fixed block, all 8 probes")
import numpy as np
for c in codes[1:]:
    a=B.load(c); r=B.call(B.CAND,op="t",code=c,xml=T[c]["xml"],cmds=a["cmds"]); q=B.call(B.CAND,op="t",code=c,xml=ok,cmds=a["cmds"])
    print(c,T[c]["kind"],"truth",[round(float(B.misfit(p,o)[0]),2) for p,o in zip(r["traces"],a["obs"])],"block",[round(float(B.misfit(p,o)[0]),1) for p,o in zip(q["traces"],a["obs"])])
