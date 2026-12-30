"""Sculpts the lungs as separate solids -> dense coloured meshes (parts/*.npz).
Model units, Blender axes: x right, y back (front is negative), z up. x<0 is the person's right lung.
usage: python sculpt.py <step> <part>     step .024 draft, .013 final
parts: RightUpper RightMiddle RightLower LeftUpper LeftLower (add _cut for the opened version), Trachea, Vessels
Run tree.py first: the opened lobes are dissected along its airways."""
import sys,os,importlib.util
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE,'..','heart'))
_s=importlib.util.spec_from_file_location('kit',os.path.join(HERE,'..','heart','sculpt.py'));K=importlib.util.module_from_spec(_s);_s.loader.exec_module(K)
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes
rgb,mix,ss,smin,smax,noise,fbm,Tube=K.rgb,K.mix,K.ss,K.smin,K.smax,K.noise,K.fbm,K.Tube
F=np.float32;H=float(sys.argv[1]) if len(sys.argv)>1 else .024
OUT=os.path.join(HERE,'parts');os.makedirs(OUT,exist_ok=True)
class Grid:
    def __init__(s,lo,hi):
        s.lo=np.array(lo,float);s.n=np.ceil((np.array(hi)-s.lo)/H).astype(int)+1
        s.p=np.stack(np.meshgrid(*[s.lo[i]+H*np.arange(s.n[i]) for i in range(3)],indexing='ij'),-1).reshape(-1,3).astype(F)
    def mesh(s,d,blur=.55):
        d=gaussian_filter(d.reshape(s.n),blur);v,f,_,_=marching_cubes(d,0,allow_degenerate=False);v=K.relax(v,f)*H+s.lo
        a,b,c=(v[f[:,i]] for i in range(3))
        if np.einsum('ij,ij->i',a,np.cross(b,c)).sum()<0:f=f[:,::-1]
        return v,f
def normals(v,f):return -K.normals(v,f)
def save(name,v,f,c,r):
    np.savez(os.path.join(OUT,name+'.npz'),v=v.astype(F),f=f.astype(np.int32),c=np.clip(c,0,1).astype(F),r=np.clip(r,0,1).astype(F))
    print(name,len(v),len(f),v.min(0).round(2),v.max(0).round(2),flush=True)
# ------------------------------------------------------------------ form of one lung
Z=[-2.0,-1.5,-1.0,-.5,0,.5,.9,1.2,1.38,1.5]
OUTER=[1.56,1.69,1.75,1.72,1.61,1.42,1.21,1.02,.87,.70]
INNER=[.34,.22,.14,.10,.10,.12,.17,.25,.34,.48]
FRONT=[-.72,-.84,-.91,-.90,-.85,-.75,-.60,-.42,-.26,-.04]
BACK=[.96,.98,.98,.96,.92,.84,.72,.58,.43,.2]
def ell(p,c,r):
    q=(p-np.array(c,F))/np.array(r,F);k=np.sqrt((q**2).sum(1));return (k-1)*min(r)
