"""Run one blind attempt with a named model through the Claude command line. Only the four experiment tools, no settings, no project notes. usage: agent.py STATE_DIR CODE MODEL base|view|tune"""
import json,os,subprocess,sys,time
D,code,model,TS=sys.argv[1:5]; H="/home/user/sim/b5"; W=f"{D}/agents/{code}"; os.makedirs(W,exist_ok=True)
json.dump({"mcpServers":{"sealedbox":{"type":"stdio","command":"/opt/simvenv/bin/python","args":[H+"/blindmcp.py"],"env":{"BLIND_DIR":D+"/mcp","BLIND_TOOLS":TS}}}},open(W+"/mcp.json","w"))
T=",".join("mcp__sealedbox__"+t for t in["probe","simulate","compare","submit"]+dict(base=[],view=["locate","plot","look"],tune=["locate","plot","look","tune"])[TS]); t0=time.time()
cmd=["claude","-p","--model",model,"--tools","","--mcp-config",W+"/mcp.json","--strict-mcp-config","--setting-sources","","--allowedTools",T,"--system-prompt","You are taking part in a sealed-box experiment. Follow the brief you are given and use only your tools.","--output-format","stream-json","--verbose","--max-turns","160"]
brief=open(H+"/brief.md").read().replace("{CODE}",code).replace("{EXTRA}","" if TS=="base" else open(f"{H}/brief_{TS}.txt").read()).replace("share a limit","share a limit" if TS=="base" else "and look share a limit").replace("simulate and compare and look","simulate, compare and look")
env={**os.environ,"MCP_TOOL_TIMEOUT":"3600000","CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS":"3600000"}; open(W+"/stream.jsonl","w").close(); sid=None
def over(): return any('attempt is over' in l for l in open(W+"/stream.jsonl") if '"tool_result"' in l)
go=0
while go<6:     # if the agent ends its turn early, the same conversation is resumed with a neutral line
    with open(W+"/stream.jsonl","a") as o,open(W+"/err.txt","a") as e: subprocess.run(cmd+(["--resume",sid] if sid else []),input=brief if not sid else "The attempt is not over yet. Please continue.",text=True,stdout=o,stderr=e,cwd=W,env=env,timeout=20000)
    if over(): break
    for l in open(W+"/stream.jsonl"): sid=json.loads(l).get("session_id") or sid
    R=[json.loads(l) for l in open(W+"/stream.jsonl") if '"type":"result"' in l]
    if R and "hit your" in str(R[-1].get("result")): print("usage limit, waiting 10 minutes",flush=True); time.sleep(600); continue
    go+=1; print("resumed after an early stop",go,flush=True)
ids=set(); u={}; tools={}
for l in open(W+"/stream.jsonl"):
    m=json.loads(l)
    if m["type"]=="system" and m.get("subtype")=="init": print("tools",m.get("tools"),"model",m.get("model"))
    if m["type"]=="assistant":
        for b in m["message"]["content"]:
            if b["type"]=="tool_use": tools[b["name"]]=tools.get(b["name"],0)+1
    if m["type"]=="result": print(code,model,"turns",m.get("num_turns"),"cost_usd_listed",m.get("total_cost_usd"),"models",json.dumps(m.get("modelUsage"))); print("FINAL",m.get("result"))
print("calls",tools,"seconds",round(time.time()-t0))
