"""Snap probe for the blind-rebuild server: fast wrist move, hard stop, hold to 2 s, slow return over 1.4 s.
Command: snap AXIS DEGREES.  AXIS pitch (joint 6) or roll (joint 5): 5 to 25 degrees. twist (joint 7): 5 to 60. Either sign.
Commanded speed and acceleration stay under the Panda (FER) limits: 2.61 rad/s on joints 5-7; 15, 20, 20 rad/s2.
Use with the R02 Box: j,w,back=snap_probe("twist",60); tr=box.move(j,w,2.,True); box.move(j,back,1.4,False)"""
import math
V=2.4                                        # rad/s, commanded
SPEC={"pitch":(5,18.,25),"roll":(4,13.5,25),"twist":(6,18.,60)}   # joint index, rad/s2, max degrees
def check_snap(axis,deg):
    """Raises ValueError with a message that is safe to show the agent."""
    if axis not in SPEC: raise ValueError("axis: pitch, roll or twist")
    try: deg=float(deg)
    except (TypeError,ValueError): raise ValueError("degrees must be a number")
    if not 5<=abs(deg)<=SPEC[axis][2]: raise ValueError(f"degrees must be 5 to {SPEC[axis][2]}, either sign")   # also rejects nan
    return axis,deg
def snap_probe(axis,deg):
    axis,deg=check_snap(axis,deg); j,a,_=SPEC[axis]; A=math.radians(deg); s=math.copysign(1,A); B=abs(A)
    v=min(V,math.sqrt(B*a)); ta=v/a; tc=B/v-ta; D=2*ta+tc
    def w(t):
        if t<ta: return s*a*t*t/2
        if t<ta+tc: return s*(v*ta/2+v*(t-ta))
        if t<D: return s*(B-a*(D-t)**2/2)
        return A
    return j,w,lambda t:A*max(1-t/.6,0)
