import bpy as b, math, random, os, sys
from math import sin,cos,pi,sqrt
from mathutils import Vector as V
from mathutils.noise import noise
mobile='mobile' in sys.argv
web='web' in sys.argv or mobile
ultra='ultra' in sys.argv
tier='Ultra' if ultra else ('Tablet' if mobile else 'High')
random.seed(11)
R=random.uniform
T=2*pi
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.unit_settings.scale_length=.012
s.unit_settings.length_unit='MILLIMETERS'
path=os.path.dirname(os.path.abspath(__file__))
def group(name):
 global col
 col=b.data.collections.new(name);s.collection.children.link(col)
def mat(name,h,rough=.43):
 m=b.data.materials.new(name); m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF')
 c=tuple((i/255)**2.2 for i in bytes.fromhex(h))+(1,)
 m.diffuse_color=c;p.inputs[0].default_value=c;p.inputs['Roughness'].default_value=rough
 return m
def grain(m,scale,strength):
 n=m.node_tree.nodes;l=m.node_tree.links.new
 a=n.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=scale;a.location=(-650,-100)
 d=n.new('ShaderNodeBump');d.inputs['Strength'].default_value=strength;d.inputs['Distance'].default_value=.011;d.location=(-340,-100)
 l(a.outputs[0],d.inputs['Height']);l(d.outputs[0],n['Principled BSDF'].inputs['Normal'])
white=mat('Pearl | collagen','f4e7d5');grain(white,95,.21)
dark=mat('Pigmented uvea','52212b');grain(dark,48,.32)
red=mat('Retina | copper','d36039');grain(red,65,.29)
rim=mat('Retina | section','ffb958')
artery=mat('Arterial vermilion','c01f17',.32)
vein=mat('Venous plum','591d38',.36)
cap=mat('Episcleral capillaries','ba5350')
cord=mat('Nerve sheath','e8b681');grain(cord,37,.33)
gold=mat('Nerve bundles','ffcd74')
disc=mat('Optic disc','ffcf87')
black=mat('Pupil | depth proxy','060d17',.55)
body=mat('Ciliary muscle','842832')
fold=mat('Ciliary processes','bb5450')
fiber=mat('Zonules','fff1c2')
lens=mat('Lens | illustrative tint','92cfda',.21)
iris=mat('Iris | radial stroma','348c93',.46)
nt=iris.node_tree;v=nt.nodes.new('ShaderNodeVertexColor');v.layer_name='Stroma';v.location=(-400,100);nt.links.new(v.outputs[0],nt.nodes['Principled BSDF'].inputs[0])
def mesh(name,m,vs,fs):
 d=b.data.meshes.new(name);d.from_pydata(vs,[],fs);d.update()
 o=b.data.objects.new(name,d);col.objects.link(o);d.materials.append(m)
 for f in d.polygons:f.use_smooth=True
 return o
def grid(name,m,n,k,fn,flip=False):
 if web:
  d=5 if mobile else 2.5
  n,k=max(2,round(n/d)),max(2,round(k/d))
  if name=='Radial folds':k=216 if mobile else 432
  if name.startswith('Iris'):n,k=(24,256) if mobile else (48,640)
  if name.endswith('margin'):n=round(110/d)
  if name.endswith('end'):k=round(170/d)
 vs=[fn(i/n,j/k) for i in range(n+1) for j in range(k+1)]
 fs=[]
 for i in range(n):
  for j in range(k):
   p=i*(k+1)+j;f=(p,p+k+1,p+k+2,p+1);fs.append(f[::-1] if flip else f)
 return mesh(name,m,vs,fs)
def rot(x,r,a):return V((x,-r*cos(a),r*sin(a)))
def sphere(t,a,r):return rot(-r*cos(t),r*sin(t),a)
def oval(name,m,center,size):
 return grid(name,m,64,112,lambda u,v:V(center)+V(tuple(x*y for x,y in zip(sphere(pi*u,T*v,1),size))))
def ring(name,m,x,r,w):
 return grid(name,m,24,192,lambda u,v:rot(x-w*cos(T*u),r+w*sin(T*u),T*v))
def paths(name,m,lines,sides=7):
 vs=[];fs=[]
 if web:sides=4 if mobile else 5
 for line in lines:
  if web and len(line)>5 and line[0][1]<(.0024 if mobile else .00115):continue
  if web and len(line)>5:line=line[:-1:(5 if mobile else 4)]+[line[-1]]
  h=None
  for i,(p,r) in enumerate(line):
   z=(line[min(i+1,len(line)-1)][0]-line[max(0,i-1)][0]).normalized()
   h=z.orthogonal().normalized() if h is None else (h-z*h.dot(z)).normalized()
   q=z.cross(h);a=len(vs)
   for j in range(sides):
    vs.append(p+r*(cos(T*j/sides)*h+sin(T*j/sides)*q))
    if i:
     l=a+j;k=a+(j+1)%sides;fs.append((l-sides,k-sides,k,l))
 return mesh(name,m,vs,fs)
