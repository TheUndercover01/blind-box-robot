import json,re,numpy as np,pics,side,sys; from PIL import Image,ImageDraw,ImageFont; from scene import mul
R="/mnt/project-files/robotics-sim/SIM-001/runs/"; Y=lambda a:[np.cos(np.radians(a/2)),0,0,np.sin(np.radians(a/2))]; LX=mul(Y(25),[.5**.5,0,.5**.5,0]); LXr=mul(Y(25),[.5**.5,0,-.5**.5,0])
BLK,GR=".16 .16 .18 1",".7 .7 .72 1"; WD,ST=".72 .45 .2 1",".45 .47 .5 1"
C=dict(car=(.9385,"B05","9K9ZQX","../run5",.21,[(Y(25),[".1 .35 .8 1",".55 .75 .9 1"]+[".08 .08 .08 1"]*4)],"toy car"),
 mug=(1.012,"B07","UWD4YM","../run7",.21,[(Y(25),[".8 .2 .18 1"])],"mug"), hammer=(.9585,"B08","66D2JD","../run8",.21,[(Y(115),[ST,ST,ST,WD])],"hammer"),
 dumbbell=(.9385,"B08","PXG6EV","../run8",.21,[(LX,[BLK]),(LX,[BLK,BLK,GR])],"dumbbell"), pan=(.9437,"B08","5KDHRW","../run8",.23,[(Y(25),[BLK]),(Y(25),[BLK])],"frying pan"),
 goblet=(1.027,"B06","TPFN89","../run6",.24,[(Y(25),[".85 .65 .2 1"])]*3,"goblet"))
T=json.load(open("../run5/truth/truth.json"))["rows"][0]["xml"]; C["car"]=(float(re.search(r'size="([\d.]+)',T)[1])/.046,)+C["car"][1:]
def g(x,q,cols):
    x=re.sub(r"<(joint|freejoint)[^>]*/>","",x); b=side.parse(x)[0][0]; b["pos"]=[0,0,0]; b["quat"]=np.array(q); z=side.low(b,top=False); n=[0]
    def c(m): n[0]+=1; return f'<geom rgba="{cols[min(n[0]-1,len(cols)-1)]}" '
    x=re.sub(r"<geom ",c,x); return re.sub(r'<body pos="[^"]+"( euler="[^"]+")?',f'<body pos="0 0 {.001-z:.5f}" quat="{" ".join(map(str,q))}"',x,count=1)
f=lambda s:ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",s); fin={}
for k,(sz,run,code,d,dist,look,nm) in C.items():
    S=[r for r in map(json.loads,open(d+"/truth/truth_log.jsonl")) if "submit" in r and r["code"]==code]; shot=lambda x:pics.shot(x,dist=dist,W=900,H=640)
    I=[(shot(side.real(k,sz)),"Real object")]+[(shot(g(r["submit"],*look[i])),f'Claude, try {r["try"]}: "{r["name"]}"') for i,r in enumerate(S)]
    im=Image.new("RGB",(900*len(I),720),"white"); D=ImageDraw.Draw(im)
    for i,(p,t) in enumerate(I): im.paste(p,(900*i,0)); D.text((900*i+40,660),t,fill="black",font=f(36))
    im.save(f"{R}{run}/{k}-real-vs-claude.png"); im.save(f"{R}../video-data/{k}/{k}-real-vs-claude.png"); fin[k]=(I[0][0],I[-1][0],nm,S)
W,H=600,427; im=Image.new("RGB",(W*4+60,(H+80)*3),"white"); D=ImageDraw.Draw(im)
for i,(k,(a,b,nm,S)) in enumerate(fin.items()):
    x,y=(i%2)*(2*W+60),(i//2)*(H+80); im.paste(a.resize((W,H)),(x,y)); im.paste(b.resize((W,H)),(x+W,y)); ok=S[-1]["score"]["passed"]
    D.text((x+20,y+H+18),f"Real {nm}",fill="black",font=f(28)); D.text((x+W+20,y+H+18),(f'Claude: "{S[-1]["name"]}", try {S[-1]["try"]}' if ok else f'Claude: "{S[-1]["name"]}", missed'),fill=(20,110,50) if ok else (180,40,30),font=f(28))
im.save(R+"all-six-real-vs-claude.png"); print("ok")
