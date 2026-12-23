import sys,time; sys.path.insert(0,'.'); from bl import *
s=reset(864,1080,12); s.cycles.adaptive_threshold=.1; s.cycles.max_bounces=4; s.cycles.denoising_quality='FAST'; W=World('mug'); studio(); cam=camera(55)
W.scan.outputs[0].default_value=1.1
for i in range(5):
    W.pose(20.4+i/30); aim(cam,(1.25,-.75,.62),(.55,0,.52)); s.render.filepath=f't2_{i}.png'; a=time.time(); bpy.ops.render.render(write_still=True); print('TIME',time.time()-a)
