import * as T from 'three'

/** Living-tissue shading: a physically based material with a wet surface film,
 * procedural noise for fine relief, and Fresnel reflections at grazing angles. */
export interface Tissue{
 /** Model units to noise units; keeps the grain the same size on every organ. */
 scale?:number
 /** Depth of the fine surface relief. */
 relief?:number
 /** Strength of the wet film, 0 to 1. */
 wet?:number
 /** Strength of the soft light along the silhouette. */
 rim?:number
}
const VERTEX='varying vec3 vTissue;\n'
const FRAGMENT=`varying vec3 vTissue;
uniform mat3 normalMatrix;
float tissueHash(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
// Value noise: xyz = slope, w = value from -1 to 1.
vec4 tissueNoise(vec3 x){
 vec3 i=floor(x),f=fract(x),u=f*f*f*(f*(f*6.-15.)+10.),du=30.*f*f*(f*(f-2.)+1.);
 float a=tissueHash(i),b=tissueHash(i+vec3(1,0,0)),c=tissueHash(i+vec3(0,1,0)),d=tissueHash(i+vec3(1,1,0)),
  e=tissueHash(i+vec3(0,0,1)),g=tissueHash(i+vec3(1,0,1)),h=tissueHash(i+vec3(0,1,1)),k=tissueHash(i+vec3(1,1,1));
 float k1=b-a,k2=c-a,k3=e-a,k4=a-b-c+d,k5=a-c-e+h,k6=a-b-e+g,k7=-a+b+c-d+e-g-h+k;
 return vec4(2.*du*vec3(k1+k4*u.y+k6*u.z+k7*u.y*u.z,k2+k5*u.z+k4*u.x+k7*u.z*u.x,k3+k6*u.x+k5*u.y+k7*u.x*u.y),
  2.*(a+k1*u.x+k2*u.y+k3*u.z+k4*u.x*u.y+k5*u.y*u.z+k6*u.z*u.x+k7*u.x*u.y*u.z)-1.);
}
`
const glsl=(n:number)=>n.toFixed(4)
export function tissue(source:T.MeshStandardMaterial,{scale=1,relief=.05,wet=.55,rim=.1}:Tissue={}){
 const m=new T.MeshPhysicalMaterial()
 T.MeshStandardMaterial.prototype.copy.call(m,source)
 Object.assign(m,{defines:{STANDARD:'',PHYSICAL:''}})   // copy() above resets these to the plain standard material
 m.clearcoat=wet;m.clearcoatRoughness=.29
 const before=source.onBeforeCompile,key=source.customProgramCacheKey()
 m.onBeforeCompile=(s,r)=>{
  before.call(source,s,r)
  // Sampled before the heartbeat moves the surface, so the grain stays attached to it.
  s.vertexShader=VERTEX+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>\nvTissue=position*${glsl(scale)};`)
   // Shadows are looked up at the resting position, so one shadow map serves the whole heartbeat.
   .replace('#include <worldpos_vertex>',`#include <worldpos_vertex>
#ifdef USE_SHADOWMAP
 worldPosition=modelMatrix*vec4(position,1.);
#endif`)
  s.fragmentShader=FRAGMENT+s.fragmentShader
   .replace('#include <roughnessmap_fragment>',`#include <roughnessmap_fragment>
 float tissuePixel=length(fwidth(vTissue));
 vec4 broad=tissueNoise(vTissue*4.),fine=tissueNoise(vTissue*vec3(17.,11.,17.)),grain=tissueNoise(vTissue*46.);
 // Fade each layer out before it becomes smaller than a pixel.
 fine*=1.-smoothstep(.25,.8,tissuePixel*17.);grain*=1.-smoothstep(.25,.8,tissuePixel*46.);
 roughnessFactor=clamp(roughnessFactor+.09*broad.w+.07*fine.w+.05*grain.w,.12,1.);
 diffuseColor.rgb*=1.+.05*broad.w+.035*fine.w+.03*grain.w;`)
   .replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
 vec3 tissueSlope=normalMatrix*(fine.xyz+.9*grain.xyz)*${glsl(relief)};
 normal=normalize(normal-(tissueSlope-dot(tissueSlope,normal)*normal));`)
   .replace('#include <clearcoat_normal_fragment_maps>',`#include <clearcoat_normal_fragment_maps>
 clearcoatNormal=normalize(mix(nonPerturbedNormal,normal,.65));`)
   .replace('#include <opaque_fragment>',`float tissueFresnel=pow(1.-saturate(dot(normal,geometryViewDir)),3.5);
 outgoingLight+=tissueFresnel*${glsl(rim)}*mix(diffuseColor.rgb,vec3(1.,.93,.88),.45);
 #include <opaque_fragment>`)
 }
 m.customProgramCacheKey=()=>`tissue${key}/${scale}/${relief}/${rim}`
 return m
}
