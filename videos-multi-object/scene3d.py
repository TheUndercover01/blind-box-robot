"""Everything that touches Blender: materials, studio lights, the arm, the box, the objects, and drawing one layer of one shot."""
import bpy,math,json,os,sys,time,numpy as np
from mathutils import Matrix,Vector,Quaternion
C=bpy.context; D=bpy.data; HERE=os.path.dirname(os.path.abspath(__file__))
H=[.07,.07,.045]; T=.004        # inside half sizes of the box and wall thickness, metres
CORAL=(1.0,.23,.075)
TINT=dict(orange=dict(base=(.80,.19,.07),glow=CORAL,edge=(1,.13,.03)),blue=dict(base=(.02,.20,.72),glow=(.05,.32,1.),edge=(.03,.30,1.)))  # Opus is orange, Sonnet is blue
def gpu(want='auto'):
    """Turn on the best graphics card Blender can use. Returns its kind, or CPU."""
    if want!='cpu':
        p=bpy.context.preferences.addons['cycles'].preferences
        for k in ([want.upper()] if want!='auto' else ['OPTIX','CUDA','HIP','METAL','ONEAPI']):
            try: p.compute_device_type=k; p.refresh_devices()
            except Exception: continue
            on=[d for d in p.devices if d.type==k]
            if on:
                for d in p.devices: d.use=d.type==k
                return k,', '.join(d.name for d in on)
    return 'CPU','no graphics card found' if want!='cpu' else 'asked for CPU'
def reset(w,h,q,device):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; kind,name=gpu(device)
    c.device='CPU' if kind=='CPU' else 'GPU'; c.samples=q['samples']; c.use_adaptive_sampling=True; c.adaptive_threshold=q['noise']; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    if kind!='CPU':
        try: c.denoising_use_gpu=True
        except Exception: pass
    c.max_bounces=8; c.diffuse_bounces=3; c.glossy_bounces=4; c.transmission_bounces=4; c.transparent_max_bounces=12; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=4
    s.render.use_persistent_data=True; s.render.resolution_x,s.render.resolution_y=w,h; s.render.resolution_percentage=100
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'
    s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'; s.render.image_settings.compression=15
    return s,kind,name
def mat(name,base=(.8,.8,.8),rough=.4,metal=0,coat=0,emit=None,es=0,**k):
    m=D.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*base,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.08
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=es
    for a,v in k.items(): b.inputs[a.replace('_',' ')].default_value=v
    return m
def mesh_obj(name,V,F,M,smooth=True,angle=35):
    me=D.meshes.new(name); me.from_pydata(V.tolist() if hasattr(V,'tolist') else V,[],F.tolist() if hasattr(F,'tolist') else F); me.update()
    o=D.objects.new(name,me); C.scene.collection.objects.link(o)
    if M: me.materials.append(M)
    if smooth:
        import bmesh; b=bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-5); b.to_mesh(me); b.free()
        me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(angle))
    o.rotation_mode='QUATERNION'; return o
def prim(t,s):
    """bmesh of a MuJoCo primitive"""
    import bmesh; b=bmesh.new()
    if t=='box': bmesh.ops.create_cube(b,size=2); [setattr(v,'co',Vector((v.co.x*s[0],v.co.y*s[1],v.co.z*s[2]))) for v in b.verts]
    elif t=='cylinder': bmesh.ops.create_cone(b,cap_ends=True,segments=72,radius1=s[0],radius2=s[0],depth=2*s[1])
    elif t in('sphere','ellipsoid'): bmesh.ops.create_uvsphere(b,u_segments=48,v_segments=24,radius=1); r=[s[0]]*3 if t=='sphere' else s; [setattr(v,'co',Vector((v.co.x*r[0],v.co.y*r[1],v.co.z*r[2]))) for v in b.verts]
    else:
        bmesh.ops.create_uvsphere(b,u_segments=40,v_segments=24,radius=s[0])
        for v in b.verts:
            if v.co.z>1e-6: v.co.z+=s[1]
            elif v.co.z<-1e-6: v.co.z-=s[1]
            else: pass
    return b
