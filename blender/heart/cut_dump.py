"""blender -b Heart.blend -P cut_dump.py -- <workdir> : sculpted surface -> ext.npz (layout units)"""
import bpy,sys,os,numpy as np
out=sys.argv[-1];R={}
for o in bpy.data.collections['Heart'].objects:
    if o.type!='MESH':continue
    me=o.data;n=len(me.vertices);g=lambda a,k,d:(lambda q:(a.foreach_get(k,q),q.reshape(-1,d))[1])(np.empty(n*d,'f'))
    v=g(me.vertices,'co',3);N=g(me.vertex_normals,'vector',3);c=g(me.color_attributes['Color'].data,'color',4)[:,:3];ao=g(me.attributes['AO'].data,'value',1)
    c=c*(np.array([.30,.13,.17])*(1-ao)+np.array([.86,.83,.85])*ao)
    R[o.name+'_v']=np.stack([v[:,0]/.4133+5,v[:,1]/.4133+5,5-v[:,2]/.4133],1).astype('f');R[o.name+'_n']=np.stack([N[:,0],N[:,1],-N[:,2]],1).astype('f');R[o.name+'_c']=c.astype('f');print('EXT',o.name,n)
np.savez(os.path.join(out,'ext.npz'),**R)
