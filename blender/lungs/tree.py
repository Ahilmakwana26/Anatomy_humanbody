"""Grows airways, arteries and veins that fill each lobe -> parts/tree.npz (points) and parts/tree_mesh.npz.
Volume-filling branching: each branch heads for the middle of the lung tissue it serves, then divides that tissue in two."""
import sys,os
HERE=os.path.dirname(os.path.abspath(__file__));sys.argv=[sys.argv[0],'.03']
sys.path.insert(0,HERE)
import sculpt as S,numpy as np
from sculpt import rgb,mix,ss
from scipy.interpolate import CubicSpline,PchipInterpolator
rng=np.random.default_rng(12)
def samples(name,n):
    lo,hi=S.BOX[name];p=rng.uniform(lo,hi,(n*60,3)).astype('f');p=p[S.lobesdf(p,name)<-.05];keep=[]
    size=(np.prod(np.array(hi)-lo)*len(p)/(n*60)/n)**(1/3)*.82
    for q in p:
        if not keep or np.min(((np.array(keep)-q)**2).sum(1))>size**2:keep.append(q)
        if len(keep)==n:break
    return np.array(keep)
def grow(start,direction,pts,name,r0,frac=.42,expo=2.55):
    """returns list of branches [points, radii] where the bigger child continues its parent"""
    N=len(pts);rad=lambda n:max(r0*(n/N)**(1/expo),(.0068));out=[]
    def step(p,d,P,path):
        if len(P)==1:
            e=P[0];path.append((p+(e-p)*.5+.05*np.linalg.norm(e-p)*rng.normal(size=3),rad(1)));path.append((e,rad(1)*.55));out.append(path);return
        c=P.mean(0)-p;L=np.linalg.norm(c);g=c/L;h=.35*d+.65*g;h/=np.linalg.norm(h);l=np.clip(frac*L,.045,.55);q=p+h*l
        for _ in range(6):
            if S.lobesdf(q[None].astype('f'),name)[0]<-.05:break
            q=p+(q-p)*.7
        path.append((q,rad(len(P))));w=P-q;w=w-np.outer(w@h,h);_,_,V=np.linalg.svd(w-w.mean(0),full_matrices=False);s=(P-P.mean(0))@V[0]
        o=np.argsort(s);k=int(np.clip(round(len(P)*rng.uniform(.38,.62)),1,len(P)-1));A,B=P[o[:k]],P[o[k:]]
        if len(A)>len(B):A,B=B,A
        step(q,h,B,path);step(q,h,A,[(q-h*.0,rad(len(A)))])
    step(np.array(start,float),np.array(direction,float)/np.linalg.norm(direction),pts,[(np.array(start,float),r0)]);return out
LOBES={ # airway, artery and vein roots: start, direction, radius
 'RightUpper':(((-.60,.085,.34),(-1,0,.5),.062),((-.64,-.01,.06),(-1,0,.9),.052),((-.58,-.045,-.08),(-1,-.2,.9),.046)),
 'RightMiddle':(((-.53,.12,-.22),(-1,-.9,-.5),.046),((-.66,-.01,.02),(-.8,-.6,-1),.038),((-.56,-.05,-.09),(-1,-.6,-.8),.034)),
 'RightLower':(((-.56,.15,-.33),(-.5,.3,-1),.068),((-.68,.0,.02),(-.4,.5,-1),.056),((-.60,.225,-.36),(-1,.2,-.8),.046)),
 'LeftUpper':(((.66,.04,.08),(1,-.4,.5),.062),((.60,.08,.18),(1,-.5,.8),.052),((.60,-.02,-.05),(1,-.2,.6),.046)),
 'LeftLower':(((.63,.20,-.22),(.5,.3,-1),.066),((.64,.09,.14),(.5,.5,-1),.054),((.62,.245,-.34),(1,.2,-.8),.046))}
COUNT=dict(RightUpper=110,RightMiddle=62,RightLower=125,LeftUpper=130,LeftLower=115)
COL=dict(Airways=('F1D9C0','E79C8E'),Arteries=('5B6FB0','8C86B8'),Veins=('C03A40','D9706A'))
P,R,KD=[],[],[];mesh={k:[[],[],[],0] for k in COL}
def tube(kind,path,first):
    p=np.array([a for a,_ in path]);r=np.array([b for _,b in path]);keep=np.r_[True,np.linalg.norm(np.diff(p,axis=0),axis=1)>1e-4];p,r=p[keep],r[keep]
    if len(p)<2:return
    t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];n=max(3,int(t[-1]/np.clip(r.mean()*2.4,.034,.06)));u=np.linspace(0,t[-1],n)
    c=CubicSpline(t,p)(u) if len(p)>2 else p[0]+(p[1]-p[0])*(u/t[-1])[:,None];q=PchipInterpolator(t,r)(u)
    if not first:q=q*(1+.45*np.exp(-u/(1.6*q[0]+1e-6)))          # flare where a branch leaves its parent
    fine=np.linspace(0,t[-1],max(4,int(t[-1]/.008)));fc=np.stack([np.interp(fine,u,c[:,i]) for i in range(3)],1);P.append(fc);R.append(np.interp(fine,u,q));KD.append(np.full(len(fine),list(COL).index(kind)))
    T=np.gradient(c,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];a=np.cross(T[0],[.3,.5,.8]);a/=np.linalg.norm(a);m=int(np.clip(q.max()*190,4,12));th=np.arange(m)*2*np.pi/m;V=[];C=[]
    c0,c1=(rgb(h) for h in COL[kind])
    for i in range(n):
        a=a-T[i]*(a@T[i]);a/=np.linalg.norm(a);b=np.cross(T[i],a);V.append(c[i]+q[i]*(np.cos(th)[:,None]*a+np.sin(th)[:,None]*b))
        band=1-.10*(i%2)*(q[i]>.014)*(kind=='Airways');C.append(np.repeat((mix(c1,c0,ss(.006,.04,q[i]))*band)[None],m,0))
    V.append(c[-1:]+T[-1]*q[-1]*.7);C.append(C[-1][:1]);M=mesh[kind];o=M[3];F=[]
    for i in range(n-1):
        for j in range(m):
            k=(j+1)%m;x=o+i*m;F+=[(x+j,x+k,x+m+k),(x+j,x+m+k,x+m+j)]
    for j in range(m):F.append((o+(n-1)*m+j,o+(n-1)*m+(j+1)%m,o+n*m))
    M[0].append(np.vstack(V));M[1].append(np.array(F));M[2].append(np.vstack(C));M[3]+=n*m+1
for name,(a,b,v) in LOBES.items():
    pts=samples(name,COUNT[name]);side=-1 if name.startswith('Right') else 1
    air=grow(*a[:2],pts,name,a[2])
    for i,path in enumerate(air):tube('Airways',path,i==0)
    # arteries keep close to the airways; veins run between them
    j=pts+rng.normal(0,.035,pts.shape);art=grow(*b[:2],j,name,b[2],.44)
    for i,path in enumerate(art):tube('Arteries',path,i==0)
    for i,path in enumerate(grow(*v[:2],samples(name,int(COUNT[name]*.65)),name,v[2],.38)):tube('Veins',path,i==0)
    print(name,len(pts),flush=True)
np.savez(os.path.join(S.OUT,'tree.npz'),p=np.vstack(P),r=np.concatenate(R),k=np.concatenate(KD))
np.savez(os.path.join(S.OUT,'tree_mesh.npz'),**{k+s:np.vstack(m[i]) for k,m in mesh.items() for i,s in enumerate(('_v','_f','_c'))});print({k:sum(len(f) for f in m[1]) for k,m in mesh.items()})
