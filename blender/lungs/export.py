"""Bakes light meshes with colour/normal maps -> export/<file>.glb
blender -b -P export.py -- outside|cut|tree [texture size]"""
import bpy,sys,os,time,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));P=os.path.join(HERE,'parts');X=os.path.join(HERE,'export');os.makedirs(X,exist_ok=True)
job,*rest=sys.argv[sys.argv.index('--')+1:];N=int(rest[0]) if rest else 4096;t0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine='CYCLES';s.render.threads_mode='FIXED';s.render.threads=6
lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def mesh(n,v,f,c=None,kind='FLOAT_COLOR'):
    me=bpy.data.meshes.new(n);me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel().astype('f'));me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel().astype('i'));me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'));me.update(calc_edges=True);me.validate();me.shade_smooth()
    if c is not None:me.color_attributes.new('Color',kind,'POINT').data.foreach_set('color',np.c_[lin(c),np.ones(len(c))].astype('f').ravel())
    o=bpy.data.objects.new(n,me);s.collection.objects.link(o);return o
def pick(*o):
    bpy.ops.object.select_all(action='DESELECT')
    for a in o:a.select_set(True)
    bpy.context.view_layer.objects.active=o[-1]
def out(name,obs,**k):
    pick(*obs);f=os.path.join(X,name);bpy.ops.export_scene.gltf(filepath=f,use_selection=True,**k);print('DONE',name,sum(len(o.data.polygons) for o in obs),'faces',os.path.getsize(f)//1000,'KB',round(time.time()-t0))
if job=='tree':
    z=np.load(P+'/tree_mesh.npz');m=bpy.data.materials.new('Tree');m.use_nodes=True;a=m.node_tree.nodes.new('ShaderNodeVertexColor');a.layer_name='Color';b=m.node_tree.nodes['Principled BSDF'];m.node_tree.links.new(a.outputs[0],b.inputs[0]);b.inputs['Roughness'].default_value=.42;L=[]
    for k in ('Airways','Arteries','Veins'):o=mesh(k,z[k+'_v'],z[k+'_f'],z[k+'_c']);o.data.materials.append(m);L.append(o)
    out('lungs-tree.glb',L,export_texcoords=False,export_vertex_color='MATERIAL');sys.exit()
SETS=dict(outside=dict(RightUpper=17000,RightMiddle=12000,RightLower=19000,LeftUpper=21000,LeftLower=19000,Trachea=22000,Artery=1800,Vein=2400),cut=dict(RightUpper_cut=20000,RightMiddle_cut=9000,RightLower_cut=24000,LeftUpper_cut=21000,LeftLower_cut=22000))[job]
hi=bpy.data.materials.new('high');hi.use_nodes=True;nt=hi.node_tree;A=nt.nodes;p=A['Principled BSDF'];end=A['Material Output']
at=A.new('ShaderNodeAttribute');at.attribute_name='Color';ao=A.new('ShaderNodeAmbientOcclusion');ao.samples=24;ao.inputs['Distance'].default_value=.16;ao.only_local=job!='cut'
tone=A.new('ShaderNodeMix');tone.data_type='RGBA';tone.inputs[6].default_value=(.42,.17,.18,1);tone.inputs[7].default_value=(1,1,1,1);nt.links.new(ao.outputs['AO'],tone.inputs[0])
mu=A.new('ShaderNodeMix');mu.data_type='RGBA';mu.blend_type='MULTIPLY';mu.inputs[0].default_value=1;nt.links.new(at.outputs['Color'],mu.inputs[6]);nt.links.new(tone.outputs[2],mu.inputs[7]);em=A.new('ShaderNodeEmission');nt.links.new(mu.outputs[2],em.inputs[0])
img={k:bpy.data.images.new('Lungs_'+job+'_'+k,N,N,is_data=k=='Normal') for k in ('Color','Normal')};img['Normal'].generated_color=(.5,.5,1,1)
m=bpy.data.materials.new('Lungs_'+job);m.use_nodes=True;q=m.node_tree;B=q.nodes['Principled BSDF'];B.inputs['Roughness'].default_value=.44;tx={k:q.nodes.new('ShaderNodeTexImage') for k in img}
for k in tx:tx[k].image=img[k]
pairs=[]
for n,tris in SETS.items():
    z=np.load(f'{P}/{n}.npz');h=mesh(n+'_high',z['v'],z['f'],z['c']);h.data.materials.append(hi);l=mesh(n,z['v'],z['f']);d=l.modifiers.new('D','DECIMATE');d.ratio=min(1,tris/len(z['f']))
    lo=bpy.data.meshes.new_from_object(l.evaluated_get(bpy.context.evaluated_depsgraph_get()));l.modifiers.clear();l.data=lo;lo.name=n;lo.materials.append(m);lo.shade_smooth();pairs.append((h,l))
L=[l for _,l in pairs];pick(*L);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.35,island_margin=.0015,area_weight=.6);bpy.ops.object.mode_set(mode='OBJECT');print('UV',round(time.time()-t0),flush=True)
b=s.render.bake;b.target='IMAGE_TEXTURES';b.margin=8;b.use_selected_to_active=True;b.cage_extrusion=.012;b.max_ray_distance=.03;b.use_clear=False
for k,t in (('Color','EMIT'),('Normal','NORMAL')):
    nt.links.new((em if t=='EMIT' else p).outputs[0],end.inputs['Surface']);q.nodes.active=tx[k];s.cycles.samples=4 if t=='EMIT' else 2
    for h,l in pairs:
        for a,c in pairs:a.hide_render=c.hide_render=not(a is h)
        pick(h,l);bpy.ops.object.bake(type=t)
    img[k].filepath_raw=f'{P}/{img[k].name}.png';img[k].file_format='PNG';img[k].save();print(k,round(time.time()-t0),flush=True)
q.links.new(tx['Color'].outputs[0],B.inputs['Base Color']);nm=q.nodes.new('ShaderNodeNormalMap');q.links.new(tx['Normal'].outputs[0],nm.inputs['Color']);q.links.new(nm.outputs[0],B.inputs['Normal'])
out('lungs.glb' if job=='outside' else 'lungs-cut.glb',L,export_image_format='AUTO',export_vertex_color='NONE')
if job=='outside':
    # editable master: full-detail sculpt plus the light version
    for h,_ in pairs:h.hide_render=False;h.hide_set(False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE,'Lungs.blend'),compress=True)
