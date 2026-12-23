"""The four tools an attempt gets. Talks to the truth server for probes and to the candidate runner for guesses. Misfit uses only the noisy torques already shown."""
import json,os,urllib.request,time,numpy as np
from mcp.server.fastmcp import FastMCP
from scene import table,bins,NOISE
from mcp.server.fastmcp import Image
TOOLS=os.environ.get('BLIND_TOOLS','base')   # base, view, tune
MAXTUNE=4
TRUTH,CAND="http://127.0.0.1:8741","http://127.0.0.1:8742"; MAXC=30; SD=os.environ.get("BLIND_DIR","/home/user/sim/blind/state")
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def call(u,**k):
    r=json.load(op.open(urllib.request.Request(u,json.dumps(k).encode()),timeout=3000))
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
def submit(code:str,candidate:str,object_name:str,what_is_inside:str,confidence:float)->str:
    """Submit your answer for this try: a candidate content, object_name (the everyday name of the object, one name, at most 3 words), a plain description of what is inside and how it moves, and your confidence from 0 to 1."""
    if not 0<=confidence<=1: raise ValueError("confidence must be 0 to 1")
    r=call(TRUTH,op="submit",code=code,xml=candidate,name=object_name,note=what_is_inside,confidence=confidence)
    if r["state"]=="next": a=load(code); a["segs"].append(dict(cmds=[],obs=[])); a["runs"]=0; save(code,a)
    return r["text"]
def allp(a): return [(i,c,o) for i,(c,o) in enumerate(((c,o) for g in a["segs"] for c,o in zip(g["cmds"],g["obs"])),1)]
if TOOLS in("view","tune"):
    import locate as LO,view as VI
    @s.tool()
    def locate(code:str)->str:
        """Work out, from the steady torques at the end of every turn, tilt and snap so far, the total mass and where the centre of weight sat in the box in each pose, with error bars. Free: uses no candidate run."""
        A=allp(load(code)); return LO.text([c for _,c,_ in A],[o for _,_,o in A])
    @s.tool()
    def plot(code:str,probes:list[int])->Image:
        """Picture of the measured torques over time for up to 3 of your probes (numbers counted across all tries), the four busiest joints each. Free: uses no candidate run."""
        A={i:(i," ".join(map(str,c)),np.array(o)) for i,c,o in allp(load(code))}; I=[A[i] for i in probes[:3] if i in A]
        if not I: raise ValueError("no such probe")
        return Image(data=VI.plot_probes(I),format="png")
    @s.tool()
    def look(code:str,candidate:str,show_probe:int)->Image:
        """Picture for one probe (number counted across all tries): measured against your candidate's torques over time, and 3D views of YOUR OWN candidate lying in the box before the move, at the end of the hold and after it. The red arrow is gravity. It never shows the real content. Uses one of your 30 candidate runs per try."""
        a=load(code); n=0
        for g in a["segs"]:
            if n<show_probe<=n+len(g["cmds"]):
                spend(code,a); k=show_probe-n; r=call(CAND,op="look",code=code,xml=candidate,cmds=g["cmds"][:k]); a["runs"]+=1; save(code,a)
                return Image(data=VI.look(show_probe," ".join(map(str,g["cmds"][k-1])),np.array(g["obs"][k-1]),np.array(r["traces"][-1]),r["poses"]),format="png")
            n+=len(g["cmds"])
        raise ValueError("no such probe")
if TOOLS=="tune":
    @s.tool()
    def tune(code:str,template:str,numbers:dict[str,list[float]],probe_try:int=0)->str:
        """Let the computer find the best numbers for a kind of shape that you choose. template: a candidate where any number may be written as {expression} using your own named numbers, for example size="{a} {t} {t}" pos="{a-t} 0 0". numbers: up to 12 names, each [start, low, high]. It tries 320 settings against all probes of one try (probe_try, 0 for the latest with probes) and returns the best. It only tunes numbers and cannot change the kind of shape. At most 4 per try, apart from your candidate runs."""
        a=load(code); G=[(i,g) for i,g in enumerate(a["segs"],1) if g["cmds"]]; k=str(len(a["segs"])); T=a.setdefault("tunes",{})
        if not G: raise ValueError("make a probe first")
        if T.get(k,0)>=MAXTUNE: raise ValueError(f"no tunes left in this try (limit {MAXTUNE})")
        i,g=next(((i,g) for i,g in G if i==probe_try),G[-1]); r=call(CAND,op="tune",code=code,xml=template,params=numbers,cmds=g["cmds"],obs=g["obs"]); a=load(code); T=a.setdefault("tunes",{}); T[k]=T.get(k,0)+1; save(code,a)
        return f"tune {T[k]} of {MAXTUNE}, on the {len(g['cmds'])} probes of try {i}: misfit {r['first']:.2f} at your start, {r['best']:.2f} at the best setting\n"+", ".join(f"{n} = {v:.5g}" for n,v in r["params"].items())+"\n"+r["xml"]
if __name__=="__main__": s.run()
