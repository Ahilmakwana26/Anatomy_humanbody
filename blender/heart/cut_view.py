"""blender -b -P cut_view.py -- <workdir> <out.png> [yaw...] quick look at the vertex-coloured sculpt"""
import bpy,sys,os,math,numpy as np
from mathutils import Vector as V
a=sys.argv[sys.argv.index('--')+1:];W,out=a[:2];yaw=[float(q) for q in a[2:]] or [0]
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
m=bpy.data.materials.new('m');m.use_nodes=True;N=m.node_tree.nodes;p=N['Principled BSDF']
for k,n in (('Base Color','Color'),('Roughness','Roughness')):
    q=N.new('ShaderNodeAttribute');q.attribute_name=n;m.node_tree.links.new(q.outputs[0 if n=='Color' else 2],p.inputs[k])
for fn in ('cut','valves'):
    if not os.path.exists(f'{W}/{fn}.npz'):continue
    z=np.load(f'{W}/{fn}.npz');me=bpy.data.meshes.new(fn);v,f=z['v'],z['f'];me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel());me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel());me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'));me.update(calc_edges=True);me.shade_smooth()
    me.color_attributes.new('Color','FLOAT_COLOR','POINT').data.foreach_set('color',np.c_[z['c'],np.ones(len(v))].astype('f').ravel());me.attributes.new('Roughness','FLOAT','POINT').data.foreach_set('value',z['r'])
    me.materials.append(m);s.collection.objects.link(bpy.data.objects.new(fn,me))
w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(1,.94,.88,1);w.node_tree.nodes['Background'].inputs[1].default_value=.55
def light(loc,e,z):
    l=bpy.data.lights.new('l','AREA');l.energy=e;l.size=z;o=bpy.data.objects.new('l',l);o.location=loc;o.rotation_euler=(-V(loc)).to_track_quat('-Z','Y').to_euler();s.collection.objects.link(o)
light((-3.5,-6,5.5),480,1.8);light((6,-5,1),110,4)
c=bpy.data.objects.new('c',bpy.data.cameras.new('c'));s.collection.objects.link(c);s.camera=c;c.data.type='ORTHO';c.data.ortho_scale=4.3
s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=True;s.cycles.max_bounces=3;s.view_settings.view_transform='Standard';s.render.resolution_x=s.render.resolution_y=1000
for y in yaw:
    q=math.radians(y);c.location=(math.sin(q)*9,-math.cos(q)*9,.6);c.rotation_euler=(V((0,0,0))-c.location).to_track_quat('-Z','Y').to_euler();s.render.filepath=out.replace('.png',f'_{int(y)}.png');bpy.ops.render.render(write_still=True)
