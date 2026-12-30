"""Sculpts the heart as signed-distance solids -> dense coloured meshes (parts/*.npz).
Layout units: x right, y depth (front small), r row (down). Centre (5,5,5).
usage: python sculpt.py [step]   (0.04 draft, 0.02 final)"""
import sys,os
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(HERE,'..','.libs'))   # scipy / skimage
import numpy as np
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates,gaussian_filter
from skimage.measure import marching_cubes
H=float(sys.argv[1]) if len(sys.argv)>1 else .04
OUT=os.path.join(HERE,'parts');os.makedirs(OUT,exist_ok=True)
F=np.float32
def rgb(h):return np.array([int(h[i:i+2],16)/255 for i in (0,2,4)],F)
def mix(a,b,t):
    t=np.asarray(t,F)[...,None] if np.ndim(t) else t
    return a*(1-t)+b*t
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def smin(a,b,k):
    h=np.maximum(k-np.abs(a-b),0)/k;return np.minimum(a,b)-h*h*k*.25
def smax(a,b,k):return -smin(-a,-b,k)
_lat={}
def noise(p,f,seed=0):
    if seed not in _lat:_lat[seed]=np.random.default_rng(seed).uniform(-1,1,(32,32,32)).astype(F)
    f=np.broadcast_to(np.asarray(f,float),(3,))
    return map_coordinates(_lat[seed],(p*f+seed*3.7).T,order=3,mode='grid-wrap')
def fbm(p,f,seed=0,o=4):return sum(noise(p,np.asarray(f)*2.03**i,seed+i)*.55**i for i in range(o))

class Tube:
    """spline tube; rows of (x,y,row,radius)"""
    def __init__(s,pts,open_end=False,wall=.66,depth=.8):
        P=np.array(pts,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,:3],axis=0),axis=1))]
        u=np.linspace(0,t[-1],int(t[-1]/.012)+2)
        s.c=CubicSpline(t,P[:,:3])(u);s.r=PchipInterpolator(t,P[:,3])(u);s.u=u;s.L=t[-1]
        s.T=np.gradient(s.c,axis=0);s.T/=np.linalg.norm(s.T,axis=1)[:,None]
        s.tree=cKDTree(s.c);s.open=open_end;s.wall=wall;s.depth=depth
    def sdf(s,p,cut=2.):
        d,i=s.tree.query(p,workers=2,distance_upper_bound=cut+s.r.max())
        ok=np.isfinite(d);i=np.where(ok,i,0);o=np.where(ok,d-s.r[i],cut)
        if s.open:
            e=s.c[-1];r=s.r[-1];q=p-e;pl=q@s.T[-1];near=(q**2).sum(1)<(2.2*r)**2
            o=np.where(near,smax(o,pl,.09),o)
            bore=np.where(ok&(s.u[i]>s.L-s.depth),d-r*s.wall,cut)
            o=smax(o,-bore,.07)
        return o.astype(F)

def relax(v,f,it=4):
    """Taubin smoothing: evens out marching-cubes slivers without shrinking"""
    from scipy.sparse import coo_matrix
    e=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);e=np.vstack([e,e[:,::-1]])
    A=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(len(v),len(v))).tocsr();g=np.maximum(np.asarray(A.sum(1)),1)
    for _ in range(it):
        for l in (.55,-.57):v=v+l*(A@v/g-v)
    return v
class Grid:
    def __init__(s,lo,hi):
        s.lo=np.array(lo,float);s.n=np.ceil((np.array(hi)-s.lo)/H).astype(int)+1
        ax=[s.lo[i]+H*np.arange(s.n[i]) for i in range(3)]
        s.p=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3).astype(F)
    def mesh(s,d):
        d=gaussian_filter(d.reshape(s.n),.55)
        v,f,_,_=marching_cubes(d,0,allow_degenerate=False);v=relax(v,f)*H+s.lo
        w=v.copy();w[:,2]=-w[:,2]
        a,b,c=(w[f[:,i]] for i in range(3))
        if np.einsum('ij,ij->i',a,np.cross(b,c)).sum()<0:f=f[:,::-1]
        return v,f
