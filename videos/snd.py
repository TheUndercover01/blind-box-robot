"""snd.py VIDEO : soft bed, servo hum that follows the real joint speeds, and knocks where the object really hits the box."""
import sys,json,numpy as np; from scipy.io import wavfile; from scipy.signal import butter,sosfilt; sys.path.insert(0,'.'); import replay
SR=48000; rng=np.random.default_rng(3); v=sys.argv[1]
SH=dict(hook2=[('mug',1,36.9,.85,96),('mug',1,14.35,.7,84),('mug',1,4.2,1.45,57),('mug',1,14.5,1.4,57),('mug',1,20.4,1.3,57),('mug',1,25.6,1.4,57),('mug',1,16.95,.05,66),('land',90)],hero=[('mug',1,36.9,.85,96),(('mug',1,25.2,1.8,96)),('build',16,.42,105,30),('land',120)],car=[('car',1,34.92,.3,75),('car',1,18.6,.3,80),('build',6,.42,80,26),('land',95)],think=[('mug',1,20.5,.6,96),('pops',[0,75,150],230)],trio=[('hammer',1,38.25,.95,52),('land',76),('dumbbell',1,29.45,1.,56),('land',90),('pan',2,14.6,.95,52),('land',90)],all=[('pops',[0,45,80,115,150,185],210)],miss=[('goblet',1,30.7,.7,90),('pops',[0,50,100,160],250)])
if len(sys.argv)>2: SH[v]=json.loads(sys.argv[2])
N=sum(s[-1] if s[0]!='build' else s[3] for s in SH[v]); T=np.arange(int(N/30*SR))/SR; out=np.zeros(len(T))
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
t0=0.
for s in SH[v]:
    if s[0] in('mug','car','goblet','hammer','dumbbell','pan'):
        kind,tr,a,sp,n=s; m,z=replay.load(kind,tr); r=np.arange(int(a*100),min(int((a+n/30*sp)*100)+1,len(z))); nq=m.nq; import mujoco; d=mujoco.MjData(m)
        jv=np.abs(z[r][:,1+nq:1+nq+7]).sum(1); rel=[]; b=[m.jnt_bodyid[j] for j in range(m.njnt) if m.jnt_type[j]==0][0]
        for q in r: d.qpos[:]=z[q,1:1+nq]; mujoco.mj_forward(m,d); c=d.body('crate'); rel.append(c.xmat.reshape(3,3).T@(d.xpos[b]-c.xpos))
        rel=np.array(rel); vel=np.gradient(rel,.01,axis=0); acc=np.linalg.norm(np.diff(vel,axis=0),axis=1); tt=(r/100-a)/sp; seg=(T>=t0)&(T<t0+n/30); x=np.interp(T[seg]-t0,tt,jv); ph=2*np.pi*np.cumsum(70+55*x)/SR
        out[seg]+=.05*np.minimum(x,2.5)/1.2*(np.sin(ph)+.5*np.sin(2.01*ph)+.25*np.sin(5.03*ph))
        last=-1
        for i in np.argsort(-acc)[:40]:
            if acc[i]>.12 and all(abs(tt[i]-u)>.12 for u in ([last] if isinstance(last,float) else last if isinstance(last,list) else [])):
                last=(last if isinstance(last,list) else [])+[tt[i]]; add(t0+tt[i],knock(dict(mug=620,goblet=880,car=300).get(kind,520),.11),min(acc[i],.9)*.75)
        t0+=n/30
    elif s[0]=='build':
        P,wf,n,hold=s[1:]; m=n-hold; w=m*wf
        for k in range(P): add(t0+((m-w)*k/max(P-1,1)+w*.8)/30,knock(360+34*k,.05,.5),.22)
        t0+=n/30
    elif s[0]=='land': add(t0+.25,boom(),.55); add(t0+.33,knock(700,.2,.3),.25); t0+=s[-1]/30
    elif s[0]=='pops':
        for i,k in enumerate(s[1]): add(t0+k/30+.08,boom(),.4 if i<len(s[1])-1 else .6); add(t0+k/30+.12,knock(440+80*i,.12,.4),.2)
        t0+=s[-1]/30
if v in('hero','hook2'): add(75/30,knock(210,.16,.8),.55); add(75/30,boom(),.5)
if v=='hook2':
    for k in range(4): add((180+57*k+8)/30,knock(300+70*k,.18,.2),.18)
    add(418/30,boom(),.5)
out*=np.minimum(1,np.minimum(T/.05,(T[-1]-T)/.5)); out=np.tanh(out*1.3); out/=np.abs(out).max()/.72
d=int(.011*SR); L=out+.12*np.roll(out,d); R=out+.12*np.roll(out,int(.017*SR)); wavfile.write(f'{v}.wav',SR,(np.stack([L,R],1)/1.13*32767).astype(np.int16)); print(v,len(T)/SR)
