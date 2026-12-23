"""Replay Claude's own candidate models through the same probe commands (its 'simulate/compare' tool does exactly this)."""
import sys,json,numpy as np,mujoco,pickle; sys.path.insert(0,'.'); import replay; from replay import *; import beats
g=json.load(open('data/mug/guesses.json')); SOLID='<content><body pos="0 0.004 0.032"><freejoint/><geom type="cylinder" size="0.031 0.0315" pos="0 0 0" mass="0.555" friction="0.35"/></body></content>'
FIN=json.load(open('data/mug/submits.json'))[0]['xml']; P=json.load(open('data/mug/probes.json'))
def run(xml):
    s=Sim(PX,parse(strip(xml))[0]); e=Sim(PX,None); T=[s.probe(p['cmd'])-e.probe(p['cmd']) for p in P]; return np.array(s.states),T
if __name__=='__main__':
    R={k:run(x) for k,x in dict(cyl=SOLID,handle=g[0]['xml'],final=FIN).items()}; pickle.dump(R,open('ideas.pkl','wb'))
    z=np.load('data/mug/motion_try1.npz')['states']; R['real']=(z,[np.array(p['torque_measured']) for p in P]); m,_=replay.load('mug'); d=mujoco.MjData(m); b=m.jnt_bodyid[[j for j in range(m.njnt) if m.jnt_type[j]==0][0]]
    tm=beats.times('mug')
    for n in(4,5,6,7,9):
        _,c,a,e,f=tm[n-1]; print('##',c)
        for k in R:
            Z=R[k][0]; o=[]
            for t in np.linspace(a,e-.05,13):
                d.qpos[:]=Z[int(t*100),1:1+m.nq]; mujoco.mj_forward(m,d); cr=d.body('crate'); r=cr.xmat.reshape(3,3).T; p=r@(d.xpos[b]-cr.xpos)*1000; h=r@d.xmat[b].reshape(3,3)[:,0]; o.append(f'{p[0]:.0f},{p[1]:.0f}/{np.degrees(np.arctan2(h[1],h[0])):.0f}')
            print(k.ljust(7),' '.join(o))
        r=R['real'][1][n-1]
        for k in('cyl','handle','final'):
            q=R[k][1][n-1]; print(k,'rms by joint',np.sqrt(((q-r)**2).mean(0)).round(2))
