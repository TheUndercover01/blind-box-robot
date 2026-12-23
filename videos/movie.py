"""movie.py SHOT scale step spp [a:b]   shots: i intro, r real box (top pane), s Claude's shape (bottom pane), f other objects (top pane), e ending"""
import sys,time,os; from bl import *; from turn import load_real; from sdf import Idea,Grid,U; from scipy.interpolate import PchipInterpolator as PC
ease=lambda x:(lambda x:x*x*(3-2*x))(min(max(x,0),1)); lerp=lambda a,b,x:np.array(a,float)*(1-x)+np.array(b,float)*x
# video frame -> second in the mug recording: one continuous take, only the speed changes
TM=PC([0,75,165,185,285,330,375,450,481],[.6,5.9,12.7,14.3,17.2,20.4,22.6,27.9,28.3]); AZ=PC([0,75,185,285,345,385,445,481],[50,60,66,62,-8,-10,55,62])
CL=[('car',1,8.0,0),('hammer',1,8.0,0),('dumbbell',2,1.2,1),('pan',2,11.3,1),('goblet',3,1.2,2)]; CN=27; CS=1.5
def off(az,d,h): a=math.radians(az); return np.array([d*math.cos(a),d*math.sin(a),h])
def smooth(T,w=6.):
    K=np.exp(-.5*(np.arange(-24,25)/w)**2); K/=K.sum(); P=np.pad(T,((24,24),(0,0)),mode='edge'); return np.stack([np.convolve(P[:,j],K,'valid') for j in range(3)],1)