def normals(v,f):
    a,b,c=(v[f[:,i]] for i in range(3));n=np.cross(b-a,c-a);N=np.zeros_like(v)
    for i in range(3):
        for k in range(3):N[:,k]+=np.bincount(f[:,i],n[:,k],len(v))
    N/=np.linalg.norm(N,axis=1)[:,None]+1e-12
    return -N          # row axis is flipped, so handedness is too
def save(name,v,f,col,rough):
    w=np.stack([v[:,0]-5,v[:,1]-5,5-v[:,2]],1)*.4133
    np.savez(os.path.join(OUT,name+'.npz'),v=w.astype(F),f=f.astype(np.int32),c=np.clip(col,0,1).astype(F),r=np.clip(rough,0,1).astype(F))
    print(name,len(v),len(f),w.min(0).round(2),w.max(0).round(2),flush=True)

def wrinkles(v,tubes,seed,density=2.6,depth=.02):
    """incised partial rings across the vessels; returns displacement (negative) and mask"""
    rng=np.random.default_rng(seed);out=np.zeros(len(v))
    own=np.stack([ (lambda q:q[0]-t.r[q[1]])(t.tree.query(v,workers=2)) for t in tubes],1).argmin(1)
    for k,t in enumerate(tubes):
        m=np.where(own==k)[0]
        if not len(m):continue
        _,i=t.tree.query(v[m]);T=t.T[i];q=v[m]-t.c[i]
        ref=np.cross(T,[.31,.2,.93]);ref/=np.linalg.norm(ref,axis=1)[:,None]
        ang=np.arctan2((q*np.cross(T,ref)).sum(1),(q*ref).sum(1));u=t.u[i]+(q*T).sum(1)
        u=u+.05*noise(v[m],1.6,seed)+.02*noise(v[m],5,seed+1)
        o=np.zeros(len(m))
        for _ in range(int(t.L*density*3.2)):
            u0=rng.uniform(.0,t.L);a0=rng.uniform(-np.pi,np.pi);w=rng.uniform(.3,.95);dp=rng.uniform(.25,1)
            da=(ang-a0+np.pi)%(2*np.pi)-np.pi
            o=np.maximum(o,dp*np.exp(-((u-u0-.07*da*da)/.0125)**2)*np.clip(1-(da/w)**2,0,1))
        if t.open:o*=ss(.08,.25,t.L-u)
        rings=noise(np.stack([u*13,np.cos(ang)*1.5,np.sin(ang)*1.5+k*3],1).astype(F),1.,seed+5)
        o=o+.30*np.clip(rings,0,1)*(ss(.1,.3,t.L-u) if t.open else 1)
        out[m]=o
    return -depth*out,out
def openings(v,tubes,col,rough,rim,dark):
    for t in tubes:
        if not t.open:continue
        q=v-t.c[-1];ax=q@t.T[-1];rad=np.sqrt(np.maximum((q**2).sum(1)-ax**2,0))
        d,i=t.tree.query(v,workers=2)
        r=t.r[-1];inside=(d<r*(t.wall+.1))&(t.u[i]>t.L-t.depth-.15)&(ax<.02)
        lip=np.exp(-(np.maximum(-ax,0)/.06)**2)*((rad<r*1.25)&(ax<.15))
        col=mix(col,rim,.75*lip);deep=inside*ss(.02,.3,-ax)
        col=mix(col,dark,deep);rough=rough+.2*deep
    return col,rough
def union(p,tubes,k):
    d=None
    for t in tubes:
        e=t.sdf(p);d=e if d is None else smin(d,e,k)
    # re-open bores that a neighbour may have filled
    return d

