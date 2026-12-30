"""Quick look: blender -b -P view.py -- <out.png> <yaw> <size> <part> [part ...]"""
import bpy,sys,os,math,numpy as np
from mathutils import Vector as V
out,yaw,size,*parts=sys.argv[sys.argv.index('--')+1:];P=os.path.join(os.path.dirname(os.path.abspath(__file__)),'parts')
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
m=bpy.data.materials.new('t');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];a=m.node_tree.nodes.new('ShaderNodeAttribute');a.attribute_name='Color';m.node_tree.links.new(a.outputs[0],b.inputs[0]);b.inputs['Roughness'].default_value=.42;b.inputs['Coat Weight'].default_value=.3;b.inputs['Coat Roughness'].default_value=.3
lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def add(n,v,f,c):
    me=bpy.data.meshes.new(n);me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel().astype('f'));me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel().astype('i'));me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'));me.update(calc_edges=True);me.validate();me.shade_smooth()
    me.color_attributes.new('Color','FLOAT_COLOR','POINT').data.foreach_set('color',np.c_[lin(c),np.ones(len(c))].astype('f').ravel());me.materials.append(m);s.collection.objects.link(bpy.data.objects.new(n,me))
for n in parts:
    if n=='tree':
        z=np.load(P+'/tree_mesh.npz')
        for k in ('Airways','Arteries','Veins'):add(k,z[k+'_v'],z[k+'_f'],z[k+'_c'])
    else:z=np.load(f'{P}/{n}.npz');add(n,z['v'],z['f'],z['c'])
w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(1,.94,.9,1);w.node_tree.nodes['Background'].inputs[1].default_value=.55
for l,e,z in (((-3.5,-6,5.5),420,1.6),((6,-5,1),90,4),((5,4,4),260,2)):
    d=bpy.data.lights.new('l','AREA');d.energy=e;d.size=z;o=bpy.data.objects.new('l',d);o.location=l;o.rotation_euler=(-V(l)).to_track_quat('-Z','Y').to_euler();s.collection.objects.link(o)
c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=4.3;o=bpy.data.objects.new('c',c);q=math.radians(float(yaw));o.location=(-math.sin(q)*10,-math.cos(q)*10,.1);o.rotation_euler=(V((0,0,.05))-o.location).to_track_quat('-Z','Y').to_euler();s.collection.objects.link(o);s.camera=o
s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=True;s.render.threads_mode='FIXED';s.render.threads=5;s.view_settings.view_transform='Standard';s.render.resolution_x=s.render.resolution_y=int(size);s.render.filepath=os.path.abspath(out);bpy.ops.render.render(write_still=True)