TZ=.4182
class Table:
    """All six real objects on a table, the open box, and the arm waiting behind it"""
    def __init__(s):
        s.W=W=World('mug'); studio(); m=mat('table',(.02,.022,.028),.3,Specular_IOR_Level=.3); b=mesh_obj('table',[(x,y,z) for z in(TZ-.03,TZ) for x,y in((.38,-.62),(1.02,-.62),(1.02,.62),(.38,.62))],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,False); md=b.modifiers.new('b','BEVEL'); md.width=.008; md.segments=4
        W.pose(0); s.mug=W.objs[0]; s.home=np.array(s.mug.location); s.q=s.mug.rotation_quaternion.copy(); s.c0=W.cpos(); s.grip=[o for o in D.objects if o.name.startswith('grip')][0]
        X=[('car',.83,-.135),('hammer',.83,.0),('dumbbell',.70,-.135),('pan',.83,.135),('goblet',.70,.125)]; s.o=[]
        for k,x,y in X: e=load_real(k,W.M); e.location=(x,y,TZ); e.rotation_mode='XYZ'; e.rotation_euler=(0,0,math.radians(dict(car=60,hammer=-60,dumbbell=70,pan=-75,goblet=0)[k])); s.o.append(e)
        s.lineup=np.array([.70,-.005,TZ+.0012]); s.lid=mesh_obj('lid',[(x*.0745,y*.0745,z) for z in(-.0035,.0) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat('lid',(.02,.021,.025),.3,coat=.7),False)
        m=W.m; d=W.d; s.q0=W.z[0,1:1+m.nq].copy(); d.qpos[:]=s.q0; mujoco.mj_forward(m,d); s.h0=d.body('hand').xpos.copy(); s.R0=d.body('hand').xmat.reshape(3,3).copy(); s.last=s.q0.copy(); s.cr=(s.W.crate.location.copy(),s.W.crate.rotation_quaternion.copy())
    REST=np.array([-.13,0,.13])   # waiting place: well inside the arm's reach (the old one was at its limit, so the solver never settled and the arm shook)
    def path(s,end,n=40):
        """joint angles from the recorded start pose out to +end, solved once in small steps"""
        m,d=s.W.m,s.W.d; q=s.q0.copy(); J=np.zeros((3,m.nv)); K=np.zeros((3,m.nv)); h=m.body('hand').id; out=[]
        for k in range(n+1):
            for _ in range(200):
                d.qpos[:]=q; mujoco.mj_forward(m,d); R=d.body('hand').xmat.reshape(3,3); e=np.r_[s.h0+np.array(end)*k/n-d.body('hand').xpos,.5*sum(np.cross(R[:,i],s.R0[:,i]) for i in range(3))]
                if np.linalg.norm(e)<1e-7: break
                mujoco.mj_jacBody(m,d,J,K,h); A=np.r_[J[:,:7],K[:,:7]]; P=A.T@np.linalg.inv(A@A.T+1e-8*np.eye(6)); q[:7]+=P@e+(np.eye(7)-P@A)@(s.q0[:7]-q[:7])*.2
            assert np.linalg.norm(e)<1e-5,(end,k,e); out.append(q[:7].copy())
        return np.array(out)
    def arm(s,away,lift,fing):
        """away: 0 on the box .. 1 waiting place; lift: 0..1 of 10 cm"""
        m,d=s.W.m,s.W.d
        if not hasattr(s,'pa'): s.pa=s.path(s.REST); s.pl=s.path([0,0,.10])
        p,u=(s.pa,away) if away>0 else (s.pl,lift); x=min(max(u,0),1)*(len(p)-1); a=min(int(x),len(p)-2); d.qpos[:]=s.q0; d.qpos[:7]=p[a]*(1-x+a)+p[a+1]*(x-a); s.J=d.qpos[:7].copy(); d.qpos[7:9]=fing; mujoco.mj_forward(m,d); r=np.zeros(4)
        for o,i,k in s.W.track:
            if k=='g': mujoco.mju_mat2Quat(r,d.geom_xmat[i]); o.location=d.geom_xpos[i]; o.rotation_quaternion=Quaternion(r)
    def put(s,hop=0.,lid=0.,scan=1.1,away=1.,fing=.04,lift=0.):
        s.arm(away,lift/.10,fing); u=np.array([0,0,lift]); W=s.W; W.crate.location=s.cr[0]+Vector(u); W.crate.rotation_quaternion=s.cr[1]
        x=ease(hop); p=lerp(s.lineup,s.home,x); p[2]+=.17*math.sin(math.pi*hop)*(1-.15*hop) if hop<1 else 0; s.mug.location=Vector(p)+Vector(u); s.mug.rotation_quaternion=Quaternion((0,0,1),math.radians(-60*(1-x)))@s.q
        top=s.c0[2]+MS.H[2]+MS.T; l=lerp((.0,.30,.12),(0,0,0),ease(lid)); l[2]=.16*(1-ease((lid-.45)/.55)) ; l[1]=.34*(1-ease(lid/.6)); on=lid>0
        s.lid.hide_render=s.grip.hide_render=not on; s.lid.location=(s.c0[0]+l[0],s.c0[1]+l[1],top+.0035+l[2]+lift); s.grip.location=(l[0],-l[1],-(MS.H[2]+MS.T)-.015-.003-l[2]); W.scan.outputs[0].default_value=scan
def intro(cam,T,i):
    # objects 0-70, mug hops 66-100, lid 100-128, box goes dark 126-142, hand comes down 134-172, grips, lifts 178-205
    T.put(hop=min(max((i-62)/34.,0),1),lid=min(max((i-98)/28.,0),1),scan=1.1-1.2*ease((i-122)/18.),away=1-ease((i-128)/42.),fing=.04-.02*ease((i-168)/8.),lift=.10*ease((i-176)/30.))
    x=ease((i-50)/60.); y=ease(i/70.); aim(cam,lerp(lerp((1.50,-.30,.86),(1.44,-.12,.80),y),(1.28,-.34,.76),x)+np.array([0,0,.05*ease((i-150)/50.)]),lerp((.72,.0,.475),(.565,0,.50),x)+np.array([0,0,.09*ease((i-140)/50.)]))
def ending(cam,T,i):
    T.put(hop=0,lid=0); x=ease(i/74.); aim(cam,lerp((1.36,.16,.76),(1.52,.0,.86),x),lerp((.74,0,.45),(.72,0,.485),x))
if __name__=='__main__':
    nm=sys.argv[1]; sc=float(sys.argv[2]); step=int(sys.argv[3]); spp=int(sys.argv[4]); N=dict(i=205,r=481,s=616,f=135,e=75)[nm]; R=range(*map(int,sys.argv[5].split(':'))) if len(sys.argv)>5 else range(N)
    S=reset(int(1080*sc),int((1350 if nm in'ie' else 675)*sc),spp); S.cycles.adaptive_threshold=.1; S.cycles.max_bounces=4; S.cycles.denoising_quality='FAST'; out=f'{"mv" if step==1 else "mvp"}/{nm}'; os.makedirs(out,exist_ok=True); J={}
    cr=lambda W: W.crate
    if nm in'ie': T=Table(); cam=camera(50)
    elif nm=='r':
        W=World('mug'); studio(my=-1); cam=camera(60); P=[]
        for i in range(N): W.pose(float(TM(i))); P.append(W.cpos())
        P=smooth(np.array(P))
    elif nm=='f': cur=None
    else:
        W=World('mug',1,idea=(U('mug'),np.zeros((1,40)))); studio(my=-1,floor=False); cam=camera(60); [setattr(o,'hide_render',True) for o in W.objs]; G=Grid(.0015 if step>1 else .0011)
        CYL='<content><body pos="0 0.004 0.032"><freejoint/><geom type="cylinder" size="0.031 0.0315" pos="0 0 0" mass="0.555" friction="0.35"/></body></content>'
        cyl=Idea('mug',CYL,1); sol=Idea('mug',U('mug'),1,True); fin=Idea('mug',U('mug'),1); oth=[Idea(k,U(k,j),tr) for k,tr,t,j in CL]; m,z=replay.load('mug'); real=[(m,z,mujoco.MjData(m))]
        for k,tr,t,j in CL: m,z=replay.load(k,tr); real.append((m,z,mujoco.MjData(m)))
        def crate(k,t):
            m,z,d=real[k]; x=min(max(t*100,0),len(z)-1.001); n=int(x); d.qpos[:]=z[n,1:1+m.nq]*(1-x+n)+z[n+1,1:1+m.nq]*(x-n); mujoco.mj_forward(m,d); q=np.zeros(4); mujoco.mju_mat2Quat(q,d.body('crate').xmat); return d.body('crate').xpos.copy(),q
        def cdt(i): return (0,float(TM(i))) if i<481 else (1+min((i-481)//CN,4),CL[min((i-481)//CN,4)][2]+(i-481)%CN/30*CS)
        p1=smooth(np.array([crate(*cdt(i))[0] for i in range(481)])); b0=cyl.prims(3.)[0][2]; ob=None
    for i in R:
        if i%step: continue
        f=f'{out}/{i:04d}.png'
        if nm=='i': intro(cam,T,i)
        elif nm=='e': ending(cam,T,i)
        elif nm=='r':
            W.pose(float(TM(i))); a=float(AZ(i)); aim(cam,P[i]+off(a,.74,.27),P[i]+np.array([0,0,.0]))
            W.scan.outputs[0].default_value=-.1+1.2*(ease((i-190)/22.)-ease((i-292)/20.)+ease((i-432)/26.))
        elif nm=='f':
            k=min(i//CN,4); K,tr,t0,j=CL[k]
            if cur!=k: reset_scene=S.render.resolution_x,S.render.resolution_y; S=reset(*reset_scene,spp); S.cycles.adaptive_threshold=.1; S.cycles.max_bounces=4; S.cycles.denoising_quality='FAST'; W=World(K,tr); studio(my=-1); cam=camera(60); cur=k; W.scan.outputs[0].default_value=1.1; Q=[]; [ (W.pose(t0+q/30*CS),Q.append(W.cpos())) for q in range(CN)]; Q=smooth(np.array(Q))
            W.pose(t0+i%CN/30*CS); aim(cam,Q[i%CN]+off(40-10*(i%CN)/CN,.66,.28),Q[i%CN])
        else:
            k,t=cdt(i); p,q=crate(k,t); W.crate.location=p; W.crate.rotation_quaternion=Quaternion(q); c=p1[i] if i<481 else p; a=float(AZ(i)) if i<481 else 40-10*((i-481)%CN)/CN; aim(cam,c+off(a,.49,.178),c+np.array([0,0,-.038]))
            if i<481:
                h=ease((i-18)/40.); w1=ease((i-88)/62.); w2=ease((i-322)/42.); w3=ease((i-392)/40.); F=None
                if w1<1: F=G.blob(cyl.prims(t)[0][2]+np.array([0,0,-.02*(1-h)]),i/30,.031*ease((i-4)/22.)+.0001)
                if w1>0 and w2<1: Y=G.field(cyl.prims(t)); F=Y if w1>=1 else F*(1-w1)+Y*w1
                if w2>0 and w3<1: Y=G.field(sol.prims(t)); F=Y if w2>=1 else F*(1-w2)+Y*w2
                if w3>0: Y=G.field(fin.prims(t)); F=Y if w3>=1 else F*(1-w3)+Y*w3
            else:
                g=(i-481)%CN; w=ease(g/13.); F=G.field(oth[k-1].prims(t))
                if w<1: E=G.field(fin.prims(float(TM(480))) if k==1 else oth[k-2].prims(CL[k-2][2]+(CN-1)/30*CS)); F=E*(1-w)+F*w
            if ob: me=ob.data; D.objects.remove(ob); D.meshes.remove(me)
            r=G.mesh(F); ob=None
            if r:
                v,fc,n=r; me=D.meshes.new('idea'); me.from_pydata(v.tolist(),[],fc.tolist()); me.materials.append(W.M['claude']); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.update(); ob=D.objects.new('idea',me); C.scene.collection.objects.link(ob); ob.parent=W.crate
                sm=ob.modifiers.new('s','SMOOTH'); sm.iterations=3; sm.factor=.4
        if nm in'ie':
            from bpy_extras.object_utils import world_to_camera_view as wv; bpy.context.view_layer.update(); J[i]=[[round(x,4) for x in wv(C.scene,cam,o.matrix_world.translation)[:2]] for o in [T.mug]+T.o]
        if os.path.exists(f) and step==1: continue
        S=C.scene; S.render.filepath=f+'.tmp.png'; a=time.time(); bpy.ops.render.render(write_still=True); os.replace(f+'.tmp.png',f); print(nm,i,round(time.time()-a,1),flush=True)
    if J: json.dump(J,open(f'mv_{nm}{"" if len(sys.argv)<6 else "_t"}.json','w'))
