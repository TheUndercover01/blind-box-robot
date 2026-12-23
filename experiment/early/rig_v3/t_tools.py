"""Scripted check of every new tool on a throwaway box. No agent."""
import os,sys,json,time; D="/home/user/sim/t4"; os.environ.update(BLIND_DIR=D+"/mcp",BLIND_TOOLS="tune")
import blindmcp as B
c=json.load(open(D+"/truth/public.json"))["codes"][0][0]
for p in["turn roll 90","turn pitch 90","turn roll -90","turn pitch -75","tilt left 25","shake pitch 2 2"]: B.probe(c,p)
print(B.locate(c)); L='<content><body pos="0 0 .013" euler="0 0 40"><freejoint/><geom type="box" size=".038 .011 .011" mass=".35"/><geom type="box" size=".011 .023 .011" pos="-.027 .034 0" mass=".25"/></body></content>'
open(D+"/plot.png","wb").write(B.plot(c,[1,2,6]).data); open(D+"/look.png","wb").write(B.look(c,L,2).data)
t=time.time(); print(B.tune(c,'<content><body pos="{x} {y} {t+.001}" euler="0 0 {h}"><freejoint/><geom type="box" size="{a} {t} {t}" mass="{m*.6}" friction="{f}"/><geom type="box" size="{t} {b} {t}" pos="{t-a} {b+t} 0" mass="{m*.4}" friction="{f}"/></body></content>',dict(x=[0,-.03,.03],y=[0,-.03,.03],t=[.011,.007,.016],h=[40,0,360],a=[.038,.02,.05],b=[.023,.01,.035],m=[.6,.4,.9],f=[.3,.1,.6]))); print("seconds",time.time()-t)
for f in[lambda:B.tune(c,'<content>{__import__("os")}</content>',dict(x=[0,-1,1])),lambda:B.tune(c,L,dict(x=[0,1,2])),lambda:B.look(c,L,99),lambda:B.locate("../x")]:
    try: print("NOT REFUSED",f())
    except Exception as e: print("refused:",e)
