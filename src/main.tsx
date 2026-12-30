import React,{useState,useRef,useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {ArrowLeft,Bookmark,Maximize,Minimize,LockKeyhole,Search,RefreshCw,RotateCw,ChevronRight,X,Eye,Layers,Info,HeartPulse,Pause,Play,Wind} from 'lucide-react'
import '@fontsource-variable/inter/index.css'
import './style.css'
import {organs,info,inner,flowSteps,type Organ,type Part,type View} from './data'
import type {Blood} from './flow'
import {createViewer,type Mode} from './scene'

function Sketch({name}:{name:string}){
 const lines:Record<string,string>={
  Aorta:'M6 40Q6 25 16 18L14 8L19 7L21 15L25 14V5H30V14L34 15L38 7L42 9L39 18Q47 23 46 37M13 40Q15 21 27 21Q37 21 39 30',
  'Pulmonary trunk':'M6 41Q9 27 17 21L15 9L20 8L23 18L27 17L26 8L31 8L33 17L45 20L43 26Q23 20 19 42',
  'Right atrium':'M14 5Q21 3 22 14Q32 9 37 19L42 30Q42 36 34 38L19 42Q10 43 8 33Q6 24 12 17Q16 12 14 5Z',
  'Left ventricle':'M13 4Q3 21 11 35T26 42Q40 29 42 16Q45 7 28 6Q21 6 16 27L16 34M29 13L22 28M35 16L24 38M19 40L28 26',
  'Right ventricle':'M8 10Q5 26 14 36T36 43Q28 30 27 12Q17 6 8 10ZM13 15Q12 26 19 33T28 37Q22 26 22 15Z',
  'Left atrium':'M36 5Q29 3 28 14Q18 9 13 19L8 30Q8 36 16 38L31 42Q40 43 42 33Q44 24 38 17Q34 12 36 5Z',
  Septum:'M5 9Q3 30 25 44Q47 30 45 9M21 8Q23 24 23 42M29 8Q27 24 27 42',
  'Heart valves':'M25 5A20 20 0 1 1 24.9 5M25 25V5M25 25L8 35M25 25L42 35',
  'Tricuspid valve':'M25 5A20 20 0 1 1 24.9 5M25 25V5M25 25L8 35M25 25L42 35',
  'Mitral valve':'M25 5A20 20 0 1 1 24.9 5M6 20Q25 36 44 20',
  'Aortic valve':'M25 5A20 20 0 1 1 24.9 5M25 25V45M25 25L8 15M25 25L42 15',
  'Pulmonary valve':'M25 5A20 20 0 1 1 24.9 5M25 25V5M25 25L8 35M25 25L42 35',
  'Right lung':'M34 4Q41 12 41 26V37Q28 36 12 44Q7 28 15 15Q24 2 34 4ZM11 26L41 24M18 41L41 29',
  'Left lung':'M16 4Q9 12 9 24Q17 29 14 38Q26 36 38 44Q43 28 35 15Q26 2 16 4ZM32 11Q36 28 20 37',
  'Right upper lobe':'M34 4Q41 12 41 25L10 28Q10 16 20 8Q29 2 34 4Z',
  'Right middle lobe':'M8 12L42 9Q43 26 40 38Q28 34 20 38Q10 28 8 12Z',
  'Right lower lobe':'M12 6Q32 16 42 40Q26 36 8 44Q4 22 12 6Z',
  'Left upper lobe':'M16 4Q9 12 9 24Q17 29 14 40Q32 34 37 14Q28 2 16 4Z',
  'Left lower lobe':'M38 6Q18 16 8 40Q24 36 42 44Q46 22 38 6Z',
  Windpipe:'M19 4V27L8 42M31 4V27L42 42M25 33L18 43M25 33L32 43M19 9H31M19 15H31M19 21H31M19 27H31',
  Airways:'M25 4V20L12 30L6 27M12 30L10 42M12 30L18 40M25 20L38 30L44 27M38 30L40 42M38 30L32 40',
  'Pulmonary vessels':'M4 14Q20 12 28 20T46 24M4 22Q18 20 26 28T46 32M4 36H46',
  'Pulmonary arteries':'M25 44V26Q25 16 10 12M25 26Q26 16 40 12M17 17L15 6M33 17L36 6',
  'Pulmonary veins':'M25 6V22Q25 34 10 38M25 22Q26 34 40 38M17 34L14 44M33 34L36 44',
  'Spongy tissue':'M8 25A17 17 0 1 0 42 25A17 17 0 1 0 8 25ZM16 19A3 3 0 1 0 22 19A3 3 0 1 0 16 19ZM27 16A3 3 0 1 0 33 16A3 3 0 1 0 27 16ZM18 30A4 4 0 1 0 26 30A4 4 0 1 0 18 30ZM30 27A3 3 0 1 0 36 27A3 3 0 1 0 30 27Z',
  'Ascending aorta':'M13 43Q12 28 25 13L27 5H38Q39 11 33 17Q24 27 23 43',
  'Aortic arch':'M5 39Q5 23 16 18L14 8L19 7L21 15L25 14V5H30V14L34 15L38 7L42 9L39 18Q47 23 46 37M13 40Q15 21 27 21Q37 21 39 36',
  'Descending aorta':'M10 5Q26 20 16 42H29Q38 22 23 6Z'
 }
 return lines[name]?<svg className="sketch" viewBox="0 0 50 48"><path d={lines[name]}/></svg>:name==='Retina'?<Layers/>:<Eye/>
}
function App(){
 const [organ,setOrgan]=useState<Organ>('Heart'), [query,filter]=useState('')
 const [path,go]=useState<Part[]>([]), [isolated,isolate]=useState(false),[cut,section]=useState(false)
 const [notice,notify]=useState(''),[status,loading]=useState('Loading heart…'),[rotating,rotate]=useState(false)
 const [saved,save]=useState<string[]>(()=>JSON.parse(localStorage.getItem('forma.saved')||'[]'))
 const [fullscreen,full]=useState(false), [drawer,draw]=useState(false)
 const [view,look]=useState<View>('exterior'),[playing,play]=useState(false),[bpm,rate]=useState(60)
 const [step,goStep]=useState(-1),[blood,showBlood]=useState<Blood>('all'),[tour,guide]=useState(false)
 const container=useRef<HTMLDivElement>(null),viewer=useRef<ReturnType<typeof createViewer>|null>(null)
 const mode:Mode=organ==='Eye'?'':cut?'cut':view==='airways'?'airways':'', details=inner[organ+mode]??info[organ], current=path.at(-1), flowing=view==='flow', key=[organ,...path.map(p=>p.name)].join(' / ')
 const bookmarked=saved.includes(key)
 function inspect(p:Part,child=false){
  go(child?[...path,p]:[p]);isolate(false);rotate(false)
  if(p.name==='Lens'||p.name==='Retina')section(true)
 }
 function change(next:View){
  go([]);isolate(false);section(false);look(next);goStep(-1);guide(false);showBlood('all')
  play(next==='flow'&&!matchMedia('(prefers-reduced-motion: reduce)').matches)
 }
 function toStep(i:number){goStep(i);if(i>=0&&blood!=='all'&&(blood==='rich')!==flowSteps[i].rich)showBlood('all')}
 function reset(){goStep(-1);guide(false);go([]);isolate(false);rotate(false);viewer.current?.reset()}
 function body(){notify('The full-body model is still being built. You can explore the heart, lungs and eye in Single organ.')}
 function pick(name:string){
  if(!(name in info)){notify(name+' is locked. This model is not available yet.');return}
  reset();change('exterior');setOrgan(name as Organ);draw(false);filter('')
 }
 useEffect(()=>{
  try{viewer.current=createViewer(container.current!,p=>inspect(p),loading)}
  catch{loading('WebGL 2 is required to display the model.')}
  const onFull=()=>full(Boolean(document.fullscreenElement))
  document.addEventListener('fullscreenchange',onFull)
  return ()=>{viewer.current?.dispose();document.removeEventListener('fullscreenchange',onFull)}
 },[])
 useEffect(()=>{viewer.current?.select(organ,mode)},[organ,mode])
 useEffect(()=>{viewer.current?.update(current,isolated,cut);viewer.current?.paint()},[current,isolated,cut,status])
 useEffect(()=>{viewer.current?.look(view,step,blood);viewer.current?.paint()},[view,step,blood,status])
 useEffect(()=>{viewer.current?.play(playing,bpm)},[playing,bpm,status])
 useEffect(()=>{if(!tour)return;const t=setTimeout(()=>{if(step===flowSteps.length-1){guide(false);goStep(-1)}else goStep(step+1)},6500);return()=>clearTimeout(t)},[tour,step])
 useEffect(()=>{viewer.current?.spin(rotating)},[rotating])
 useEffect(()=>{if(!notice)return;const t=setTimeout(()=>notify(''),4300);return()=>clearTimeout(t)},[notice])
 useEffect(()=>{
  function escape(e:KeyboardEvent){if(e.key==='Escape'){if(notice)notify('');else if(drawer)draw(false);else if(flowing&&step>=0){guide(false);goStep(-1)}else if(current){go(path.slice(0,-1));isolate(false);rotate(false)}}}
  window.addEventListener('keydown',escape);return()=>window.removeEventListener('keydown',escape)
 })
 const list=organs.filter(n=>n.toLowerCase().includes(query.trim().toLowerCase()))
 function bookmark(){
  const next=bookmarked?saved.filter(k=>k!==key):[...saved,key]
  save(next);localStorage.setItem('forma.saved',JSON.stringify(next));notify(bookmarked?'Bookmark removed':key+' bookmarked on this device.')
 }
 const rows=current?current.sections:details.parts
 return <>
 <header><div className="brand"><img src="/forma.svg" alt=""/>Forma</div>
 <nav className="seg mode"><button onClick={body}>Full body</button><button aria-pressed="true" onClick={()=>{reset();section(false)}}>Single organ</button></nav>
 <div className="utilities"><button title={bookmarked?'Remove bookmark':'Bookmark this view'} aria-pressed={bookmarked} onClick={bookmark}><Bookmark fill={bookmarked?'currentColor':'none'}/></button><button title="Toggle fullscreen" onClick={async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch{notify('Fullscreen is unavailable in this browser.')}}}>{fullscreen?<Minimize/>:<Maximize/>}</button></div></header>
 <main>
 <button className="browse" onClick={()=>draw(true)}><Search/> Body parts</button>
 {drawer&&<button className="veil" aria-label="Close library" onClick={()=>draw(false)}/>}
 <aside className={'library '+(drawer?'open':'')}>
 <h2>Body parts<button className="close" aria-label="Close" onClick={()=>draw(false)}><X/></button></h2>
 <label><Search/><input placeholder="Search parts" aria-label="Search parts" value={query} onChange={e=>filter(e.target.value)}/>{query&&<button aria-label="Clear search" onClick={()=>filter('')}><X/></button>}</label>
 <div className="parts">{list.map(name=>{
 const i=organs.indexOf(name),locked=!(name in info)
 return <button key={name} className="organ" aria-pressed={name===organ} onClick={()=>pick(name)}>
 <span className="thumb" style={{backgroundPosition:(i%4)*100/3+'% '+(i>3?100:0)+'%'}}/>{name}{locked?<LockKeyhole aria-label="locked"/>:saved.includes(name)?<Bookmark fill="currentColor"/>:null}</button>
 })}{!list.length&&<p>No matching parts</p>}</div></aside>
 <section className="stage" aria-label="Model viewer">
 <nav className={'seg tabs '+(organ==='Heart'?'four':organ==='Lungs'?'three':'')}><button aria-pressed={!cut&&view==='exterior'} onClick={()=>{reset();change('exterior')}}>Exterior</button><button aria-pressed={cut} onClick={()=>{reset();change('exterior');section(true)}}>Cross-section</button>{organ==='Heart'&&<><button aria-pressed={view==='wire'} onClick={()=>change('wire')}>Wireframe</button><button aria-pressed={flowing} onClick={()=>change('flow')}>Blood flow</button></>}{organ==='Lungs'&&<button aria-pressed={view==='airways'} onClick={()=>change('airways')}>Airways</button>}</nav>
 <div className="shadow"/>
 <div className="viewport">
 <div className="canvas" ref={container}/>
 {status?<div className="loading" role="status">{status.startsWith('Loading')&&<i/>}{status}{status==='Model unavailable'&&<button onClick={()=>viewer.current?.select(organ,mode)}>Retry</button>}</div>:
 flowing?(step>=0&&<div data-pin={step} className="pin focus" key={'step'+step}><span>{flowSteps[step].name}</span></div>):(current?[current]:details.parts).map((p,i)=><button data-pin={i} key={p.name} title={p.name} aria-label={'Inspect '+p.name} className={'pin '+(current?'focus':'')} onClick={()=>{if(!current)inspect(p)}}>{current&&<span>{p.name}</span>}</button>)}
 </div>
 <nav className={'tools '+(organ!=='Eye'?'four':'')}><button aria-pressed={rotating} onClick={()=>rotate(!rotating)}><RefreshCw/>Rotate</button><button onClick={()=>viewer.current?.zoom()}><Search/>Zoom</button>{organ==='Heart'&&<button aria-pressed={playing} onClick={()=>play(!playing)}>{!flowing?<HeartPulse/>:playing?<Pause/>:<Play/>}{!flowing?'Beat':playing?'Pause':'Play'}</button>}{organ==='Lungs'&&<button aria-pressed={playing} onClick={()=>play(!playing)}><Wind/>Breathe</button>}<button onClick={reset}><RotateCw/>Reset</button></nav>
 </section>
 {flowing?<aside className="details flow" key="flow">
 <div className="system">Inside the heart</div>
 <h1 className="long">Blood flow</h1>
 <div className="legend" role="group" aria-label="Blood shown">{([['all','All'],['poor','Oxygen-poor'],['rich','Oxygen-rich']] as const).map(([id,label])=><button key={id} className={id} aria-pressed={blood===id} onClick={()=>{showBlood(id);guide(false);if(step>=0&&id!=='all'&&(id==='rich')!==flowSteps[step].rich)goStep(-1)}}>{label}</button>)}</div>
 <ol className="steps">{flowSteps.map((s,i)=><li key={s.name} className={s.rich?'rich':'poor'}><button aria-expanded={i===step} onClick={()=>{guide(false);toStep(i===step?-1:i)}}><b>{i+1}</b>{s.name}</button>{i===step&&<p>{s.text}</p>}</li>)}</ol>
 <label className="rate">Heart rate<input type="range" min="30" max="140" step="5" value={bpm} aria-label="Heart rate" onChange={e=>rate(+e.target.value)}/><output>{bpm} bpm</output></label>
 {step<0&&<p className="note">Blue is a teaching color. Oxygen-poor blood is really dark red. Chambers and valves are simplified.</p>}
 <button className="action" onClick={()=>{if(tour){guide(false);goStep(-1)}else{showBlood('all');goStep(0);guide(true);play(true)}}}>{tour?'Stop guided path':'Follow the blood'}</button>
 </aside>:<aside className="details" key={key}>
 {current?<button className="back" onClick={()=>{go(path.slice(0,-1));isolate(false);rotate(false)}}><ArrowLeft/> Back to {(path.at(-2)?.name||organ).toLowerCase()}</button>:<div className="system">{details.system}</div>}
 <h1 className={(current?.name.length||0)>9?'long':''}>{current?.name||organ}</h1>
 <p>{current?.description||details.description}</p>
 {current&&<div className="function"><h3>Function</h3><p>{current.fn}</p></div>}
 {rows&&<div className={'inspect '+(rows.length>5?'dense':'')}><h3>{current?'Explore sections':'Inspect a part'}</h3>{rows.map(p=><button className="row" key={p.name} onClick={()=>inspect(p,!!current)}><Sketch name={p.name}/><span>{p.name}</span><ChevronRight/></button>)}</div>}
 <button className="action" onClick={()=>current?(rotate(false),isolate(!isolated)):body()}>{current?(isolated?'Show surrounding anatomy':'Isolate '+current.name.toLowerCase()):'Show in full body'}</button>
 </aside>}</main>
 {notice&&<div role="status" className="notice"><Info/><span>{notice}</span><button aria-label="Dismiss" onClick={()=>notify('')}><X/></button></div>}
 </>
}
createRoot(document.getElementById('root')!).render(<App/>)



