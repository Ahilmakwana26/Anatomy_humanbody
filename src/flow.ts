import * as T from 'three'

export type Blood='all'|'poor'|'rich'
export const BLUE=0x4a6fb5,RED=0xd23a2c
// Shared heartbeat. x = ventricles squeezing, y = atria squeezing.
export const pulse={value:new T.Vector2()}
const GLSL=`uniform vec2 uPulse;
vec3 heartBeat(vec3 p){
 float w=1.-smoothstep(-.35,.5,p.y),a=(p.y-.1)/.34;
 p.xz=mix(p.xz,vec2(.05,.12),uPulse.x*.085*w+uPulse.y*.03*exp(-a*a));
 p.y+=uPulse.x*.07*(1.-smoothstep(-1.6,.3,p.y));
 return p;
}
`
/** Makes any material follow the heartbeat, so every layer moves together. */
export function beating<M extends T.Material>(m:M,inset=0):M{
 m.onBeforeCompile=s=>{
  s.uniforms.uPulse=pulse
  s.vertexShader=GLSL+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\ntransformed=heartBeat(transformed'+(inset?`-normal*${inset.toFixed(3)}`:'')+');')
 }
 m.customProgramCacheKey=()=>'beat'+inset
 return m
}
const smooth=(a:number,b:number,x:number)=>{const t=Math.min(1,Math.max(0,(x-a)/(b-a)));return t*t*(3-2*t)}
function beatPoint(p:T.Vector3){
 const w=1-smooth(-.35,.5,p.y),a=(p.y-.1)/.34,k=pulse.value.x*.085*w+pulse.value.y*.03*Math.exp(-a*a)
 p.x+=(.05-p.x)*k;p.z+=(.12-p.z)*k;p.y+=pulse.value.x*.07*(1-smooth(-1.6,.3,p.y))
}

// Knots are x, depth, row, radius on the 10 x 10 drawing grid used to sculpt the heart.
type Knot=[number,number,number,number]
const K=.4133,at=(x:number,d:number,r:number)=>new T.Vector3((x-5)*K,(5-r)*K,(5-d)*K)
const cava:Knot[]=[[3.58,4.18,2.8,.26],[3.35,4.4,3.6,.3],[3.35,4.6,4.4,.36]]
const right:{seg:number,k:Knot[]}[]=[
 {seg:1,k:[[3.4,4.95,4.95,.48],[3.5,4.55,5.3,.36]]},
 {seg:2,k:[[3.68,4.28,5.58,.3],[3.95,3.75,6.3,.6],[4.55,3.74,7.4,.52],[4.85,3.5,6.4,.44],[5.05,3.4,5.4,.34]]}]
const left:{seg:number,k:Knot[]}[]=[
 {seg:5,k:[[6.05,5.45,4.4,.42]]},
 {seg:6,k:[[6.13,5.35,4.98,.3],[6.4,5.1,6.1,.58],[6.2,4.85,7.7,.42],[5.95,4.9,6.5,.46],[5.5,4.7,5.35,.27]]}]
const rise:Knot[]=[[5.05,4.52,4.68,.26],[4.78,4.4,4.2,.3],[4.66,4.2,3.5,.32],[4.68,4.1,2.95,.34],[4.78,4.1,2.5,.33]]
const poorIn:Knot[][]=[
 [[3.39,3.8,.72,.12],[3.54,3.9,1.25,.13],[3.66,4,1.75,.19],[3.7,4.05,2.2,.23],...cava],
 [[4.46,3.28,1.12,.1],[4.2,3.55,1.45,.11],[3.95,3.85,1.8,.14],[3.7,4.05,2.3,.22],...cava],
 [[2.5,3.9,2.1,.15],[2.85,4.05,1.95,.14],[3.2,4.13,1.94,.14],[3.58,4.12,2.25,.2],...cava],
 [[3.95,4.95,.5,.12],[4.17,5.1,1.2,.16],[4.4,5.35,2,.22],[4.4,5.65,2.8,.26],[4.2,5.92,3.5,.29],[3.95,5.8,4.3,.36]]]
