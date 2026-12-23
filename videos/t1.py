import sys,time; sys.path.insert(0,'.'); from bl import *
s=reset(1080,1350,24); W=World('mug'); studio(); cam=camera(55)
for i,(t,sc,loc,to) in enumerate([(20.4,1.1,(1.25,-.75,.62),(.55,0,.52)),(8,0,(1.5,-.95,.75),(.42,0,.5))]):
    W.scan.outputs[0].default_value=sc; W.pose(t); aim(cam,loc,to); s.render.filepath=f't1_{i}.png'; a=time.time(); bpy.ops.render.render(write_still=True); print('TIME',time.time()-a)
