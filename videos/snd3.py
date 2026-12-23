"""snd.py VIDEO : soft bed, servo hum that follows the real joint speeds, and knocks where the object really hits the box."""
import sys,json,numpy as np; from scipy.io import wavfile; from scipy.signal import butter,sosfilt; sys.path.insert(0,'.'); import replay
SR=48000; rng=np.random.default_rng(3); v=sys.argv[1]
SH=dict(hook2=[('mug',1,36.9,.85,96),('mug',1,14.35,.7,84),('mug',1,4.2,1.45,57),('mug',1,14.5,1.4,57),('mug',1,20.4,1.3,57),('mug',1,25.6,1.4,57),('mug',1,16.95,.05,66),('land',90)],hero=[('mug',1,36.9,.85,96),(('mug',1,25.2,1.8,96)),('build',16,.42,105,30),('land',120)],car=[('car',1,34.92,.3,75),('car',1,18.6,.3,80),('build',6,.42,80,26),('land',95)],think=[('mug',1,20.5,.6,96),('pops',[0,75,150],230)],trio=[('hammer',1,38.25,.95,52),('land',76),('dumbbell',1,29.45,1.,56),('land',90),('pan',2,14.6,.95,52),('land',90)],all=[('pops',[0,45,80,115,150,185],210)],miss=[('goblet',1,30.7,.7,90),('pops',[0,50,100,160],250)])
if len(sys.argv)>2: SH[v]=json.loads(sys.argv[2])
N=815; T=np.arange(int(N/30*SR))/SR; out=np.zeros(len(T))
f=lambda lo,hi,x:sosfilt(butter(2,[lo,hi],'band',fs=SR,output='sos'),x)
def add(t,x,g=1.):
    i=int(t*SR); 
    if i<0 or i>=len(out): return
    x=x[:len(out)-i]; out[i:i+len(x)]+=g*x
def knock(hz=420,d=.09,br=1.):
    t=np.arange(int(.35*SR))/SR; return np.exp(-t/d)*(np.sin(2*np.pi*hz*t)+.5*np.sin(2*np.pi*hz*2.76*t)*np.exp(-t/.03))*.5+br*.25*np.exp(-t/.008)*rng.normal(size=len(t))
def boom():
    t=np.arange(int(1.6*SR))/SR; return np.exp(-t/.45)*np.sin(2*np.pi*(48*t+18*.12*(1-np.exp(-t/.12))))
# bed: two detuned low notes with slow swell
bed=sum(a*np.sin(2*np.pi*h*T+p) for h,a,p in((55,.5,0),(55.3,.5,1),(82.5,.28,2),(110.2,.16,.5),(164.8,.07,1.2)))*(.75+.25*np.sin(2*np.pi*T/7)); out+=.10*bed

import mujoco; from tl2 import Ta,Ts
def run(kind,tr,tt,f0):   # tt: recording second for each video frame
    m,z=replay.load(kind,tr); d=mujoco.MjData(m); nq=m.nq; b=[m.jnt_bodyid[j] for j in range(m.njnt) if m.jnt_type[j]==0][0]; n=len(tt); r=np.arange(int(tt[0]*100),min(int(tt[-1]*100)+1,len(z))); vt=np.interp(r/100,tt,np.arange(n)/30)
    jv=np.interp(np.arange(n)/30,vt,np.abs(z[r][:,1+nq:1+nq+7]).sum(1))*np.gradient(tt)*30; seg=(T>=f0/30)&(T<(f0+n)/30); x=np.interp(T[seg]-f0/30,np.arange(n)/30,jv); ph=2*np.pi*np.cumsum(70+40*np.minimum(x,4))/SR; out[seg]+=.05*np.minimum(x,2.5)/1.2*(np.sin(ph)+.5*np.sin(2.01*ph)+.25*np.sin(5.03*ph)); rel=[]
    for q in r: d.qpos[:]=z[q,1:1+nq]; mujoco.mj_forward(m,d); c=d.body('crate'); rel.append(c.xmat.reshape(3,3).T@(d.xpos[b]-c.xpos))
    a=np.linalg.norm(np.diff(np.gradient(np.array(rel),.01,axis=0),axis=0),axis=1); L=[]
    for i in np.argsort(-a)[:40]:
        if a[i]>.12 and all(abs(vt[i]-u)>.15 for u in L): L.append(vt[i]); add(f0/30+vt[i],knock(dict(mug=620,goblet=880,car=300).get(kind,520),.11),min(a[i],.9)*.75)
run('mug',1,np.maximum.accumulate(Ta[:92]+np.arange(92)*1e-5),0); run('mug',1,np.maximum.accumulate(Ta[92:192]+np.arange(100)*1e-5),92); run('mug',1,np.maximum.accumulate(Ta[192:]+np.arange(83)*1e-5),192)
for u,w in((0,150),(214,375)): run('mug',1,np.maximum.accumulate(Ts[u:w]+np.arange(w-u)*1e-5),365+u)
i=int((365+150)/30*SR); w=np.linspace(0,1,int(1.2*SR)); out[i:i+len(w)]+=.07*np.sin(np.pi*w)**2*np.sin(2*np.pi*np.cumsum(300-170*w)/SR)   # rewind
for fr,hz,g in((94,520,.35),(194,520,.35),(280,520,.35),(365+112,150,.5),(365+192,440,.3)): add(fr/30,knock(hz,.14,.4),g)
for k in range(7): add((198+k*3)/30,knock(700+90*k,.05,.1),.14)
for fr,g in((0,.4),(275,.3),(365+322,.6),(742,.4)): add(fr/30,boom(),g)
out*=np.minimum(1,np.minimum(T/.05,(T[-1]-T)/.5)); out=np.tanh(out*1.3); out/=np.abs(out).max()/.72
d=int(.011*SR); L=out+.12*np.roll(out,d); R=out+.12*np.roll(out,int(.017*SR)); wavfile.write(f'{v}.wav',SR,(np.stack([L,R],1)/1.13*32767).astype(np.int16)); print(v,len(T)/SR)
