"""Everyday objects in miniature, built from simple shapes, metal unless said. Each: geoms (type,size,pos,euler,density,rgba) in the object's own frame resting on z=0, plus wheels."""
import numpy as np
X,Y,Z=(0,90,0),(90,0,0),(0,0,0); ST=7800
def hammer():
    return [("capsule",(.0065,.040),(0,0,.0115),X,750,(.72,.45,.2)),("cylinder",(.0085,.010),(-.041,0,.0115),X,ST,(.45,.47,.5)),("cylinder",(.0115,.012),(-.041,-.018,.0115),Y,ST,(.45,.47,.5)),("box",(.008,.012,.008),(-.041,.004,.0115),Z,ST,(.45,.47,.5)),
            ("box",(.0075,.011,.0035),(-.041,.024,.0135),(-12,0,0),ST,(.45,.47,.5))],[]
def dumbbell():
    g=[("cylinder",(.0065,.026),(0,0,.021),X,ST,(.7,.7,.72))]
    for s in(-1,1): g+=[("cylinder",(.021,.007),(s*.029,0,.021),X,ST,(.16,.16,.18)),("cylinder",(.015,.005),(s*.041,0,.021),X,ST,(.16,.16,.18))]
    return g,[]
def mug():
    R,h,w=.027,.030,.0022; g=[("cylinder",(R,.0025),(0,0,.0025),Z,ST,(.8,.2,.18))]; n=10
    for k in range(n): a=2*np.pi*k/n; g.append(("box",(w,R*np.tan(np.pi/n)+w*.6,h-.0015),(R*np.cos(a),R*np.sin(a),h+.0015),(0,0,360*k/n),ST,(.8,.2,.18)))
    g+=[("capsule",(.0038,.010),(R+.012,0,.046),X,ST,(.8,.2,.18)),("capsule",(.0038,.014),(R+.021,0,.031),Z,ST,(.8,.2,.18)),("capsule",(.0038,.010),(R+.012,0,.017),X,ST,(.8,.2,.18))]; return g,[]
def car():
    c=(.1,.35,.8); g=[("box",(.046,.018,.008),(0,0,.018),Z,2700,c),("box",(.023,.0155,.008),(-.005,0,.033),Z,2700,(.55,.75,.9))]
    return g,[("cylinder",(.0115,.005),(x,y,.0115),Y,ST,(.08,.08,.08)) for x in(-.028,.028) for y in(-.0245,.0245)]
def pan():
    R=.032; g=[("cylinder",(R,.0025),(0,0,.0025),Z,ST,(.13,.13,.14))]; n=10
    for k in range(n): a=2*np.pi*k/n; g.append(("box",(.0018,R*np.tan(np.pi/n)+.001,.0065),(R*np.cos(a),R*np.sin(a),.0065),(0,0,360*k/n),ST,(.13,.13,.14)))
    g.append(("box",(.028,.0055,.003),(R+.027,0,.0105),Z,ST,(.13,.13,.14))); return g,[]
def goblet():
    c=(.85,.65,.2); g=[("cylinder",(.024,.002),(0,0,.002),Z,ST,c),("cylinder",(.004,.014),(0,0,.018),Z,ST,c),("cylinder",(.014,.003),(0,0,.034),Z,ST,c)]; n=10; R=.021
    for k in range(n): a=2*np.pi*k/n; g.append(("box",(.0018,.0078,.018),(R*np.cos(a),R*np.sin(a),.053),(0,0,360*k/n),ST,c))
    return g,[]
OB=dict(hammer=hammer,dumbbell=dumbbell,mug=mug,car=car,pan=pan,goblet=goblet)
# names that count, fixed before any run (matched as whole words in the name Claude submits)
NAMES=dict(hammer=["hammer","mallet"],dumbbell=["dumbbell","dumb-bell","barbell","weight bar"],mug=["mug","cup","teacup","tankard","stein"],car=["car","truck","van","vehicle","automobile","bus"],pan=["pan","skillet","saucepan"],goblet=["goblet","wine glass","wineglass","chalice","trophy","trophy cup","stemmed glass"])
def geom(t,s,p,e,rho,c,k,mu,rgba):
    v=dict(sphere=lambda s:4/3*np.pi*s[0]**3,box=lambda s:8*np.prod(s),cylinder=lambda s:2*np.pi*s[0]**2*s[1],capsule=lambda s:np.pi*s[0]**2*(2*s[1]+4/3*s[0]))[t](np.array(s)*k)
    return f'<geom type="{t}" size="{" ".join(f"{u*k:.5f}" for u in s)}" pos="{" ".join(f"{u*k:.5f}" for u in p)}" euler="{e[0]:g} {e[1]:g} {e[2]:g}" mass="{v*rho:.5f}" friction="{mu:.3f}"'+(f' rgba="{c[0]} {c[1]} {c[2]} 1"' if rgba else "")+"/>"
def content(kind,r,rgba=False):
    g,w=OB[kind](); k=r.uniform(.93,1.05); rho=r.uniform(.93,1.07); mu=r.uniform(.25,.45); a=r.uniform(0,360)
    P=np.array([[q[2][0],q[2][1]] for q in g+w]); ext=max(np.linalg.norm(q[2][:2])+np.linalg.norm(q[1][:2]) for q in g+w)*k
    c=(P.max(0)+P.min(0))/2*k if kind in("pan","mug","hammer") else np.zeros(2); half=max(np.linalg.norm(np.array(q[2][:2])*k-c)+np.linalg.norm(np.array(q[1]))*k for q in g+w); room=max(.064-half,0)
    ca,sa=np.cos(np.radians(a)),np.sin(np.radians(a)); o=r.uniform(-1,1,2)*room-np.array([ca*c[0]-sa*c[1],sa*c[0]+ca*c[1]])
    s=f'<content><body pos="{o[0]:.4f} {o[1]:.4f} 0.0010" euler="0 0 {a:.1f}"><freejoint/>'+"".join(geom(*q[:5],q[5],k,mu,rgba) if 0 else geom(q[0],q[1],q[2],q[3],q[4]*rho,q[5],k,mu,rgba) for q in g)
    for q in w: s+=f'<body pos="{" ".join(f"{u*k:.5f}" for u in q[2])}"><joint type="hinge" axis="0 1 0" damping="0.000005"/>'+geom(q[0],q[1],(0,0,0),q[3],q[4]*rho,q[5],k,mu,rgba)+"</body>"
    return s+"</body></content>"
