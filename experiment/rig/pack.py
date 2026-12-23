"""pack.py KIND STATE_DIR CODE REAL_XML_FILE|-  : everything a video needs for one finished blind run"""
import sys,json,re,os,glob,shutil,subprocess,numpy as np
kind,D,code,real=sys.argv[1:5]; O=f"/mnt/project-files/robotics-sim/SIM-001/video-data/{kind}"; os.makedirs(O,exist_ok=True)
J=lambda f:[json.loads(l) for l in open(f)] if os.path.exists(f) else []
L=[r for r in J(D+"/truth/truth_log.jsonl") if r["code"]==code]
pr=[dict(ts=r["ts"],try_=r["try"],n=r["probe"],cmd=r["cmd"],torque_measured=r["noisy"]) for r in L if "probe" in r]; sub=[dict(ts=r["ts"],try_=r["try"],name=r["name"],confidence=r["confidence"],what_is_inside=r["note"],xml=r["submit"],score=r["score"]) for r in L if "submit" in r]
json.dump(pr,open(O+"/probes.json","w")); json.dump(sub,open(O+"/submits.json","w"),indent=1)
g=[dict(ts=r["ts"],kind="tuned",xml=r["xml"],mismatch=r["best"]) for r in J(D+"/cand/tune_log.jsonl") if r["code"]==code]+[dict(ts=r["ts"],kind=r["op"],xml=r["xml"]) for r in J(D+"/cand/cand_log.jsonl") if r["code"]==code]
json.dump(sorted(g,key=lambda r:r["ts"]),open(O+"/guesses.json","w"),indent=1)
for f in glob.glob(f"{D}/truth/traj_{code}_try*.npz"): shutil.copy(f,O+"/motion_"+f.split("_")[-1])
st=f"{D}/agents/{code}/stream.jsonl"; open(O+"/reasoning.txt","w").write(subprocess.run([sys.executable,"/home/user/sim/b5/story.py",st,"100000"],capture_output=True,text=True).stdout)
if real!="-": shutil.copy(real,O+"/real.xml")
print(kind,len(pr),len(sub),len(g),sorted(os.listdir(O)))
