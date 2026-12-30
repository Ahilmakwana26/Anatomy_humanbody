"""Cut-open heart: sculpted outside, carved chambers, valves. python cut.py <workdir> [step] [color]   ("color" reuses the carved shape)
Layout units as in sculpt.py: x right, y depth (front small), r row (down)."""
import sys,os
W=sys.argv[1];STEP=float(sys.argv[2]) if len(sys.argv)>2 else .03;RECOLOUR='color' in sys.argv;sys.argv=['x',str(STEP)]
import numpy as np, sculpt as s
from scipy.spatial import cKDTree
from scipy.ndimage import zoom,map_coordinates,label
ss,mix,rgb,noise=s.ss,s.mix,s.rgb,s.noise
import time;t0=time.time();log=lambda *a:print(f'{time.time()-t0:5.0f}s',*a,flush=True)
class T(s.Tube):
    def __init__(a,pts):
        s.Tube.__init__(a,pts);a.c=a.c[::3];a.r=a.r[::3];a.tree=cKDTree(a.c)
    def sdf(a,p,cut=2.):
        d,i=a.tree.query(p,workers=10);return (d-a.r[i]).astype('f')
lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
YC=4.65                                             # depth of the main cut
E=np.load(os.path.join(W,'ext.npz'));names=sorted({k[:-2] for k in E.files})
trees={n:(cKDTree(E[n+'_v']),E[n+'_v'],E[n+'_n'],E[n+'_c']) for n in names}
small={n:(cKDTree(E[n+'_v'][::12]),E[n+'_v'][::12],E[n+'_n'][::12]) for n in names}
def ext(p,fine):
    o=np.full(len(p),9.,'f')
    for n in names:
        t,v,N=(trees[n][:3] if fine else small[n]);d,i=t.query(p,workers=8)
        pl=((p-v[i])*N[i]).sum(1);o=np.minimum(o,pl if fine else np.sign(pl)*d)
    return o
def un(p,L,k=.3):return s.union(p,[T(t) for t in L],k)
VES=dict(
 aorta=[[(5.08,4.6,4.75,.4),(4.78,4.4,4.2,.42),(4.66,4.2,3.5,.42),(4.68,4.1,2.95,.44),(4.78,4.1,2.5,.44),(5.05,4.25,2.02,.41),(5.45,4.62,1.7,.37),(5.8,5.1,1.58,.35),(6.1,5.7,1.7,.35),(6.2,6.2,2.1,.37),(6.12,6.4,2.6,.38),(5.9,6.45,3.1,.38),(5.6,6.42,3.5,.35)]],
 trunk=[[(4.9,3.35,5.6,.5),(5.35,3.62,4.85,.5),(5.4,3.82,4.05,.54),(5.66,3.95,3.36,.42),(6.1,4.25,2.95,.31),(6.7,4.55,2.74,.24),(7.3,4.75,2.68,.21)]],
 cava=[[(3.66,4.0,1.75,.23),(3.7,4.05,2.2,.27),(3.58,4.18,2.8,.31),(3.4,4.42,3.6,.4),(3.3,4.65,4.3,.5)],[(4.4,5.35,2.0,.27),(4.4,5.65,2.8,.33),(4.2,5.92,3.5,.36),(3.8,5.6,4.5,.42)]],
 pveins=[[(7.1,6.12,3.6,.145),(6.5,5.85,3.65,.2),(6.2,5.6,4.2,.34)],[(7.3,6.72,4.1,.16),(7.02,6.45,4.3,.2),(6.5,5.9,4.5,.34)]])
def fields(p):
    x,y,r=p.T;f={k:un(p,v,.2) for k,v in VES.items()}
    f['RA']=un(p,[[(3.55,4.3,4.4,.5),(3.2,4.75,4.95,.86),(3.35,5.5,5.1,.78),(4.0,5.85,5.05,.55)],[(3.3,4.75,5.0,.75),(3.6,4.78,5.45,.60),(3.80,4.78,5.8,.56)]])
    f['RV']=un(p,[[(3.85,4.78,5.75,.58),(3.72,4.7,6.45,1.0),(4.02,4.65,7.25,.92),(4.42,4.6,7.95,.62),(4.62,4.6,8.3,.4)],[(3.9,4.2,6.4,.8),(4.6,3.6,6.0,.6),(5.2,3.55,5.2,.5)]])
    f['LV']=un(p,[[(6.28,4.85,5.6,.62),(6.2,4.85,6.4,.95),(6.2,4.8,7.3,.88),(6.1,4.75,8.15,.58),(6.07,4.72,8.75,.25)]])
    f['LVOT']=un(p,[[(5.95,4.75,6.1,.5),(5.45,4.7,5.35,.42),(5.08,4.6,4.75,.44)]])
    f['LA']=un(p,[[(6.0,5.6,4.45,.55),(6.45,5.15,4.65,.8),(6.32,4.9,5.1,.68),(6.28,4.85,5.55,.58)],[(6.5,5.1,4.5,.5),(6.8,4.75,4.05,.34),(6.72,4.4,4.0,.25)]])
    return f
