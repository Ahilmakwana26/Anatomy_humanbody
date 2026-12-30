// Shrinks finished models for the web: node tools/pack-models.mjs [organ ...]
// Reads blender/<organ>/export/*.glb, writes public/models/*.glb. Names, parts and triangles are kept.
import {readdirSync,statSync,existsSync} from 'node:fs'
import {NodeIO} from '@gltf-transform/core'
import {ALL_EXTENSIONS,EXTMeshoptCompression} from '@gltf-transform/extensions'
import {quantize,reorder,textureCompress,weld} from '@gltf-transform/functions'
import {MeshoptEncoder,MeshoptDecoder} from 'meshoptimizer'
import sharp from 'sharp'
await MeshoptEncoder.ready;await MeshoptDecoder.ready
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder':MeshoptEncoder,'meshopt.decoder':MeshoptDecoder})
const organs=process.argv.slice(2),all=readdirSync('blender').filter(d=>existsSync(`blender/${d}/export`))
const mb=n=>(n/1e6).toFixed(2)+' MB'
for(const organ of organs.length?organs:all)for(const file of readdirSync(`blender/${organ}/export`).filter(f=>f.endsWith('.glb'))){
 const from=`blender/${organ}/export/${file}`,to=`public/models/${file}`,doc=await io.read(from)
 await doc.transform(
  weld(),
  textureCompress({encoder:sharp,targetFormat:'webp',slots:/baseColor/,quality:82,effort:80}),
  // Normal maps show blocky shine if squeezed harder than this.
  textureCompress({encoder:sharp,targetFormat:'webp',slots:/normal/,quality:90,effort:80}),
  reorder({encoder:MeshoptEncoder,target:'size'}),
  quantize({quantizePosition:14,quantizeNormal:10,quantizeTexcoord:14,quantizeColor:8}))
 doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.QUANTIZE})
 await io.write(to,doc)
 console.log(file.padEnd(20),mb(statSync(from).size),'->',mb(statSync(to).size),'  textures',doc.getRoot().listTextures().map(t=>mb(t.getImage().byteLength)).join(' '))
}
