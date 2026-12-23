"""timeline for video 2: which second of the mug recording each video frame shows"""
import numpy as np
A=14.2; N=dict(a=275,c=90,t=375,b=375,z=75); TOT=815
def sm(x,w=3.):
    K=np.exp(-.5*(np.arange(-12,13)/w)**2); K/=K.sum(); return np.convolve(np.pad(x,12,mode='edge'),K,'valid')
import beats; _t={n:(a,e,f) for n,c,a,e,f in beats.times('mug')}
a7,e7,f7=_t[7]
i=np.arange(275.); Ta=np.where(i<92,np.interp(i,[0,88],[.5,3.95]),np.where(i<192,np.interp(i,[96,140,150,188],[a7,a7+1.75,e7,f7-.02]),np.interp(i,[194,274],[A,A+2.7])))
for _u,_v in((0,92),(92,192),(192,275)): Ta[_u:_v]=sm(Ta[_u:_v],2.)
j=np.arange(375.); Ts=sm(np.interp(j,[0,18,128,150,188,214,314,375],[A,A,A+2.9,A+2.9,A,A,A+2.9,A+2.9]),2.5)
