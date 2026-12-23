import sys; W0=sys.argv[1].split(','); sys.argv=['x']; from movie import *
from turn import stage,assemble
from bpy_extras.object_utils import world_to_camera_view as wv
os.makedirs('v2',exist_ok=True)
# name: (portrait?, second in the car recording, camera angle, distance, height, box clear?, trail from second, idea parts)
L=dict(a=(1,34.92,-52,.62,.24,0,None),b=(1,35.36,-24,.60,.20,0,34.95),c=(1,19.02,-66,.66,.22,0,18.6),d=(1,37.9,-45,.50,.20,0,None),
 t1=(0,16.5,-45,.74,.27,0,None),t2=(0,35.36,-60,.74,.27,0,None),t3=(0,40.8,-60,.74,.27,0,None),t4=(0,41.2,-60,.70,.27,1,None),
 i1=(0,16.5,-45,.49,.178,[0],None),i2=(0,35.36,-60,.49,.178,[0,2,3,4,5],None),i3=(0,40.8,-60,.49,.178,[0,1,2,3,4,5],None),z=(1,))
for n in W0:
    S=reset(700,875 if L[n][0] else 437,8); S.cycles.adaptive_threshold=.1; S.cycles.max_bounces=4; J=None
    if n=='z':
        M=materials(); stage(); a=load_real('car',M); from turn import assemble; b=assemble(parse(strip(U('car')))[0][0],'car',M); a.location=(-.062,0,0); b.location=(.062,0,0); a.rotation_euler=b.rotation_euler=(0,0,math.radians(-38)); a.rotation_mode=b.rotation_mode='XYZ'; a.rotation_euler=b.rotation_euler=(0,0,math.radians(-38)); cam=camera(60); aim(cam,(0,-.52,.23),(0,0,.03))
    else:
        p,t,az,dist,h,clear,tr=L[n]; idea=n[0]=='i'
        if not idea: W=World('car'); studio(my=1); W.pose(t); W.scan.outputs[0].default_value=1.1 if clear else -.1
        else:
            I=Idea('car',U('car'),1); G=Grid(.0012); P=I.prims(t); d=I.d; W=World('car',1,idea=(U('car'),I.z)); studio(my=1,floor=False); [setattr(o,'hide_render',True) for o in W.objs]; W.pose(t)
            v,f,_=G.mesh(G.field([P[k] for k in clear])); me=D.meshes.new('i'); me.from_pydata(v.tolist(),[],f.tolist()); me.materials.append(W.M['claude']); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); o=D.objects.new('i',me); C.scene.collection.objects.link(o); o.parent=W.crate; o.modifiers.new('s','SMOOTH').iterations=3
        c=W.cpos(); cam=camera(60); aim(cam,c+off(az,dist*(1.25 if p else 1),h),c+np.array([0,0,-.035 if idea else (.02 if p else 0)]))
        if tr:
            m,z=W.m,W.z; dd=mujoco.MjData(m); b=[m.jnt_bodyid[j] for j in range(m.njnt) if m.jnt_type[j]==0][0]; bpy.context.view_layer.update(); R=np.array(W.crate.matrix_world); J=[]
            for q in np.linspace(tr,t,24):
                dd.qpos[:]=z[int(q*100),1:1+m.nq]; mujoco.mj_forward(m,dd); cr=dd.body('crate'); l=cr.xmat.reshape(3,3).T@(dd.xpos[b]-cr.xpos)+[0,0,-.012]; u=wv(C.scene,cam,Vector(R[:3,:3]@l+R[:3,3])); J.append([u[0]*1080,(1-u[1])*1350])
            json.dump(J,open(f'v2/{n}.json','w'))
    S.render.filepath=f'v2/{n}.png'; bpy.ops.render.render(write_still=True); print('ok',n)
