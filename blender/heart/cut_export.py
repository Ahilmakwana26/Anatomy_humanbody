"""blender -b -P cut_export.py -- <workdir> <out.glb> [texture size]   light mesh + baked colour/normal maps"""
import bpy,sys,os,time,numpy as np
from mathutils.kdtree import KDTree
W,OUT,*rest=sys.argv[sys.argv.index('--')+1:];N=int(rest[0]) if rest else 4096;t0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine='CYCLES';s.render.threads_mode='FIXED';s.render.threads=10
hi=bpy.data.materials.new('high');hi.use_nodes=True;nt=hi.node_tree;A=nt.nodes;p=A['Principled BSDF'];out=A['Material Output']
def attr(n):q=A.new('ShaderNodeAttribute');q.attribute_name=n;return q
# occlusion darkens only the carved inside; the outer colour already carries it
ao=A.new('ShaderNodeAmbientOcclusion');ao.samples=24;ao.inputs['Distance'].default_value=.42
tone=A.new('ShaderNodeMix');tone.data_type='RGBA';tone.inputs[6].default_value=(.34,.13,.15,1);tone.inputs[7].default_value=(1,1,1,1);nt.links.new(ao.outputs['AO'],tone.inputs[0])
sw=A.new('ShaderNodeMix');sw.data_type='RGBA';sw.inputs[6].default_value=(1,1,1,1);nt.links.new(attr('Inside').outputs['Fac'],sw.inputs[0]);nt.links.new(tone.outputs[2],sw.inputs[7])
mu=A.new('ShaderNodeMix');mu.data_type='RGBA';mu.blend_type='MULTIPLY';mu.inputs[0].default_value=1;nt.links.new(attr('Color').outputs['Color'],mu.inputs[6]);nt.links.new(sw.outputs[2],mu.inputs[7])
em=A.new('ShaderNodeEmission');nt.links.new(mu.outputs[2],em.inputs[0])
img={k:bpy.data.images.new('HeartCut_'+k,N,N,is_data=k=='Normal') for k in ('Color','Normal')};img['Normal'].generated_color=(.5,.5,1,1)
m=bpy.data.materials.new('bake');m.use_nodes=True;q=m.node_tree;P=q.nodes['Principled BSDF'];P.inputs['Roughness'].default_value=.45
tx={k:q.nodes.new('ShaderNodeTexImage') for k in img}
for k in tx:tx[k].image=img[k]
pairs=[]
for fn,tris in (('cut',110000),('valves',26000)):
    z=np.load(f'{W}/{fn}.npz');v,f=z['v'],z['f'];me=bpy.data.meshes.new(fn+'_high');me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel());me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel());me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'));me.update(calc_edges=True);me.shade_smooth()
    h=bpy.data.objects.new(fn+'_high',me);s.collection.objects.link(h);l=h.copy();l.data=me.copy();l.name='Cut_'+fn;s.collection.objects.link(l)
    me.attributes.new('Color','FLOAT_COLOR','POINT').data.foreach_set('color',np.c_[z['c'],np.ones(len(v))].astype('f').ravel())
    ins=(z['l']>0) if fn=='cut' else np.ones(len(v));me.attributes.new('Inside','FLOAT','POINT').data.foreach_set('value',ins.astype('f'));me.materials.append(hi)
    d=l.modifiers.new('D','DECIMATE');d.ratio=tris/len(f)
    # keep full detail along label borders so highlighted regions have clean edges
    lb=z['l'][f];mixed=np.unique(f[(lb[:,0]!=lb[:,1])|(lb[:,1]!=lb[:,2])]);w=np.ones(len(v));w[mixed]=0
    gr=l.vertex_groups.new(name='free');gr.add(np.where(w>0)[0].tolist(),1.,'REPLACE');gr.add(mixed.tolist(),0.,'REPLACE');d.vertex_group='free';d.vertex_group_factor=50
    lo=bpy.data.meshes.new_from_object(l.evaluated_get(bpy.context.evaluated_depsgraph_get()));l.modifiers.clear();l.data=lo;lo.materials.clear();lo.materials.append(m);lo.shade_smooth()
    pairs.append((h,l,z))
def pick(*o):
    bpy.ops.object.select_all(action='DESELECT')
    for a in o:a.select_set(True)
    bpy.context.view_layer.objects.active=o[-1]
pick(*[l for _,l,_ in pairs]);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.35,island_margin=.0015,area_weight=.6);bpy.ops.object.mode_set(mode='OBJECT');print('UV',round(time.time()-t0),flush=True)
b=s.render.bake;b.target='IMAGE_TEXTURES';b.margin=8;b.use_selected_to_active=True;b.cage_extrusion=.012;b.max_ray_distance=.03;b.use_clear=False
for k,t in (('Color','EMIT'),('Normal','NORMAL')):
    nt.links.new((em if t=='EMIT' else p).outputs[0],out.inputs['Surface']);q.nodes.active=tx[k];s.cycles.samples=2
    for h,l,_ in pairs:
        for a,c,_ in pairs:a.hide_render=c.hide_render=not(a is h)
        pick(h,l);bpy.ops.object.bake(type=t)
    img[k].filepath_raw=f'{W}/{img[k].name}.png';img[k].file_format='PNG';img[k].save();print(k,round(time.time()-t0),flush=True)
q.links.new(tx['Color'].outputs[0],P.inputs['Base Color']);nm=q.nodes.new('ShaderNodeNormalMap');q.links.new(tx['Normal'].outputs[0],nm.inputs['Color']);q.links.new(nm.outputs[0],P.inputs['Normal'])
for h,l,z in pairs:            # one material slot per teaching part, all sharing the same maps
    kd=KDTree(len(z['v']));[kd.insert(c,i) for i,c in enumerate(z['v'].tolist())];kd.balance();lo=l.data;lo.materials.clear()
    for n in z['names']:c=m.copy();c.name='CUT_'+str(n);lo.materials.append(c)
    for f in lo.polygons:f.material_index=int(z['l'][kd.find(f.center)[1]])
    for i,n in enumerate(z['names']):
        c=[f.center for f in lo.polygons if f.material_index==i];print('PART',round(time.time()-t0),n,len(c),np.round(np.mean(c,0),2) if c else '')
pick(*[l for _,l,_ in pairs]);bpy.ops.export_scene.gltf(filepath=OUT,use_selection=True,export_image_format='JPEG',export_image_quality=86,export_vertex_color='NONE');print('DONE',os.path.getsize(OUT)//1000,'KB',round(time.time()-t0))
