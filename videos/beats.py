import json,numpy as np,mujoco,sys
sys.path.insert(0,'.'); import replay; from scene import motion
def times(kind,tr=1):
    t=.6; out=[]
    for p in json.load(open(f'data/{kind}/probes.json')):
        if p['try_']!=tr: continue
        a,b=motion(p['cmd']); r=sum(x[2] for x in a); k=sum(x[2] for x in b); out.append((p['n'],' '.join(map(str,p['cmd'])),t,t+r,t+r+k)); t+=r+k
    return out
if __name__=='__main__':
    for kind,tr in [('hammer',1),('dumbbell',1),('dumbbell',2),('pan',1),('pan',2)]:
        m,z=replay.load(kind,tr); d=mujoco.MjData(m); P=[]
        b=m.jnt_bodyid[[j for j in range(m.njnt) if m.jnt_type[j]==0][0]]
        for r in z[::10]:
            d.qpos[:]=r[1:1+m.nq]; mujoco.mj_forward(m,d); c=d.body('crate'); R=c.xmat.reshape(3,3); p=R.T@(d.xpos[b]-c.xpos)*1000; ax=R.T@d.xmat[b].reshape(3,3); P.append(np.r_[p,ax[:,2],ax[:,0]])
        P=np.array(P); print('##',kind,tr,len(z))
        for n,c,a,e,f in times(kind,tr):
            i=np.linspace(a*10,f*10-1,9).astype(int); i=np.minimum(i,len(P)-1); print(n,c,f'{a:.1f}-{e:.1f}-{f:.1f}'); print('   x',P[i,0].round().astype(int),'y',P[i,1].round().astype(int),'z',P[i,2].round().astype(int),'up.z',P[i,5].round(1),'hd',np.degrees(np.arctan2(P[i,7],P[i,6])).round().astype(int))
