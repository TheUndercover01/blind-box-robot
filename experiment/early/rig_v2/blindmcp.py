"""The four tools an attempt gets. Talks to the truth server for probes and to the candidate runner for guesses. Misfit uses only the noisy torques already shown."""
import json,os,urllib.request,time,numpy as np
from mcp.server.fastmcp import FastMCP
from scene import table,bins,NOISE
TRUTH,CAND="http://127.0.0.1:8741","http://127.0.0.1:8742"; MAXC=30; SD=os.environ.get("BLIND_DIR","/home/user/sim/blind/state")
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def call(u,**k):
    r=json.load(op.open(urllib.request.Request(u,json.dumps(k).encode()),timeout=600))
    if "error" in r: raise ValueError(r["error"])
    return r
s=FastMCP("sealedbox")
# counts and seen probes live on disk per attempt, so a restarted tool server cannot reset them
def load(c):
    if not c.isalnum(): raise ValueError("unknown attempt code")
    f=f"{SD}/att_{c}.json"; return json.load(open(f)) if os.path.exists(f) else dict(segs=[dict(cmds=[],obs=[])],runs=0)
def save(c,a): open(f"{SD}/att_{c}.json","w").write(json.dumps(a))
def spend(code,a):
    if a["runs"]>=MAXC: raise ValueError(f"no candidate runs left in this try (limit {MAXC}); submit your best guess")
def misfit(p,o):
    p,o=np.array(p),np.array(o); n=len(o)/20; d=(bins(p)[0]-bins(o)[0])/(NOISE/np.sqrt(n)); return np.sqrt((d**2).mean()),np.sqrt((d**2).mean(0))
@s.tool()
def probe(code:str,command:str)->str:
    """Move the real sealed box. command: 'turn AXIS DEGREES', 'tilt DIRECTION DEGREES', 'shake AXIS HZ SECONDS', 'twist HZ SECONDS' or 'snap AXIS DEGREES'. At most 10 per try."""
    a=load(code); r=call(TRUTH,op="probe",code=code,cmd=command.split()); a["segs"][-1]["cmds"].append(r["cmd"]); a["segs"][-1]["obs"].append(r["trace"]); save(code,a)
    return f"try {r['tr']}, probe {r['n']} of {r['max']}: {' '.join(map(str,r['cmd']))}\ntorque change against the empty box, Nm: mean per time bin (spread in the bin)\n"+table(np.array(r["trace"]))
@s.tool()
def simulate(code:str,candidate:str,commands:list[str])->str:
    """Run your own candidate content through any list of probe commands (in order, starting fresh) and see the torques it would give, without noise. Uses one of your 30 candidate runs per try."""
    a=load(code); spend(code,a); r=call(CAND,op="simulate",code=code,xml=candidate,cmds=[c.split() for c in commands][:8]); a["runs"]+=1; save(code,a)
    w="\nWARNING: a loose body left the box, so this content does not fit." if r["escaped"] else ""
    return f"candidate run {a['runs']} of {MAXC}, total mass {r['mass']:.3f} kg{w}\n"+"\n".join(f"{c}\n"+table(np.array(t),False) for c,t in zip(commands,r["traces"]))
@s.tool()
def compare(code:str,candidate:str,show_probe:int=0)->str:
    """Replay every probe you have made, in order (each try from a fresh start), on your candidate content and compare with the torques you measured. show_probe: number of a probe, counted across all tries, whose leftover error you want as a table (0 for none). Uses one of your 30 candidate runs per try."""
    a=load(code)
    g=[s for s in a["segs"] if s["cmds"]]
    if not g: raise ValueError("make a probe first")
    spend(code,a); R=[call(CAND,op="compare",code=code,xml=candidate,cmds=s["cmds"]) for s in g]; r=dict(mass=R[0]["mass"],escaped=any(x["escaped"] for x in R),traces=[t for x in R for t in x["traces"]]); C=[c for s in g for c in s["cmds"]]; O=[o for s in g for o in s["obs"]]; a["runs"]+=1; save(code,a); L=[]; F=[]
    for i,(c,p,o) in enumerate(zip(C,r["traces"],O)):
        f,j=misfit(p,o); F.append(f); L.append(f"probe {i+1} ({' '.join(map(str,c))}): misfit {f:.2f}; by joint "+" ".join(f"{x:.1f}" for x in j))
    open(f"{SD}/misfit_log.jsonl","a").write(json.dumps(dict(ts=time.time(),code=code,run=a["runs"],misfit=[round(float(x),3) for x in F],xml=candidate))+"\n")
    out=f"candidate run {a['runs']} of {MAXC}, total mass {r['mass']:.3f} kg. Misfit 1.0 means nothing but sensor noise is left.\n"+"\n".join(L)+f"\nall probes: {np.sqrt(np.mean(np.square(F))):.2f}"
    if r["escaped"]: out+="\nWARNING: a loose body left the box, so this content does not fit."
    if 0<show_probe<=len(F): out+=f"\nprobe {show_probe}, measured minus candidate, Nm\n"+table(np.array(O[show_probe-1])-np.array(r["traces"][show_probe-1]),False)
    return out
@s.tool()
def submit(code:str,candidate:str,what_is_inside:str,confidence:float)->str:
    """Submit your answer for this try: a candidate content, a plain description of what is inside and how it moves, and your confidence from 0 to 1."""
    if not 0<=confidence<=1: raise ValueError("confidence must be 0 to 1")
    r=call(TRUTH,op="submit",code=code,xml=candidate,note=what_is_inside,confidence=confidence)
    if r["state"]=="next": a=load(code); a["segs"].append(dict(cmds=[],obs=[])); a["runs"]=0; save(code,a)
    return r["text"]
if __name__=="__main__": s.run()