def merged(name,geoms,M,voxel=.0005,smooth=6):
    """Fuse the simple shapes of one rigid part into one skin with softly rounded edges. geoms: (type,size,pos,quat)"""
    import bmesh; V=[];F=[];n=0
    for t,s,p,q in geoms:
        b=prim(t,s); T=Matrix.Translation(Vector(p))@Quaternion(q).to_matrix().to_4x4(); b.transform(T); b.verts.ensure_lookup_table(); b.verts.index_update()
        V+=[tuple(v.co) for v in b.verts]; F+=[tuple(n+v.index for v in f.verts) for f in b.faces]; n+=len(b.verts); b.free()
    o=mesh_obj(name,V,F,M,False)
    if voxel:
        r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=voxel; r.use_smooth_shade=True; a=o.modifiers.new('s','SMOOTH'); a.iterations=smooth; a.factor=.5
        dg=C.evaluated_depsgraph_get(); me=D.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=me
        if M and not me.materials: me.materials.append(M)
    return o
def materials(tint='orange'):
    M={'tint':TINT[tint]}
    M['white']=mat('white',(.86,.87,.88),.28,coat=.5); M['off']=mat('off',(.62,.65,.68),.35,coat=.3); M['black']=mat('blk',(.018,.019,.022),.38,coat=.2)
    M['green']=mat('green',(.02,.3,.08),.3); M['blue']=mat('lb',(.02,.24,.5),.3)
    M['red']=mat('red',(.62,.02,.015),.16,coat=1); M['carblue']=mat('cb',(.012,.09,.62),.22,metal=.35,coat=1); M['glass']=mat('cabin',(.18,.45,.75),.08,coat=1); M['tyre']=mat('tyre',(.012,.012,.013),.55); M['gold']=mat('gold',(.95,.56,.14),.2,metal=1)
    M['steel']=mat('steel',(.55,.57,.6),.24,metal=1); M['wood']=mat('wood',(.42,.17,.045),.42,coat=.4); M['enamel']=mat('enamel',(.012,.30,.27),.2,coat=1); M['rubber']=mat('rubber',(.20,.05,.62),.34,coat=.5); M['iron']=mat('iron',(.03,.031,.035),.35,metal=.7,coat=.3); M['chrome']=mat('chrome',(.85,.86,.88),.12,metal=1)
    M['claude']=mat('claude',M['tint']['base'],.32,coat=.6,emit=M['tint']['glow'],es=.18)
    M['chrome2']=mat('chrome2',(.80,.82,.86),.2,metal=1); M['tool']=mat('tool',(.62,.65,.70),.42,metal=.55)
    return M
