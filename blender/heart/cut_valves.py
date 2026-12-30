"""Valve leaflets and cords for the cut heart. python cut_valves.py <workdir>"""
import sys,os
W=sys.argv[1];sys.argv=['x','.013']
import numpy as np, sculpt as s
from scipy.spatial import cKDTree
YC=4.65;lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def frame(a):
    a=np.array(a,float);a/=np.linalg.norm(a);u=np.cross(a,[0,1,0]);u/=np.linalg.norm(u);return a,u,np.cross(a,u)
def skirt(c,axis,R,cusps,length,phase):
    a,u,w=frame(axis);t=np.linspace(0,2*np.pi,900,endpoint=False);z=np.linspace(0,1,110);t,z=np.meshgrid(t,z,indexing='ij')
    lobe=np.abs(np.cos((t-phase)*cusps/2))**.6;L=length*(.38+.62*lobe)
    rad=R*(1.06-.50*z**1.25*(.55+.45*lobe))+.035*np.sin(t*9+3*z)*z;h=L*z
    P=np.array(c)+h[...,None]*a+rad[...,None]*(np.cos(t)[...,None]*u+np.sin(t)[...,None]*w);return P,t
def semilunar(c,axis,R,phase):
    a,u,w=frame(axis);out=[]
    for k in range(3):
        q,z=np.meshgrid(np.linspace(-1,1,160),np.linspace(0,1,100),indexing='ij');m=phase+k*2*np.pi/3;th=m+q*np.pi/3;e=m+np.sign(q)*np.pi/3
        W0=(np.cos(th)[...,None]*u+np.sin(th)[...,None]*w)*R*1.03+(R*.95*q**2)[...,None]*a
        E0=(np.cos(e)[...,None]*u+np.sin(e)[...,None]*w)*(np.abs(q)*R)[...,None]+(R*.85+0*q)[...,None]*a
        out.append((W0*(1-z[...,None])+E0*z[...,None]-(.22*R*np.sin(np.pi*z)*(1-q**2))[...,None]*a).reshape(-1,3)+np.array(c))
    return np.vstack(out)
jobs={}
for n,c,ax,R,k,L,ph,tips in [
  ('Tricuspid',(3.80,4.80,5.66),(.12,0,1),.535,3,.80,.4,[(3.55,5.05,6.78),(4.28,5.02,6.98)]),
  ('Mitral',(6.28,4.85,5.50),(-.05,0,1),.60,2,.92,0.,[(5.9,5.12,6.88),(6.56,5.12,6.78)])]:
    P,t=skirt(c,ax,R,k,L,ph);edge=P[:,-1];cords=[];rng=np.random.default_rng(4)
    ok=np.where(edge[:,1]>YC+.03)[0];pick=ok[np.linspace(4,len(ok)-5,16).astype(int)]
    for i in pick:
        b=np.array(tips[np.argmin([np.linalg.norm(edge[i]-q) for q in tips])])+rng.normal(0,.03,3);z=np.linspace(0,1,120)[:,None]
        for off in (-9,9):
            a0=P[(i+off)%len(P),-6];mid=(edge[i]*.75+b*.25);cu=np.where(z<.3,a0+(mid-a0)*z/.3,mid+(b-mid)*(z-.3)/.7);cords.append(cu)
    jobs[n]=(P.reshape(-1,3),np.vstack(cords))
jobs['Aortic']=(semilunar((5.12,4.62,4.86),(-.42,-.12,-1),.43,np.pi/2+.2),None)
jobs['PulmonaryValve']=(semilunar((5.40,3.82,4.12),(0,.05,-1),.52,.5),None)
V=[];F=[];C=[];RR=[];L=[];o=0
for j,(n,(P,ch)) in enumerate(jobs.items()):
    al=P if ch is None else np.vstack([P,ch]);g=s.Grid(al.min(0)-.1,al.max(0)+.1);t=cKDTree(P);d=t.query(g.p,workers=8)[0]-.026;d=d.astype('f')
    if ch is not None:d=s.smin(d,(cKDTree(ch).query(g.p,workers=8)[0]-.0155).astype('f'),.02)
    if n!='PulmonaryValve':d=np.maximum(d,YC-.0-g.p[:,1])
    # keep the thin sheet: no blur here
    v,f,_,_=s.marching_cubes(d.reshape(g.n),0,allow_degenerate=False);v=s.relax(v,f,3)*s.H+g.lo
    w=v.copy();w[:,2]*=-1;a,b,c=(w[f[:,i]] for i in range(3))
    if np.einsum('ij,ij->i',a,np.cross(b,c)).sum()<0:f=f[:,::-1]
    dl=t.query(v,workers=8)[0];col=s.mix(lin(s.rgb('F3DFC6')),lin(s.rgb('E9B9A2')),s.ss(-.5,.6,s.fbm(v,3,301)));col=np.where((dl>.05)[:,None],lin(s.rgb('F7EBD6')),col)
    V.append(np.stack([v[:,0]-5,v[:,1]-5,5-v[:,2]],1)*.4133);F.append(f+o);C.append(col);RR.append(np.full(len(v),.36));L.append(np.full(len(v),j));o+=len(v);print(n,len(f))
np.savez(os.path.join(W,'valves.npz'),v=np.vstack(V).astype('f'),f=np.vstack(F).astype('i'),c=np.vstack(C).astype('f'),r=np.concatenate(RR).astype('f'),l=np.concatenate(L).astype('i'),names=list(jobs))