const poorOut:Knot[][]=[
 [[5.42,3.76,4.5,.3],[5.4,3.82,4.05,.36],[5.66,3.95,3.36,.3],[6.1,4.25,2.95,.24],[6.7,4.55,2.74,.18],[7.3,4.75,2.68,.16],[7.9,4.88,2.67,.16]],
 [[5.42,3.76,4.5,.3],[5.4,3.82,4.05,.36],[5.62,3.95,3.4,.3],[5.95,4.25,3.05,.22],[6.45,5.05,3.02,.17],[7.1,5.42,3.18,.13],[7.83,5.53,3.25,.13]]]
const richIn:Knot[][]=[
 [[7.86,6.3,3.68,.1],[7.1,6.12,3.6,.11],[6.5,5.85,3.65,.15],[6,5.6,4.05,.28]],
 [[7.58,7,4,.12],[7.3,6.72,4.1,.12],[7.02,6.45,4.3,.15],[6.5,5.95,4.5,.24]]]
const arch:Knot[]=[[5.05,4.25,2.02,.31],[5.45,4.62,1.7,.27]]
const down:Knot[]=[...rise,...arch,[5.8,5.1,1.58,.25],[6.1,5.7,1.7,.25],[6.2,6.2,2.1,.27],[6.12,6.4,2.6,.28],[5.9,6.45,3.1,.27],[5.6,6.42,3.5,.25]]
const richOut:Knot[][]=[down,down,down,
 [...rise,[4.78,4.25,1.8,.17],[4.62,4.3,1.35,.12],[4.45,4.35,.9,.11],[4.36,4.37,.48,.11]],
 [...rise,[5.05,4.35,1.95,.26],[5.27,4.65,1.55,.16],[5.28,4.76,1,.1],[5.27,4.78,.45,.1]],
 [...rise,...arch,[5.72,5.1,1.45,.15],[5.77,5.27,.9,.1],[5.78,5.29,.4,.1]],
 [...rise,...arch,[5.8,5.15,1.6,.2],[6.05,5.6,1.45,.14],[6.16,5.77,.95,.1],[6.24,5.86,.48,.1]]]

interface Route{p:T.Vector3[],r:Float32Array,d:Float32Array,seg:Uint8Array,rich:boolean,length:number,inlet:number,apex:number,outlet:number}
const STEP=14
function route(parts:{seg:number,k:Knot[]}[],rich:boolean):Route{
 const knots=parts.flatMap(q=>q.k.map(k=>({k,seg:q.seg})))
 const curve=new T.CatmullRomCurve3(knots.map(({k})=>at(k[0],k[1],k[2])),false,'centripetal')
 const n=(knots.length-1)*STEP,p=curve.getPoints(n),r=new Float32Array(n+1),d=new Float32Array(n+1),seg=new Uint8Array(n+1)
 for(let i=0;i<=n;i++){
  const a=Math.min(Math.floor(i/STEP),knots.length-2),t=i/STEP-a
  r[i]=T.MathUtils.lerp(knots[a].k[3],knots[a+1].k[3],t)*K
  seg[i]=knots[i===n?a+1:a].seg;d[i]=i?d[i-1]+p[i].distanceTo(p[i-1]):0
 }
 const first=(s:number)=>knots.findIndex(q=>q.seg===s)
 const v=first(rich?6:2)
 return {p,r,d,seg,rich,length:d[n],inlet:d[v*STEP],apex:d[(v+2)*STEP],outlet:d[first(rich?7:3)*STEP]}
}
const routes=[
 ...poorIn.flatMap(a=>poorOut.map(b=>route([{seg:0,k:a},...right,{seg:3,k:b}],false))),
 ...richOut.flatMap(b=>richIn.map(a=>route([{seg:4,k:a},...left,{seg:7,k:b}],true)))]
const poor=routes.filter(q=>!q.rich),rich=routes.filter(q=>q.rich)

