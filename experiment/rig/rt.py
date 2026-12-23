import json,urllib.request,sys
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
c=json.load(open(sys.argv[1]+"/truth/public.json"))["codes"][0][0]
def f(**k): return json.load(op.open(urllib.request.Request("http://127.0.0.1:8741",json.dumps(k).encode()),timeout=300))
for q in sys.argv[2:]: r=f(op="probe",code=c,cmd=q.split()); print(r.get("n"),r.get("error"),str(r.get("trace"))[:60])
