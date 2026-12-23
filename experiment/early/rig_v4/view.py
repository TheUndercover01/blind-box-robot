"""Pictures from the arm's own readings and the agent's own guess. Never sees the hidden content."""
import io,numpy as np,matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scene import bins,NOISE
def curves(ax,obs,pred=None):
    n=len(obs); m=bins(obs)[0]; t=(np.arange(20)+.5)*n/2000; js=[j for j in np.argsort(-np.abs(m).max(0))[:4]]; js.sort()
    for k,j in enumerate(js):
        ax.plot(t,m[:,j],"o",ms=3.5,color=f"C{k}",label=f"joint {j+1}")
        if pred is not None: ax.plot(t,bins(pred)[0][:,j],"-",lw=1.3,color=f"C{k}")
    ax.set_ylabel("Nm, over seconds",fontsize=8); ax.tick_params(labelsize=7); ax.legend(fontsize=7,ncol=4,loc='upper center',bbox_to_anchor=(.5,-.13),frameon=False); ax.grid(alpha=.3)
def mesh(t,s):
    u,v=np.meshgrid(np.linspace(0,2*np.pi,17),np.linspace(0,np.pi,9))
    if t in("sphere","ellipsoid"): r=np.array(list(s)*3)[:3] if t=="sphere" else np.array(s); return [(r[0]*np.cos(u)*np.sin(v),r[1]*np.sin(u)*np.sin(v),r[2]*np.cos(v))]
    if t=="capsule": z=np.cos(v); return [(s[0]*np.cos(u)*np.sin(v),s[0]*np.sin(u)*np.sin(v),s[0]*z+np.where(z>=0,1,-1)*s[1])]
    if t=="cylinder":
        a=np.linspace(0,2*np.pi,17); A,R=np.meshgrid(a,[0,s[0]]); Z=np.ones_like(A)*s[1]; return [(s[0]*np.cos(np.array([a,a])),s[0]*np.sin(np.array([a,a])),np.array([-s[1]+0*a,s[1]+0*a])),(R*np.cos(A),R*np.sin(A),Z),(R*np.cos(A),R*np.sin(A),-Z)]
    F=[]; g=np.array([-1.,1.]); A,B=np.meshgrid(g,g)
    for i in range(3):
        for e in(-1,1): q=[None]*3; q[i]=np.full_like(A,e)*s[i]; j,k=[x for x in range(3) if x!=i]; q[j]=A*s[j]; q[k]=B*s[k]; F.append(tuple(q))
    return F
def box3d(ax,geoms,up,title):
    for a in([-66,66],):
        for x in a:
            for y in a: ax.plot([x,x],[y,y],[0,82],color="#999",lw=.7)
        for z in(0,82): ax.plot([-66,66,66,-66,-66],[-66,-66,66,66,-66],[z]*5,color="#999" if z else "#333",lw=.7 if z else 1.4)
    for k,(t,s,p,R) in enumerate(geoms):
        p,R=np.array(p),np.array(R).reshape(3,3)
        for f in mesh(t,s): S=R@np.array([q.ravel() for q in f])+p[:,None]; X=[(S[i]*1000).reshape(f[0].shape) for i in range(3)]; ax.plot_surface(*X,color=f"C{k%10}",alpha=.85,linewidth=0)
    d=-np.array(up)*35; ax.quiver(0,0,41,*d,color="red",lw=1.5); ax.set_box_aspect((132,132,82)); ax.set_xlim(-66,66); ax.set_ylim(-66,66); ax.set_zlim(0,82)
    ax.set_xlabel("x",fontsize=8,labelpad=-8); ax.set_ylabel("y",fontsize=8,labelpad=-8); ax.set_zlabel("z",fontsize=8,labelpad=-8); ax.tick_params(labelsize=6,pad=-3); ax.set_title(title,fontsize=8); ax.view_init(24,-60)
def png(fig): b=io.BytesIO(); fig.savefig(b,format="png",dpi=80); plt.close(fig); return b.getvalue()
def plot_probes(items):
    k=len(items); fig,ax=plt.subplots(1,k,figsize=(4.4*k,3.1),squeeze=False,layout="constrained")
    for a,(n,c,o) in zip(ax[0],items): curves(a,o); a.set_title(f"probe {n}: {c}",fontsize=9)
    return png(fig)
def look(n,c,o,pred,poses):
    fig=plt.figure(figsize=(11,6.2),layout="constrained"); g=fig.add_gridspec(2,3); a=fig.add_subplot(g[0,:2]); curves(a,o,pred); a.set_title(f"probe {n}: {c}. dots measured, lines your guess",fontsize=9)
    a=fig.add_subplot(g[0,2]); m=(bins(o)[0]-bins(pred)[0])/(NOISE/np.sqrt(len(o)/20)); a.plot((np.arange(20)+.5)*len(o)/2000,np.sqrt((m**2).mean(1)),color="k"); a.axhline(1,color="g",ls="--",lw=1); a.set_ylim(0); a.set_title("misfit over time (1 = noise)",fontsize=9); a.tick_params(labelsize=7)
    for k,(t,up,G) in enumerate(poses): box3d(fig.add_subplot(g[1,k],projection="3d"),G,up,"your guess "+t)
    return png(fig)