const chambers:Record<string,{seg:number,rich:boolean,kind?:'v'|'a'}>={
 VenaCava:{seg:0,rich:false},RightAtrium:{seg:1,rich:false,kind:'a'},RightVentricle:{seg:2,rich:false,kind:'v'},PulmonaryArtery:{seg:3,rich:false},
 PulmonaryVeins:{seg:4,rich:true},LeftAtrium:{seg:5,rich:true,kind:'a'},LeftVentricle:{seg:6,rich:true,kind:'v'},Aorta:{seg:7,rich:true}}

/** Leaflets hinged on a ring. */
function valve(center:T.Vector3,dir:T.Vector3,radius:number,cusps:number){
 const g=new T.Group(),mat=new T.MeshStandardMaterial({color:0xffd27a,roughness:.5,side:T.DoubleSide,emissive:0x8a5a10,emissiveIntensity:.45}),hinges:T.Group[]=[]
 g.add(new T.Mesh(new T.TorusGeometry(radius,radius*.09,8,40),mat))
 const N=8,span=Math.PI*2/cusps
 for(let c=0;c<cusps;c++){
  const pos:number[]=[],index:number[]=[],hinge=new T.Group(),turn=new T.Group()
  const reach=radius*Math.cos(span/2)                       // hinge line = chord of this leaflet
  for(let i=0;i<=N;i++)for(let j=0;j<=N;j++){
   const s=i/N,a=(j/N-.5)*span,x=radius*Math.cos(a)*(1-s),y=radius*Math.sin(a)*(1-s)
   pos.push(x-reach,y,Math.sin(s*Math.PI)*radius*.16)
   if(i<N&&j<N){const q=i*(N+1)+j;index.push(q,q+1,q+N+1,q+1,q+N+2,q+N+1)}
  }
  const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setIndex(index);geo.computeVertexNormals()
  hinge.add(new T.Mesh(geo,mat));hinge.position.x=reach;turn.add(hinge);turn.rotation.z=c*span;g.add(turn);hinges.push(hinge)
 }
 g.position.copy(center);g.quaternion.setFromUnitVectors(new T.Vector3(0,0,1),dir.normalize())
 const home=center.clone()
 return {g,mat,open(v:number){for(const h of hinges)h.rotation.y=v*1.2;g.position.copy(home);beatPoint(g.position)}}
}

