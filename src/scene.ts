import * as T from 'three'
import {openModel} from './models'
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js'
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js'
import {info,inner,flowSteps,type Organ,type Part,type View} from './data'
import {tissue} from './tissue'
import {breathing,shell,settleBreath,tickBreath} from './breath'
import {beating,createInside,region,type Blood} from './flow'

type Surface=T.Mesh<T.BufferGeometry,T.MeshStandardMaterial>
// HeartAtelier fuses the pulmonary trunk, ventricular surfaces and superficial
// veins. Partition its existing triangles for teaching highlights only.
function partition(root:T.Group,name:string){
 const mesh=root.getObjectByName(name) as Surface
 const {geometry:g}=mesh, p=g.attributes.position, idx=g.index!
 const bins:Record<string,number[]>={}
 const mid=new T.Vector3(),v=new T.Vector3()
 for(let i=0;i<idx.count;i+=3){
  const ids=[idx.getX(i),idx.getX(i+1),idx.getX(i+2)]
  mid.setScalar(0)
  for(const id of ids)mid.add(v.fromBufferAttribute(p,id))
  const {x,y,z}=mid.multiplyScalar(1/3)
  const key=region(name,x,y,z)
  ;(bins[key]??=[]).push(...ids)
 }
 for(const [key,indices] of Object.entries(bins)){
  const geom=new T.BufferGeometry()
  for(const [attr,value] of Object.entries(g.attributes))geom.setAttribute(attr,value)
  geom.setIndex(indices)
  const piece=new T.Mesh(geom,mesh.material)
  piece.name=key
  root.add(piece)
 }
 mesh.removeFromParent()
}
/** Which model of an organ is on screen: the outside, the opened one, or the clear one. */
export type Mode=''|'cut'|'airways'
const matches=(m:Surface,p:Part)=>p.meshes.some(key=>m.name.startsWith(key))
export function createViewer(host:HTMLDivElement,onPick:(part:Part)=>void,loading:(state:string)=>void){
 const r=new T.WebGLRenderer({alpha:true,antialias:true})
 host.prepend(r.domElement)
 r.domElement.setAttribute('aria-label','Interactive anatomical model')
 r.setPixelRatio(Math.min(devicePixelRatio,2))
 r.toneMapping=T.ACESFilmicToneMapping
 r.toneMappingExposure=1.04
 // Soft shadows are redrawn only when the model changes, since the light never moves.
 r.shadowMap.enabled=true;r.shadowMap.type=T.PCFShadowMap;r.shadowMap.autoUpdate=false
 const scene=new T.Scene(),cam=new T.OrthographicCamera(-2,2,2,-2,.1,80)
 cam.position.z=10
 const controls=new OrbitControls(cam,r.domElement)
 controls.screenSpacePanning=true;controls.zoomToCursor=true
 controls.enableDamping=true
 controls.dampingFactor=.105
 controls.rotateSpeed=.78
 controls.minZoom=.65;controls.maxZoom=9;controls.autoRotateSpeed=1.45
 const pm=new T.PMREMGenerator(r),room=new RoomEnvironment(),env=pm.fromScene(room,.04)
 scene.environment=env.texture;scene.environmentIntensity=.33;room.dispose();pm.dispose()
 function light(x:number,y:number,z:number,c:number,power:number){
  const l=new T.DirectionalLight(c,power);l.position.set(x,y,z);scene.add(l);return l
 }
 const sun=light(-3,5,4,0xfff0e2,3.1),lens=sun.shadow.camera
 sun.castShadow=true;sun.shadow.mapSize.set(1536,1536);sun.shadow.radius=2.6;sun.shadow.intensity=.85;sun.shadow.bias=-.0006;sun.shadow.normalBias=.022
 lens.left=lens.bottom=-2.75;lens.right=lens.top=2.75;lens.near=2;lens.far=12
 light(4,0,3,0xffe6da,.64);light(3,3,-4,0xffe2d6,2);light(-4,2,-3,0xffe2d6,1.5)
 const cache=new Map<string,Promise<T.Group>>()
 let view:View='exterior',step=-1,blood:Blood='all',playing=false,bpm=60,inside:ReturnType<typeof createInside>|undefined,turn:{from:number,to:number,t:number}|undefined
 let organ:Organ='Heart',mode:Mode='',root:T.Group|undefined,part:Part|undefined,solo=false,cut=false,dead=false,epoch=0
 const surfaces=(group:T.Object3D,fn:(m:Surface)=>void)=>group.traverse(o=>{if(o instanceof T.Mesh)fn(o as Surface)})
 const teaching=()=>(inner[organ+mode]??info[organ]).parts
 /** The heart with its front removed. Loaded only when Cross-section is first opened. */
 async function loadOpened(){
  const model=await openModel('heart-cut')
  surfaces(model,m=>{
   m.name=m.material.name.replace('CUT_','')
   const valve=/Tricuspid|Mitral|Aortic|PulmonaryValve/.test(m.name)
   const base=tissue(beating(m.material.clone()),valve?{relief:.02,wet:.35,rim:.06}:{relief:.045,wet:.42,rim:.07}),ghost=beating(m.material.clone())
   if(base.map)base.map.anisotropy=8
   base.color.setRGB(1.06,.93,.92);base.roughness=m.name==='Outside'?.447:.4
   ghost.transparent=true;ghost.opacity=.16;ghost.depthWrite=false;ghost.color.setRGB(.93,.78,.73)
   m.userData.base=base;m.userData.ghost=ghost
  })
  return model
 }
 /** Lungs. The three views share one outside model; the other files load when first needed. */
 let lungs:ReturnType<typeof openModel>|undefined
 async function loadLungs(kind:Mode){
  lungs??=openModel('lungs').catch(e=>{lungs=undefined;throw e})
  const [outside,opened,tree]=await Promise.all([lungs,kind==='cut'?openModel('lungs-cut'):undefined,kind?openModel('lungs-tree'):undefined])
  const group=new T.Group(),lobe=/^(Right|Left)/
  const add=(from:T.Object3D,keep:(name:string)=>boolean)=>surfaces(from,m=>{if(keep(m.name))group.add(new T.Mesh(m.geometry,m.material).copy(m,false))})
  add(outside,name=>kind!=='cut'||!lobe.test(name))
  if(opened)add(opened,()=>true)
  if(tree)add(tree,()=>true)
  group.children.forEach(o=>{
   const m=o as Surface,isLobe=lobe.test(m.name),source=m.material
   m.userData={}
   if(isLobe&&kind==='airways'){m.name='Shell';m.userData.shell=true;m.userData.base=m.userData.ghost=shell();return}
   const base=tissue(breathing(source.clone()),isLobe?{relief:.03,wet:.4,rim:.1}:{relief:.012,wet:.34,rim:.07}),ghost=breathing(source.clone())
   if(base.map)base.map.anisotropy=8
   if(isLobe)base.color.setRGB(1.05,.92,.91)
   ghost.map=null;ghost.normalMap=null;ghost.vertexColors=false
   ghost.transparent=true;ghost.opacity=isLobe?.13:.1;ghost.depthWrite=false;ghost.color.setRGB(.9,.66,.62)
   m.userData.base=base;m.userData.ghost=ghost
  })
  return group
 }
 async function load(key:Organ,kind:Mode):Promise<T.Group>{
  if(key==='Lungs')return loadLungs(kind)
  if(kind==='cut')return loadOpened()
  const group=new T.Group()
  const [base,cover]=await Promise.all([openModel(key==='Heart'?'heart':'eye'),key==='Eye'?openModel('cover'):undefined])
  if(key==='Heart'){
   const [pools,wire]=await Promise.all([openModel('heart-blood'),openModel('heart-wire')])
   if(dead)return group
   inside=createInside(pools,wire);scene.add(inside.group);inside.rest()
   partition(base,'Aorta');partition(base,'Ventricles')
  }else{
   base.scale.setScalar(1/.012)
   cover!.scale.setScalar(1/.012)
   cover!.name='Globe cover'
   group.add(cover!)
  }
  group.add(base)
  surfaces(group,m=>{
   m.material=m.material.clone()
   m.userData.base=m.material
   const ghost=m.material.clone()
   ghost.side=T.FrontSide;ghost.transparent=true;ghost.opacity=.14;ghost.depthWrite=false
   ghost.color.setRGB(.93,.78,.73)
   m.userData.ghost=ghost
   if(key==='Heart'){m.material.roughness=.447;m.material.color.setRGB(1.08,.86,.85)
    m.material=m.userData.base=tissue(beating(m.material),{relief:.045,wet:.42,rim:.12});beating(ghost)
    // Faint skin for the see-through view, and an invisible one that hides the far side of the wire mesh.
    const skin=beating(new T.MeshBasicMaterial({color:0xd9a294,transparent:true,opacity:.055,depthWrite:false}));m.userData.skin=skin
    m.userData.mask=beating(new T.MeshBasicMaterial({colorWrite:false}),.03)
   }else if(!m.material.transparent)m.material=m.userData.base=tissue(m.material,{scale:1/.012,relief:.012,wet:.5,rim:.05})
  })
  return group
 }
 let frame=0
 function paint(){
  if(dead)return
  r.render(scene,cam)
  if(!root||!host.parentElement)return
  const eye=organ==='Eye'
  const direction=cam.position.clone().normalize()
  const pins=host.parentElement.querySelectorAll<HTMLElement>('[data-pin]')
  pins.forEach(el=>{
   const target=view==='flow'?flowSteps[step]:part||teaching()[Number(el.dataset.pin)]
   if(!target)return
   const pos=root!.localToWorld(new T.Vector3(...target.point))
   const behind=view!=='flow'&&direction.z<(cut&&!eye?.3:-.15) && !part
   // From the side, one lung covers the dots of the other.
   const covered=organ==='Lungs'&&!mode&&!part&&(target.point[0]*direction.x+target.point[2]*direction.z)/Math.hypot(target.point[0],target.point[2])<.12
   pos.project(cam)
   el.style.left=(pos.x+1)*50+'%'
   el.style.top=(1-pos.y)*50+'%'
   el.style.visibility=behind||covered||Math.abs(pos.x)>.98||Math.abs(pos.y)>.97||(!part&&eye&&!cut&&[1,2,3].includes(+el.dataset.pin!))?'hidden':'visible'
   el.classList.toggle('flip',pos.x>.28)
  })
 }
 // Coalesce pointer events and let inertia settle without rendering while idle.
 let lastTime=0
 function requestFrame(){
  if(!dead&&!frame)frame=requestAnimationFrame(animate)
 }
 function animate(now:number){
  const dt=lastTime?Math.min((now-lastTime)/1000,.05):1/60
  lastTime=now
  if(turn){
   turn.t=Math.min(1,turn.t+dt/.9)
   const e=turn.t*turn.t*(3-2*turn.t),a=turn.from+(turn.to-turn.from)*e,o=cam.position.clone().sub(controls.target),h=Math.hypot(o.x,o.z)
   cam.position.set(Math.sin(a)*h,o.y,Math.cos(a)*h).add(controls.target)
   if(turn.t===1)turn=undefined
  }
  const beats=playing&&organ==='Heart'&&!!inside&&!!root
  if(beats)inside!.tick(dt,bpm)
  let live=beats
  if(organ==='Lungs'&&root){if(playing){tickBreath(dt);live=true}else live=settleBreath(dt)}
  const moved=controls.update(dt)
  frame=0
  paint()
  if(moved||controls.autoRotate||live||turn)requestFrame()
  else lastTime=0
 }
 function spin(value:boolean){
  controls.autoRotate=value
  requestFrame()
 }
 controls.addEventListener('change',requestFrame)
 controls.addEventListener('start',()=>{turn=undefined})

 function size(){
  const aspect=host.clientWidth/Math.max(host.clientHeight,1)
  const h=organ==='Heart'?Math.max(4.49,2.75/aspect):organ==='Lungs'?Math.max(4.4,3.95/aspect):Math.max(2.58,3.86/aspect)
  cam.top=h/2;cam.bottom=-h/2;cam.left=-h*aspect/2;cam.right=-cam.left
  cam.updateProjectionMatrix();r.setSize(host.clientWidth,host.clientHeight);paint()
 }
 const observer=new ResizeObserver(size);observer.observe(host)
 function reset(){
  // Flush pending motion before restoring the home camera.
  controls.autoRotate=false;turn=undefined
  controls.enableDamping=false
  controls.update()
  controls.enableDamping=true
  cam.position.set(0,0,10);cam.zoom=1;controls.target.set(0,0,0)
  controls.update();size()
 }
 function refresh(){
  if(!root)return
  const cover=root.getObjectByName('Globe cover')
  if(cover)cover.visible=!cut
  if(organ==='Eye'){
   root.rotation.y=cut?.55:1.01
   root.position.set(cut?-.43:-.12,.08,0)
  }
  if(organ==='Lungs')root.position.y=-.2
  surfaces(root,m=>{
   const show=!part||matches(m,part)
   m.visible=show||!solo
   m.material=show?m.userData.base:m.userData.ghost
   m.renderOrder=show?0:1
   if(organ==='Heart'&&view!=='exterior'){m.material=view==='flow'?m.userData.skin:m.userData.mask;m.renderOrder=view==='flow'?1:-1}
   // Only solid surfaces take part in shadows, not ghosted, see-through or wireframe ones.
   m.castShadow=m.receiveShadow=m.material===m.userData.base&&!m.material.transparent
  })
  if(inside){
   const focus=part
   inside.show(organ==='Heart'&&view!=='airways'?view:'exterior',step,blood,focus&&(name=>focus.meshes.some(k=>name.startsWith(k))),solo)
  }
  r.shadowMap.needsUpdate=true
  if(solo&&part){
   const box=new T.Box3(),point=new T.Vector3()
   root.updateMatrixWorld(true)
   surfaces(root,m=>{
    if(!m.visible)return
    const {index,attributes}=m.geometry
    for(let i=0;i<(index?.count??attributes.position.count);i++){
     point.fromBufferAttribute(attributes.position,index?index.getX(i):i)
     box.expandByPoint(point.applyMatrix4(m.matrixWorld))
    }
   })
   if(!box.isEmpty()){
    const center=box.getCenter(new T.Vector3()),extent=box.getSize(new T.Vector3())
    controls.target.copy(center);cam.position.copy(center).add(new T.Vector3(0,0,10))
    cam.zoom=Math.min(3.8,1.55*cam.right/extent.x,1.55*cam.top/extent.y)
    cam.updateProjectionMatrix();controls.update()
   }
  }
  paint()
 }
 async function select(key:Organ,kind:Mode=''){
  const file=key+kind
  const ticket=++epoch
  if(root)scene.remove(root)
  inside?.show('exterior',-1,'all',undefined,false)
  root=undefined;organ=key;mode=kind;part=undefined;cut=kind==='cut';solo=false;reset();loading('Loading '+key.toLowerCase()+'…')
  if(!cache.has(file))cache.set(file,load(key,kind))
  try{
   const model=await cache.get(file)!
   if(dead||ticket!==epoch)return
   root=model;scene.add(root);refresh();loading('');requestFrame()
  }catch{cache.delete(file);if(ticket===epoch&&!dead)loading('Model unavailable')}
 }
 let start=[0,0]
 const canvas=r.domElement
 canvas.onpointerdown=e=>{start=[e.clientX,e.clientY]}
 canvas.onpointerup=e=>{
  if(part||!root||view==='flow'||Math.hypot(e.clientX-start[0],e.clientY-start[1])>5)return
  const rect=canvas.getBoundingClientRect(),ray=new T.Raycaster()
  ray.setFromCamera(new T.Vector2(2*(e.clientX-rect.left)/rect.width-1,1-2*(e.clientY-rect.top)/rect.height),cam)
  const hits=ray.intersectObject(root,true)
  for(const hit of hits){
   const m=hit.object as Surface
   if(!m.visible||m.userData.shell||m.name.startsWith('Corneal'))continue
   if(!cut&&organ==='Eye'&&m.name.startsWith('Sclera'))return
   const picked=teaching().find(p=>matches(m,p))
   if(picked){onPick(picked);return}
   if(organ!=='Eye')break
  }
 }
 return {select,reset,spin,paint,
 zoom:()=>{cam.zoom=cam.zoom>1.2?1:1.68;cam.updateProjectionMatrix();paint()},
 /** View mode, highlighted step of the blood path and which blood to show. */
 look:(mode:View,index:number,show:Blood)=>{
  const changed=step!==index;view=mode;step=index;blood=show;refresh()
  if(mode==='flow'&&index>=0&&changed){
   const o=cam.position.clone().sub(controls.target),from=Math.atan2(o.x,o.z),to=flowSteps[index].yaw*Math.PI/180
   turn={from,to:from+Math.atan2(Math.sin(to-from),Math.cos(to-from)),t:0}
  }
  requestFrame()
 },
 play:(on:boolean,rate:number)=>{
  playing=on;bpm=rate
  if(!on&&view==='exterior')inside?.rest()
  requestFrame()
 },
 update:(focus:Part|undefined,isolate:boolean,section:boolean)=>{
  if(part!==focus||cut!==section||solo!==isolate)reset()
  part=focus;solo=isolate;cut=section;refresh()
 },
 dispose(){
  dead=true;inside?.dispose();cancelAnimationFrame(frame);controls.removeEventListener('change',requestFrame);controls.dispose();observer.disconnect()
  cache.forEach(p=>p.then(g=>surfaces(g,m=>{
   m.geometry.dispose();m.userData.base.dispose();m.userData.ghost.dispose();m.userData.skin?.dispose();m.userData.mask?.dispose()
   for(const v of Object.values(m.userData.base))if(v instanceof T.Texture)v.dispose()
  })).catch(()=>{}))
  sun.shadow.dispose();env.dispose();r.dispose();canvas.remove()
 }}
}



