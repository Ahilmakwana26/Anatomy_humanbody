import * as T from 'three'
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'
import {MeshoptDecoder} from 'three/examples/jsm/libs/meshopt_decoder.module.js'

const loader=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
/** Loads a packed model. The packer stores rounded whole numbers plus a scale on
 * each node, so turn them back into plain coordinates in model space. */
export async function openModel(file:string){
 const {scene}=await loader.loadAsync('/models/'+file+'.glb')
 scene.updateMatrixWorld(true)
 const plain=new Map<T.BufferAttribute|T.InterleavedBufferAttribute,T.BufferAttribute>()
 const parts:(T.Mesh|T.LineSegments)[]=[]
 scene.traverse(o=>{if(o instanceof T.Mesh||o instanceof T.LineSegments)parts.push(o)})
 for(const o of parts){
  const g=new T.BufferGeometry()
  g.setIndex(o.geometry.index)
  for(const [name,a] of Object.entries(o.geometry.attributes) as [string,T.BufferAttribute][]){
   const own=name==='position'||name==='normal'
   let f=own?undefined:plain.get(a)
   if(!f){
    const n=a.itemSize,out=new Float32Array(a.count*n)
    for(let i=0;i<a.count;i++)for(let k=0;k<n;k++)out[i*n+k]=a.getComponent(i,k)
    f=new T.BufferAttribute(out,n)
    if(!own)plain.set(a,f)
   }
   g.setAttribute(name,f)
  }
  g.applyMatrix4(o.matrixWorld)
  o.geometry.dispose();o.geometry=g
 }
 scene.traverse(o=>{o.position.set(0,0,0);o.quaternion.identity();o.scale.setScalar(1);o.updateMatrix()})
 return scene
}
