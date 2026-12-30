"""blender -b Heart.blend -P export_glb.py -- <1|2>   bakes a light mesh + 2048 colour/normal maps for one texture set
   blender -b -P export_glb.py -- join              merges both sets into Heart.glb"""
import bpy,os,sys,time
HERE=os.path.dirname(os.path.abspath(__file__));arg=sys.argv[-1];tmp=lambda k:os.path.join(HERE,'draft',f'set{k}.glb')
if arg=='join':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for k in '12':bpy.ops.import_scene.gltf(filepath=tmp(k))
    bpy.ops.export_scene.gltf(filepath=os.path.join(HERE,'Heart.glb'),export_image_format='AUTO',export_vertex_color='NONE')
    n=0
    for o in bpy.context.scene.objects:
        if o.type=='MESH':n+=len(o.data.polygons);print('LOW',o.name,len(o.data.polygons))
    print('LOW TOTAL',n);sys.exit()
SETS={'1':['Ventricles'],'2':['Aorta','VenaCava','PosteriorVein','PulmonaryVeins','RightAtrium','LeftAuricle']}
TRIS=dict(Ventricles=90000,Aorta=26000,VenaCava=14000,PosteriorVein=7000,PulmonaryVeins=16000,RightAtrium=36000,LeftAuricle=9000)
s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=6
hi=bpy.data.materials['MAT_Heart_Tissue'];nt=hi.node_tree;p=nt.nodes['Principled BSDF']
N=2048;img={k:bpy.data.images.new(f'Heart_{arg}_{k}',N,N,is_data=k=='Normal') for k in ('Color','Normal')}
m=bpy.data.materials.new('MAT_Heart_'+('Ventricles' if arg=='1' else 'Vessels'));m.use_nodes=True;q=m.node_tree;P=q.nodes['Principled BSDF'];P.inputs['Roughness'].default_value=.56
tx={k:q.nodes.new('ShaderNodeTexImage') for k in img}
for k in tx:tx[k].image=img[k]
low=[];bpy.ops.object.select_all(action='DESELECT')
for n in SETS[arg]:
    h=bpy.data.objects[n];l=h.copy();l.data=h.data.copy();l.name=n+'_low';l.parent=None;bpy.data.collections['Heart'].objects.link(l)
    d=l.modifiers.new('D','DECIMATE');d.ratio=TRIS[n]/len(h.data.polygons)
    dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(l.evaluated_get(dg));l.modifiers.clear();l.data=me
    for a in list(me.color_attributes):me.color_attributes.remove(a)
    for a in ('Roughness','AO'):
        if a in me.attributes:me.attributes.remove(me.attributes[a])
    me.materials.clear();me.materials.append(m);me.shade_smooth();low.append((h,l))
for h,l in low:l.select_set(True)
bpy.context.view_layer.objects.active=low[0][1]
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.35,island_margin=.002,area_weight=.6);bpy.ops.object.mode_set(mode='OBJECT');print('UV',time.process_time())
s.render.bake.target='IMAGE_TEXTURES';s.render.bake.margin=10;s.render.bake.use_selected_to_active=True;s.render.bake.cage_extrusion=.02;s.render.bake.max_ray_distance=.05;s.render.bake.use_clear=False
em=nt.nodes.new('ShaderNodeEmission');out=nt.nodes['Material Output'];col=p.inputs['Base Color'].links[0].from_socket;nt.links.new(col,em.inputs[0])
for k,t in (('Color','EMIT'),('Normal','NORMAL')):
    nt.links.new((em if t=='EMIT' else p).outputs[0],out.inputs['Surface']);q.nodes.active=tx[k];s.cycles.samples=4
    if k=='Normal':img[k].generated_color=(.5,.5,1,1)
    for h,l in low:
        bpy.ops.object.select_all(action='DESELECT');h.select_set(True);l.select_set(True);bpy.context.view_layer.objects.active=l
        bpy.ops.object.bake(type=t)
    img[k].filepath_raw=os.path.join(HERE,'draft',img[k].name+'.png');img[k].file_format='PNG';img[k].save()
q.links.new(tx['Color'].outputs[0],P.inputs['Base Color']);nm=q.nodes.new('ShaderNodeNormalMap');q.links.new(tx['Normal'].outputs[0],nm.inputs['Color']);q.links.new(nm.outputs[0],P.inputs['Normal'])
bpy.ops.object.select_all(action='DESELECT')
for h,l in low:h.name+='_high';l.name=h.name[:-5];l.select_set(True)
bpy.ops.export_scene.gltf(filepath=tmp(arg),use_selection=True,export_vertex_color='NONE',export_tangents=False);print('DONE',arg,time.process_time())
