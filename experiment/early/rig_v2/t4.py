import numpy as np; from scene import parse; from shape import *; import truthd
B=lambda g:parse(f'<content><body><freejoint/>{g}</body></content>')[0]
c=B('<geom type="cylinder" size=".015 .03" mass="1"/>'); s=.015*np.pi**.5/2
b=B(f'<geom type="box" size="{s} {s} .03" mass="1"/>')
print(cloud(prims(c[0]))[1],cloud(prims(b[0]))[1],np.pi*.015**2*.06)
print(iou(c,b),iou(c,c),"expected about .83")
x=truthd.content("can",np.random.default_rng(0)); print(x)