RIM=rgb('E08582');DARK=rgb('3A1014')
WINE=rgb('9C4A5C');PURP=rgb('80607F')

# ------------------------------------------------------------------ aorta
def aorta():
    T=[Tube([(4.78,4.4,4.2,.5),(4.66,4.2,3.5,.6),(4.68,4.1,2.95,.65),(4.78,4.1,2.5,.65),(5.05,4.25,2.02,.6),(5.45,4.62,1.7,.54),(5.8,5.1,1.58,.51),(6.1,5.7,1.7,.52),(6.2,6.2,2.1,.55),(6.12,6.4,2.6,.56),(5.9,6.45,3.1,.56),(5.5,6.4,3.6,.57),(4.95,6.3,4.25,.58)]),
       Tube([(4.85,4.25,1.9,.32),(4.62,4.3,1.35,.27),(4.45,4.35,.9,.24),(4.36,4.37,.5,.255)],True),
       Tube([(5.32,4.65,1.6,.27),(5.3,4.72,1.1,.225),(5.28,4.77,.8,.215),(5.27,4.78,.47,.235)],True),
       Tube([(5.76,5.15,1.5,.26),(5.76,5.23,1.0,.215),(5.77,5.27,.7,.205),(5.78,5.29,.41,.225)],True),
       Tube([(6.05,5.6,1.6,.26),(6.12,5.72,1.1,.22),(6.18,5.8,.8,.2),(6.24,5.86,.5,.225)],True)]
    g=Grid((3.8,3.2,.2),(6.95,7.2,4.8));v,f=g.mesh(union(g.p,T,.34));n=normals(v,f)
    d,w=wrinkles(v,T,11,2.6,.012);v2=v+n*(d+.007*fbm(v,2.2,3)+.0025*noise(v,14,4))[:,None]
    x,y,r=v.T
    c=mix(rgb('D4585A'),rgb('DC6666'),ss(-.8,.9,fbm(v,1.0,5,2)))
    c=mix(c,rgb('D94E44'),.75*ss(2.4,1.3,r)*ss(.7,1.2,r))
    c=mix(c,rgb('D0606A'),ss(2.4,3.8,r)*ss(5,6,y))
    c=mix(c,WINE,.6*ss(4.55,4.9,y)*ss(4.8,4.4,x)*ss(1.9,1.2,r))
    c=c*(1-.36*np.clip(w,0,1)[:,None])
    ro=.55+.05*fbm(v,4,7);c,ro=openings(v,T,c,ro,RIM,DARK);save('Aorta',v2,f,c,ro)
# ------------------------------------------------------------------ great veins
def cava():
    T=[Tube([(3.0,4.75,4.4,.72),(3.32,4.4,3.6,.55),(3.58,4.18,2.8,.43),(3.7,4.05,2.2,.385),(3.66,4.0,1.75,.34),(3.54,3.9,1.25,.24),(3.39,3.8,.76,.245)],True),
       Tube([(3.76,4.0,2.15,.3),(3.98,3.8,1.75,.25),(4.2,3.55,1.45,.215),(4.42,3.32,1.18,.21)],True),
       Tube([(3.6,4.15,1.98,.3),(3.2,4.13,1.94,.27),(2.85,4.05,1.95,.27),(2.56,3.93,2.09,.305)],True)]
    g=Grid((2.1,2.9,.4),(4.8,5.6,5.0));v,f=g.mesh(union(g.p,T,.2));n=normals(v,f)
    d,w=wrinkles(v,T,21,3.0,.013);v2=v+n*(d+.007*fbm(v,2.4,13))[:,None]
    x,y,r=v.T
    c=mix(rgb('8C6080'),rgb('7D6A8A'),ss(-.4,.6,fbm(v,1.6,15)))
    c=mix(c,rgb('C2616E'),ss(2.7,3.9,r+.5*(y-4.1)));c=mix(c,rgb('AA566B'),.8*ss(4.1,4.5,y)*ss(3.2,2.4,r))
    c=mix(c,RIM,.7*ss(2.95,2.6,x)*ss(2.6,2.3,r));c=c*(1-.36*np.clip(w,0,1)[:,None])
    ro=.55+.05*fbm(v,4,17);c,ro=openings(v,T,c,ro,RIM,DARK);save('VenaCava',v2,f,c,ro)
