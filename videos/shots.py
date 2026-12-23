"""python shots.py SHOT [scale] [step] [spp]  -> frames/SHOT/0000.png ..."""
import sys,time,os; sys.path.insert(0,'.'); from turn import *
ease=lambda x:(lambda x:x*x*(3-2*x))(min(max(x,0),1)); lerp=lambda a,b,x:np.array(a)*(1-x)+np.array(b)*x
def back(x,k=1.4): x=min(max(x,0),1)-1; return 1+(k+1)*x**3+k*x*x
SUB=lambda k,i=0: parse(json.load(open(f'data/{k}/submits.json'))[i]['xml'])[0][0]
def key(v,fr): v.keyframe_insert('default_value',frame=fr)
def proj(cam,W,n):
    from bpy_extras.object_utils import world_to_camera_view as wv; J=[]
    for i in range(n): C.scene.frame_set(i); J.append([[round(c,4) for c in list(wv(C.scene,cam,o.matrix_world.translation))[:2]] for o in(W.crate,W.objs[0])])
    json.dump(J,open(f'proj_{sys.argv[1]}.json','w'))
def arm(kind,tr,t0,speed,n,cam0,cam1,to0,to1,follow=.7,scan=lambda i:1.1,lens=55,glow=lambda i:14.,my=1,idea=None):
    """Camera eases from cam0 to cam1; its target follows the box, smoothed"""
    W=World(kind,tr,idea=idea); studio(my=my,floor=idea is None); cam=camera(lens); T=[]
    for i in range(n): W.pose(t0+i/30*speed); T.append(W.cpos())
    T=np.array(T); K=np.exp(-.5*(np.arange(-24,25)/9.)**2); K/=K.sum(); P=np.pad(T,((24,24),(0,0)),mode='edge'); S=np.stack([np.convolve(P[:,j],K,'valid') for j in range(3)],1); home=np.array([.572,0,.463])
    for i in range(n):
        W.pose(t0+i/30*speed,i); f=(S[i]-home)*follow; x=ease(i/(n-1)); aim(cam,lerp(cam0,cam1,x)+f*.55,lerp(to0,to1,x)+f,i)
        W.scan.outputs[0].default_value=scan(i); key(W.scan.outputs[0],i); W.glow.inputs[1].default_value=glow(i); key(W.glow.inputs[1],i)
    proj(cam,W,n); return n