const CELLS=1100
export function createInside(bloodScene:T.Object3D,wireScene:T.Object3D){
 const group=new T.Group(),pools=new T.Group(),lines=new T.Group();group.visible=false;group.add(pools,lines)
 const vessels:{mesh:T.Mesh<T.BufferGeometry,T.MeshStandardMaterial>,seg:number,rich:boolean,kind?:string}[]=[]
 bloodScene.traverse(o=>{
  if(!(o instanceof T.Mesh))return
  const spec=chambers[o.name.replace('Blood_','')];if(!spec)return
  const geo=(o.geometry as T.BufferGeometry).clone();geo.computeBoundingBox()
  const mid=geo.boundingBox!.getCenter(new T.Vector3())
  const mat=new T.MeshStandardMaterial({color:spec.rich?RED:BLUE,roughness:.35,transparent:true,opacity:.3,depthWrite:false})
  if(spec.kind)geo.translate(-mid.x,-mid.y,-mid.z);else beating(mat)
  const mesh=new T.Mesh(geo,mat);if(spec.kind)mesh.position.copy(mid)
  mesh.userData.mid=mid;mesh.renderOrder=2;pools.add(mesh);vessels.push({mesh,...spec})
 })
 // Wire mesh, split with the same rules as the surface so parts can be highlighted.
 const wires:{name:string,rich:boolean,front:T.LineSegments<T.BufferGeometry,T.LineBasicMaterial>,back:T.LineSegments<T.BufferGeometry,T.LineBasicMaterial>}[]=[]
 wireScene.traverse(o=>{
  if(!(o instanceof T.LineSegments))return
  const base=o.name.replace('Wire_',''),p=o.geometry.attributes.position,idx=o.geometry.index!,bins:Record<string,number[]>={}
  for(let i=0;i<idx.count;i+=2){
   const a=idx.getX(i),b=idx.getX(i+1)
   ;(bins[region(base,(p.getX(a)+p.getX(b))/2,(p.getY(a)+p.getY(b))/2,(p.getZ(a)+p.getZ(b))/2)]??=[]).push(a,b)
  }
  for(const [name,index] of Object.entries(bins)){
   const geo=new T.BufferGeometry();geo.setAttribute('position',p);geo.setIndex(index)
   const isRich=/^(ascending|arch|descending|left|LeftAuricle|PulmonaryVeins)$/.test(name)
   const mat=()=>beating(new T.LineBasicMaterial({color:isRich?0xb5341f:0x3f5c9c,transparent:true,depthWrite:false}))
   const front=new T.LineSegments(geo,mat()),back=new T.LineSegments(geo,mat());back.material.depthTest=false
   front.renderOrder=4;back.renderOrder=3;lines.add(back,front);wires.push({name,rich:isRich,front,back})
  }
 })
 // Red blood cells: small biconcave discs.
 const outline=[[0,.28],[.6,.56],[.92,.46],[1,0],[.92,-.46],[.6,-.56],[0,-.28]].map(([x,y])=>new T.Vector2(x,y*.55))
 const cellMat=new T.MeshStandardMaterial({roughness:.38,emissiveIntensity:.25,emissive:0x331111}),cellGeo=new T.LatheGeometry(outline.reverse(),9)
 const cells=new T.InstancedMesh(cellGeo,cellMat,CELLS);cells.frustumCulled=false;group.add(cells)
 const state=Array.from({length:CELLS},(_,i)=>{
  const pool=i%2?rich:poor,q=pool[(i>>1)%pool.length],a=Math.random()*Math.PI*2,m=Math.sqrt(Math.random())*.82
  return {q,s:Math.random()*q.length,i:0,ox:Math.cos(a)*m,oy:Math.sin(a)*m,rate:.8+Math.random()*.4,rot:new T.Euler(Math.random()*6,Math.random()*6,0),spin:.5+Math.random()*1.6,size:.019+Math.random()*.005}
 })
 const valves=[
  {rich:false,seg:2,kind:'av',v:valve(at(3.6,4.4,5.46),new T.Vector3(.18,-.42,.45),.165,3)},
  {rich:false,seg:3,kind:'sl',v:valve(at(5.42,3.76,4.5),new T.Vector3(0,1,-.12),.16,3)},
  {rich:true,seg:6,kind:'av',v:valve(at(6.12,5.36,4.92),new T.Vector3(.1,-.95,.25),.165,2)},
  {rich:true,seg:7,kind:'sl',v:valve(at(5.05,4.52,4.68),new T.Vector3(-.45,.85,.15),.14,3)}]
 valves.forEach(({v})=>group.add(v.g))
 let phase=.6,focus=-1,shown:Blood='all'
 const cream=new T.Color(0xdcc6bb),hueP=new T.Color(BLUE),hueR=new T.Color(RED),col=new T.Color()
 const pos=new T.Vector3(),nx=new T.Vector3(),ny=new T.Vector3(),dir=new T.Vector3(),mtx=new T.Matrix4(),quat=new T.Quaternion(),scl=new T.Vector3()
 const allowed=(r:boolean)=>shown==='all'||(shown==='rich')===r
 function cycle(){
  // One beat: atria squeeze, inlet valves shut, ventricles eject, then everything refills.
  const atria=smooth(0,.07,phase)*(1-smooth(.12,.22,phase)),squeeze=smooth(.18,.32,phase)*(1-smooth(.46,.62,phase))
  const inlet=1-smooth(.16,.21,phase)+smooth(.54,.62,phase),outlet=smooth(.22,.28,phase)*(1-smooth(.46,.52,phase))
  pulse.value.set(squeeze,atria);return {atria,squeeze,inlet,outlet}
 }
 function place(){
  const c=cycle()
  for(const e of vessels)if(e.kind)
   {e.mesh.scale.setScalar(e.kind==='v'?1-.2*c.squeeze:1-.16*c.atria);e.mesh.position.copy(e.mesh.userData.mid);beatPoint(e.mesh.position)}
  for(const {v,kind} of valves)v.open(kind==='av'?c.inlet:c.outlet)
  state.forEach((b,n)=>{
   const {q}=b;while(b.i<q.d.length-2&&q.d[b.i+1]<b.s)b.i++
   const i=b.i,t=(b.s-q.d[i])/Math.max(q.d[i+1]-q.d[i],1e-5)
   pos.lerpVectors(q.p[i],q.p[i+1],t);dir.subVectors(q.p[i+1],q.p[i]).normalize()
   nx.set(-dir.y,dir.x,.001).normalize();ny.crossVectors(dir,nx)
   const rad=T.MathUtils.lerp(q.r[i],q.r[i+1],t)-b.size
   pos.addScaledVector(nx,b.ox*rad).addScaledVector(ny,b.oy*rad);beatPoint(pos)
   const hot=focus<0||q.seg[i]===focus,edge=Math.min(1,b.s/.12,(q.length-b.s)/.12)
   quat.setFromEuler(b.rot);scl.setScalar(allowed(q.rich)?b.size*Math.max(edge,.001)*(hot?1:.6):0)
   cells.setMatrixAt(n,mtx.compose(pos,quat,scl))
   cells.setColorAt(n,col.copy(q.rich?hueR:hueP).lerp(cream,hot?0:.62))
  })
  cells.instanceMatrix.needsUpdate=true;if(cells.instanceColor)cells.instanceColor.needsUpdate=true
 }
 function advance(dt:number,bpm:number){
  phase=(phase+dt*bpm/60)%1
  const c=cycle(),k=dt*bpm/60
  for(const b of state){
   const q=b.q,s=b.s
   let v=s<q.inlet-.1?.32+.35*c.inlet:s<q.inlet+.06?1.15*c.inlet:s<q.apex?.12+1.05*c.inlet:s<q.outlet-.06?.05+2.3*c.squeeze:s<q.outlet+.08?2.8*c.outlet:.3+2.1*c.outlet
   b.s+=v*b.rate*k;b.rot.x+=b.spin*k;b.rot.y+=b.spin*.6*k
   if(b.s>=q.length){b.s=0;b.i=0}
  }
 }
 return {group,
  /** Advance the animation. Pass false for `cellsToo` when only the beat is visible. */
  tick(dt:number,bpm:number){advance(dt,bpm);if(group.visible&&cells.visible)place();else cycle()},
  rest(){phase=.8;cycle();if(cells.visible)place()},
  show(mode:'exterior'|'wire'|'flow',step:number,blood:Blood,match:((name:string)=>boolean)|undefined,solo:boolean){
   const flow=mode==='flow';focus=flow?step:-1;shown=blood
   group.visible=mode!=='exterior';pools.visible=cells.visible=flow
   valves.forEach(q=>{q.v.g.visible=flow&&allowed(q.rich)&&(focus<0||q.seg===focus||q.seg===focus+1)})
   for(const e of vessels){e.mesh.visible=allowed(e.rich);e.mesh.material.opacity=focus<0?.3:e.seg===focus?.55:.07}
   for(const w of wires){
    const hit=!match||match(w.name),f=w.front.material,b=w.back.material
    w.front.visible=hit||!solo;w.back.visible=w.front.visible&&!flow   // the see-through shell needs one pass only
    // Inside view: one quiet neutral shell, so the colored blood stands out.
    const c=flow?0x8a6455:w.rich?0xb5341f:0x3f5c9c;f.color.setHex(c);b.color.setHex(c)
    f.opacity=flow?.21:hit?.85:.16;b.opacity=hit?.13:.04
   }
   if(flow)place()
  },
  dispose(){
   group.traverse(o=>{if(o instanceof T.Mesh||o instanceof T.LineSegments){o.geometry.dispose();(o.material as T.Material).dispose()}});cells.dispose()
  }}
}
/** Teaching regions of the fused surface, calculated from position. */
export function region(name:string,x:number,y:number,z:number){
 if(name==='Aorta')return y>1.22?'arch':z<-.14?'descending':'ascending'
 if(name==='Ventricles')return y>.49-.23*x?'trunk':x>.2-.13*y-.10*z?'left':'right'
 if(name==='PulmonaryVeins')return y>.64?'PulmonaryArtery':name
 return name
}