def backvein():
    T=[Tube([(3.95,6.15,4.4,.62),(4.2,5.95,3.5,.51),(4.4,5.65,2.8,.46),(4.4,5.35,2.0,.4),(4.17,5.1,1.2,.3),(3.95,4.95,.5,.255)],True)]
    g=Grid((3.1,4.4,.2),(5.1,7.1,5.1));v,f=g.mesh(union(g.p,T,.2));n=normals(v,f)
    d,w=wrinkles(v,T,31,1.6,.014);v2=v+n*(d+.006*fbm(v,2.4,23))[:,None];r=v[:,2]
    c=mix(rgb('A05A70'),rgb('CB5E6C'),ss(1.2,3.8,r+.3*fbm(v,1.5,24)));c=mix(c,PURP,.75*ss(5.0,4.6,v[:,1])*ss(2.4,1.2,r))
    c=c*(1-.36*np.clip(w,0,1)[:,None]);ro=.55+.05*fbm(v,4,27);c,ro=openings(v,T,c,ro,RIM,DARK);save('PosteriorVein',v2,f,c,ro)
def pulveins():
    T=[Tube([(5.0,4.95,2.75,.4),(5.7,5.05,2.92,.4),(6.4,5.2,3.05,.33),(7.1,5.42,3.18,.265),(7.8,5.52,3.25,.26)],True),
       Tube([(5.9,5.5,3.75,.4),(6.5,5.85,3.62,.27),(7.1,6.12,3.6,.215),(7.82,6.3,3.68,.215)],True),
       Tube([(6.35,6.0,5.0,.5),(6.72,6.2,4.6,.42),(7.02,6.45,4.3,.3),(7.3,6.72,4.1,.245),(7.55,6.98,4.0,.25)],True),
       Tube([(5.0,5.3,4.4,.8),(5.7,5.4,4.1,.85),(6.2,5.7,4.4,.7)])]
    g=Grid((3.9,4.1,2.0),(8.2,7.5,5.7));v,f=g.mesh(union(g.p,T,.16));n=normals(v,f)
    d,w=wrinkles(v,T,41,2.2,.013);v2=v+n*(d+.006*fbm(v,2.4,33))[:,None];x,y,r=v.T
    c=mix(rgb('8A5873'),rgb('BE5766'),ss(3.1,4.3,r+.25*(y-5.4)+.2*fbm(v,1.5,34)))
    c=c*(1-.36*np.clip(w,0,1)[:,None]);ro=.55+.05*fbm(v,4,37);c,ro=openings(v,T,c,ro,RIM,DARK);save('PulmonaryVeins',v2,f,c,ro)
# ------------------------------------------------------------------ lobed atria
def lobes(v,n,seed,size,stretch,amp,axisfade=None):
    """cellular fat lobules: rounded pads separated by narrow creases"""
    rng=np.random.default_rng(seed);sc=np.array(stretch)
    q=v/sc+.16*np.stack([noise(v,1.7,seed+i) for i in range(3)],1)
    S=q[rng.permutation(len(q))[:min(len(q),40000)]];pts=[]
    tree=None
    for p in S:                                   # poisson-disc seeds on the surface
        if len(pts)<1 or np.min(((np.array(pts)-p)**2).sum(1))>(size*(.72+.5*((p[0]*7.3+p[1]*3.1)%1)))**2:pts.append(p)
        if len(pts)>420:break
    d,_=cKDTree(np.array(pts)).query(q,k=2,workers=2);e=(d[:,1]-d[:,0])/size
    pad=1-np.exp(-e*3.2);crease=np.exp(-(e/.13)**2)*(.55+.45*ss(-.5,.4,noise(v,1.3,seed+9)))
    return amp*(.55+.45*ss(-.5,.4,noise(v,1.3,seed+9)))*(pad-.75)-amp*.12*crease,crease