A=pi/2;B=3*pi/2;start=.50;end=pi
def wall(t,a,r):
 x,y,z=sphere(t,a,r)
 w=-.32*max(0,min(1,(t-1.66)/1.15))
 return V((x*cos(w)-y*sin(w),y*cos(w)+x*sin(w),z))
def tint(o,colors):
 o.data.color_attributes.new(name='Stroma',type='FLOAT_COLOR',domain='POINT').data.foreach_set('color',colors)
def paint(m):
 nt=m.node_tree;v=nt.nodes.new('ShaderNodeVertexColor');v.layer_name='Stroma';v.location=(-400,180);nt.links.new(v.outputs[0],nt.nodes['Principled BSDF'].inputs[0])
paint(red)
def fundus(p):
 d=(p-V((.89,-.07,-.03))).length
 n=noise(p*15)*.16+noise(p*56)*.09+noise(p*4)*.17
 f=(1+n)*(.98-.53*math.exp(-(d/.15)**2))
 return [.72*f,.115*f*f,.052*f,1]
def shell(name,m,r,w,a,b_,edge):
 t0={'Sclera':start,'Choroid':.78,'Retina':1.045}[name.split()[0]];t1=end
 first=set(col.objects)
 grid(name,m,110,170,lambda u,v:wall(t0+(t1-t0)*u,a+(b_-a)*v,r))
 grid(name,m,110,170,lambda u,v:wall(t0+(t1-t0)*u,a+(b_-a)*v,r-w),True)
 for i,c in enumerate((a,b_)):
  grid(name+' | margin',edge,110,2,lambda u,v:wall(t0+(t1-t0)*u,c,r-w*v),bool(i))
 for i,t in enumerate((t0,)):
  grid(name+' | end',edge,2,170,lambda u,v:wall(t,a+(b_-a)*v,r-w*u),not i)

 parts=sorted(set(col.objects)-first,key=lambda a:a.name)
 if m==red:
  for obj in parts:
   if obj.data.materials[0]==red:tint(obj,[c for pt in obj.data.vertices for c in fundus(pt.co)])
 b.ops.object.select_all(action='DESELECT')
 for obj in parts:obj.select_set(True)
 b.context.view_layer.objects.active=parts[0];b.ops.object.join()
 parts[0].name=name
for i,(name,m,r,w,e) in enumerate([('Sclera',white,1,.056,white),('Choroid',dark,.944,.033,dark),('Retina',red,.911,.018,rim)]):
 group('0%d   %s'%(i+1,name));shell(name,m,r,w,A,B,e)
 if not i:main=col
 if i==2:ret=col
 if i==0:group('00   Restore globe  |  toggle visibility');cover=col
 col=cover;shell(name+' | lid',m,r,w,B,A+T,e)
cover.hide_render=True;cover.hide_viewport=True
col=main
def trees(name,m,roots,radius):
 lines=[]
 def twig(t,a,dt,da,w,depth):
  line=[];p=R(0,T);q=R(0,T)
  for j in range(41):
   u=j/40;f=sin(pi*u)
   x=t+dt*u+f*(.018*sin(7*u+p)+.005*sin(23*u+q))
   y=a+da*u+f*(.04*sin(6*u+q)+.008*sin(21*u+p))
   if not (start<=x<=pi and low+.002<y<high-.002):break
   width=w*(1-.91*u)
   line.append((wall(x,y,radius),width))
   if depth and j in (10,19,27,33):
    d=R(.36,.68);g=random.choice([-1,1])
    twig(x,y,dt*d+g*da*.19,da*d-g*dt*R(.24,.54),width*.59,depth-1)
  if len(line)>1:lines.append(line)
 for root in roots:twig(*root)
 paths(name,m,lines)
for low,high,col in [(A,B,main),(B,A+T,cover)]:
 trees('Episcleral vessels',cap,[(R(1.12,1.55),R(low,high),-R(.56,1.04),R(-.34,.34),R(.0016,.0036),2) for i in range(42)],1)
col=ret
def back(y,z,r=.891):
 d=math.hypot(y,z);k=r*sin(d)/max(d,1e-9)
 return V((r*cos(d),k*y,k*z))
def patch(name,m,y,z,w,h,r):
 return grid(name,m,12,96,lambda u,v:back(y+w*u*cos(T*v),z+h*u*sin(T*v),r-.004*(1-u*u)),True)
