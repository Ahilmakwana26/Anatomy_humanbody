import * as T from 'three'

/** Shared breath, 0 = breathed out, 1 = breathed in. */
export const breath={value:0}
// The ribs swing outward and forward while the diaphragm pulls the base down. The windpipe stays put.
const GLSL=`uniform float uBreath;
vec3 breathe(vec3 p){
 float w=1.-smoothstep(-1.,1.4,p.y);
 p.x*=1.+.062*uBreath*w;p.z+=(p.z+.95)*.075*uBreath*w;p.y-=.15*uBreath*w*w;
 return p;
}
`
export function breathing<M extends T.Material>(m:M):M{
 m.onBeforeCompile=s=>{
  s.uniforms.uBreath=breath
  s.vertexShader=GLSL+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\ntransformed=breathe(transformed);')
 }
 m.customProgramCacheKey=()=>'breath'
 return m
}
/** Clear shell: nearly invisible face-on, brighter along the outline. */
export function shell(){
 const m=breathing(new T.MeshStandardMaterial({color:0xe39a90,roughness:.35,transparent:true,opacity:.3,depthWrite:false})),before=m.onBeforeCompile
 m.onBeforeCompile=(s,r)=>{
  before.call(m,s,r)
  s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>','diffuseColor.a*=mix(.22,2.1,pow(1.-abs(dot(normal,geometryViewDir)),2.2));\n#include <opaque_fragment>')
 }
 m.customProgramCacheKey=()=>'shell'
 return m
}
let phase=0
const ease=(t:number)=>t*t*(3-2*t)
/** Calm breathing: a shorter breath in, a longer breath out, then a brief rest. */
export function tickBreath(dt:number,perMinute=14){
 phase=(phase+dt*perMinute/60)%1
 breath.value=phase<.4?ease(phase/.4):phase<.88?1-ease((phase-.4)/.48):0
}
/** Lets the air out when breathing is switched off. Returns false once at rest. */
export function settleBreath(dt:number){
 phase=0;breath.value=Math.max(0,breath.value-dt*1.6)
 return breath.value>0
}