PM={0:'white',1:'off',2:'black',3:'green',4:'blue'}
def box(s):
    hx,hy,hz=H[0]+T,H[1]+T,H[2]+T
    import bmesh; b=bmesh.new(); bmesh.ops.create_cube(b,size=2); [setattr(v,'co',Vector((v.co.x*hx,v.co.y*hy,v.co.z*hz))) for v in b.verts]; bmesh.ops.bevel(b,geom=b.edges[:],offset=.006,segments=5,affect='EDGES',profile=.5)
    me=D.meshes.new('shell'); b.to_mesh(me); b.free(); s.shell=D.objects.new('shell',me); C.scene.collection.objects.link(s.shell); s.shell.parent=s.crate; [setattr(p,'use_smooth',True) for p in me.polygons]
    # shell: opaque lacquer above the scan line, thin clear shell below it. ctrl 'scan' runs 0 (all closed) to 1 (all clear)
    m=D.materials.new('shell'); m.use_nodes=True; n=m.node_tree.nodes; L=m.node_tree.links; n.clear(); N=lambda t,**k:(lambda x:[setattr(x,a,v) for a,v in k.items()] and x or x)(n.new('ShaderNode'+t))
    out=N('OutputMaterial'); tc=N('TexCoord'); sx=N('SeparateXYZ'); L.new(tc.outputs['Object'],sx.inputs[0]); s.scan=N('Value'); s.scan.outputs[0].default_value=0
    # box z points down towards the floor in the crate frame: normalise so u=0 at the lowest face
    u=N('MapRange'); u.inputs['From Min'].default_value=hz*1.05; u.inputs['From Max'].default_value=-hz*1.05; L.new(sx.outputs[2],u.inputs['Value'])
    dlt=N('Math',operation='SUBTRACT'); L.new(s.scan.outputs[0],dlt.inputs[0]); L.new(u.outputs[0],dlt.inputs[1])
    st=N('Math',operation='GREATER_THAN'); L.new(dlt.outputs[0],st.inputs[0]); st.inputs[1].default_value=0
    ab=N('Math',operation='ABSOLUTE'); L.new(dlt.outputs[0],ab.inputs[0]); band=N('MapRange'); band.inputs['From Min'].default_value=0; band.inputs['From Max'].default_value=.045; band.inputs['To Min'].default_value=1; band.inputs['To Max'].default_value=0; L.new(ab.outputs[0],band.inputs['Value'])
    solid=N('BsdfPrincipled'); solid.inputs['Base Color'].default_value=(.02,.021,.025,1); solid.inputs['Roughness'].default_value=.3; solid.inputs['Coat Weight'].default_value=.7
    tr=N('BsdfTransparent'); tr.inputs[0].default_value=(.93,.95,.97,1); gl=N('BsdfGlossy'); gl.inputs['Roughness'].default_value=.05; gl.inputs[0].default_value=(1,1,1,1); fr=N('LayerWeight'); fr.inputs[0].default_value=.12
    fk=N('Math',operation='MULTIPLY'); L.new(fr.outputs['Fresnel'],fk.inputs[0]); fk.inputs[1].default_value=.22
    clear=N('MixShader'); L.new(fk.outputs[0],clear.inputs[0]); L.new(tr.outputs[0],clear.inputs[1]); L.new(gl.outputs[0],clear.inputs[2])
    mx=N('MixShader'); L.new(st.outputs[0],mx.inputs[0]); L.new(solid.outputs[0],mx.inputs[1]); L.new(clear.outputs[0],mx.inputs[2])
    em=N('Emission'); em.inputs[0].default_value=(*CORAL,1); s.glow=N('Math',operation='MULTIPLY'); L.new(band.outputs[0],s.glow.inputs[0]); s.glow.inputs[1].default_value=14; L.new(s.glow.outputs[0],em.inputs[1])
    ad=N('AddShader'); L.new(mx.outputs[0],ad.inputs[0]); L.new(em.outputs[0],ad.inputs[1]); L.new(ad.outputs[0],out.inputs[0]); me.materials.append(m)
    # glowing frame along the edges
    s.edge=mat('edge',(.02,.02,.02),.4,emit=s.M['tint']['edge'],es=1.5); V=[];F=[]
    cu=D.curves.new('edges','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0011; e=.0012
    for i in range(3):
        for a in(-1,1):
            for c in(-1,1):
                h=[hx-.0018,hy-.0018,hz-.0018]; j,k=[x for x in range(3) if x!=i]; p=[0,0,0]; p[j]=a*h[j]; p[k]=c*h[k]; sp=cu.splines.new('POLY'); sp.points.add(1)
                for q,g in((0,-1),(1,1)): v=list(p); v[i]=g*(h[i]-e); sp.points[q].co=(*v,1)
    eo=D.objects.new('edges',cu); cu.materials.append(s.edge); C.scene.collection.objects.link(eo); eo.parent=s.crate; s.edges=eo
    # grip block between the fingers (cosmetic: in the simulation the box is fixed to the hand)
    b=bmesh.new(); bmesh.ops.create_cube(b,size=2); [setattr(v,'co',Vector((v.co.x*.011,v.co.y*.0195,v.co.z*.016))) for v in b.verts]; bmesh.ops.bevel(b,geom=b.edges[:],offset=.002,segments=3,affect='EDGES'); me2=D.meshes.new('grip'); b.to_mesh(me2); b.free(); go=D.objects.new('grip',me2); go.location=(0,0,-hz-.015); me2.materials.append(s.M['steel']); C.scene.collection.objects.link(go); go.parent=s.crate
def area(name,loc,to,size,power,col=(1,1,1),sy=None):
    l=D.lights.new(name,'AREA'); l.energy=power; l.color=col; l.size=size
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=D.objects.new(name,l); o.location=loc; o.rotation_mode='QUATERNION'; o.rotation_quaternion=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y'); C.scene.collection.objects.link(o); return o
def studio(c=(.572,0,.463),my=1,floor=True):
    w=D.worlds.new('w'); C.scene.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.0022,.0026,.004,1); w.node_tree.nodes['Background'].inputs[1].default_value=1
    if not floor: area('key',(1.2,1.1*my*-1,1.5),(.5,0,.6),.8,20,(1,.95,.9)); area('back',(-.4,-1.2*my*-1,1.),(.5,0,.6),.5,22,(.5,.65,1)); return {}
    fl=mat('floor',(.007,.0078,.011),.45,Specular_IOR_Level=.05); mesh_obj('floor',[(-60,-60,0),(60,-60,0),(60,60,0),(-60,60,0)],[(0,1,2,3)],fl,False)
    L={}
    L['key']=area('key',(1.5,-1.3*my,1.7),c,.9,42,(1,.95,.9)); L['rim']=area('rim',(-.5,1.5*my,1.3),(.4,0,.6),.35,60,(.45,.65,1),1.6); L['warm']=area('warm',(.2,-1.7*my,.5),(.45,0,.55),.3,22,(1,.42,.2),1.4); L['top']=area('top',(.5,0*my,2.1),(.5,0,.4),.7,10); L['fill']=area('fill',(1.6,-.5*my,.35),c,.4,7,(1,.97,.94))
    return L
