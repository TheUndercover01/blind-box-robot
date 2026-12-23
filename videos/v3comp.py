from comp import *
from comp import _x,_y
def warm(im,cx):
    B=Image.new('RGB',(1080,675)); B.paste(im.resize((670,419),Image.LANCZOS),(0 if cx else 211,45)); b=np.asarray(B,np.float32); w=np.clip(1-np.hypot((_x[:675]-(320 if cx else 540))/950.,(_y[:675]-290)/560.),0,1)[...,None]*np.array([74,30,14.])+np.array([20,9,6.]); return Image.fromarray(np.clip(255-(255-b)*(1-w/255),0,255).astype('uint8'))
o=lambda n:Image.open(f'v3/{n}.png').convert('RGB'); S=Image.new('RGB',(5*360,2*450))
for k,n in enumerate(['q','m','f','c','s1','s2','s3','s4','z']):
    if n[0]=='s': b=Image.new('RGB',(1080,1350)); b.paste(o('t'+{'1':'1','2':'2','3':'2','4':'4'}[n[1]]).resize((1080,675),Image.LANCZOS),(0,0)); b=haze(b); b.paste(warm(o('i'+str(min(int(n[1]),3))),n!='s4'),(0,675))
    elif n=='c':
        b=np.asarray(o(n).resize((1080,1350),Image.LANCZOS),np.float32); w=np.clip(1-np.hypot((_x-540)/950.,(_y-675)/900.),0,1)[...,None]*np.array([84,34,16.])+np.array([20,9,6.]); b=Image.fromarray(np.clip(255-(255-b)*(1-w/255),0,255).astype('uint8'))
    else:
        im=o('q' if n=='z' else n).resize((1080,1350),Image.LANCZOS)
        if n=='f': B=Image.new('RGB',im.size); B.paste(im,(20,-190)); im=B
        b=haze(im)
    q=Image.open(f'v3/o_{n}.png'); b.paste(q,(0,0),q); b=b.resize((640,800),Image.LANCZOS); b.save(f'site/img/x_{n}.jpg',quality=88); S.paste(b.resize((360,450)),(k%5*360,k//5*450))
S.save('sA.png')
