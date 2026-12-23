exec(open("/home/user/sim/b2/patch.py").read().split('sub("truthd.py"')[0])
sub("scene.py",[
("class Bad(ValueError)","TURN=dict(pitch=(5,-75,90),roll=(4,-90,90))   # joint 6 has a limit near -78 degrees from this pose\nclass Bad(ValueError)"),
('    if k=="twist": return','''    if k=="turn":
        j=TURN[c[1]][0]; a=math.radians(c[2]); f=lambda t:a*(.5-.5*math.cos(math.pi*min(t/1.5,1)))
        return [(j,f,3.)],[(j,lambda t:a-f(t),2.5)]
    if k=="twist": return'''),
('    if n==3 and c[0]=="twist":','''    if n==3 and c[0]=="turn":
        if c[1] not in TURN: raise Bad("turn axis: pitch or roll")
        v=num(c[2],*TURN[c[1]][1:],"degrees")
        if abs(v)<25: raise Bad("turn: at least 25 degrees either way; use tilt for less")
        return ["turn",c[1],v]
    if n==3 and c[0]=="twist":'''),
("probes: 'tilt DIRECTION DEGREES',","probes: 'turn AXIS DEGREES', 'tilt DIRECTION DEGREES',"),
])
t=open("truthd.py").read(); i=t.index("def content("); j=t.index("def felt("); 
t=t[:i]+'''def content(kind,r):
    """Loose odd-shaped objects, uniform density, lying flat, random size, mass, friction, place and heading."""
    if kind=="L": a,b,h=r.uniform(.03,.04),r.uniform(.016,.026),r.uniform(.008,.012); g=[("box",(a,h,h),(0,0,0),(0,0,0),8*a*h*h),("box",(h,b,h),(-a+h,b+h,0),(0,0,0),8*b*h*h)]; z=h
    elif kind=="dumbbell": R,q,d=r.uniform(.018,.024),r.uniform(.010,.015),r.uniform(.024,.032); g=[("sphere",(R,),(-d,0,0),(0,0,0),R**3*4.19),("sphere",(q,),(d,0,0),(0,0,0),q**3*4.19),("capsule",(.005,d),(0,0,0),(0,90,0),np.pi*.005**2*(2*d-R-q))]; z=R
    else: R,q=r.uniform(.013,.02),r.uniform(.024,.034); g=[("cylinder",(R,q),(0,0,0),(90,0,0),2*np.pi*R*R*q)]; z=R
    v=sum(x[4] for x in g); M=r.uniform(.7,1.4); c=sum(np.array(x[2])*x[4] for x in g)/v; f=r.uniform(.2,.5)
    ext=max(np.linalg.norm(np.array(x[2])-c)+np.linalg.norm(x[1]) for x in g); p=r.uniform(-1,1,2)*max(.062-ext,0)
    return f'<content><body pos="{p[0]:.4f} {p[1]:.4f} {z+.001:.4f}" euler="0 0 {r.uniform(0,360):.1f}"><freejoint/>'+"".join(f'<geom type="{t}" size="{" ".join(f"{u:.4f}" for u in s)}" pos="{" ".join(f"{u:.4f}" for u in np.array(o)-c)}" euler="{e[0]} {e[1]} {e[2]}" mass="{M*w/v:.4f}" friction="{f:.3f}"/>' for t,s,o,e,w in g)+"</body></content>"
'''+t[j:]
open("truthd.py","w").write(t)
sub("truthd.py",[("MAXP,MAXT=8,3","MAXP,MAXT=10,3"),("def __init__(s,xml,sd,nb,np_,k)","def __init__(s,xml,sd,k)"),('kinds=["ball"]*nb+["pendulum"]*np_; r.shuffle(kinds)','kinds=["L","dumbbell","can"]; r.shuffle(kinds)'),("25 new candidate runs","30 new candidate runs"),
("PORT N_BALL N_PENDULUM ATTEMPTS_PER_BOX","PORT ATTEMPTS_PER_BOX"),("map(int,sys.argv[4:7])","map(int,sys.argv[4:5])"),
("codes=[x[\"code\"] for x in rows]","codes=[[x[\"code\"] for x in rows if x[\"box\"]==b] for b in r.permutation(len(kinds)).tolist()]")])
t=open("score.py").read(); i=t.index("def score("); j=t.index("if __name__")
t=t[:i]+'''OVER=.65
def score(xml,truth,sub,cmds,seed):
    """Match: the heaviest body is loose, total mass within 10%, 3D overlap at least OVER."""
    T,mt=parse(truth["xml"]); C,mc=parse(sub); s=[Sim(xml,T),Sim(xml,C),Sim(xml,None)]
    loose=bool(max(C,key=heavy)["free"]); ov=iou(T,C); H=[[],[]]
    for c in cmds:
        for x in s: x.probe(c)
    for k,c in enumerate(HO):
        h=[x.probe(c) for x in s]; o=h[0]-h[2]+np.random.default_rng([seed,99,k]).normal(0,NOISE,h[0].shape)
        for l,p in zip(H,(h[1]-h[2],h[0]-h[2])): l.append(round(misfit(p,o),2))
    mk=bool(abs(mc/mt-1)<=.1); return dict(motion=loose,overlap=round(ov,3),mass_true=round(mt,4),mass=round(mc,4),mass_ok=mk,heldout=H[0],heldout_floor=H[1],passed=bool(loose and mk and ov>=OVER))
'''+t[j:]
open("score.py","w").write(t)
sub("score.py",[('HO=[["tilt","right",12.],["shake","pitch",2.2,2.]]','HO=[["turn","roll",60.],["shake","pitch",2.2,2.]]'),("from scene import *\n","from scene import *\nfrom shape import iou\n")])
sub("blindmcp.py",[("MAXC=25","MAXC=30"),("command: 'tilt DIRECTION DEGREES',","command: 'turn AXIS DEGREES', 'tilt DIRECTION DEGREES',"),("At most 8 per try.","At most 10 per try.")])
open("blindmcp.py","r+").write(open("blindmcp.py").read().replace("your 25 candidate runs","your 30 candidate runs"))
sub("start.sh",[("rpc.py score.py truthd.py","rpc.py score.py shape.py truthd.py"),(" 8741 $2 $3 $4 "," 8741 $2 ")])
sub("brief.md",[("you get 8 new probes and 25 new candidate runs","you get 10 new probes and 30 new candidate runs"),
("A match means that your model moves in the same way as the content and has the same total mass within 10%. The exact shape is not judged.","A match needs all three: your model is loose in the box or attached to it in the same way as the content, its total mass is within 10%, and its 3D shape overlaps the real one by at least 65% (shared volume divided by combined volume, after the best alignment; where it lies in the box does not matter). So the size and shape matter, not only the motion."),
("At most 8 per try.","At most 10 per try."),
("  - tilt DIRECTION DEGREES:","  - turn AXIS DEGREES: turns the box far over in 1.5 s, holds until 3 s, then turns it back in 2.5 s. AXIS pitch (positive is forward, -75 to 90) or roll (positive is left, -90 to 90), at least 25 degrees either way. At 90 the box stands on its side.\n  - tilt DIRECTION DEGREES:"),
("share a limit of 25 runs","share a limit of 30 runs"),
("Work out what it is by","Work out what it is, including its size and 3D shape, by"),
])
