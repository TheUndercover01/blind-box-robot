"""Numbers and layout for the graphs in video 2. No Blender in here: scene3d.py draws the blocks and make.py draws the words, and both read this file.
The numbers cover the same four boxes for every model, one try each."""
import math
NAMES=('Opus 5.6','Opus 5.5','Sonnet 5.6','Sonnet 5.5')
TESTS=(88,39,49,5)      # guesses each model checked against the arm, all four boxes together
NAMED=(3,1,3,0)         # things named right, out of 10
REAL=(2,3,2,3)          # things really inside boxes 1 to 4
SAID=((2,1,1,2),(1,1,2,1),(2,2,2,2),(1,1,1,1))  # how many things each model said, boxes 1 to 4
X=(-.45,-.15,.15,.45); TOP=.40; WIDE=.055; SMALL=.0185; STEP=.041
def smooth(x): x=min(max(x,0.),1.); return x*x*(3-2*x)
def grown(i,f): # bar i on frame f, 0 to 1
    x=min(max((f-8-i*9)/38,0.),1.); return 1-(1-x)**3
def bar(i): return TOP*TESTS[i]/max(TESTS)
def split(i,n,f): return smooth((f-6-i*3-n*1.2)/26)   # 0: part of the bar, 1: its own small block
OUTLINE=58                                            # from here on, blocks are empty outlines
def lit(i,n,f): # 0 to about 1: block n of model i lighting up for a thing named right
    if n>=NAMED[i]: return 0.
    x=min(max((f-76-n*14-i*4)/10,0.),1.); return 1+2.7*(x-1)**3+1.7*(x-1)**2 if x>0 else 0.
def count(i,f): return sum(lit(i,n,f)>.5 for n in range(NAMED[i]))
LOOK=(0.,0.,.205)
def eye(n,f): a=math.radians(-4+8*smooth(f/n)); return (1.30*math.sin(a),-1.30*math.cos(a),.30)
def project(p,n,f):
    """Where a point of the 3D graph lands on the screen, as parts of the width and height (50 mm lens, 36 mm high sensor, 16:9)"""
    e=eye(n,f); v=[b-a for a,b in zip(e,LOOK)]; m=math.sqrt(sum(x*x for x in v)); v=[x/m for x in v]; r=(v[1],-v[0],0.); m=math.hypot(*r[:2]); r=[x/m for x in r]
    u=(r[1]*v[2]-r[2]*v[1],r[2]*v[0]-r[0]*v[2],r[0]*v[1]-r[1]*v[0]); d=[b-a for a,b in zip(e,p)]; dot=lambda a,b:sum(x*y for x,y in zip(a,b)); z=dot(d,v)*.36*2
    return .5+dot(d,r)/z*9/16,.5-dot(d,u)/z
