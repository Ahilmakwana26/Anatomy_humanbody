"""blender -b Heart.blend -P export_inside.py -- <npzdir> <outdir> : heart-blood.glb + heart-wire.glb"""
import bpy,sys,os,glob,numpy as np
src,out=sys.argv[-2:];s=bpy.context.scene
high=[o for o in bpy.data.collections['Heart'].objects if o.type=='MESH']
def fresh(n,v,e,f):
    me=bpy.data.meshes.new(n);me.from_pydata(v,e,f);me.update();o=bpy.data.objects.new(n,me);s.collection.objects.link(o);return o
def only(L):
    bpy.ops.object.select_all(action='DESELECT')
    for o in L:o.select_set(True)
    bpy.context.view_layer.objects.active=L[0]
area=lambda me:sum(p.area for p in me.polygons)
mat=bpy.data.materials.new('Blood');B=[]
for fn in glob.glob(src+'/*.npz'):
    z=np.load(fn);n=os.path.basename(fn)[:-4];o=fresh('Blood_'+n,z['v'].tolist(),[],z['f'].tolist());o.data.materials.append(mat);o.data.shade_smooth()
    d=o.modifiers.new('d','DECIMATE');d.ratio=min(1,4500/len(z['f']));B.append(o)
only(B);bpy.ops.export_scene.gltf(filepath=out+'/heart-blood.glb',use_selection=True,export_apply=True,export_texcoords=False)
Q=dict(Ventricles=5200,RightAtrium=1900,Aorta=2300,VenaCava=1200,PosteriorVein=650,PulmonaryVeins=1500,LeftAuricle=700);W=[]
for o in high:
    alt=os.path.join(src,'solid',o.name+'.npz')
    if os.path.exists(alt):z=np.load(alt);k=o.name;o.name=k+'_hollow';o=fresh(k,z['v'].tolist(),[],z['f'].tolist())
    for vox in (.03,.024,.02,.034,.027,.038,.042,.046,.05,.055):      # thin vessel rims can voxelise badly, so try other sizes
        only([o]);bpy.ops.object.duplicate();q=bpy.context.object;q.data.remesh_voxel_size=vox;q.data.use_remesh_fix_poles=False;bpy.ops.object.voxel_remesh()
        r=bpy.ops.object.quadriflow_remesh(mode='FACES',target_faces=Q[o.name],use_mesh_symmetry=False,seed=2);me=q.data
        uses=np.zeros(len(me.edges),int);np.add.at(uses,[l.edge_index for l in me.loops],1)
        size=np.ptp(np.array([v.co for v in me.vertices]),axis=0)/np.array(o.dimensions)
        if 'FINISHED' in r and (uses==2).mean()>.995 and size.min()>.96 and area(me)>.8*area(o.data):break
    else:raise SystemExit('quad remesh failed: '+o.name)
    print('WIRE',o.name,r,vox,len(me.polygons),len(me.edges))
    W.append(fresh('Wire_'+o.name,[tuple(v.co) for v in me.vertices],[tuple(e.vertices) for e in me.edges],[]))
only(W);bpy.ops.export_scene.gltf(filepath=out+'/heart-wire.glb',use_selection=True,use_mesh_edges=True,export_materials='NONE')
