import * as T from 'three'
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js'
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js'
import {info,heartCut,flowSteps,type Organ,type Part,type View} from './data'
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
type Model=Organ|'Opened'
const matches=(m:Surface,p:Part)=>p.meshes.some(key=>m.name.startsWith(key))
export function createViewer(host:HTMLDivElement,onPick:(part:Part)=>void,loading:(state:string)=>void){
 const r=new T.WebGLRenderer({alpha:true,antialias:true})
 host.prepend(r.domElement)
 r.domElement.setAttribute('aria-label','Interactive anatomical model')
 r.setPixelRatio(Math.min(devicePixelRatio,2))
 r.toneMapping=T.ACESFilmicToneMapping
 r.toneMappingExposure=1.04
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
  const l=new T.DirectionalLight(c,power);l.position.set(x,y,z);scene.add(l)
 }
 light(-3,5,4,0xfff0e2,3.1);light(4,0,3,0xffe6da,.64);light(3,3,-4,0xffe2d6,2);light(-4,2,-3,0xffe2d6,1.5)
 const loader=new GLTFLoader()
 const cache=new Map<Model,Promise<T.Group>>()
 let view:View='exterior',step=-1,blood:Blood='all',playing=false,bpm=60,inside:ReturnType<typeof createInside>|undefined,turn:{from:number,to:number,t:number}|undefined
 let organ:Organ='Heart',root:T.Group|undefined,part:Part|undefined,solo=false,cut=false,dead=false,epoch=0
 const surfaces=(group:T.Object3D,fn:(m:Surface)=>void)=>group.traverse(o=>{if(o instanceof T.Mesh)fn(o as Surface)})
 const teaching=()=>organ==='Heart'&&cut?heartCut.parts:info[organ].parts
 /** The heart with its front removed. Loaded only when Cross-section is first opened. */
 async function loadOpened(){
  const {scene:model}=await loader.loadAsync('/models/heart-cut.glb')
  surfaces(model,m=>{
   m.name=m.material.name.replace('CUT_','')
   const base=beating(m.material.clone()),ghost=beating(m.material.clone())
   if(base.map)base.map.anisotropy=8
   base.color.setRGB(1.06,.93,.92);base.roughness=m.name==='Outside'?.447:.4
   ghost.transparent=true;ghost.opacity=.16;ghost.depthWrite=false;ghost.color.setRGB(.93,.78,.73)
   m.userData.base=base;m.userData.ghost=ghost
  })
  return model
 }
 async function load(key:Model):Promise<T.Group>{
  if(key==='Opened')return loadOpened()
  const group=new T.Group()
  const [base,cover]=await Promise.all([loader.loadAsync(key==='Heart'?'/models/heart.glb':'/models/eye.glb'),key==='Eye'?loader.loadAsync('/models/cover.glb'):undefined])
  if(key==='Heart'){
   const [pools,wire]=await Promise.all([loader.loadAsync('/models/heart-blood.glb'),loader.loadAsync('/models/heart-wire.glb')])
   if(dead)return group
   inside=createInside(pools.scene,wire.scene);scene.add(inside.group);inside.rest()
   partition(base.scene,'Aorta');partition(base.scene,'Ventricles')
  }else{
   base.scene.scale.setScalar(1/.012)
   cover!.scene.scale.setScalar(1/.012)
   cover!.scene.name='Globe cover'
   group.add(cover!.scene)
  }
  group.add(base.scene)
  surfaces(group,m=>{
   m.material=m.material.clone()
   m.userData.base=m.material
   const ghost=m.material.clone()
   ghost.side=T.FrontSide;ghost.transparent=true;ghost.opacity=.14;ghost.depthWrite=false
   ghost.color.setRGB(.93,.78,.73)
   m.userData.ghost=ghost
   if(key==='Heart'){m.material.roughness=.447;m.material.color.setRGB(1.08,.86,.85)
    beating(m.material);beating(ghost)
    // Faint skin for the see-through view, and an invisible one that hides the far side of the wire mesh.
    const skin=beating(new T.MeshBasicMaterial({color:0xd9a294,transparent:true,opacity:.055,depthWrite:false}));m.userData.skin=skin
    m.userData.mask=beating(new T.MeshBasicMaterial({colorWrite:false}),.03)
   }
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
   pos.project(cam)
   el.style.left=(pos.x+1)*50+'%'
   el.style.top=(1-pos.y)*50+'%'
   el.style.visibility=behind||Math.abs(pos.x)>.98||Math.abs(pos.y)>.97||(!part&&eye&&!cut&&[1,2,3].includes(+el.dataset.pin!))?'hidden':'visible'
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
  const live=playing&&organ==='Heart'&&!!inside&&!!root
  if(live)inside!.tick(dt,bpm)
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
  const h=organ==='Heart'?Math.max(4.49,2.75/aspect):Math.max(2.58,3.86/aspect)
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
  surfaces(root,m=>{
   const show=!part||matches(m,part)
   m.visible=show||!solo
   m.material=show?m.userData.base:m.userData.ghost
   m.renderOrder=show?0:1
   if(organ==='Heart'&&view!=='exterior'){m.material=view==='flow'?m.userData.skin:m.userData.mask;m.renderOrder=view==='flow'?1:-1}
  })
  if(inside){
   const focus=part
   inside.show(organ==='Heart'?view:'exterior',step,blood,focus&&(name=>focus.meshes.some(k=>name.startsWith(k))),solo)
  }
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
 async function select(key:Organ,opened=false){
  const file:Model=opened?'Opened':key
  const ticket=++epoch
  if(root)scene.remove(root)
  inside?.show('exterior',-1,'all',undefined,false)
  root=undefined;organ=key;part=undefined;cut=opened;solo=false;reset();loading('Loading '+key.toLowerCase()+'…')
  if(!cache.has(file))cache.set(file,load(file))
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
   if(!m.visible||m.name.startsWith('Corneal'))continue
   if(!cut&&organ==='Eye'&&m.name.startsWith('Sclera'))return
   const picked=teaching().find(p=>matches(m,p))
   if(picked){onPick(picked);return}
   if(organ==='Heart')break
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
  env.dispose();r.dispose();canvas.remove()
 }}
}



