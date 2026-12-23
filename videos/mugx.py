import json,re,numpy as np; from simg import PX,Sim,parse,strip; from scene import bins,NOISE
T=open('data/mug/reasoning.txt').read(); C=[json.loads(l[l.index('{'):])['candidate'] for l in T.splitlines() if 'CALL compare' in l]
S=json.load(open('data/mug/submits.json')); P=[p for p in json.load(open('data/mug/probes.json')) if p['try_']==1]
out={}
for nm,x in [('can',C[0]),('handle',C[1]),('final',S[0]['xml'])]:
    s=Sim(PX,parse(strip(x))[0]); e=Sim(PX,None); out[nm]=[s.probe(p['cmd'])-e.probe(p['cmd']) for p in P]
tot={}
for n,p in enumerate(P):
    r=np.array(p['torque_measured']); br=bins(r)[0]; row=[]
    for nm in out:
        d=(bins(out[nm][n])[0]-br)/(NOISE/np.sqrt(len(r)/20)); m=float(np.sqrt((d**2).mean())); tot.setdefault(nm,[]).append(m); row.append((nm,round(m,2),np.sqrt((d**2).mean(0)).round(1).tolist()))
    print(n+1,p['cmd'],*row,sep='\n   ')
for nm in tot: print(nm,[round(float(np.sqrt(np.mean(np.square(tot[nm][:k])))),2) for k in range(4,len(P)+1)])
np.savez('mugx.npz',**{f'{nm}{n}':bins(out[nm][n])[0] for nm in out for n in range(len(P))},**{f'real{n}':bins(np.array(p['torque_measured']))[0] for n,p in enumerate(P)})
print(C[0]); print(len(P[0]['torque_measured']),P[0].keys())