PAP={'LV':[[(5.6,5.5,8.0,.34),(5.78,5.25,7.4,.24),(5.9,5.12,6.85,.13)],[(6.85,5.5,7.7,.34),(6.68,5.25,7.2,.24),(6.56,5.12,6.75,.13)]],
     'RV':[[(3.3,5.5,7.5,.3),(3.42,5.2,7.1,.2),(3.55,5.05,6.75,.11)],[(4.5,5.4,7.9,.3),(4.4,5.15,7.35,.2),(4.28,5.02,6.95,.11)]]}
def keep(p):
    """negative where tissue stays: behind the cut, or above a shelf that spares the great vessels"""
    x,y,r=p.T;rs=3.3+1.2*ss(3.7,4.35,x)*ss(6.5,6.1,x)
    return s.smin((YC-y).astype('f'),((r-rs+.3*(YC-y))*.8).astype('f'),.3)
def carve(p,f,d):
    x,y,r=p.T;c={}
    tr=1-np.abs(noise(p,(2.6,2.6,.8),201))*2.2;tr2=1-np.abs(noise(p+.3,(4.2,4.2,1.5),203))*2.2;tr3=1-np.abs(noise(p,(6.5,6.5,2.6),207))*2.2;rid=np.clip(tr,0,1)**2+.6*np.clip(tr2,0,1)**2+.3*np.clip(tr3,0,1)**2
    pec=np.clip(1-np.abs(noise(p,(1.0,2.4,3.4),205))*2.4,0,1)**2
    lvot=np.minimum(f['LVOT'],f['aorta']);q=np.where(x<4.6,r-5.66,r-5.42);guard=.17*np.exp(-(q/.2)**2)*((x<4)|(x>6))   # room for the coronary vessels
    lv=f['LV']+.10*rid*ss(5.9,6.9,r);c['LV']=np.maximum(lv,d+.60-.22*ss(8.0,8.9,r))
    c['LV']=np.minimum(c['LV'],np.maximum(f['LVOT'],d+.2))
    rv=f['RV']+.13*rid*ss(5.9,6.7,r);rv=np.maximum(rv,d+.24+.6*guard);c['RV']=np.maximum(rv,.58-np.minimum(f['LV'],f['LVOT']+.2))
    for k,L in PAP.items():c[k]=s.smax(c[k],-un(p,L,.1),.16)
    c['RV']=np.minimum(c['RV'],np.maximum(f['trunk'],np.maximum(d+.12,.13-lvot)))
    c['LA']=np.maximum(np.maximum(f['LA'],d+.15+guard),.13-lvot);c['LA']=np.minimum(c['LA'],np.maximum(f['pveins'],d+.07))
    c['RA']=np.maximum(np.maximum(f['RA']+.07*pec*ss(3.9,3.0,x),d+.15+guard),.16-lvot);c['RA']=np.minimum(c['RA'],np.maximum(f['cava'],d+.09))
    # the fibrous skeleton separates atria from ventricles except through the valve rings
    c['AO']=np.maximum(f['aorta'],d+.12)
    c['COR']=np.where((x<4)|(x>6),np.hypot(d+.165,q)-.085,.5)   # coronary vessels in the fat groove
    return c
from concurrent.futures import ThreadPoolExecutor
def par(fn,n,k=150000):
    with ThreadPoolExecutor(8) as ex:return list(ex.map(fn,[slice(i,i+k) for i in range(0,n,k)]))
