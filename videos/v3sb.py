import sys; W0=sys.argv[1].split(','); sys.argv=['x']; from movie import *
from bpy_extras.object_utils import world_to_camera_view as wv
import re
T=open('data/mug/reasoning.txt').read(); CX=[json.loads(l[l.index('{'):])['candidate'] for l in T.splitlines() if 'CALL compare' in l]
A=14.2
# portrait?, second, az, dist, height, scan, idea, look-offset
L=dict(q=(1,.3,-48,.62,.22,0,None,(0,0,.02)),m=(1,A+.6,-38,1.15,.3,0,None,(-.09,0,.07)),f=(1,A+2.,-38,1.75,.42,0,None,(-.24,0,.06)),
 c=(1,.3,-48,.50,.2,0,0,(0,0,-.01)),t1=(0,A+.55,62,.66,.16,0,None,(0,-.02,.02)),t2=(0,A+2.8,62,.66,.16,0,None,(0,-.03,.01)),t4=(0,A+2.8,62,.56,.14,1,None,(0,-.03,.0)),
 i1=(0,A+.55,62,.40,.1,0,0,(0,0,-.0)),i2=(0,A+2.8,62,.40,.1,0,0,(0,0,0)),i3=(0,A+2.8,62,.40,.1,0,1,(0,0,0)))
for n in W0:
    p,t,az,dist,h,clear,idea,lk=L[n]; S=reset(700,875 if p else 437,8); S.cycles.adaptive_threshold=.1; S.cycles.max_bounces=4; J={}
    if idea is None: W=World('mug'); studio(my=1 if p else -1); W.pose(t); W.scan.outputs[0].default_value=1.1 if clear else -.1
    else:
        I=Idea('mug',CX[idea],1); G=Grid(.0012); W=World('mug',1,idea=(CX[idea],I.z)); studio(my=1 if p else -1,floor=False); [setattr(o,'hide_render',True) for o in W.objs]; W.pose(t)
        v,f,_=G.mesh(G.field(I.prims(t))); me=D.meshes.new('i'); me.from_pydata(v.tolist(),[],f.tolist()); me.materials.append(W.M['claude']); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); o=D.objects.new('i',me); C.scene.collection.objects.link(o); o.parent=W.crate; o.modifiers.new('s','SMOOTH').iterations=3
    c=W.cpos(); cam=camera(60); aim(cam,c+off(az,dist*(1.25 if p else 1),h),c+np.array(lk)); bpy.context.view_layer.update(); H=1350 if p else 675
    pr=lambda x:(lambda u:[u[0]*1080,(1-u[1])*H])(wv(C.scene,cam,Vector(x)))
    if n=='f': J['j']=[pr(W.d.xanchor[j]) for j in range(7)]; print([W.m.joint(j).name for j in range(9)])
    if n=='i2':
        b=[W.m.jnt_bodyid[j] for j in range(W.m.njnt) if W.m.jnt_type[j]==0][0]; J['p']=[]
        for q in np.linspace(A+1.3,A+2.6,14): W.pose(q); J['p'].append(pr(W.d.xipos[b].copy()))
        W.pose(t)
    json.dump(J,open(f'v3/{n}.json','w')); S.render.filepath=f'v3/{n}.png'; bpy.ops.render.render(write_still=True); print('ok',n)