def lungsdf(p,side,shape=None):
    x,y,z=p.T;u=side*x;zc=np.clip(z,Z[0],Z[-1]);o,i,f,b=(PchipInterpolator(Z,a)(zc) for a in (OUTER,INNER,FRONT,BACK))
    if side<0:o=o*1.02
    else:o=o*.97
    cx,rx,cy,ry=(o+i)/2,(o-i)/2,(f+b)/2,(b-f)/2
    k=(np.abs((u-cx)/rx)**2.12+np.abs((y-cy)/ry)**2.12)**(1/2.12);d=(k-1)*np.minimum(rx,ry)
    # rounded top
    d=smax(d,np.sqrt(((u-.63)/1.05)**2+((y-.09)/1.05)**2+np.maximum(z-.47,0)**2)-1.0,.2)
    # what sits between the lungs: heart, spine, windpipe and great vessels
    m=u-.17
    m=smin(m,np.hypot(x,y-.98)-.44,.14)
    m=smin(m,ell(p,(.20 if side>0 else .10,-.36,-.62),(.72,.80,.86)),.16)
    m=smin(m,np.where(z>-.3,np.hypot(x,y-.02)-.31,1.),.12)
    if side>0:m=smin(m,ell(p,(.42,-.95,-.78),(.52,.55,.46)),.10)      # cardiac notch
    m=smax(m,-ell(p,(side*.66,.13,-.10),(.31,.24,.36)),.24)            # root of the lung, where tubes enter
    d=smax(d,-m,.17)
    # diaphragm: a dome under each lung, back edge lower than the front
    top=-1.02 if side<0 else -1.12
    dome=ell(p,(side*.80,.0,top-1.02),(1.16,1.12,1.02));d=smax(d,-dome,.05);d=smax(d,-(z+1.46+.05*y+.24*(u-.9)+.10*(u-.9)**2+.03*noise(p,1.3,203)),.07)
    return d.astype(F)
def fissures(p,side):
    """>0 above the oblique fissure; >0 above the horizontal one"""
    x,y,z=p.T;w=.035*noise(p,1.1,201)+.012*noise(p,3.2,202)
    ob=(z-(-.46+1.28*y-.16*(side*x-.9)+.10*np.sin(2.2*y)))/1.62+w
    ho=z-(-.12-.13*(side*x-.9)+.05*y+.05*np.sin(3.1*x+1))+w*1.1
    return ob,ho
GAP=.004
def lobesdf(p,name):
    side=-1 if name.startswith('Right') else 1;d=lungsdf(p,side);ob,ho=fissures(p,side);k=.05
    if 'Lower' in name:return smax(d,ob+GAP,k)
    d=smax(d,-ob+GAP,k)
    if name.startswith('RightUpper'):d=smax(d,-ho+GAP,k)
    if name.startswith('RightMiddle'):d=smax(d,ho+GAP,k)
    return d
BOX=dict(RightUpper=((-1.75,-1.0,-.45),(0,1.1,1.65)),RightMiddle=((-1.95,-1.05,-1.85),(0,.75,.2)),RightLower=((-1.95,-1.05,-2.1),(0,1.15,1.1)),
         LeftUpper=((0,-1.05,-1.85),(1.9,1.1,1.65)),LeftLower=((0,-1.05,-2.1),(1.9,1.15,1.1)))