patch('Optic disc',disc,.35,0,.071,.092,.887)
patch('Physiologic cup',fiber,.35,0,.031,.044,.882)
patch('Fovea centralis',mat('Foveal reflex','822a20'),-.08,-.034,.054,.048,.889)
# The surrounding macular pigment is a gradual transition in retinal vertex color.
for idx,m in enumerate((vein,artery)):
 lines=[]
 def branch(y,z,dy,dz,width,depth):
  line=[];phase=R(0,T)
  for j in range(37):
   u=j/36;w=sin(pi*u)
   Y=y+dy*u+w*(.016*sin(u*8+phase)+.005*sin(u*27+phase))
   Z=z+dz*u+w*.014*sin(10*u+phase)
   if math.hypot(Y,Z)>2.025 or Y<-.23 or math.hypot(Y+.08,Z+.034)<.075:break
   size=width*(1-u*.91)
   line.append((back(Y,Z,.89),size))
   if depth and j in (8,15,22,28):
    a=R(.45,1.05)*random.choice([-1,1]);k=R(.34,.63)
    branch(Y,Z,k*(dy*cos(a)-dz*sin(a)),k*(dz*cos(a)+dy*sin(a)),size*.59,depth-1)
  if len(line)>1:lines.append(line)
 for sign in [-1,1]:
  for j in range(3):
   line=[];w0=.008 if idx==0 else .006
   for i in range(61):
    u=i/60
    y=.35+[-.54*sin(1.55*u)**1.65,.42*u**1.6,1.58*u][j]+.06*idx*sin(pi*u)+.012*sin(17*u)
    z=sign*([.89,1.66,.44][j]*u+.12*sin(pi*u)+.014*sin(28*u)+idx*.067*sin(pi*u*1.5))
    w=w0*(1-.92*u)
    line.append((back(y,z,.878+.012*min(1,u*15)),w))
    if i in (6,11,17,25,32,41,49):
     branch(y,z,R(.22,.57)*(-1 if i%2 else 1),sign*R(.07,.58),w*.64,2)
   lines.append(line)
 paths(m.name+' | retinal branches',m,lines)
group('04   Optic nerve')
def center(u):return V(( .89+u*1.6,.327+u*.27,-.4*u+.072*sin(T*u)))
def nerve(u,v,r):
 p=center(u);z=(center(u+.001)-center(u-.001)).normalized();h=z.cross(V((0,1,0))).normalized()
 return p+r*(h*cos(v)+z.cross(h)*sin(v))
grid('Dural sleeve',cord,100,120,lambda u,v:nerve(u,T*v,.17+.045*math.exp(-u*11)+.002*sin(36*T*v+4*u)),True)
grid('Nerve base',cord,4,96,lambda u,v:nerve(0,T*v,.215*u),True)
grid('Nerve section',gold,2,96,lambda u,v:nerve(1,T*v,.17*u))
paths('Longitudinal fascicles',gold,[[(nerve(j/60,T*i/44+.06*sin(j/15+i),.169+.045*math.exp(-j/60*11)),.004) for j in range(61)] for i in range(44)])
group('05   Ciliary body and zonules')
ciliary=col
for col,lo in [(ciliary,A),(cover,B)]:
 grid('Ciliary body',body,36,192,lambda u,v:rot(-.627-.148*cos(T*u),.633+.14*sin(T*u)-.088*cos(T*u),lo+pi*v))
 grid('Radial folds',fold,36,720,lambda u,v:rot(-.663-.096*cos(T*u),.506+(.048+.035*cos(36*T*v))*sin(T*u)-.022*cos(T*u),lo+pi*v))
 paths('Zonular fibers',fiber,[[(rot(-.661+.031*k,.491,a),.0018),(rot(-.617+.057*k,.37,a+.02*k),.0011)] for i in range(72) for a in [lo+pi*(i+.5)/72] for k in [-1,0,1]],5)
group('06   Crystalline lens')
grid('Crystalline lens',lens,64,128,lambda u,v:rot(-.617-.186*cos(pi*u)+.02*cos(pi*u)**2,.387*sin(pi*u),T*v))
group('07   Iris and pupil')
# Dark backing for the pupil in the teaching view only.
group('07b   Pupil shading  |  display aid')
oval('Display aid | pupil shadow',black,(-.797,0,0),(.007,.16,.16))
group('07c   Iris stroma')
ring('Pupillary border',dark,-.814,.151,.009)
limbus=mat('Limbal slate','162732')
grid('Limbus',limbus,16,192,lambda u,v:rot(-.88+.076*u,.474+.006*sin(pi*u),T*v),True)
grid('Iris root',dark,14,192,lambda u,v:rot(-.805+.059*u,.463+.061*u,T*v),True)
colors=[]
def stroma(u,v):
 a=v*T+.014*sin(23*v*T+4*u)+.005*sin(55*v*T+9*u);r=.15+.32*u
 def N(k,l):return noise(V((k*cos(a),k*sin(a),u*l)))
 f=N(86,4);g=N(31,3);h=N(11,2);c=.28+.092*h+.036*g
 y=(.55+.43*f+.35*g+.24*h+.09*sin(286*a+6*g))*(1-.78*u**8)
 z=math.exp(-((u-c)/.043)**2)
 y=max(.07,y+.18*z+.066*sin(118*u+7*h)*u-.2*max(0,N(39,10)+.2)*z+.11*N(125,8))
 mix=max(0,min(1,(c-u)*8+.4))
 colors.extend([y*y*(.15+.85*mix),y*y*(.53-.1*mix),y*y*(.49-.37*mix),1])
 return rot(-.806-.023*sin(pi*u)-.011*y-.009*z,r,a)
