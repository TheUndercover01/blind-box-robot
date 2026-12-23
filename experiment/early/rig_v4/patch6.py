exec(open("/home/user/sim/b2/patch.py").read().split('sub("truthd.py"')[0])
sub("scene.py",[("roll=(4,-90,90))","roll=(4,-160,160))"),
("j=TURN[c[1]][0]; a=math.radians(c[2]); f=lambda t:a*(.5-.5*math.cos(math.pi*min(t/1.5,1)))","j=TURN[c[1]][0]; a=math.radians(c[2]); up=max(1.5,abs(a)/2.8*2.); f=lambda t:a*(.5-.5*math.cos(math.pi*min(t/up,1)))"),
("return [(j,f,3.)],[(j,lambda t:a-f(t),2.5)]","return [(j,f,round(up+1.5,1))],[(j,lambda t:a-f(t),round(up+1.,1))]")])
t=open("truthd.py").read(); i=t.index("def content("); j=t.index("def felt("); t=t[:i]+"from objects import content,NAMES\n"+t[j:]; open("truthd.py","w").write(t)
sub("truthd.py",[('q["xml"],a["cmds"],a["t"]["seed"])','q["xml"],a["cmds"],a["t"]["seed"],q.get("name",""))'),('submit=q["xml"],score=r','submit=q["xml"],name=q.get("name","")[:60],score=r'),
('                if not parse(q["xml"])[1]','                if not re.fullmatch(r"[A-Za-z][A-Za-z \\-]{1,29}",q.get("name","")) or len(q["name"].split())>3 or re.search(r"\\b(or|and)\\b",q["name"]): raise Bad("object_name: one name, at most 3 words, letters only")\n                if not parse(q["xml"])[1]')])
t=open("score.py").read(); i=t.index("OVER="); j=t.index("if __name__"); s=t[i:j]
s=s.replace("OVER=.65\n","from objects import NAMES\ndef named(kind,name): return any(re.search(r'\\b'+re.escape(n)+r's?\\b',name.lower()) for n in NAMES[kind])\n").replace("cmds,seed)","cmds,seed,name)").replace("Match: the heaviest body is loose, total mass within 10%, 3D overlap at least OVER.","Match: the right everyday name and total mass within 10%. 3D overlap, plain and of the outer hulls, is reported but not required, because thin hollow walls can hardly overlap.")
s=s.replace("ov=iou(T,C)","ov=iou(T,C); hu=hull(T,C)").replace("overlap=round(ov,3)","name=name,name_ok=named(truth['kind'],name),overlap=round(ov,3),hull=round(hu,3)").replace("passed=bool(loose and mk and ov>=OVER)","passed=bool(named(truth['kind'],name) and mk)")
t=t[:i]+s+t[j:]; t=t.replace("import iou\n","import iou,hull\nimport re\n"); open("score.py","w").write(t)
t=open("shape.py").read(); t=t.replace("def iou(a,b):\n",'''def hull(a,b):
    """Same overlap, for the convex hulls: outer size and proportions, hollows ignored."""
    from scipy.spatial import Delaunay; Q=[]
    for c in(a,b): p=cloud(prims(max(c,key=heavy)))[0]; h=Delaunay(p[:6000]); lo,hi=p.min(0),p.max(0); g=lo+(hi-lo)*_S[:2**14]; g=g[h.find_simplex(g)>=0]; Q.append((h,g,len(g)/2**14*float(np.prod(hi-lo))))
    (ha,ca,va),(hb,cb,vb)=Q; ma,mb=ca.mean(0),cb.mean(0); X=(ca-ma)[:2500]; rng=np.random.default_rng(0)
    f=lambda R:(lambda i:i/(va+vb-i))((hb.find_simplex(R.apply(X)+mb)>=0).mean()*va)
    top=sorted([(f(R),R) for R in list(Ro.create_group("O"))+list(Ro.random(120,random_state=1))],key=lambda t:-t[0])[:4]
    for sc in(.25,.1,.04): top=sorted(top+[(f(q),q) for _,R in top for q in [Ro.from_rotvec(rng.normal(size=3)*sc)*R for _ in range(12)]],key=lambda t:-t[0])[:4]
    return float(top[0][0])
def iou(a,b):
'''); open("shape.py","w").write(t)
sub("blindmcp.py",[("def submit(code:str,candidate:str,what_is_inside:str,confidence:float)","def submit(code:str,candidate:str,object_name:str,what_is_inside:str,confidence:float)"),("Submit your answer for this try: a candidate content,","Submit your answer for this try: a candidate content, object_name (the everyday name of the object, one name, at most 3 words),"),('op="submit",code=code,xml=candidate,','op="submit",code=code,xml=candidate,name=object_name,')])
sub("start.sh",[("shape.py truthd.py","shape.py objects.py truthd.py")])
t=open("brief.md").read(); i=t.index("A match needs all three"); j=t.index("\n",i)
t=t[:i]+"A match needs the right everyday name for the object and a total mass within 10%. The 3D shape of your model is measured too and will be shown next to the real one, so make it look like the object as well as you can."+t[j:]
t=t.replace("Something is inside. Work out","Inside is a small model of an everyday object that most people would recognise at a glance. It may be made of more than one material and may have moving parts. Work out")
t=t.replace("AXIS pitch (positive is forward, -75 to 90) or roll (positive is left, -90 to 90), at least 25 degrees either way. At 90 the box stands on its side.","AXIS pitch (positive is forward, -75 to 90) or roll (positive is left, -160 to 160), at least 25 degrees either way. At 90 the box stands on its side; at 160 it is nearly upside down and the content can fall onto the lid. Turns past 110 degrees take a little longer.")
t=t.replace("submit(code, candidate, what_is_inside, confidence)","submit(code, candidate, object_name, what_is_inside, confidence)").replace("A low misfit alone does not prove","Think about which everyday object would slide, roll, topple and balance in the way you feel. A low misfit alone does not prove"); open("brief.md","w").write(t)
t=open("agent.py").read().replace("sim/b4","sim/b5"); open("agent.py","w").write(t)
t=open("pics.py").read().replace('diffuse=".7 .7 .7" castshadow="true"','diffuse=".45 .45 .45" castshadow="true" cutoff="80" exponent="1"').replace('ambient=".35 .35 .35" diffuse=".35 .35 .35"','ambient=".5 .5 .5" diffuse=".25 .25 .25" specular="0 0 0"'); open("pics.py","w").write(t)