def cells(v,seed,size,warp=.10,cap=5000):
    """polygonal lobules on the surface: 0 at a border, rising inward"""
    rng=np.random.default_rng(seed);q=v+warp*size*4*np.stack([noise(v,1.2/size*.35,seed+i) for i in range(3)],1)
    S=q[rng.permutation(len(q))[:60000]];keep=[];t=None
    from collections import defaultdict
    G=defaultdict(list)
    for p in S:
        r=size*(.75+.5*rng.random());g=tuple((p//size).astype(int));ok=True
        for a in range(-1,2):
            for b in range(-1,2):
                for c in range(-1,2):
                    for h in G[(g[0]+a,g[1]+b,g[2]+c)]:
                        if ((h-p)**2).sum()<r*r:ok=False
        if ok:G[g].append(p);keep.append(p)
        if len(keep)>cap:break
    d,i=cKDTree(np.array(keep)).query(q,k=2,workers=4);return (d[:,1]-d[:,0])/size,i[:,0]
def pleura(v,n,name):
    """outer surface: relief and colour of healthy, moist lung"""
    s=sum(map(ord,name[:7]));side=np.sign(v[:,0].mean());x,y,z=v.T;u=side*x
    e1,i1=cells(v,s,.175,.20);e2,i2=cells(v,s+7,.075);rng=np.random.default_rng(s)
    b1=np.exp(-(e1/.10)**2);b2=np.exp(-(e2/.16)**2);vary=ss(-.5,.5,fbm(v,1.4,s+3))
    # soft grooves where the ribs lie, on the outer side only
    outside=ss(.1,.75,(n*np.array([side,-.25,0])).sum(1));ribs=np.sin((z-.42*np.abs(y+.2)+.03*fbm(v,1.,s+4))*2*np.pi/.40)
    puff=1-np.exp(-e1*2.6);puff2=1-np.exp(-e2*3.)
    disp=.0062*(puff-.6)*(.4+.6*vary)+.0036*(puff2-.6)-.0035*b1*(.3+.7*vary)+.007*outside*ribs+.012*fbm(v,1.5,s+5)+.0012*noise(v,30,s+6)
    c=mix(rgb('D67672'),rgb('EB9F94'),ss(-.8,.8,fbm(v,1.1,s+8)));c=mix(c,rgb('C2555C'),.60*ss(.0,1.0,fbm(v,2.1,s+9)))
    c=c*(1+.10*(rng.random(i1.max()+1)[i1]-.5)+.09*(rng.random(i2.max()+1)[i2]-.5))[:,None]
    c=mix(c,rgb('F6C6BA'),.30*puff*ss(.1,.8,fbm(v,3.3,s+10)))
    c=mix(c,rgb('A4434F'),(.40*b1*(.25+.75*vary)));c=mix(c,rgb('B65A60'),.22*b2)
    # lower and back parts hold more blood; the root of the lung is darker
    c=mix(c,rgb('B9525C'),.30*ss(.1,1.0,y)+.12*ss(-.6,-1.7,z));hil=np.exp(-(((u-.42)/.3)**2+((y-.1)/.34)**2+((z+.02)/.42)**2));c=mix(c,rgb('93394A'),.6*hil)
    # fine dark speckle that everyone gathers with age
    c=mix(c,rgb('6E3D49'),.30*ss(.45,.8,noise(v,17,s+12))*b2*ss(-.2,.5,fbm(v,1.7,s+13)))
    return disp,c,.44+.05*fbm(v,4,s+11)+.10*b1
CUT=.10
def tree():
    z=np.load(os.path.join(OUT,'tree.npz'));return z['p'],z['r'],z['k']
def dissect(p):
    """the front half, plus channels that uncover the larger tubes. negative = removed"""
    P,R,kind=tree();m=(R>.026)&(P[:,1]<CUT+.17)&(P[:,1]>CUT-.12);P,R=P[m],R[m]
    d=p[:,1]-(CUT+.018*noise(p,1.5,301));out=d.copy();near=np.where((d>-.05)&(d<.45))[0];q=p[near]
    t=cKDTree(np.c_[P[:,0],P[:,2],P[:,1]*.35]);e,i=t.query(np.c_[q[:,0],q[:,2],q[:,1]*.35],k=6,workers=4,distance_upper_bound=.35)
    bad=~np.isfinite(e);i=np.where(bad,0,i);h=np.hypot(P[i,0]-q[:,0,None],P[i,2]-q[:,2,None]);r=R[i]
    g=np.maximum(h-1.55*r-.008,(q[:,1,None]-P[i,1]-.2*r));g=np.where(bad,1.,g).min(1);out[near]=smin(d[near],g,.03)
    return out.astype(F)
def lobe(name):
    cut=name.endswith('_cut');base=name.replace('_cut','');g=Grid(*BOX[base]);d=lobesdf(g.p,base)
    if cut:
        k=dissect(g.p);d=smax(d,-k,.018)
    v,f=g.mesh(d,.5 if cut else .7);n=normals(v,f);disp,c,ro=pleura(v,n,base);label=np.zeros(len(v),np.int8)
    if cut:
        k=dissect(v.astype(F));lob=lobesdf(v.astype(F),base);q=ss(.020,.008,np.abs(k))*ss(-.004,-.016,lob);label=(q>.5).astype(np.int8)
        # sponge: open air spaces between thin walls, with paler walls around tubes
        a,_=cells(v,411,.040,.05,90000);b,_=cells(v,412,.10,.06,9000);pore=ss(.22,.60,a)*ss(-.75,.15,noise(v,8,413)+.3*noise(v,17,414))
        c2=mix(rgb('E9A79B'),rgb('D27B77'),ss(-.6,.7,fbm(v,2.2,415)));c2=mix(c2,rgb('8E2F3B'),.80*pore);c2=mix(c2,rgb('F6D3C4'),.45*np.exp(-(b/.09)**2))
        P,R,kd=tree();m=R>.006;e,i=cKDTree(P[m]).query(v,workers=4);sheath=np.exp(-(np.maximum(e-R[m][i],0)/.02)**2);c2=mix(c2,rgb('F0C9B8'),.75*sheath)
        rim=np.exp(-((lob+.01)/.014)**2);c2=mix(c2,rgb('F3BFB2'),.6*rim)
        disp=mix(disp[:,None],(-.0085*pore*(1-sheath)+.004*fbm(v,3,416))[:,None],q)[:,0];c=mix(c,c2,q);ro=ro*(1-q)+q*(.42+.2*pore)
    v=v+n*disp[:,None];save(name,v,f,c,ro)
    if cut:np.savez(os.path.join(OUT,name+'_label.npz'),l=label)
# ------------------------------------------------------------------ windpipe and main bronchi
AIR=[Tube([(0,.02,1.98,.150),(0,.035,1.5,.150),(0,.07,1.0,.150),(0,.10,.6,.153),(0,.11,.40,.150),(-.03,.11,.28,.12)],False),
     Tube([(-.02,.11,.42,.12),(-.12,.11,.27,.118),(-.27,.11,.12,.112),(-.42,.11,-.04,.104),(-.52,.12,-.22,.090),(-.57,.16,-.36,.078)]),
     Tube([(-.27,.11,.14,.09),(-.39,.10,.22,.083),(-.54,.09,.30,.074),(-.66,.08,.38,.066)]),
     Tube([(.02,.11,.42,.115),(.14,.11,.26,.106),(.32,.12,.12,.100),(.50,.14,.0,.094),(.60,.18,-.14,.082),(.65,.24,-.30,.072)]),
     Tube([(.48,.13,.02,.085),(.60,.07,.05,.078),(.73,.0,.12,.068)])]
def trachea():
    g=Grid((-.85,-.22,-.55),(.92,.48,2.06));d=None
    for t in AIR:e=t.sdf(g.p);d=e if d is None else smin(d,e,.05)
    d=smax(d,g.p[:,2]-1.955,.03);bore=AIR[0].sdf(g.p)+.036;d=smax(d,-np.where(g.p[:,2]>1.0,bore,1.),.018)
    v,f=g.mesh(d);n=normals(v,f);own=np.stack([(lambda q:q[0]-t.r[q[1]])(t.tree.query(v,workers=4)) for t in AIR],1).argmin(1)
    ring=np.zeros(len(v));back=np.zeros(len(v));rng=np.random.default_rng(4)
    for k,t in enumerate(AIR):
        m=np.where(own==k)[0]
        if not len(m):continue
        dd,i=t.tree.query(v[m]);T=t.T[i];q=v[m]-t.c[i];ref=np.array([0,1.,0])-T*T[:,1:2];ref/=np.linalg.norm(ref,axis=1)[:,None]
        ang=np.arctan2((q*np.cross(T,ref)).sum(1),(q*ref).sum(1));s=t.u[i]+(q*T).sum(1);step=.098 if k==0 else .076
        s=s/step+.10*np.sin(ang*1.0+k)+.16*noise(v[m],1.6,501)+.05*noise(v[m],6,502);ph=s-np.floor(s);w=.30+.05*np.sin(np.floor(s)*7.3)
        c_=ss(.5-w-.13,.5-w+.06,ph)*(1-ss(.5+w-.06,.5+w+.13,ph));bk=ss(.95,.55,np.abs(ang)) if k==0 else .6*ss(.75,.35,np.abs(ang))
        ring[m]=c_*(1-bk);back[m]=bk
    top=ss(1.90,1.94,v[:,2]);axis=AIR[0].tree.query(v)[0];inside=((axis<.129)&(v[:,2]>.98)).astype(float);ring*=(1-inside)*(1-top)
    disp=.0165*ring-.006*(1-ring)*(1-back)*(1-inside)-.022*back*(1-inside)*(own==0)+.0022*fbm(v,5,503)+.0009*noise(v,40,504)
    c=mix(rgb('C9686A'),rgb('D98079'),ss(-.6,.6,fbm(v,3,505)));c=mix(c,mix(rgb('F0DCC8'),rgb('E6C6B2'),ss(-.5,.6,fbm(v,4,506))),.92*ring);c=mix(c,rgb('C46A68'),.8*back*(1-inside))
    c=mix(c,rgb('B9484F'),.30*(1-ring)*ss(.2,.7,noise(v,11,507)));c=mix(c,rgb('8E3A42'),inside*ss(1.95,1.5,v[:,2]));c=mix(c,rgb('E9BBA8'),top*.8)
    save('Trachea',v+n*disp[:,None],f,c,.42+.06*fbm(v,5,508)-.05*ring)
# ------------------------------------------------------------------ large vessels at the root of each lung
VES=dict(Artery=[Tube([(-.24,-.10,.17,.085),(-.42,-.06,.14,.082),(-.58,-.02,.08,.070),(-.72,.0,.0,.055)],True),Tube([(.22,-.09,.24,.085),(.40,-.02,.26,.082),(.56,.06,.20,.070),(.70,.1,.1,.055)])],
         Vein=[Tube([(-.24,-.06,-.12,.066),(-.44,-.05,-.10,.062),(-.64,-.04,-.06,.05)]),Tube([(-.25,.22,-.32,.066),(-.45,.23,-.33,.060),(-.66,.22,-.38,.05)]),
               Tube([(.24,-.06,-.10,.066),(.44,-.03,-.08,.062),(.66,-.02,-.04,.05)]),Tube([(.25,.24,-.30,.066),(.45,.25,-.31,.060),(.68,.24,-.36,.05)])])
def vessels():
    for kind,T in VES.items():
        g=Grid((-.9,-.35,-.7),(.9,.4,.5));d=None
        for t in T:
            # flat, hollow end facing the heart
            e=t.sdf(g.p);a=(g.p-t.c[0])@t.T[0];near=np.linalg.norm(g.p-t.c[0],axis=1)<.25
            e=np.where(near,smax(e,-a,.02),e);bore=np.where(near&(a<.12),t.sdf(g.p)+.022,1.);e=smax(e,-bore,.012);d=e if d is None else np.minimum(d,e)
        v,f=g.mesh(d);n=normals(v,f);col=(rgb('5F6FA6'),rgb('7C86B4')) if kind=='Artery' else (rgb('B83D44'),rgb('CF5C58'))
        c=mix(*col,ss(-.6,.6,fbm(v,3,601)));dk=np.zeros(len(v))
        for t in T:
            q=v-t.c[0];a=q@t.T[0];rad=np.sqrt(np.maximum((q**2).sum(1)-a*a,0));dk=np.maximum(dk,(rad<t.r[0]-.012)*(a<.14)*(a>.004))
        c=mix(c,rgb('3A1418'),.75*dk);save(kind,v+n*(.004*fbm(v,4,602))[:,None],f,c,.42+0*v[:,0])
if __name__=='__main__':
    for part in sys.argv[2:]:
        trachea() if part=='Trachea' else vessels() if part=='Vessels' else lobe(part)
