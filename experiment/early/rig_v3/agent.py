"""Run one blind attempt with a named model through the Claude command line. Only the four experiment tools, no settings, no project notes. usage: agent.py STATE_DIR CODE MODEL base|view|tune"""
import json,os,subprocess,sys,time
D,code,model,TS=sys.argv[1:5]; H="/home/user/sim/b4"; W=f"{D}/agents/{code}"; os.makedirs(W,exist_ok=True)
json.dump({"mcpServers":{"sealedbox":{"type":"stdio","command":"/opt/simvenv/bin/python","args":[H+"/blindmcp.py"],"env":{"BLIND_DIR":D+"/mcp","BLIND_TOOLS":TS}}}},open(W+"/mcp.json","w"))
T=",".join("mcp__sealedbox__"+t for t in["probe","simulate","compare","submit"]+dict(base=[],view=["locate","plot","look"],tune=["locate","plot","look","tune"])[TS]); t0=time.time()
cmd=["claude","-p","--model",model,"--tools","","--mcp-config",W+"/mcp.json","--strict-mcp-config","--setting-sources","","--allowedTools",T,"--system-prompt","You are taking part in a sealed-box experiment. Follow the brief you are given and use only your tools.","--output-format","stream-json","--verbose","--max-turns","160"]
with open(W+"/stream.jsonl","w") as o,open(W+"/err.txt","w") as e: subprocess.run(cmd,input=open(H+"/brief.md").read().replace("{CODE}",code).replace("{EXTRA}","" if TS=="base" else open(f"{H}/brief_{TS}.txt").read()).replace("share a limit","share a limit" if TS=="base" else "and look share a limit").replace("simulate and compare and look","simulate, compare and look"),text=True,stdout=o,stderr=e,cwd=W,env={**os.environ,"MCP_TOOL_TIMEOUT":"600000"},timeout=7000)
ids=set(); u={}; tools={}
for l in open(W+"/stream.jsonl"):
    m=json.loads(l)
    if m["type"]=="system" and m.get("subtype")=="init": print("tools",m.get("tools"),"model",m.get("model"))
    if m["type"]=="assistant":
        for b in m["message"]["content"]:
            if b["type"]=="tool_use": tools[b["name"]]=tools.get(b["name"],0)+1
    if m["type"]=="result": print(code,model,"turns",m.get("num_turns"),"cost_usd_listed",m.get("total_cost_usd"),"models",json.dumps(m.get("modelUsage"))); print("FINAL",m.get("result"))
print("calls",tools,"seconds",round(time.time()-t0))
