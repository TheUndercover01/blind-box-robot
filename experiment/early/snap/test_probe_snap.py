from probe_snap import *;import snap,numpy as np
for ax,(j,a,mx) in SPEC.items():
    for d in(5,-mx,mx):
        J,w,b=snap_probe(ax,d);t=np.arange(0,2,.001);x=np.array([w(i) for i in t]);y=np.array([snap.snap(np.radians(d),a)[0](i) for i in t])
        assert J==j and abs(x-y).max()<1e-12 and abs(x[-1]-np.radians(d))<1e-12 and abs(b(0)-x[-1])<1e-12
        v=np.diff(x)/.001;assert abs(v).max()<=2.401 and abs(np.diff(v)).max()/.001<=a*1.01
for bad in(("yaw",10),("twist","nan"),("twist",61),("pitch",3),("roll","x"),("pitch",None),("twist","inf")):
    try:check_snap(*bad);print("ACCEPTED",bad)
    except ValueError:pass
print("ok")
