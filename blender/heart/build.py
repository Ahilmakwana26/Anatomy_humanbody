"""Assembles parts/*.npz into a shaded, lit Blender scene.
blender -b -P build.py -- [draft|final]"""
import bpy,sys,os,math,glob
import numpy as np
from mathutils import Vector as V
HERE=os.path.dirname(os.path.abspath(__file__));mode=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
def coll(n):
    c=bpy.data.collections.new(n);s.collection.children.link(c);return c
HEART,STAGE,LIGHTS=coll('Heart'),coll('Stage'),coll('Lights')
def lin(c):return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
m=bpy.data.materials.new('MAT_Heart_Tissue');m.use_nodes=True;nt=m.node_tree;N=nt.nodes;L=nt.links.new;p=N['Principled BSDF'];p.location=(300,0)
a=N.new('ShaderNodeAttribute');a.attribute_name='Color';a.location=(-600,200)
r=N.new('ShaderNodeAttribute');r.attribute_name='Roughness';r.location=(-600,-60)
ao=N.new('ShaderNodeAttribute');ao.attribute_name='AO';ao.location=(-600,460)
gm=N.new('ShaderNodeMix');gm.data_type='RGBA';gm.location=(-330,460);gm.inputs[6].default_value=(.30,.13,.17,1);gm.inputs[7].default_value=(.86,.83,.85,1);L(ao.outputs['Fac'],gm.inputs[0])
mu=N.new('ShaderNodeMix');mu.data_type='RGBA';mu.blend_type='MULTIPLY';mu.inputs[0].default_value=1;mu.location=(-60,300);L(a.outputs['Color'],mu.inputs[6]);L(gm.outputs[2],mu.inputs[7]);L(mu.outputs[2],p.inputs['Base Color']);L(r.outputs['Fac'],p.inputs['Roughness'])
tc=N.new('ShaderNodeTexCoord');tc.location=(-900,-400);no=N.new('ShaderNodeTexNoise');no.location=(-600,-350);no.inputs['Scale'].default_value=38;no.inputs['Detail'].default_value=4
L(tc.outputs['Object'],no.inputs['Vector']);bu=N.new('ShaderNodeBump');bu.location=(-200,-300);bu.inputs['Strength'].default_value=.16;bu.inputs['Distance'].default_value=.012
L(no.outputs[0],bu.inputs['Height']);L(bu.outputs[0],p.inputs['Normal'])
p.inputs['Coat Weight'].default_value=.0;p.inputs['Coat Roughness'].default_value=.22;p.inputs['Specular IOR Level'].default_value=.5
root=bpy.data.objects.new('Heart',None);HEART.objects.link(root)
for fn in sorted(glob.glob(os.path.join(HERE,'parts','*.npz'))):
    z=np.load(fn);v,f,c,ro=z['v'],z['f'],z['c'],z['r'];n=os.path.basename(fn)[:-4]
    me=bpy.data.meshes.new(n);me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel())
    me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel().astype('i'))
    me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'))
    me.update(calc_edges=True);me.validate();me.shade_smooth()
    at=me.color_attributes.new('Color','FLOAT_COLOR','POINT');at.data.foreach_set('color',np.c_[lin(c),np.ones(len(c))].astype('f').ravel())
    at=me.attributes.new('Roughness','FLOAT','POINT');at.data.foreach_set('value',ro)
    me.materials.append(m);o=bpy.data.objects.new(n,me);o.parent=root;HEART.objects.link(o)
    print('PART',n,len(v),len(f))
# contact shading: ray-traced occlusion stored per vertex, multiplied into the tissue colour
s.render.engine='CYCLES';s.cycles.samples=24
wd=bpy.data.worlds.new('bake');s.world=wd;wd.light_settings.distance=.45
hs=[o for o in HEART.objects if o.type=='MESH']
for o in hs:
    at=o.data.color_attributes.new('AOb','FLOAT_COLOR','POINT');o.data.color_attributes.active_color=at;o.select_set(True)
