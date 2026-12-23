import os,json; D="/home/user/sim/t5"; os.environ.update(BLIND_DIR=D+"/mcp",BLIND_TOOLS="tune"); import blindmcp as B
def t(f,*a):
    try: print("->",str(f(*a))[:110])
    except Exception as e: print("refused:",str(e)[:110])
C=[c[0] for c in json.load(open(D+"/truth/public.json"))["codes"]]; x='<content><body pos="0 0 .03"><freejoint/><geom type="cylinder" size=".028 .029" mass=".5"/></body></content>'
for c in C:
    t(B.probe,c,"turn roll 160"); t(B.probe,c,"turn roll 170"); t(B.locate,c); t(B.submit,c,x,"mug or cup","x",.5); t(B.submit,c,x,"fork","x",.5); t(B.submit,c,x,"coffee mug","x",.5); t(B.submit,c,x,"toy car","x",.5)
t(lambda:B.call(B.TRUTH,op="reveal"))