def camera(lens=60,fstop=None):
    c=D.cameras.new('cam'); c.lens=lens; c.sensor_width=36; c.sensor_fit='VERTICAL'; c.sensor_height=36; o=D.objects.new('cam',c); o.rotation_mode='QUATERNION'; C.scene.collection.objects.link(o); C.scene.camera=o
    if fstop: c.dof.use_dof=True; c.dof.aperture_fstop=fstop
    return o
def aim(cam,loc,to,fr=None,roll=0):
    cam.location=loc; q=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y')
    if roll: q=q@Quaternion((0,0,1),roll)
    if cam.rotation_quaternion.dot(q)<0: q.negate()
    cam.rotation_quaternion=q; cam.data.dof.focus_distance=(Vector(to)-Vector(loc)).length
    if fr is not None: cam.keyframe_insert('location',frame=fr); cam.keyframe_insert('rotation_quaternion',frame=fr)
# ---------- the recorded test ----------
_I=json.load(open(HERE+'/data/scenes.json')); _M=np.load(HERE+'/data/motion.npz'); KINDS=['wrench','ball','car']
def geo(g): return (g['type'],g['size'],g['pos'],g['quat'])
class Track:
    """Positions of the arm, box and contents at any second of one recording, for the real box or for one of the model's guesses"""
    def __init__(s,run,what):
        k=f'{run}/{what}/'; s.crate=_M[k+'crate']; s.obj=_M[k+'obj']; s.arm=_M[k+'arm'] if k+'arm' in _M else None; s.desc=_I['runs'][run]['objects'][what]
    @staticmethod
    def at(A,t):
        x=min(max(t*100,0),len(A)-1.001); i=int(x); f=x-i; a,b=A[i].astype(float),A[i+1].astype(float); qa,qb=a[...,3:],b[...,3:]; sg=np.where((qa*qb).sum(-1,keepdims=True)<0,-1,1); q=(1-f)*qa+f*sg*qb
        return np.concatenate([(1-f)*a[...,:3]+f*b[...,:3],q/np.linalg.norm(q,axis=-1,keepdims=True)],-1)
def place(o,p):
    q=Quaternion(p[3:]); o.location=p[:3]; o.rotation_mode='QUATERNION'; o.rotation_quaternion=q
class Set:
    """Blender objects for one track"""
    def __init__(s,run,what,M):
        s.M=M; s.t=Track(run,what); s.real=what=='real'; s.arm=[]; s.kind=what
        if s.real:
            A=np.load(HERE+'/data/arm.npz'); s.arm=[mesh_obj(f'arm{k}',A[f'v{k}'],A[f'f{k}'],M[PM[int(m)]]) for k,m in enumerate(A['mat'])]
        s.crate=D.objects.new('crate',None); s.crate.rotation_mode='QUATERNION'; C.scene.collection.objects.link(s.crate); box(s)
        if not s.real:
            s.shell.hide_render=True
            for o in D.objects:
                if o.name.startswith('grip'): o.hide_render=True
        s.objs=objects(s.t.desc,M,s.real)
    def pose(s,t):
        if s.arm: [place(o,p) for o,p in zip(s.arm,Track.at(s.t.arm,t))]
        place(s.crate,Track.at(s.t.crate,t)); P=Track.at(s.t.obj,t); [place(o,P[i]) for o,i in s.objs]
