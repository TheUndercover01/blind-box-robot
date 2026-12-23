import json,re,numpy as np; from scene import *; from PIL import Image,ImageDraw,ImageFont; import pics
R="/home/user/sim/run5/"; T=json.load(open(R+"truth/truth.json"))["rows"][0]["xml"]; S=[json.loads(l) for l in open(R+"truth/truth_log.jsonl") if '"submit"' in l][0]["submit"]
a=json.load(open([__import__("glob").glob(R+"mcp/att_*.json")][0][0]))["segs"][0]
def mf(x):
    s,e=Sim("/opt/blind/panda/panda.xml",parse(x)[0]),Sim("/opt/blind/panda/panda.xml",None); return float(np.sqrt(np.mean([np.mean(((bins(s.probe(c)-e.probe(c))[0]-bins(np.array(o))[0])/(NOISE/np.sqrt(len(o)/20)))**2) for c,o in zip(a["cmds"],a["obs"])])))
print("truth",mf(T),"claude",mf(S),"claude with wheels locked",mf(re.sub(r"<joint[^>]*/>","",S)),"truth with wheels locked",mf(re.sub(r"<joint[^>]*/>","",T)))
col=[".1 .35 .8 1",".55 .75 .9 1"]+[".08 .08 .08 1"]*4
def paint(x):
    i=iter(col); x=re.sub(r"<geom ",lambda m:f'<geom rgba="{next(i)}" ',x); return re.sub(r'<body pos="[^"]+"( euler="[^"]+")?>',lambda m:'<body pos="0 0 0.001" euler="0 0 25">',x,count=1)
im=Image.new("RGB",(1800,800),"white"); f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",34); d=ImageDraw.Draw(im)
for k,(x,t) in enumerate([(T,"Real object in the box"),(S,"What Claude built from arm torques alone")]): im.paste(pics.shot(paint(x),dist=.25),(900*k,0)); d.text((900*k+40,735),t,fill="black",font=f)
D="/mnt/project-files/robotics-sim/SIM-001/runs/B05/"; import os; os.makedirs(D,exist_ok=True); im.save(D+"car-real-vs-claude.png")