if __name__=='__main__':
    lo,hi=(1.9,2.5,.15),(8.35,7.65,9.9);g=s.Grid(lo,hi);n=g.n
    cache=os.path.join(W,'field.npy')
    if RECOLOUR:o=np.load(cache)
    else:
        s.H=STEP*2;q=s.Grid(lo,np.array(hi)+STEP*2);s.H=STEP
        up=lambda a:map_coordinates(a.reshape(q.n),np.meshgrid(*[np.arange(k)/2 for k in n],indexing='ij'),order=1,output='f').ravel()
        D=up(ext(q.p,False));F={k:up(v) for k,v in fields(q.p).items()};log('coarse',g.p.shape)
        m=np.where(np.abs(D)<STEP*3.2)[0];D[m]=ext(g.p[m],True)
        # square off the open vessel tips, where the nearest-surface sign is unreliable
        tip=np.hypot(g.p[:,0]-6.24,g.p[:,1]-5.86)<.45;D[tip]=np.maximum(D[tip],.47-g.p[tip,2])
        K=keep(g.p);act=np.where((D<.1)&(K<.1))[0];p=g.p[act];f={k:v[act] for k,v in F.items()}
        da=D[act];R=par(lambda i:(lambda c:(np.minimum.reduce(list(c.values())),c['COR']))(carve(p[i],{k:q[i] for k,q in f.items()},da[i])),len(p));cav=np.concatenate([a[0] for a in R]);cor=np.concatenate([a[1] for a in R])
        log('carved')
        # fill stray pockets that the muscle ridges pinch off
        o=np.full(len(g.p),.1,'f');o[act]=cav;lab,_=label(o.reshape(n)<0);cnt=np.bincount(lab.ravel());lim=40000*(.02/STEP)**3;stray=cnt[lab.ravel()]<lim
        q=np.full(len(o),.1,'f');q[act]=cor;o[stray&(o<0)&(q>0)]=.05;cav=o[act];log('pockets',(cnt<lim).sum())
        o=np.full(len(g.p),.1,'f');o[act]=np.maximum(s.smax(D[act],-cav,.035),K[act])
        lab,_=label(o.reshape(n)<0);big=np.bincount(lab.ravel())[1:].argmax()+1;o[(lab.ravel()!=big)&(o<0)]=.05
        np.save(cache,o)
    v,fa=g.mesh(o);N=s.normals(v,fa);log('mesh',len(v),len(fa))
    # ---- classify and colour
    v=v.astype('f');d=ext(v,True);f=fields(v);C=carve(v,f,d);k=keep(v);x,y,r=v.T;ck=list(C);cs=np.stack([C[a] for a in ck],1)
    near=cs.min(1);who=cs.argmin(1);face=np.exp(-(k/.02)**2)*ss(-.0,-.03,d);out=np.abs(d)<.03
    e=np.full(len(v),9.);ce=np.zeros((len(v),3))
    for a in names:
        t,_,_,cc=trees[a];dd,i=t.query(v,workers=8);b=dd<e;e[b]=dd[b];ce[b]=cc[i[b]]
    base=dict(RA='B8606A',RV='B4525A',LA='DB8A82',LV='CB5F5C',AO='E3A08E',COR='C9453F');inner=np.stack([lin(rgb(base[a])) for a in ck])[who]
    fib=s.fbm(v,(1.1,1.1,5),211,3);inner=inner*(1+.13*s.fbm(v,3,213,3))[:,None]
    rid=np.clip(1-np.abs(noise(v,(2.6,2.6,.8),201))*2.2,0,1)**2;pale=lin(rgb('E9A79B'));inner=mix(inner,pale,.35*rid*ss(5.9,6.8,r))
    ring=np.exp(-((r-5.62)/.11)**2)*(C['AO']>.3);inner=mix(inner,lin(rgb('EBCDB4')),.6*ring)
    # myocardium swirls around each ventricle: fibres follow wall depth
    wall=np.minimum(near,2);sw=np.sin(near*46+4*noise(v,1.6,215)+2*noise(v,4,216));mus=mix(lin(rgb('A8393D')),lin(rgb('C45550')),.5+.5*np.clip(.55*sw+.7*fib,-1,1))
    mus=mus*(1+.10*noise(v,18,217))[:,None]
    ves=np.maximum(ss(5.15,4.55,r+.25*noise(v,1.5,219)),ss(.2,.1,np.minimum(f['LVOT'],f['aorta']))*ss(5.5,5.0,r));mus=mix(mus,lin(rgb('DE9C8C')),(.8*ves).astype('f'))
    fat=ss(-.13,-.05,d)*(.35+.65*np.exp(-((r-5.45)/.5)**2));groove=np.clip(1.2-np.abs(r-5.62)/.33,0,1)*ss(-.34,-.12,d)
    mus=mix(mus,lin(rgb('EBBE7C')),np.clip(np.maximum(fat*.8,groove)*(.85+.3*noise(v,7,218)),0,1)*(r>4.2))
    mus=mix(mus,lin(rgb('EDB4A4')),.85*ss(.045,.012,near))
    mus=mix(mus,lin(rgb('D9574E')),.9*ss(.06,.03,np.abs(C['COR']))*(C['COR']<.06))
    col=np.where(out[:,None],ce,inner);col=mix(col,mus,face);ro=np.where(out,.55,.40);ro=ro*(1-face)+.5*face
    # ---- teaching labels
    n_=['Outside','RightAtrium','RightVentricle','LeftAtrium','LeftVentricle','Septum','Aorta','PulmonaryTrunk']
    m=dict(RA=1,RV=2,LA=3,LV=4,AO=6,COR=0);L=np.array([m[a] for a in ck])[who];L[out&(face<.5)]=0
    L[(who==ck.index('LV'))&(f['LVOT']<.12)&(r<5.25)]=6;L[(r<4.62)&(f['trunk']<.35)&(L!=0)&(f['trunk']<f['aorta'])]=7
    sep=(np.minimum(C['RV'],C['RA'])<.75)&(np.minimum(C['LV'],f['LVOT'])<.75)&(r>5.2)&(d<-.42)&(face>.5)&(x<5.9);L[sep]=5
    w=np.stack([v[:,0]-5,v[:,1]-5,5-v[:,2]],1)*.4133
    np.savez(os.path.join(W,'cut.npz'),v=w.astype('f'),f=fa.astype('i'),c=np.clip(col,0,1).astype('f'),r=ro.astype('f'),l=L.astype('i'),names=n_)
    print('labels',dict(zip(n_,np.bincount(L,minlength=8))),flush=True)
