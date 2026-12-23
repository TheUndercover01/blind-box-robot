"""Blender Cycles scene fed by recorded MuJoCo motion. Geometry and poses come from MuJoCo; Blender only draws them."""
import bpy,math,sys,json,re,os,numpy as np,mujoco
from mathutils import Matrix,Vector,Quaternion
import replay; from replay import strip,parse,Sim
import scene as MS
C=bpy.context; D=bpy.data
CORAL=(1.0,.23,.075); CYAN=(.12,.55,1.0)
def reset(w=1080,h=1350,spp=24):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles
    c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.05; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    try: c.denoising_quality='BALANCED'
    except Exception as e: print(e)
    c.max_bounces=6; c.diffuse_bounces=2; c.glossy_bounces=3; c.transmission_bounces=4; c.transparent_max_bounces=10; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=4
    s.render.use_persistent_data=True; s.render.resolution_x,s.render.resolution_y=w,h; s.render.resolution_percentage=100; s.render.fps=30
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'
    s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'
    return s
def tune(s):
    """Widescreen render settings. BBR_DEVICE=gpu renders on the graphics card; anything else uses fast CPU settings."""
    c=s.cycles
    if os.environ.get('BBR_DEVICE')!='gpu':
        c.adaptive_threshold=.1; c.max_bounces=3; c.denoising_quality='FAST'; c.denoising_input_passes='RGB'; c.use_light_tree=False; s.render.threads_mode='FIXED'; s.render.threads=1; return
    P=bpy.context.preferences.addons['cycles'].preferences
    for kind in('OPTIX','CUDA','HIP','ONEAPI'):
        try: P.compute_device_type=kind
        except TypeError: continue
        P.get_devices(); found=[d for d in P.devices if d.type==kind]
        if found:
            for d in P.devices: d.use=d.type==kind
            c.device='GPU'; c.denoising_use_gpu=True; c.adaptive_threshold=.02
            if not getattr(tune,'said',0): print('GPU',kind,', '.join(d.name for d in found),flush=True); tune.said=1
            return
    sys.exit('No supported GPU found. Check the driver, or run again with --cpu.')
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
def materials():
    M={}
    M['white']=mat('white',(.86,.87,.88),.28,coat=.5); M['off']=mat('off',(.62,.65,.68),.35,coat=.3); M['black']=mat('blk',(.018,.019,.022),.38,coat=.2)
    M['green']=mat('green',(.02,.3,.08),.3); M['blue']=mat('lb',(.02,.24,.5),.3)
    M['red']=mat('red',(.62,.02,.015),.16,coat=1); M['carblue']=mat('cb',(.012,.09,.62),.22,metal=.35,coat=1); M['glass']=mat('cabin',(.18,.45,.75),.08,coat=1); M['tyre']=mat('tyre',(.012,.012,.013),.55); M['gold']=mat('gold',(.95,.56,.14),.2,metal=1)
    M['steel']=mat('steel',(.55,.57,.6),.24,metal=1); M['wood']=mat('wood',(.42,.17,.045),.42,coat=.4); M['enamel']=mat('enamel',(.012,.30,.27),.2,coat=1); M['rubber']=mat('rubber',(.20,.05,.62),.34,coat=.5); M['iron']=mat('iron',(.03,.031,.035),.35,metal=.7,coat=.3); M['chrome']=mat('chrome',(.85,.86,.88),.12,metal=1)
    M['claude']=mat('claude',(.80,.19,.07),.32,coat=.6,emit=CORAL,es=.18)
    return M
