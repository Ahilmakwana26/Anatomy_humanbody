import React,{useState,useRef,useEffect} from 'react'
import {createRoot} from 'react-dom/client'
import {ArrowLeft,Bookmark,Maximize,Minimize,LockKeyhole,Search,RefreshCw,RotateCw,ChevronRight,X,Eye,Layers,Info} from 'lucide-react'
import '@fontsource-variable/inter/index.css'
import './style.css'
import {organs,info,type Organ,type Part} from './data'
import {createViewer} from './scene'

function Sketch({name}:{name:string}){
 const lines:Record<string,string>={
  Aorta:'M6 40Q6 25 16 18L14 8L19 7L21 15L25 14V5H30V14L34 15L38 7L42 9L39 18Q47 23 46 37M13 40Q15 21 27 21Q37 21 39 30',
  'Pulmonary trunk':'M6 41Q9 27 17 21L15 9L20 8L23 18L27 17L26 8L31 8L33 17L45 20L43 26Q23 20 19 42',
  'Right atrium':'M14 5Q21 3 22 14Q32 9 37 19L42 30Q42 36 34 38L19 42Q10 43 8 33Q6 24 12 17Q16 12 14 5Z',
  'Left ventricle':'M13 4Q3 21 11 35T26 42Q40 29 42 16Q45 7 28 6Q21 6 16 27L16 34M29 13L22 28M35 16L24 38M19 40L28 26',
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
 const container=useRef<HTMLDivElement>(null),viewer=useRef<ReturnType<typeof createViewer>|null>(null)
 const details=info[organ], current=path.at(-1), key=[organ,...path.map(p=>p.name)].join(' / ')
 const bookmarked=saved.includes(key)
 function inspect(p:Part,child=false){
  go(child?[...path,p]:[p]);isolate(false);rotate(false)
  if(p.name==='Lens'||p.name==='Retina')section(true)
 }
 function reset(){go([]);isolate(false);rotate(false);viewer.current?.reset()}
 function body(){notify('The full-body model is still being built. You can explore the heart and eye in Single organ.')}
 function pick(name:string){
  if(name!=='Heart'&&name!=='Eye'){notify(name+' is locked. This model is not available yet.');return}
  reset();section(false);setOrgan(name);draw(false);filter('')
 }
 useEffect(()=>{
  try{viewer.current=createViewer(container.current!,p=>inspect(p),loading)}
  catch{loading('WebGL 2 is required to display the model.')}
  const onFull=()=>full(Boolean(document.fullscreenElement))
  document.addEventListener('fullscreenchange',onFull)
  return ()=>{viewer.current?.dispose();document.removeEventListener('fullscreenchange',onFull)}
 },[])
 useEffect(()=>{viewer.current?.select(organ)},[organ])
 useEffect(()=>{viewer.current?.update(current,isolated,cut);viewer.current?.paint()},[current,isolated,cut,status])
 useEffect(()=>{viewer.current?.spin(rotating)},[rotating])
 useEffect(()=>{if(!notice)return;const t=setTimeout(()=>notify(''),4300);return()=>clearTimeout(t)},[notice])
 useEffect(()=>{
  function escape(e:KeyboardEvent){if(e.key==='Escape'){if(notice)notify('');else if(drawer)draw(false);else if(current){go(path.slice(0,-1));isolate(false);rotate(false)}}}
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
 <nav className="seg tabs"><button aria-pressed={!cut} onClick={()=>{reset();section(false)}}>Exterior</button><button aria-pressed={cut} onClick={()=>{if(organ==='Heart')notify('This heart model shows the exterior only. A cross-section is available for the eye.');else {reset();section(true)}}}>Cross-section</button></nav>
 <div className="shadow"/>
 <div className="viewport">
 <div className="canvas" ref={container}/>
 {status?<div className="loading" role="status">{status.startsWith('Loading')&&<i/>}{status}{status==='Model unavailable'&&<button onClick={()=>viewer.current?.select(organ)}>Retry</button>}</div>:
 (current?[current]:details.parts).map((p,i)=><button data-pin={i} key={p.name} title={p.name} aria-label={'Inspect '+p.name} className={'pin '+(current?'focus':'')} onClick={()=>{if(!current)inspect(p)}}>{current&&<span>{p.name}</span>}</button>)}
 </div>
 <nav className="tools"><button aria-pressed={rotating} onClick={()=>rotate(!rotating)}><RefreshCw/>Rotate</button><button onClick={()=>viewer.current?.zoom()}><Search/>Zoom</button><button onClick={reset}><RotateCw/>Reset</button></nav>
 </section>
 <aside className="details" key={key}>
 {current?<button className="back" onClick={()=>{go(path.slice(0,-1));isolate(false);rotate(false)}}><ArrowLeft/> Back to {(path.at(-2)?.name||organ).toLowerCase()}</button>:<div className="system">{details.system}</div>}
 <h1 className={(current?.name.length||0)>9?'long':''}>{current?.name||organ}</h1>
 <p>{current?.description||details.description}</p>
 {current&&<div className="function"><h3>Function</h3><p>{current.fn}</p></div>}
 {rows&&<div className="inspect"><h3>{current?'Explore sections':'Inspect a part'}</h3>{rows.map(p=><button className="row" key={p.name} onClick={()=>inspect(p,!!current)}><Sketch name={p.name}/><span>{p.name}</span><ChevronRight/></button>)}</div>}
 <button className="action" onClick={()=>current?(rotate(false),isolate(!isolated)):body()}>{current?(isolated?'Show surrounding anatomy':'Isolate '+current.name.toLowerCase()):'Show in full body'}</button>
 </aside></main>
 {notice&&<div role="status" className="notice"><Info/><span>{notice}</span><button aria-label="Dismiss" onClick={()=>notify('')}><X/></button></div>}
 </>
}
createRoot(document.getElementById('root')!).render(<App/>)



