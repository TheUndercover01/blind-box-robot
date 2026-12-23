import sys,json
for l in open(sys.argv[1]):
    m=json.loads(l)
    if m["type"]=="assistant":
        for b in m["message"]["content"]:
            if b["type"]=="text": print("SAYS:",b["text"])
            elif b["type"]=="thinking" and b.get("thinking"): print("THINKS:",b["thinking"][:1500])
            elif b["type"]=="tool_use":
                i={k:v for k,v in b["input"].items() if k!="code"}; print("  CALL",b["name"].split("__")[-1],json.dumps(i)[:int(sys.argv[2])])
    elif m["type"]=="user" and isinstance(m["message"]["content"],list):
        for b in m["message"]["content"]:
            if b["type"]=="tool_result":
                t=b["content"] if isinstance(b["content"],str) else " ".join(x.get("text","[pic]") for x in b["content"])
                if any(k in t for k in("misfit","mass","match","Correct","tries","best")): print("  GOT",t[:350].replace("\n"," | "))
