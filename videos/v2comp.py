from comp import *
from comp import _x,_y
def warm(im):
    B=Image.new('RGB',(1080,675)); B.paste(im.resize((828,518),Image.LANCZOS),(180,26)); b=np.asarray(B,np.float32); w=np.clip(1-np.hypot((_x[:675]-590)/950.,(_y[:675]-290)/560.),0,1)[...,None]*np.array([74,30,14.])+np.array([20,9,6.]); return Image.fromarray(np.clip(255-(255-b)*(1-w/255),0,255).astype('uint8'))
o=lambda n:Image.open(f'v2/{n}.png').convert('RGB'); S=Image.new('RGB',(5*360,2*450))
for k,n in enumerate(['a','b','c','d','s1','s2','s3','s4','z']):
    if n[0]=='s': b=Image.new('RGB',(1080,1350)); b.paste(o('t'+n[1]).resize((1080,675),Image.LANCZOS),(0,0)); b=haze(b); b.paste(warm(o('i'+str(min(int(n[1]),3)))),(0,675))
    else: b=haze(o(n).resize((1080,1350),Image.LANCZOS))
    q=Image.open(f'v2/o_{n}.png'); b.paste(q,(0,0),q); b=b.resize((640,800),Image.LANCZOS); b.save(f'site/img/y_{n}.jpg',quality=88); S.paste(b.resize((360,450)),(k%5*360,k//5*450))
S.save('sA.png')