def ratrium():
    T=[Tube([(4.12,3.32,3.95,.36),(3.85,3.36,3.98,.55),(3.45,3.55,4.2,.76),(3.1,4.05,4.65,.88),(3.13,4.9,5.12,.98),(3.3,5.6,5.33,1.08),(3.75,6.18,5.36,1.17),(4.5,6.3,5.22,1.08),(5.2,6.28,4.98,.88),(5.8,6.12,4.8,.58)])]
    g=Grid((1.8,2.6,3.0),(6.8,7.8,6.9));p=g.p;d=T[0].sdf(p)
    v,f=g.mesh(d);n=normals(v,f)
    amp=.050;dl,cr=lobes(v,n,51,.62,(.75,.75,1.5),amp);cr*=ss(-.6,.35,noise(v,1.1,59))
    dl+=.035*fbm(v,1.5,52);v2=v+n*(dl+.004*noise(v,12,53)-.012*np.exp(-np.abs(fbm(v,3.2,54))*14))[:,None]
    x,y,r=v.T
    c=mix(rgb('DE7A80'),rgb('E6898A'),ss(-.5,.6,fbm(v,1.4,55)))
    tan=np.maximum(ss(3.15,4.25,x+.2*noise(v,1.3,56)+.25*(r-4))*ss(4.4,3.6,y)*.9,ss(5.35,5.95,x+.25*noise(v,1.6,57)))
    c=mix(c,rgb('EAA68A'),.85*tan);c=mix(c,rgb('D9544F'),.55*np.exp(-(((x-3.9)/.35)**2+((r-3.4)/.22)**2+((y-3.4)/.6)**2)))
    c=mix(c,rgb('C2606A'),.38*cr)
    save('RightAtrium',v2,f,c,.56+.04*fbm(v,4,58)+.08*cr)
def lauricle():
    T=[Tube([(6.52,3.98,4.38,.34),(6.55,4.3,4.12,.52),(6.72,4.75,3.98,.62),(6.95,5.2,4.18,.57),(7.05,5.52,4.45,.36)]),Tube([(6.75,4.1,4.5,.3),(7.0,4.75,4.52,.42),(7.08,5.4,4.55,.32)])]
    g=Grid((5.8,3.2,3.0),(7.8,6.2,5.2));v,f=g.mesh(union(g.p,T,.25));n=normals(v,f)
    dl,cr=lobes(v,n,61,.58,(.8,.8,1.5),.052);cr*=ss(-.5,.4,noise(v,1.2,69));dl+=.03*fbm(v,1.8,62);v2=v+n*(dl+.004*noise(v,12,63))[:,None]
    x,y,r=v.T
    c=mix(rgb('EBA98A'),rgb('E3957C'),ss(-.4,.6,fbm(v,1.7,64)))
    c=mix(c,rgb('DE6A68'),.85*np.exp(-(((y-4.85-.35*(r-4))/.6)**2+((r-3.85)/.5)**2))*ss(-.9,.3,fbm(v,2,65)+.4))
    c=mix(c,rgb('CF7362'),.35*cr);save('LeftAuricle',v2,f,c,.56+.04*fbm(v,4,68)+.08*cr)