def objects(desc,M,real):
    """[(blender object, body index)]"""
    out=[]; n=0
    for k,b in enumerate(desc):
        G=[geo(g) for g in b['geoms']]; kind=KINDS[k] if real else None
        P=[(G,'claude')] if not real else [(G[:1],'carblue'),(G[1:],'glass')] if kind=='car' else [(G,'tool' if kind=='wrench' else 'chrome2')]
        out+=[(merged(f'obj{n}',gs,M[m]),n) for gs,m in P]; n+=1
        for c in b['kids']: out.append((merged(f'obj{n}',[geo(g) for g in c['geoms']],M['tyre' if real else 'claude']),n)); n+=1
    return out
# ---------- one guess melting into the next ----------
class Melt:
    def __init__(s,h):
        s.h=h; lo=np.array([-.078,-.078,-.053]); ax=[np.arange(l,-l+h,h,dtype=np.float32) for l in lo]; s.lo=lo; s.X=np.stack(np.meshgrid(*ax,indexing='ij'),-1); s.ob=None
    def field(s,tr,t):
        c=Track.at(tr.crate,t); R=np.array(Quaternion(c[3:]).to_matrix()); P=Track.at(tr.obj,t); n=0; F=None; bodies=[]
        for b in tr.desc: bodies+=[b,*b['kids']]
        for b,p in zip(bodies,P):
            Rb=np.array(Quaternion(p[3:]).to_matrix())
            for g in b['geoms']:
                z=g['size']; x=R.T@(p[:3]+Rb@np.array(g['pos'])-c[:3]); A=R.T@Rb@np.array(Quaternion(g['quat']).to_matrix()); q=(s.X-x.astype(np.float32))@A.astype(np.float32); r=.0014; y=g['type']
                if y=='sphere': d=np.linalg.norm(q,axis=-1)-z[0]
                elif y=='capsule': q[...,2]-=np.clip(q[...,2],-z[1],z[1]); d=np.linalg.norm(q,axis=-1)-z[0]
                elif y=='cylinder': a=np.hypot(q[...,0],q[...,1])-z[0]+r; e=np.abs(q[...,2])-z[1]+r; d=np.minimum(np.maximum(a,e),0)+np.hypot(np.maximum(a,0),np.maximum(e,0))-r
                else: e=np.abs(q)-np.array(z,np.float32)+r; d=np.minimum(e.max(-1),0)+np.linalg.norm(np.maximum(e,0),axis=-1)-r
                F=d if F is None else np.minimum(F,d)
        return F
    def clear(s):
        if s.ob: me=s.ob.data; D.objects.remove(s.ob); D.meshes.remove(me); s.ob=None
    def show(s,F,parent,M):
        from skimage.measure import marching_cubes
        s.clear()
        if F.min()>=0: return
        v,f,_,_=marching_cubes(np.pad(F,1,constant_values=.01),0.,spacing=(s.h,)*3); v=v+s.lo-s.h; me=D.meshes.new('melt'); me.from_pydata(v.tolist(),[],f[:,::-1].tolist()); me.materials.append(M['claude']); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.update()
        s.ob=D.objects.new('melt',me); C.scene.collection.objects.link(s.ob); s.ob.parent=parent; m=s.ob.modifiers.new('s','SMOOTH'); m.iterations=4; m.factor=.5
# ---------- time curves ----------
def ease(x): x=min(max(x,0.),1.); return x*x*(3-2*x)
def curve(K,f):
    """K: [(frame, value or tuple)], eased between keys"""
    if f<=K[0][0]: return np.array(K[0][1],float)
    for (a,u),(b,v) in zip(K,K[1:]):
        if f<=b: w=ease((f-a)/(b-a)); return (1-w)*np.array(u,float)+w*np.array(v,float)
    return np.array(K[-1][1],float)
def clock(S,f):
    """S: [(frame0, frame1, second0, second1)]. Which second of the recording shows on frame f"""
    for a,b,u,v in S:
        if f<b: return u+(v-u)*min(max((f-a)/(b-a),0),1)
    return S[-1][3]
