import sys; sys.argv=['x']; from movie import *
m,z=replay.load('mug'); d=mujoco.MjData(m); d.qpos[:]=z[0,1:1+m.nq]; mujoco.mj_forward(m,d)
class F(Table):
    def __init__(s): pass
class W_: pass
s=F(); s.W=W_(); s.W.m=m; s.W.d=d; s.W.track=[]; s.h0=d.body('hand').xpos.copy(); s.R0=d.body('hand').xmat.reshape(3,3).copy(); s.q0=d.qpos.copy(); Q=[];H=[]
for i in range(205):
    s.arm(1-ease((i-128)/42.),ease((i-176)/30.),.04); Q.append(s.J); H.append(d.body('hand').xpos.copy())
Q=np.degrees(np.array(Q)); H=np.array(H)*1000; v=np.diff(Q,axis=0); print('still frames 0-127: max joint change deg',np.abs(v[:127]).max(),'| max deg/frame',np.abs(v).max().round(2),'| max accel deg/frame2',np.abs(np.diff(v,axis=0)).max().round(3),'| hand mm/frame',np.linalg.norm(np.diff(H,axis=0),axis=1).max().round(1))
sg=np.sign(np.where(np.abs(v)<1e-3,0,v)); print('direction flips per joint',[(np.diff(x[x!=0])!=0).sum() for x in sg.T]); print(Q[0].round(1),Q[170].round(1),Q[-1].round(1),H[0].round(),H[-1].round())
# the recorded shots: check the arm there too
for i0,i1 in((0,75),(75,480)):
    q=np.array([z[int(round(float(TM(i))*100)),1:8] for i in range(i0,i1)]); a=np.abs(np.diff(np.degrees(q),2,axis=0)).max(1); print('replay accel max',i0,i1,a.max().round(2),'at',i0+a.argmax())