BLOB='<content><body pos="0 0.004 0.032"><freejoint/><geom type="sphere" size="0.03" pos="0 0 0" mass="0.555"/></body></content>'
def close(t0,speed,n,off,idea=None,lens=50,drop=0.,blob=False,scan=lambda i:-.1):
    """Camera locked to the box, for the split screen; idea = Claude's model instead of the real scene"""
    my=1 if off[1]<0 else -1; W=World('mug',1,idea=idea); studio(my=my,floor=idea is None); cam=camera(lens); T=[]
    for i in range(n): W.pose(t0+i/30*speed); T.append(W.cpos())
    T=np.array(T); K=np.exp(-.5*(np.arange(-24,25)/7.)**2); K/=K.sum(); P=np.pad(T,((24,24),(0,0)),mode='edge'); S=np.stack([np.convolve(P[:,j],K,'valid') for j in range(3)],1)
    if idea:
        m=W.objs[0].data.materials[0] if W.objs[0].data.materials else None
        if m: p=[x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'][0]; p.inputs['Emission Color'].default_value=(1,.23,.08,1); p.inputs['Emission Strength'].default_value=.22
    if blob:
        o=W.objs[0]; tx=D.textures.new('nz','CLOUDS'); tx.noise_scale=.035; md=o.modifiers.new('d','DISPLACE'); md.texture=tx; md.strength=.022; md.mid_level=.5; e=D.objects.new('nzc',None); C.scene.collection.objects.link(e); md.texture_coords='OBJECT'; md.texture_coords_object=e
        for i in range(n): e.location=(0,0,i*.0022); e.keyframe_insert('location',frame=i)
    for i in range(n):
        W.pose(t0+i/30*speed,i); aim(cam,S[i]+np.array(off)+np.array([.03*(i/n-.5),0,0]),S[i]+np.array([0,0,-drop]),i); W.scan.outputs[0].default_value=scan(i); key(W.scan.outputs[0],i); W.glow.inputs[1].default_value=14.; key(W.glow.inputs[1],i)
    proj(cam,W,n); return n
def spin(o,a,i,z=0,x=None,y=None,s=None):
    o.rotation_mode='XYZ'; o.rotation_euler=(0,0,math.radians(a)); o.keyframe_insert('rotation_euler',frame=i)
    if x is not None: o.location=(x,y or 0,z); o.keyframe_insert('location',frame=i)
    if s is not None: o.scale=(max(s,1e-4),)*3; o.keyframe_insert('scale',frame=i)
def build(kind,n,sub=0,order=None,hold=30,dist=.36,h=.034,a0=-70,a1=-20,lens=60):
    """Claude's model assembles itself piece by piece, in the order it wrote them"""
    M=materials(); stage(); e,P=pieces(SUB(kind,sub),M); cam=camera(lens); m=n-hold; w=m*.42
    for i in range(n):
        spin(e,a0+(a1-a0)*i/n,i); x=ease(i/n); aim(cam,(0,-dist*(1.12-.12*x),h+.13+.02*x),(0,0,h),i)
        for k,o in enumerate(P):
            st=(m-w)*k/max(len(P)-1,1); u=(i-st)/w; q=1-(1-min(max(u,0),1))**3; hm=np.array(o['home']); d=hm.copy(); d[2]=0; d=d/(np.linalg.norm(d)+1e-6)
            o.location=hm+(1-q)*(d*.07+np.array([0,0,.09])); o.keyframe_insert('location',frame=i); s=max(min(max(u,0)*2.2,1),1e-4); o.scale=(s,)*3; o.keyframe_insert('scale',frame=i)
    return n
def compare(kind,n,sub=0,gap=.052,dist=.44,h=.03,a0=-62,a1=-22,lens=60,ca=0,up=.17):
    M=materials(); stage(); a=load_real(kind,M); b=assemble(SUB(kind,sub),kind,M); cam=camera(lens)
    for i in range(n):
        x=ease(i/(n-1)); r=a0+(a1-a0)*i/n; q=back(i/16.); spin(a,r,i,0,-gap-(1-q)*.2); spin(b,r+ca,i,0,gap+(1-q)*.2); aim(cam,(0,-dist*(1.06-.06*x),h+up),(0,0,h),i)
    return n
SOLID='<content><body pos="0 0 0"><freejoint/><geom type="cylinder" size="0.031 0.0315" pos="0 0 0" mass="0.555"/></body></content>'
def think(n=230):
    """The models it really ran for the mug: plain cylinder, first mug with a handle, final mug"""
    M=materials(); stage(); g=json.load(open('data/mug/guesses.json')); X=[assemble(parse(x)[0][0],'mug',M) for x in(SOLID,g[0]['xml'],json.load(open('data/mug/submits.json'))[0]['xml'])]; cam=camera(60); cut=[0,75,150,n]
    for i in range(n):
        for k,o in enumerate(X):
            u=min((i-cut[k])/14.,1) if k else 1; v=1-min(max((i-cut[k+1]+4)/8.,0),1) if k<2 else 1; s=back(u) if u<1 and u>0 else(0 if u<=0 else 1); s=min(s,v) if v<1 else s
            spin(o,-75+60*(i-cut[k])/75. if k<2 else -75+60*(i-cut[k])/80.,i,0,0,0,s)
        aim(cam,(0,-.36+.02*i/n,.17),(0,0,.034),i)
    return n
def miss(n=250):
    """Goblet: three wrong answers, then the real thing"""
    M=materials(); stage(); X=[assemble(SUB('goblet',k),'goblet',M) for k in range(3)]+[load_real('goblet',M)]; cam=camera(60); D0=.19; seg=[0,50,100,160]
    for i in range(n):
        p=0.
        for k in(1,2,3): p+=ease((i-seg[k]+8)/16.)
        for k,o in enumerate(X): spin(o,-70+70*(i-seg[k])/75.,i,0,(k-p)*D0)
        aim(cam,(0,-.38+.02*i/n,.18),(0,0,.038),i)
    return n
ORD=['mug','car','hammer','dumbbell','pan','goblet']; FINAL=dict(dumbbell=1,pan=1,goblet=2)
def lineup(n=210):
    M=materials(); stage(); cam=camera(60); D0=.135; R=[];Q=[]
    st=mesh_obj('step',[(-9,.025,.0),(9,.025,.0),(9,.025,.045),(-9,.025,.045),(9,.2,.045),(-9,.2,.045)],[(0,1,2,3),(3,2,4,5)],mat('step',(.02,.022,.028),.35),False)
    for k,o in enumerate(ORD): R.append(load_real(o,M)); Q.append(assemble(SUB(o,FINAL.get(o,0)),o,M))
    for i in range(n):
        x=ease((i+4)/(n-18.)); cx=-.02+x*(5*D0+.04)
        for k in range(6):
            a=-68+55*(i/n)-6*k; spin(R[k],a,i,.045,k*D0-cx,.085); spin(Q[k],a,i,0,k*D0-cx,-.045)
        aim(cam,(0,-.52,.29),(0,.01,.052),i)
    from bpy_extras.object_utils import world_to_camera_view as wv; J=[]
    for i in range(n):
        C.scene.frame_set(i); J.append([[round(c,4) for c in list(wv(C.scene,cam,Vector((Q[k].location.x,-.1,0))))[:2]] for k in range(6)])
    json.dump(J,open('lineup.json','w')); return n
import pickle
def ideas(k):
    R=pickle.load(open('ideas.pkl','rb')); g=json.load(open('data/mug/guesses.json')); return (dict(blob=BLOB,cyl='<content><body pos="0 0.004 0.032"><freejoint/><geom type="cylinder" size="0.031 0.0315" pos="0 0 0" mass="0.555"/></body></content>',handle=g[0]['xml'],final=json.load(open('data/mug/submits.json'))[0]['xml'])[k],R['cyl' if k=='blob' else k][0])
SP=dict(cam0=(.98,1.02,.74),cam1=(.94,1.04,.74),to0=(.56,.02,.52),to1=(.56,.02,.52),follow=.75,lens=50,my=-1)
SEG=dict(a=(4.2,1.45,'blob'),b=(14.5,1.4,'cyl'),c=(20.4,1.3,'handle'),d=(25.6,1.4,'final'))
OFF=dict(a=(.35,-.80,.32),b=(.35,.80,.30),c=(.80,-.18,.38),d=(.35,.80,.30))
S=dict(
pa=lambda:close(*SEG['a'][:2],57,OFF['a'],lens=64), pb=lambda:close(*SEG['b'][:2],57,OFF['b'],lens=64), pc=lambda:close(*SEG['c'][:2],57,OFF['c'],lens=64), pd=lambda:close(*SEG['d'][:2],57,OFF['d'],lens=64),
qa=lambda:close(*SEG['a'][:2],57,np.array(OFF['a'])*.55,idea=ideas(SEG['a'][2]),lens=52,drop=.022,blob=True), qb=lambda:close(*SEG['b'][:2],57,np.array(OFF['b'])*.46,idea=ideas(SEG['b'][2]),lens=52,drop=.03,blob=False), qc=lambda:close(*SEG['c'][:2],57,np.array(OFF['c'])*.46,idea=ideas(SEG['c'][2]),lens=52,drop=.03,blob=False), qd=lambda:close(*SEG['d'][:2],57,np.array(OFF['d'])*.46,idea=ideas(SEG['d'][2]),lens=52,drop=.03,blob=False),
 n2=lambda:arm('mug',1,14.35,.7,84,(1.30,-.74,.60),(1.22,-.80,.58),(.50,0,.44),(.52,0,.46),.6,scan=lambda i:-.1,lens=56),
 n3=lambda:arm('mug',1,14.65,.7,100,scan=lambda i:-.1,**SP),
 n4=lambda:arm('mug',1,14.65,.7,100,idea=ideas('cyl'),**SP), n5=lambda:arm('mug',1,14.65,.7,100,idea=ideas('final'),**SP),
 n6=lambda:arm('mug',1,16.95,.05,66,scan=lambda i:-.1+1.25*ease((i-10)/24.),**{**SP,'cam1':(.86,.86,.72),'lens':56}),
 u1=lambda:arm('hammer',1,38.25,.95,52,(1.10,-.62,.62),(1.04,-.66,.58),(.57,0,.45),(.57,0,.455),.9,lens=76),
 u2=lambda:arm('dumbbell',1,29.45,1.,56,(1.02,-.55,.60),(1.0,-.58,.58),(.57,0,.45),(.57,0,.45),.8,lens=76),
 u3=lambda:arm('pan',2,14.6,.95,52,(1.10,-.62,.62),(1.04,-.66,.58),(.57,0,.45),(.57,0,.455),.9,lens=76),
 w1=lambda:compare('hammer',76,0,gap=.06,dist=.5,h=.02,a0=-62,a1=-40,up=.27,lens=68), w2=lambda:compare('dumbbell',90,1,gap=.058,dist=.5,h=.022,a0=-62,a1=-35,up=.24,lens=68), w3=lambda:compare('pan',90,1,gap=.062,dist=.52,h=.018,a0=-62,a1=-35,up=.27,lens=68),
 all=lineup,
 h1=lambda:arm('mug',1,36.9,.85,96,(1.18,-.62,.66),(1.02,-.66,.56),(.56,0,.45),(.57,0,.455),.9,scan=lambda i:1.1 if i<72 else 1.1-1.2*ease((i-72)/18.),lens=62),
 h2=lambda:arm('mug',1,25.2,1.8,96,(1.72,-1.08,.74),(1.6,-1.18,.68),(.34,0,.515),(.36,0,.515),.32,scan=lambda i:-.1,lens=54),
 h3=lambda:build('mug',105), h4=lambda:compare('mug',120),
 c1=lambda:arm('car',1,34.92,.3,75,(1.02,-.42,.60),(.98,-.46,.58),(.57,0,.44),(.57,0,.44),.8,lens=70),
 c2=lambda:arm('car',1,18.6,.3,80,(.98,-.62,.62),(1.0,-.66,.6),(.57,0,.45),(.57,0,.45),1.,lens=62),
 c3=lambda:build('car',80,hold=26,dist=.40,h=.024,a0=-62,a1=-30), c4=lambda:compare('car',95,gap=.06,dist=.5,h=.022,a0=-55,a1=-30),
 t1=lambda:arm('mug',1,20.5,.6,96,(1.15,-.72,.60),(1.12,-.75,.62),(.57,0,.46),(.57,0,.46),1.,lens=60),
 t2=think,
 g1=lambda:arm('goblet',1,30.7,.7,90,(1.1,-.72,.6),(1.05,-.76,.6),(.57,0,.46),(.57,0,.46),1.,lens=60),
 g2=miss)
if __name__=='__main__':
    nm=sys.argv[1]; sc=float(sys.argv[2]) if len(sys.argv)>2 else .8; step=int(sys.argv[3]) if len(sys.argv)>3 else 1; spp=int(sys.argv[4]) if len(sys.argv)>4 else 12
    s=reset(int(1080*sc),int((675 if nm[0] in'pq' else 1350)*sc),spp); s.cycles.adaptive_threshold=.1; s.cycles.max_bounces=4; s.cycles.denoising_quality='FAST'; s.render.use_motion_blur=step==1; s.render.motion_blur_shutter=.35
    n=S[nm](); out=f'{"frames" if step==1 else "prev"}/{nm}'; os.makedirs(out,exist_ok=True); print('built',nm,n,flush=True)
    for i in (range(0,n,step) if len(sys.argv)<6 else range(*map(int,sys.argv[5].split(':')))):
        f=f'{out}/{i:04d}.png'
        if os.path.exists(f) and step==1: continue
        s.frame_set(i); s.render.filepath=f+'.tmp.png'; a=time.time(); bpy.ops.render.render(write_still=True); os.replace(f+'.tmp.png',f); print(nm,i,round(time.time()-a,1),flush=True)
