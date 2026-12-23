import sys; sys.argv=['b','x']+sys.argv[1:]
import json,pickle,os; src=open('shots.py').read().split('\nif __name__')[0].split('\nnm=')[0]
exec(compile(src.split("S=dict(\n")[0],'shots','exec'))
from simg import PX,Sim,parse,strip
G=lambda k,i: json.load(open(f'data/{k}/guesses.json'))[i]['xml']; U=lambda k,i=0: json.load(open(f'data/{k}/submits.json'))[i]['xml']
I=pickle.load(open('ideas.pkl','rb')); g0=json.load(open('data/mug/guesses.json'))[0]['xml']
CYL='<content><body pos="0 0.004 0.032"><freejoint/><geom type="cylinder" size="0.031 0.0315" pos="0 0 0" mass="0.555"/></body></content>'
import re
def bare(x): return re.sub(r'<body pos="[^"]*"><joint.*?</body>','',x,flags=re.S)   # toy car without its wheels
NOCAB=lambda x:(lambda g:x.replace(g[1],''))(re.findall(r'<geom type="box"[^>]*/>',x))
A=(.35,-.80,.42); B=(.35,.80,.30); C_=(.80,-.18,.38)
L=dict(m_cloud=('mug',None,I['cyl'][0],4.5,A),m_cyl=('mug',CYL,I['cyl'][0],4.5,A),m_roll=('mug',CYL,I['cyl'][0],17.2,B),m_real=('mug','REAL',None,17.2,B),m_handle=('mug',g0,I['handle'][0],22.0,C_),m_mug=('mug',U('mug'),I['final'][0],28.2,B),
 c_slab=('car',NOCAB(bare(U('car'))),0,0,A),c_wheel=('car',NOCAB(U('car')),0,0,A),c_car=('car',U('car'),0,0,A),
 h_slab=('hammer',G('hammer',2),0,0,A),h_ham=('hammer',G('hammer',5),0,0,A),h_fin=('hammer',U('hammer'),0,0,A),
 d_cyl=('dumbbell','<content><body pos="-0.004 0.018 0.0206" euler="-90 0 0"><freejoint/><geom type="cylinder" size="0.0203 0.034" mass="0.403"/></body></content>',0,0,A),d_bot=('dumbbell',U('dumbbell',0),0,0,A),d_db=('dumbbell',U('dumbbell',1),0,0,A),
 p_disc=('pan',G('pan',0),0,0,A),p_sci=('pan',U('pan',0),0,0,A),p_slab=('pan',G('pan',12),0,0,A),p_head=('pan',G('pan',4),0,0,A),p_pan=('pan',U('pan',1),0,0,A),
 g_cyl=('goblet',G('goblet',0),0,0,A),g_mug=('goblet',U('goblet',0),0,0,A),g_gri=('goblet',U('goblet',1),0,0,A),g_hour=('goblet',U('goblet',2),0,0,A))
os.makedirs('board',exist_ok=True)
for nm in sys.argv[2].split(','):
    k,x,Z,t,off=L[nm]; reset(600,480,10); real=x=='REAL'; x=BLOB if nm=='m_cloud' else x
    if not real and isinstance(Z,int): s=Sim(PX,parse(strip(x))[0]); s.probe(['tilt','forward',1.0]); Z=np.array(s.states); t=.3
    W=World('mug' if real else k,1,idea=None if real else (x,Z)); studio(my=1 if off[1]<0 else -1,floor=real); cam=camera(50); W.pose(t); 
    if not real:
        for o in W.objs:
            p=[q for q in o.data.materials[0].node_tree.nodes if q.type=='BSDF_PRINCIPLED'][0]; p.inputs['Emission Strength'].default_value=.2
    if nm=='m_cloud':
        o=W.objs[0]; tx=D.textures.new('nz','CLOUDS'); tx.noise_scale=.035; md=o.modifiers.new('d','DISPLACE'); md.texture=tx; md.strength=.022
    c=W.cpos(); aim(cam,c+np.array(off)*(.62 if real else .40),c); W.scan.outputs[0].default_value=1.1
    C.scene.render.filepath=f'board/{nm}.png'; bpy.ops.render.render(write_still=True); print('ok',nm)
