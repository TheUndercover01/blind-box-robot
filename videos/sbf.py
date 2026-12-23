import os; from comp import *
F=[150,206,211,217,228,245,275,325,410,440,495,540,615,675,758,812,850,885]; os.system('rm -rf ovt/movie')
from concurrent.futures import ThreadPoolExecutor as X
list(X(4).map(lambda f: os.system(f'node ov.js movie {f} {f+1} 1 ovt/movie'),F)); S=Image.new('RGB',(9*220,2*275))
for k,f in enumerate(F):
    b=mvbg(f,True); o=Image.open(f'ovt/movie/{f:04d}.png'); b.paste(o,(0,0),o); S.paste(b.resize((220,275)),(k%9*220,k//9*275))
S.save('sA.png')
