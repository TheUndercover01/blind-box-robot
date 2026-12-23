import numpy as np,mujoco; from scene import *
E=Sim("/opt/blind/panda/panda.xml",None); md=mujoco.MjData(E.m); dd=np.load("/home/user/sim/run7/truth/traj_UWD4YM_try1.npz")["states"]; o=[]
for i in range(len(dd)):
    if np.abs(dd[i][26:]).max()>.02: continue
    md.qpos[:]=dd[i][1:10]; mujoco.mj_kinematics(E.m,md); c=md.body("crate"); C=c.xmat.reshape(3,3); F=np.diag([1,-1,-1.]); w=np.zeros(9); mujoco.mju_quat2Mat(w,dd[i][13:17]); p=F@(C.T@(dd[i][10:13]-c.xpos))+[0,0,FL]; ax=(F@C.T@w.reshape(3,3))[:,2]
    if ax[2]>.9995: o.append(("up",round(.082-p[2],5),i))
    if abs(ax[2])>.9995 and p[2]>.01: o.append(("on lid",round(.082-p[2],5),i, round((.082-p[2])/.0615,4)))
print([x for x in o if x[0]=="on lid"][:4],len(o))