bpy.context.view_layer.objects.active=hs[0];s.render.bake.target='VERTEX_COLORS';bpy.ops.object.bake(type='AO');s.render.bake.target='IMAGE_TEXTURES'
for o in hs:
    me=o.data;k=len(me.vertices);q=np.empty(k*4,'f');me.color_attributes['AOb'].data.foreach_get('color',q);q=q[::4]
    e=np.empty(len(me.edges)*2,'i');me.edges.foreach_get('vertices',e);e=e.reshape(-1,2);dg=np.bincount(e.ravel(),minlength=k)+1
    for _ in range(5):q=(q+np.bincount(e[:,0],q[e[:,1]],k)+np.bincount(e[:,1],q[e[:,0]],k))/dg
    print('AO',o.name,q.min().round(2),q.mean().round(2))
    me.color_attributes.remove(me.color_attributes['AOb']);me.attributes.new('AO','FLOAT','POINT').data.foreach_set('value',np.clip((q-.12)/.78,0,1).astype('f'))
    me.color_attributes.active_color=me.color_attributes['Color'];o.select_set(False)
def simple(name,col,rough):
    k=bpy.data.materials.new(name);k.use_nodes=True;q=k.node_tree.nodes['Principled BSDF'];q.inputs['Base Color'].default_value=(*col,1);q.inputs['Roughness'].default_value=rough;return k
# cream pedestal + backdrop like the site's viewer
bpy.ops.mesh.primitive_cylinder_add(vertices=160,radius=2.45,depth=.3,location=(0,0,-2.1));d=bpy.context.object;d.name='Pedestal'
b=d.modifiers.new('Bevel','BEVEL');b.width=.06;b.segments=5;d.data.materials.append(simple('MAT_Pedestal',(.68,.56,.48),.7));d.data.shade_smooth();d.modifiers.new('WN','WEIGHTED_NORMAL')
for c in d.users_collection:c.objects.unlink(d)
STAGE.objects.link(d)
w=bpy.data.worlds.new('World');s.world=w;w.use_nodes=True;WN=w.node_tree;bg=WN.nodes['Background'];bg.inputs[0].default_value=(1,.93,.87,1);bg.inputs[1].default_value=.36
bg2=WN.nodes.new('ShaderNodeBackground');bg2.inputs[0].default_value=(1,.955,.89,1);bg2.inputs[1].default_value=1.0
lp=WN.nodes.new('ShaderNodeLightPath');mx=WN.nodes.new('ShaderNodeMixShader');out=WN.nodes['World Output']
WN.links.new(lp.outputs['Is Camera Ray'],mx.inputs[0]);WN.links.new(bg.outputs[0],mx.inputs[1]);WN.links.new(bg2.outputs[0],mx.inputs[2]);WN.links.new(mx.outputs[0],out.inputs[0])
def area(n,loc,e,size,col=(1,1,1)):
    l=bpy.data.lights.new(n,'AREA');l.energy=e;l.size=size;l.color=col;o=bpy.data.objects.new(n,l);o.location=loc;o.rotation_euler=(-V(loc)).to_track_quat('-Z','Y').to_euler();LIGHTS.objects.link(o)
area('Key',(-3.5,-6,5.5),500,1.8,(1,.96,.9));area('Fill',(6,-5,1),80,4,(1,.9,.86));area('Rim_L',(-5,4,3),260,2,(1,.85,.8));area('Rim_R',(5,4,4),300,2)
cam=bpy.data.cameras.new('Camera');co=bpy.data.objects.new('Camera',cam);STAGE.objects.link(co);s.camera=co;cam.lens=70
def view(deg,dist=9.6,h=.35,t=(0,0,-.1)):
    q=math.radians(deg);co.location=(-math.sin(q)*dist,-math.cos(q)*dist,h);co.rotation_euler=(V(t)-co.location).to_track_quat('-Z','Y').to_euler()
view(0);s.render.engine='CYCLES';s.cycles.use_denoising=True;s.cycles.max_bounces=5;s.view_settings.view_transform='Standard'
s.render.image_settings.color_mode='RGB'
if mode=='draft_off':
    s.cycles.samples=12;s.render.resolution_x=s.render.resolution_y=800
    for a in (25,320):
        view(a);s.render.filepath=os.path.join(HERE,'draft',f'd{a:03d}.png');bpy.ops.render.render(write_still=True)
else:
    s.cycles.samples=64;s.render.resolution_x,s.render.resolution_y=1200,1200
    bpy.ops.object.select_all(action='DESELECT')
    for area_ in ():pass
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE,'Heart.blend'),compress=True)
