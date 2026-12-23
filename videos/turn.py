"""Product-shot stage: real object and Claude's models on a dark table."""
from bl import *
def load_real(kind,M): return assemble(parse(strip(open(f'data/{kind}/real.xml').read()))[0][0],kind,M,False)
PRE=dict(hammer=('Z',90),dumbbell=('Y',90))   # Claude wrote these in other axes; turned to stand like the real one
def assemble(b,kind,M,claude=True,voxel=.0005):
    """One object standing on z=0, centred on its body origin; returns the empty that carries it"""
    e=D.objects.new('piv',None); C.scene.collection.objects.link(e); objs=[]
    for nm,gs,mt,w in model_parts(b,kind,claude):
        o=merged(nm,gs,M[mt],voxel); o.parent=e
        if w is not None: o.location=b['kids'][w]['pos']; o.rotation_quaternion=b['kids'][w]['quat']
        if claude and kind in PRE: o.matrix_basis=Matrix.Rotation(math.radians(PRE[kind][1]),4,PRE[kind][0])@o.matrix_basis
        objs.append(o)
    bpy.context.view_layer.update(); pts=np.array([list(o.matrix_basis@v.co) for o in objs for v in o.data.vertices]); lo,hi=pts.min(0),pts.max(0); c=(lo+hi)/2
    for o in objs: o.location=o.location-Vector((c[0],c[1],lo[2]))
    e['h']=float(hi[2]-lo[2]); e['r']=float(max(hi[0]-lo[0],hi[1]-lo[1])/2); return e
def pieces(b,M,offs=True):
    """Every geom of a model as its own object, for the build-up shot"""
    e=D.objects.new('piv',None); C.scene.collection.objects.link(e); out=[]
    L=[(g,np.zeros(3),np.array([1.,0,0,0])) for g in b['geoms']]+[(g,np.array(k['pos']),k['quat']) for k in b['kids'] for g in k['geoms']]
    for i,(g,p,q) in enumerate(L):
        o=merged(f'p{i}',[(g['type'],g['size'],[0,0,0],[1,0,0,0])],M['claude'],.0005,4); o.parent=e; o.location=p+MS.rot(q,g['pos']); o.rotation_quaternion=MS.mul(q,g['quat']); o['home']=list(o.location); out.append(o)
    bpy.context.view_layer.update(); pts=np.array([list(o.matrix_basis@v.co) for o in out for v in o.data.vertices]); lo,hi=pts.min(0),pts.max(0); c=np.array([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]])
    for o in out: o['home']=list(np.array(o['home'])-c); o.location=o['home']
    return e,out
def stage():
    w=D.worlds.new('w'); C.scene.world=w; w.use_nodes=True; n=w.node_tree.nodes['Background']; n.inputs[0].default_value=(.0022,.0026,.004,1)
    mesh_obj('floor',[(-60,-60,0),(60,-60,0),(60,60,0),(-60,60,0)],[(0,1,2,3)],mat('floor',(.014,.015,.019),.28,Specular_IOR_Level=.2),False)
    area('key',(.35,-.45,.55),(0,0,.03),.35,5.5,(1,.95,.9)); area('rim',(-.4,.5,.35),(0,0,.03),.2,6,(.45,.65,1),.5); area('warm',(.5,.3,.2),(0,0,.03),.15,2.2,(1,.45,.2),.4); area('front',(-.15,-.9,.55),(0,0,.04),.9,3.2,(1,.97,.94)); area('top',(0,0,.7),(0,0,0),.4,2)