PM={0:'white',1:'off',2:'black',3:'green',4:'blue'}
class World:
    def __init__(s,kind,tr=1,M=None,idea=None):
        s.M=M or materials()
        if idea:
            import pickle; x,Z=idea; sm=Sim(replay.PX,parse(strip(x))[0]); s.m,s.z=sm.m,Z; s.d=mujoco.MjData(s.m); s.kind='idea'; s.track=[]
            s.crate=D.objects.new('crate',None); s.crate.rotation_mode='QUATERNION'; C.scene.collection.objects.link(s.crate); s.track.append((s.crate,s.m.body('crate').id,'b')); s.box(); s.shell.hide_render=True; [setattr(o,'hide_render',True) for o in D.objects if o.name.startswith('grip')]
            b=parse(strip(x))[0][0]; bid=[s.m.jnt_bodyid[j] for j in range(s.m.njnt) if s.m.jnt_type[j]==0][0]; s.objs=[]
            kids=[i for i in range(s.m.nbody) if s.m.body_parentid[i]==bid]
            for nm,gs,mt,w in model_parts(b,kind,True): o=merged(nm,gs,s.M[mt]); s.track.append((o,bid if w is None else kids[w],'b')); s.objs.append(o)
            return
        s.m,s.z=replay.load(kind,tr); s.d=mujoco.MjData(s.m); s.kind=kind; m=s.m; s.track=[]   # (object, geom id or body id, kind)
        for g in range(m.ngeom):
            if m.geom_group[g]==2 and m.geom_type[g]==7:
                i=m.geom_dataid[g]; a,n=m.mesh_vertadr[i],m.mesh_vertnum[i]; fa,fn=m.mesh_faceadr[i],m.mesh_facenum[i]
                o=mesh_obj(f'arm{g}',m.mesh_vert[a:a+n],m.mesh_face[fa:fa+fn],s.M[PM[m.geom_matid[g]]]); s.track.append((o,g,'g'))
        s.crate=D.objects.new('crate',None); s.crate.rotation_mode='QUATERNION'; C.scene.collection.objects.link(s.crate); s.track.append((s.crate,m.body('crate').id,'b')); s.box()
        s.real(kind)
    def box(s):
        H=MS.H; T=MS.T; hx,hy,hz=H[0]+T,H[1]+T,H[2]+T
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
        s.edge=mat('edge',(.02,.02,.02),.4,emit=(1,.13,.03),es=1.5); V=[];F=[]
        cu=D.curves.new('edges','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0011; e=.0012
        for i in range(3):
            for a in(-1,1):
                for c in(-1,1):
                    h=[hx-.0018,hy-.0018,hz-.0018]; j,k=[x for x in range(3) if x!=i]; p=[0,0,0]; p[j]=a*h[j]; p[k]=c*h[k]; sp=cu.splines.new('POLY'); sp.points.add(1)
                    for q,g in((0,-1),(1,1)): v=list(p); v[i]=g*(h[i]-e); sp.points[q].co=(*v,1)
        eo=D.objects.new('edges',cu); cu.materials.append(s.edge); C.scene.collection.objects.link(eo); eo.parent=s.crate; s.edges=eo
        # grip block between the fingers (cosmetic: in the simulation the box is fixed to the hand)
        b=bmesh.new(); bmesh.ops.create_cube(b,size=2); [setattr(v,'co',Vector((v.co.x*.011,v.co.y*.0195,v.co.z*.016))) for v in b.verts]; bmesh.ops.bevel(b,geom=b.edges[:],offset=.002,segments=3,affect='EDGES'); me2=D.meshes.new('grip'); b.to_mesh(me2); b.free(); go=D.objects.new('grip',me2); go.location=(0,0,-hz-.015); me2.materials.append(s.M['steel']); C.scene.collection.objects.link(go); go.parent=s.crate
    def real(s,kind):
        x=parse(strip(open(f'data/{kind}/real.xml').read()))[0][0]; bid=s.m.jnt_bodyid[[j for j in range(s.m.njnt) if s.m.jnt_type[j]==0][0]]
        parts=model_parts(x,kind); s.objs=[]
        kids=[i for i in range(s.m.nbody) if s.m.body_parentid[i]==bid]
        for nm,gs,mt,w in parts: o=merged(nm,gs,s.M[mt]); s.track.append((o,bid if w is None else kids[w],'b')); s.objs.append(o)
    def pose(s,t,fr=None):
        """t: seconds in the recording (row = t*100, interpolated)"""
        z=s.z; i=min(max(t*100,0),len(z)-1.001); a=int(i); f=i-a; m=s.m; q0,q1=z[a,1:1+m.nq],z[a+1,1:1+m.nq]; q=(1-f)*q0+f*q1
        qa=m.jnt_qposadr[[j for j in range(m.njnt) if m.jnt_type[j]==0][0]]; u,v=q0[qa+3:qa+7],q1[qa+3:qa+7]; v=v if u@v>0 else -v; w=(1-f)*u+f*v; q[qa+3:qa+7]=w/np.linalg.norm(w)
        s.d.qpos[:]=q; mujoco.mj_forward(m,s.d); r=np.zeros(4)
        for o,i,k in s.track:
            if k=='g': p=s.d.geom_xpos[i]; mujoco.mju_mat2Quat(r,s.d.geom_xmat[i])
            else: p=s.d.xpos[i]; r[:]=s.d.xquat[i]
            o.location=p; q=Quaternion(r)
            if o.get('lq') is not None and q.dot(Quaternion(o['lq']))<0: q.negate()
            o['lq']=list(q); o.rotation_quaternion=q
            if fr is not None: o.keyframe_insert('location',frame=fr); o.keyframe_insert('rotation_quaternion',frame=fr)
    def cpos(s): return s.d.body('crate').xpos.copy()
def model_parts(b,kind,claude=False):
    """(name, fused geoms, material, wheel index or None) in the frame of the object body"""
    G=[(g['type'],g['size'],g['pos'],g['quat']) for g in b['geoms']]; P=[]
    if claude: P=[('c_body',G,'claude',None)]
    elif kind=='mug': P=[('mug',G,'red',None)]
    elif kind=='car': P=[('car',G[:1],'carblue',None),('cab',G[1:],'glass',None)]
    elif kind=='goblet': P=[('goblet',G,'gold',None)]
    elif kind=='hammer': P=[('handle',G[:1],'wood',None),('head',G[1:],'steel',None)]
    elif kind=='dumbbell': P=[('bar',G[:1],'chrome',None)]+[(f'plate{i}',[g],'rubber',None) for i,g in enumerate(G[1:])]
    elif kind=='pan': P=[('pan',G,'enamel',None)]
    for i,k in enumerate(b['kids']): P.append((f'w{i}',[(g['type'],g['size'],g['pos'],g['quat']) for g in k['geoms']],'claude' if claude else 'tyre',i))
    return P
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