# ---------- drawing ----------
def table(M,desc,guess):
    """Closing shot: the guess on the left, the real things on the right"""
    for (o,i),gr in [(x,'g') for x in objects(guess,M,False)]+[(x,'r') for x in objects(desc,M,True)]: o['grp']=gr; o['i']=i
    def put(b,first,y,ang,x,z=0.):
        q=Quaternion((0,0,1),ang); bodies=[None,*b['kids']]
        for o in D.objects:
            if o.get('grp')!=first[0] or not first[1]<=o['i']<first[1]+len(bodies): continue
            k=bodies[o['i']-first[1]]
            if k is None: o.location=(x,y,z); o.rotation_quaternion=q
            else: o.location=Vector((x,y,z))+q@Vector(KID[o['i']-first[1]-1]); o.rotation_quaternion=q@Quaternion(KQ[o['i']-first[1]-1])
    tr=Track('opus56','real'); p=Track.at(tr.obj,0.); car=p[2]; Rc=Quaternion(car[3:]).inverted(); KID=[Rc@Vector(k[:3]-car[:3]) for k in p[3:]]; KQ=[tuple(Rc@Quaternion(k[3:])) for k in p[3:]]
    low=lambda b:-min(g['pos'][2]-(g['size'][2] if g['type']=='box' else g['size'][0]) for g in b['geoms'])
    ys=np.linspace(-.115,-.055,len(guess)) if len(guess)>1 else [-.10]
    for n,b in enumerate(guess): put(b,('g',n),ys[n],2.2,.55,low(b))
    for n,(b,y,a) in enumerate(zip(desc,(.02,.085,.165),(.35,0,.9))): put(b,('r',n),y,a,.55)