o=grid('Iris | fibrous relief',iris,92,1024,stroma)
o.data.color_attributes.new(name='Stroma',type='FLOAT_COLOR',domain='POINT').data.foreach_set('color',colors)
group('08   Cornea')
glass=mat('Corneal film','e7fdff',.11)
p=glass.node_tree.nodes['Principled BSDF'];p.inputs['Alpha'].default_value=.065
glass.surface_render_method='BLENDED'
grid('Corneal dome',glass,50,160,lambda u,v:rot(-1.061+.185*u*u,.48*u,T*v))
group('09   Studio')
def aim(o,pos,target):
 o.location=pos;o.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler()
def light(pos,power,size,color):
 d=b.data.lights.new('Softbox','AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color
 o=b.data.objects.new('Softbox',d);col.objects.link(o);aim(o,pos,(0,0,0))
light((-3,-4,4),390,3,(1,.91,.8))
light((2,2,3),550,3,(.66,.86,1))
light((2,-4,-2),160,3,(1,.78,.65))
s.world=b.data.worlds.new('Ink');s.world.color=(.009,.021,.035)
cam=b.data.cameras.new('Plate');o=b.data.objects.new('Plate',cam);col.objects.link(o);s.camera=o
cam.type='ORTHO';cam.ortho_scale=3.49;aim(o,(-5.1,-8,2.2),(.50,0,-.04))
s.render.engine='CYCLES';s.cycles.samples=5;s.cycles.use_denoising=True
s.render.resolution_x=900;s.render.resolution_y=630;s.render.resolution_percentage=100
def render(name):
 s.render.filepath=os.path.join(path,name+'.png');b.ops.render.render(write_still=True)
nt=glass.node_tree
gl=nt.nodes.new('ShaderNodeBsdfAnisotropic');gl.inputs['Roughness'].default_value=.08
mix=nt.nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=.043
nt.links.new(p.outputs[0],mix.inputs[1]);nt.links.new(gl.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],nt.nodes['Material Output'].inputs[0])
if 'draft' in sys.argv:render('draft')



if web or ultra:
 nt.links.new(p.outputs[0],nt.nodes['Material Output'].inputs[0])
 for obj in s.objects:
  if obj.type=='MESH':
   obj.scale=(.012,)*3
   obj['part']=obj.users_collection[0].name
 b.ops.export_scene.gltf(filepath=os.path.join(path,'Eye-'+tier+'.glb'),use_visible=True,export_apply=True,export_yup=True,export_extras=True)
 b.ops.wm.read_factory_settings(use_empty=True)
 b.ops.import_scene.gltf(filepath=os.path.join(path,'Eye-'+tier+'.glb'))
 obs=[o for o in b.context.scene.objects if o.type=='MESH']
 assert any('Fovea' in o.name for o in obs)
 assert any(o.name=='Retina' and o.data.color_attributes for o in obs)
 print('BOUNDS',[(o.name,tuple(round(d,5) for d in o.dimensions)) for o in obs if 'lens' in o.name or 'Corneal' in o.name])
 print('CHECK',len(obs),sum(len(o.data.polygons) for o in obs),[(o.name,len(o.data.color_attributes)) for o in obs if 'Iris' in o.name])
elif 'draft' not in sys.argv:
 for a in b.context.screen.areas:
  if a.type=='VIEW_3D':
   v=a.spaces.active;v.region_3d.view_perspective='CAMERA';v.overlay.show_overlays=False
   v.shading.type='MATERIAL';v.shading.color_type='MATERIAL';v.shading.show_cavity=True
 s.render.resolution_x=1920;s.render.resolution_y=1344;s.cycles.samples=12
 b.ops.wm.save_as_mainfile(filepath=os.path.join(path,'Eye.blend'),compress=True)
 render('Eye')
 cover.hide_render=False
 aim(o,(-7,-2,1),(-.67,0,0));cam.ortho_scale=1.94
 s.render.resolution_x=1250;s.render.resolution_y=1000;s.cycles.samples=10
 render('Iris')
 cover.hide_render=True
 aim(o,(-6,-8,1.7),(.72,.19,0));cam.ortho_scale=1.68
 render('Detail')



