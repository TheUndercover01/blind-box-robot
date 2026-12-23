"""overlay data: where the seven joints are on screen, how hard each is pulled, and the joint 7 lines"""
import sys; sys.argv=['x']; from movie2 import *; from scene import bins
W=World('mug'); P=pathof(W,Ta,8.); p5=[p for p in json.load(open('data/mug/probes.json')) if p['try_']==1][4]; tq=np.array(p5['torque_measured']); print(tq.shape,a7,e7,f7)
b=bins(tq)[0]; k=60/36*1350; O=[]; off_=[-.19,.0,-.12,.0,-.16,.0,.0]
for i in range(188,275):
    W.pose(float(Ta[i])); c,l=cama(i,P[i]); w=(l-c)/np.linalg.norm(l-c); r=np.cross(w,[0,0,1]); r/=np.linalg.norm(r); u=np.cross(r,w); q=[]
    for j in range(7): v=W.d.xanchor[j]+W.d.xaxis[j]*off_[j]-c; q.append([round(540+k*(v@r)/(v@w)),round(675-k*(v@u)/(v@w))])
    x=(float(Ta[i])-A)/3*19; g=[float(abs(np.interp(x,range(20),b[:,j]))/np.abs(b[:,j]).max()) for j in range(7)]; O.append([q,[round(y,2) for y in g]])
z=np.load('mugx.npz'); json.dump(dict(j=O,prog=[round(float(np.clip((t-A)/3,0,1)),4) for t in Ts],**{n:z[n+'4'][:,6].round(3).tolist() for n in('real','can','handle')}),open('mv2.json','w'))