def chart(L,out,frames,S):
    """The graphs of video 2. Bars grow, then each bar splits into ten blocks, and one lights up for each thing named right"""
    import charts as K,bmesh
    studio(); [D.objects.remove(o) for o in list(D.objects) if o.type=='LIGHT']; area('k',(-1.3,-1.1,1.5),(0,0,.2),.9,26,(1,.96,.92)); area('r',(.9,.9,1.),(0,0,.25),.6,14,(.5,.65,1)); area('f',(0,-.3,1.8),(0,0,.1),.9,9)
    cam=camera(50); lm=[mat(f'l{i}',TINT[c]['base'],.3,coat=.6,emit=TINT[c]['glow'],es=.3) for i,c in enumerate(('orange','orange','blue','blue'))]; dim=mat('dim',(.02,.02,.02),.5,emit=(.30,.34,.42),es=.35); n=L['n']; made=[]
    def add(data,m,x,z): data.materials.append(m); o=D.objects.new('c',data); o.location=(x,0,z); C.scene.collection.objects.link(o); made.append(o)
    def cube(x,z,sx,sz,m):
        b=bmesh.new(); bmesh.ops.create_cube(b,size=2); [setattr(v,'co',Vector((v.co.x*sx,v.co.y*sx,v.co.z*sz))) for v in b.verts]; bmesh.ops.bevel(b,geom=b.edges[:],offset=min(.004,sz*.4,sx*.4),segments=4,affect='EDGES'); me=D.meshes.new('c'); b.to_mesh(me); b.free(); add(me,m,x,z)
    def wire(x,z,s):
        cu=D.curves.new('w','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0013
        for i in range(3):
            for a in(-1,1):
                for c in(-1,1):
                    sp=cu.splines.new('POLY'); sp.points.add(1); j,k=[q for q in range(3) if q!=i]
                    for q,g in((0,-1),(1,1)): v=[0,0,0]; v[i]=g*s; v[j]=a*s; v[k]=c*s; sp.points[q].co=(*v,1)
        add(cu,dim,x,z)
    for f in frames:
        fn=f'{out}/{f:04d}.png'
        if os.path.exists(fn): continue
        a0=time.time()
        for o in made: d=o.data; D.objects.remove(o); (D.meshes if isinstance(d,bpy.types.Mesh) else D.curves).remove(d)
        made.clear(); aim(cam,K.eye(n,f),K.LOOK)
        for i,x in enumerate(K.X):
            h=K.bar(i)
            if L['kind']=='tests':
                h*=K.grown(i,f)
                if h>.0008: cube(x,h/2,K.WIDE,h/2,lm[i])
                continue
            for k in range(10):
                e=K.split(i,k,f); z=(1-e)*(k+.5)*h/10+e*(.02+k*K.STEP); up=K.lit(i,k,f)
                if f<K.OUTLINE: cube(x,z,(1-e)*K.WIDE+e*K.SMALL,(1-e)*h/20+e*K.SMALL,lm[i])
                else:
                    if up<.9: wire(x,z,.0175)
                    if up>.02: cube(x,z,K.SMALL*up,K.SMALL*up,lm[i])
        S.render.filepath=fn+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(fn+'.tmp.png',fn); print(f'  frame {f}  {time.time()-a0:.1f}s',flush=True)
def draw(L,W,Hh,q,device,out,frames,melt_h):
    """L: one layer from videos.py"""
    S,kind,name=reset(W,Hh,q,device); print(f'  using {kind}: {name}',flush=True); M=materials(L.get('tint','orange')); side=L.get('side',1); run=L.get('run','opus56'); real=L['show']=='real'; os.makedirs(out,exist_ok=True)
    if L['show']=='chart': return chart(L,out,frames,S)
    cam=camera(L.get('lens',50)); cam.data.shift_y=L.get('up',0.)
    if L['show']=='table':
        studio(); area('fill2',(1.0,-.5,.9),(.55,0,0),.6,14,(1,.96,.92)); table(M,_I['runs']['opus56']['objects']['real'],_I['runs'][run]['objects'][L['guess']])
    elif real: st=Set(run,'real',M); studio(my=-1 if side>0 else 1)
    else:
        names=[g for _,g in L['show'] if g] or [next(k for k in _I['runs'][run]['objects'] if k!='real')]; sets={g:Set(run,g,M) for g in dict.fromkeys(names)}; first=next(iter(sets.values())); studio(floor=False,my=side); S.render.film_transparent=True; S.render.image_settings.color_mode='RGBA'; mt=Melt(melt_h)
        for s in sets.values():
            if s is not first: s.edges.hide_render=True
    if L['show']!='table':
        tr=(st if real else first).t; n=L['n']; P=np.array([Track.at(tr.crate,clock(L['t'],f))[:3] for f in range(n)]); k=np.exp(-.5*(np.arange(-30,31)/10)**2); k/=k.sum(); P=np.stack([np.convolve(np.pad(P[:,i],30,mode='edge'),k,'valid') for i in range(3)],1)
    for f in frames:
        fn=f'{out}/{f:04d}.png'
        if os.path.exists(fn): continue
        a0=time.time(); az,dist,hh,*lk=curve(L['cam'],f); a=math.radians(az)
        if L['show']=='table': c=np.array([.565,.03,0]); aim(cam,c+[math.cos(a)*dist,math.sin(a)*dist,hh],c)
        else:
            t=clock(L['t'],f); c=P[f]; rt,upw=(*lk,0,0)[:2]; aim(cam,c+[math.cos(a)*dist,math.sin(a)*dist,hh],c+np.array([-math.sin(a)*rt,math.cos(a)*rt,upw]))
            if real: st.pose(t); st.scan.outputs[0].default_value=float(curve(L.get('scan',[(0,-.1)]),f))
            else:
                i=max(k for k,(g0,_) in enumerate(L['show']) if g0<=f); g0,g=L['show'][i]; w=1 if i==0 else ease((f-g0)/L.get('melt',26)); old=L['show'][i-1][1] if i else None
                for s in sets.values(): s.pose(t); [setattr(o,'hide_render',not(w>=1 and s is sets.get(g))) for o,_ in s.objs]
                mt.clear()
                if w<1:
                    t0=clock(L['t'],g0-1); jump=abs(clock(L['t'],g0)-t0)>.3
                    F=mt.field(sets[g].t,t) if g else None; E=mt.field(sets[old].t,t0 if jump else t) if old else None
                    if E is None: F=F+.045*(1-w)
                    elif F is None: F=E+.045*w
                    else: # melt, keeping the amount of stuff steady on the way
                        v=int((1-w)*(E<0).sum()+w*(F<0).sum()); F=E*(1-w)+F*w; F=F-float(np.partition(F.ravel(),v)[v])
                    mt.show(F,first.crate,M)
        S.render.filepath=fn+'.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(fn+'.tmp.png',fn); print(f'  frame {f}  {time.time()-a0:.1f}s',flush=True)