# ------------------------------------------------------------------ ventricles + pulmonary trunk + coronary tree
ROW=[3.95,4.2,4.5,5,5.5,6,6.5,7,7.5,8,8.5,9,9.3,9.5,9.6]
LL=[4.9,4.1,3.5,2.95,2.65,2.52,2.5,2.7,3.05,3.5,4.05,4.8,5.3,5.68,6.0]
RR=[5.9,6.6,7.0,7.4,7.65,7.72,7.7,7.6,7.47,7.3,7.1,6.85,6.65,6.42,6.1]
FF=[4.0,3.3,2.95,2.65,2.48,2.42,2.48,2.62,2.82,3.05,3.35,3.75,4.05,4.3,4.55]
BB=[5.0,5.8,6.2,6.55,6.8,6.87,6.75,6.55,6.3,6.05,5.8,5.52,5.25,5.0,4.65]
def body(p):
    r=np.clip(p[:,2],ROW[0],ROW[-1]);q=[PchipInterpolator(ROW,a)(r) for a in (LL,RR,FF,BB)]
    cx,rx,cy,ry=(q[0]+q[1])/2,(q[1]-q[0])/2,(q[2]+q[3])/2,(q[3]-q[2])/2
    return cx,rx,cy,ry
def bodysdf(g):
    # radial ellipse stack, first-order distance via gradient normalisation
    cx,rx,cy,ry=body(g.p);R=np.minimum(rx,ry)
    k=np.sqrt(((g.p[:,0]-cx)/rx)**2+((g.p[:,1]-cy)/ry)**2)
    q=((k-1)*R).astype(F).reshape(g.n);over=np.maximum(ROW[0]-g.p[:,2],g.p[:,2]-ROW[-1]).reshape(g.n)
    q=np.maximum(q,over.astype(F));G=np.gradient(q,H);q/=np.sqrt(sum(a*a for a in G))+.05
    return gaussian_filter(q,.07/H).ravel()
