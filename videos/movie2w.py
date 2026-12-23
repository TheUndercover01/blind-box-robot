"""movie2.py SHOT scale step spp [a:b]  - video 2. a: full screen real robot, c: Claude's copy forms, t: real box pane, b: copy pane, z: closing shot"""
import sys; ARG=sys.argv[1:]; sys.argv=['x']; from moview import *; from tl2 import *; import re
T_=open('data/mug/reasoning.txt').read(); CX=[json.loads(l[l.index('{'):])['candidate'] for l in T_.splitlines() if 'CALL compare' in l]
S1=lambda x:ease(min(max(x,0),1))
def cama(i,P):
    k1=S1((i-84)/34.); k2=S1((i-184)/34.); az=lerp(lerp(-52+.06*i,-38,k1),-36,k2); d=lerp(lerp(.80-.0009*i,1.30,k1),1.85,k2); h=lerp(lerp(.23,.32,k1),.42,k2); lk=lerp(lerp((0,0,.02),(-.09,0,.05),k1),(-.30,0,-.10),k2); return P+off(az,d,h),P+np.array(lk)
def camz(i,P): return P+off(-40-.1*i,.80-.0008*i,.23),P+np.array([0,0,.02])
def pathof(W,T,w): 
    O=[]
    for t in T: W.pose(float(t)); O.append(W.cpos())
    return smooth(smooth(np.array(O),w),w)
def campane(i,P,idea):
    az=64-.02*min(i,150)-47*S1((i-148)/52.)+.02*max(i-200,0); k=S1((i-316)/40.)
    return (P+off(az,.62,.155),P) if idea else (P+off(az+45*S1((i-312)/46.),.95-.13*k,.23-.03*k),P+np.array([0,-.03,.01]))
if __name__=='__main__':
    nm=ARG[0]; sc=float(ARG[1]); step=int(ARG[2]); spp=int(ARG[3]); R=range(*map(int,ARG[4].split(':'))) if len(ARG)>4 else range(N[nm]); tall=nm in'acz'
    S=reset(int((1920 if tall else 960)*sc),int(1080*sc),spp); tune(S); out=f'{"mv2w" if step==1 else "mv2wp"}/{nm}'; os.makedirs(out,exist_ok=True)
    side=nm in'tb'; idea=nm in'cb'
    if not idea:
        W=World('mug'); studio(my=-1 if side else 1); cam=camera(60); W.scan.outputs[0].default_value=-.1
        P=pathof(W,{'a':Ta,'t':Ts,'z':np.full(75,.3)}[nm],6. if nm=='t' else 8.)
    else:
        can=Idea('mug',CX[0],1); han=Idea('mug',CX[1],1); fin=Idea('mug',U('mug'),1); W=World('mug',1,idea=(U('mug'),fin.z)); studio(my=-1 if side else 1,floor=False); cam=camera(60); [setattr(o,'hide_render',True) for o in W.objs]; G=Grid(.0015 if step>1 else .0011); ob=None
        P=pathof(W,Ts if side else np.full(90,A),6.)
    for i in R:
        if i%step: continue
        f=f'{out}/{i:04d}.png'
        if os.path.exists(f): continue
        if nm=='a': W.pose(float(Ta[i])); aim(cam,*cama(i,P[i]))
        elif nm=='z': W.pose(.3); aim(cam,*camz(i,P[i]))
        elif nm=='t': W.pose(float(Ts[i])); aim(cam,*campane(i,P[i],0)); W.scan.outputs[0].default_value=-.1+1.2*S1((i-318)/22.)
        else:
            t=float(Ts[i]) if side else A; W.pose(t)
            if side: aim(cam,*campane(i,P[i],1)); w1=S1((i-184)/26.); w2=0
            else: x=S1((i-6)/80.); aim(cam,P[i]+off(-48+112*x,.62,.23),P[i]+np.array([0,0,-.01])); w1=w2=0
            if w2>0: F=G.field(fin.prims(t)); F=F if w2>=1 else G.field(han.prims(t))*(1-w2)+F*w2
            elif w1>0: F=G.field(han.prims(t)); F=F if w1>=1 else G.field(can.prims(t))*(1-w1)+F*w1
            else: F=G.field(can.prims(t))
            if not side:
                w=S1((i-22)/36.)
                if w<1: F=G.blob(can.prims(t)[0][2],i/30,.031*S1((i-4)/22.)+.0001)*(1-w)+F*w
            if ob: me=ob.data; D.objects.remove(ob); D.meshes.remove(me)
            r=G.mesh(F); ob=None
            if r:
                v,fc,n=r; me=D.meshes.new('idea'); me.from_pydata(v.tolist(),[],fc.tolist()); me.materials.append(W.M['claude']); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.update(); ob=D.objects.new('idea',me); C.scene.collection.objects.link(ob); ob.parent=W.crate; q=ob.modifiers.new('s','SMOOTH'); q.iterations=3; q.factor=.4
        cam.data.shift_x=-.22 if tall else (.18*(1-S1((i-314)/30.)) if nm=='b' else 0); cam.data.shift_y=-.10 if nm=='b' else 0
        S.render.filepath=f+'.tmp.png'; a=time.time(); bpy.ops.render.render(write_still=True); os.replace(f+'.tmp.png',f); print(nm,i,round(time.time()-a,1),flush=True)
