"""side.py KIND K OUT RUN CODE[,...]  : real object (generator at size K) next to every submitted guess"""
import sys,json,re,numpy as np,pics; from objects import OB,geom; from PIL import Image,ImageDraw,ImageFont
from scene import parse
def real(kind,k):
    g,w=OB[kind](); s='<content><body pos="0 0 0.001" euler="0 0 25">'+"".join(geom(*q,k,.3,True) for q in g)
    for q in w: s+=f'<body pos="{" ".join(f"{u*k:.5f}" for u in q[2])}">'+geom(q[0],q[1],(0,0,0),q[3],q[4],q[5],k,.3,True)+"</body>"
    return s+"</body></content>"
def guess(x,rgb,yaw=25):
    x=re.sub(r"<(joint|freejoint)[^>]*/>","",x); x=re.sub(r"<geom ",f'<geom rgba="{rgb}" ',x)
    b=parse(re.sub(r' rgba="[^"]*"',"",x))[0]; z=min(low(q) for q in b)
    return re.sub(r'<body pos="[^"]+"( euler="[^"]+")?',f'<body pos="0 0 {.001-z:.5f}" euler="0 0 {yaw}"',x,count=1)
def low(b,p=np.zeros(3),q=np.array([1.,0,0,0]),top=True):
    from scene import rot,mul
    m=9
    if not top: p=p+rot(q,b["pos"]); q=mul(q,b["quat"])
    for g in b["geoms"]:
        c=p+rot(q,g["pos"]); r=np.abs(np.array([rot(mul(q,g["quat"]),e)[2] for e in np.eye(3)])); s=g["size"]; t=g["type"]
        e=s[0] if t=="sphere" else float(r@s) if t=="box" else r[2]*s[1]+s[0]*np.sqrt(max(1-r[2]**2,0)) if t=="cylinder" else s[0]+r[2]*s[1] if t=="capsule" else float(np.linalg.norm(r*s))
        m=min(m,c[2]-e)
    for c in b["kids"]: m=min(m,low(c,p,q,False))
    return m
if __name__=="__main__":
    kind,k,out,log,rgb,dist=sys.argv[1],float(sys.argv[2]),sys.argv[3],sys.argv[4],sys.argv[5],float(sys.argv[6]); code=sys.argv[7]
    S=[r for r in map(json.loads,open(log)) if "submit" in r and r["code"]==code]; f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",34)
    im=Image.new("RGB",(900*(1+len(S)),800),"white"); d=ImageDraw.Draw(im)
    for i,(x,t) in enumerate([(real(kind,k),"Real object in the box")]+[(guess(r["submit"],rgb),f'Claude, try {r["try"]}: "{r["name"]}"') for r in S]): im.paste(pics.shot(x,dist=dist),(900*i,0)); d.text((900*i+40,735),t,fill="black",font=f)
    im.save(out)