def trunk():return Tube([(5.45,3.95,4.8,.95),(5.4,3.82,4.05,.8),(5.66,3.95,3.36,.6),(6.1,4.25,2.95,.46),(6.7,4.55,2.74,.355),(7.3,4.75,2.68,.315),(7.86,4.87,2.67,.315)],True)
from veins import FRONT,SIDE,BACK
def spl(P,n=40):
    P=np.array(P,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    m=max(6,int(t[-1]/.012));return (CubicSpline(t,P)(np.linspace(0,t[-1],m)) if len(P)>2 else np.linspace(P[0],P[1],m)),t[-1]
def grow(base,seed):
    """tapered curves for the traced veins plus faint capillaries leaving at acute angles"""
    rng=np.random.default_rng(seed);out=[]
    for P,r0,r1 in base:
        c,L=spl(P);n=len(c);u=np.linspace(0,1,n);out.append((c,r1+(r0-r1)*(1-u**1.7)))
        for _ in range(rng.poisson(L*1.6) if r0>.02 else 0):
            i=rng.integers(int(n*.2),n-2);d=c[i+1]-c[i];a=np.arctan2(d[1],d[0])+rng.choice([-1,1])*rng.uniform(.4,.8);l=rng.uniform(.2,.5);m=max(8,int(l/.012))
            aa=a+np.linspace(0,rng.normal(0,.8),m)+.15*np.sin(np.linspace(0,7,m)+rng.uniform(0,6));q=c[i]+np.cumsum(np.stack([np.cos(aa),np.sin(aa)],1),0)*l/m
            out.append((q,np.linspace(rng.uniform(.009,.015),.005,m)))
    return out
class Veins:
    """nearest vein per radius class, so capillaries never mask a trunk"""
    def __init__(s,P,R):s.c=[(cKDTree(P[m]),R[m]) for m in ((R>a)&(R<=b) for a,b in ((.055,9),(.03,.055),(.016,.03),(0,.016))) if m.any()]
    def q(s,p,fn,lim=.6):
        o=None
        for tr,R in s.c:
            d,i=tr.query(p,k=3,workers=4,distance_upper_bound=lim);r=R[np.minimum(i,len(R)-1)];v=fn(np.where(np.isfinite(d),d,9.),r).max(1)
            o=v if o is None else np.maximum(o,v)
        return o
def ventricles():
    g=Grid((2.2,2.1,2.1),(8.2,7.2,9.85));T=trunk();d=bodysdf(g)
    shift=.03*fbm(g.p[::1],.8,71,1).astype(F)
    d=smin(d,T.sdf(g.p),.55)+shift
    e=T.c[-1];q=g.p-e;ax=q@T.T[-1];m=(q**2).sum(1)<.6**2
    D=d.reshape(g.n)
    def project(curves,axis):
        P=[];R=[]
        for c,r in curves:
            s=np.arange(0,4.2,H*.5);a={'F':(1,2.15,1),'B':(1,7.15,-1),'S':(0,8.1,-1)}[axis]
            pt=np.zeros((len(c),len(s),3));pt[:,:,2]=c[:,1,None]
            pt[:,:,a[0]]=a[1]+a[2]*s;pt[:,:,1-a[0]]=c[:,0,None]
            val=map_coordinates(D,((pt-g.lo)/H).reshape(-1,3).T,order=1,cval=9).reshape(len(c),-1)
            hit=val<0;ok=hit.any(1);i=np.maximum(hit.argmax(1),1);j=np.arange(len(c));v0,v1=val[j,i-1],val[j,i]
            s0=s[i-1]+(s[i]-s[i-1])*v0/(v0-v1+1e-9)
            w=np.zeros((len(c),3));w[:,2]=c[:,1];w[:,a[0]]=a[1]+a[2]*s0;w[:,1-a[0]]=c[:,0]
            if ok.sum()<2:continue
            w=w[ok];rr=r[ok];jump=np.r_[0,np.linalg.norm(np.diff(w,axis=0),axis=1)]
            k=np.where(jump>.3)[0]
            if len(k):w=w[:k[0]];rr=rr[:k[0]]
            for a0,b0,r0 in zip(w[:-1],w[1:],rr):           # densify steep parts
                n=max(1,int(np.linalg.norm(b0-a0)/.014));u=np.linspace(0,1,n,endpoint=False)[:,None]
                P.append(a0+(b0-a0)*u);R.append(np.full(n,r0))
        return np.vstack(P),np.concatenate(R)
    A=[project(grow(FRONT,5),'F'),project(grow(SIDE,8),'S'),project(grow(BACK[:],6),'B')]
    VP=np.vstack([a[0] for a in A]);VR=np.concatenate([a[1] for a in A]);VR=np.where(VR>.05,.05+(VR-.05)*.75,VR)
    VV=Veins(VP,VR)
    near=np.where(np.abs(d)<.3)[0];dv=-VV.q(g.p[near],lambda e,r:np.where(r>.02,r-e,-9.),.4)
    d[near]=smin(d[near],np.minimum(dv,2).astype(F),.045)
    v,f=g.mesh(d);n=normals(v,f);x,y,r=v.T
    small=VV.q(v,lambda e,q:np.where(q<=.02,q*1.0*np.clip(1-(e/(q*1.7+.008))**2,0,1),0.))
    vein=VV.q(v,lambda e,q:ss(1.35,.92,e/(q*1.08+.005))*ss(.005,.020,q))
    halo=VV.q(v,lambda e,q:np.where(q>.02,np.exp(-np.maximum(e-q,0)/(.35*q+.012)),0.))
    front=ss(4.75,3.9,y+.2*noise(v,1.2,72))*ss(2.6,3.1,x+.25*np.maximum(6.5-r,0)-.4*np.maximum(r-7,0)+.5*np.maximum(5-r,0));heart=ss(3.9,4.5,r)
    def blob(*L):return np.clip(sum(a*np.exp(-(((x-cx)/w)**2+((r-cr)/h)**2)) for cx,cr,w,h,a in L),0,1)
    crum=fbm(v,(7,7,9),73,3);grain=noise(v,(15,15,24),86);wr=np.exp(-np.abs(fbm(v,(1.5,1.5,3.4),74,2))*22)*ss(.0,.5,fbm(v,1.3,87))
    dw,w=wrinkles(v,[T],75,3.0,.012);w=w*ss(3.7,3.2,r)
    disp=small*1.25+heart*(1-vein)*(front*(.006*crum+.0035*grain-.009*wr)+(1-front)*(.0018*crum+.0012*grain-.0025*wr))-.012*w-.010*halo*(1-vein)*heart+.005*fbm(v,1.6,76)
    v2=v+n*disp[:,None]
    # ---- colour
    nz=.5+.5*fbm(v,2.3,78,3);c=mix(rgb('C44C56'),rgb('D25A5E'),ss(-.6,.7,fbm(v,.9,77)))
    peach=blob((5.75,5.7,.5,.9,1),(6.5,5.6,.5,.9,.8),(5.35,7.8,.45,.45,1),(5.5,6.85,.4,.35,.9),(6.35,7.3,.3,.7,1),(3.25,5.9,.28,.4,1),(3.8,5.15,.5,.32,1),(4.6,4.65,1.1,.4,1),(5.4,4.4,.9,.5,1),(7.0,5.8,.4,.6,.6))
    c=mix(c,rgb('F29A85'),np.clip(1.25*peach*(.55+.6*nz),0,1)*front*heart)
    plum=blob((3.95,7.25,.85,1.0,1),(4.5,8.1,.9,.5,.8),(4.7,5.75,.7,.3,.45),(6.4,8.75,.6,.35,.6),(7.2,6.6,.4,.5,.4),(3.4,6.5,.4,.4,.6));c=mix(c,rgb('94405C'),np.clip(1.05*plum*(.5+.7*nz),0,.9)*front)
    spk=ss(-.1,.75,.5*noise(v,24,80)+.5*noise(v,38,81)+.25*noise(v,6,88));zone=blob((4.45,5.55,.7,.4,1),(5.0,6.0,.6,.35,.8),(4.6,6.9,.7,.5,.5),(6.5,8.15,.6,.3,1),(7.0,7.6,.3,.5,.9),(3.55,6.35,.2,.25,.8),(7.1,5.9,.3,.5,.6),(7.0,6.8,.4,.4,.5));c=mix(c,rgb('F4B3AA'),.42*spk*zone*front)
    c=mix(c,rgb('F6B2A2'),.55*np.exp(-((r-4.45)/.16)**2)*ss(4.4,4.9,x)*front)
    tp=ss(4.0,3.3,r+.22*(5.6-x)+.08*fbm(v,1.7,83));c=mix(c,rgb('E8837E'),ss(4.5,4.0,r)*(1-tp)*.7)
    c=mix(c,mix(rgb('8E6080'),rgb('A27C9B'),ss(-.4,.6,fbm(v,1.5,84)+.5*ss(5.8,7,x))),tp);c=c*(1-.30*(w*tp)[:,None])*(1-.16*(wr*heart*(.35+.65*front))[:,None])*(1+.035*(grain*heart)[:,None])
    c=mix(c,rgb('4A1524'),.8*halo**1.3*(1-vein)*heart);c=mix(c,rgb('A44C60'),np.clip(small/.008,0,1)*.85*(1-vein))
    thick=VV.q(v,lambda e,q:np.where(e<q*1.4+.01,ss(.015,.05,q),0.));c=mix(c,mix(rgb('8C4A62'),mix(rgb('5C3752'),rgb('734966'),ss(-.4,.6,fbm(v,3,85))),thick),.96*vein*ss(3.9,4.2,r))
    c,ro=openings(v,[T],c,.55+.04*crum,RIM,DARK);save('Ventricles',v2,f,c,ro)
PARTS=dict(aorta=aorta,cava=cava,backvein=backvein,pulveins=pulveins,ratrium=ratrium,lauricle=lauricle,ventricles=ventricles)
if __name__=='__main__':
    PARTS[sys.argv[2]]()

