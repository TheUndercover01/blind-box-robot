import sys,time; sys.path.insert(0,'.'); from turn import *
s=reset(864,1080,12); s.cycles.adaptive_threshold=.1; s.cycles.max_bounces=4; s.cycles.denoising_quality='FAST'
if sys.argv[1]=='a':
    W=World(sys.argv[2]); studio(); cam=camera(55); W.scan.outputs[0].default_value=1.1; W.pose(float(sys.argv[3])); aim(cam,(1.25,-.75,.62),(.55,0,.52))
else:
    M=materials(); k=sys.argv[2]; stage(); a=load_real(k,M); b=assemble(parse(json.load(open(f'data/{k}/submits.json'))[0]['xml'])[0][0],k,M)
    for o,x in((a,-.052),(b,.052)): o.rotation_mode='XYZ'; o.rotation_euler=(0,0,math.radians(-40)); o.location=(x,0,0)
    cam=camera(60); aim(cam,(0,-.42,.2),(0,0,.03))
s.render.filepath=f't3_{sys.argv[1]}{sys.argv[2]}.png'; a=time.time(); bpy.ops.render.render(write_still=True); print('TIME',time.time()-a)
