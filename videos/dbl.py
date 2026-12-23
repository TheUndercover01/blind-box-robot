import json,numpy as np; from simg import PX,Sim,parse,strip; from scene import bins,NOISE
S=json.load(open('data/dumbbell/submits.json')); P=[p for p in json.load(open('data/dumbbell/probes.json')) if p['try_']==2]; O={}
def run(x): s=Sim(PX,parse(strip(x))[0]); e=Sim(PX,None); return [s.probe(p['cmd'])-e.probe(p['cmd']) for p in P[:6]]
A,B=run(S[0]['xml']),run(S[1]['xml'])
for n in range(6):
    r=np.array(P[n]['torque_measured']); br=bins(r)[0]; o=[]
    for q in(A[n],B[n]): d=(bins(q)[0]-br)/(NOISE/np.sqrt(len(r)/20)); o.append((round(float(np.sqrt((d**2).mean())),2),np.sqrt((d**2).mean(0)).round(1).tolist()))
    print(n+1,P[n]['cmd'],'bottle',o[0],'dumbbell',o[1])
    if n in(0,1): 
        for j in (4,6): print(' J',j+1,'real',br[:,j].round(2).tolist(),'\n   bot',bins(A[n])[0][:,j].round(2).tolist(),'\n   dum',bins(B[n])[0][:,j].round(2).tolist())
