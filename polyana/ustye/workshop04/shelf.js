import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js'
const $=id=>document.getElementById(id)
const {lib,table,assets,stats}=window.stock
const slots=Object.keys(lib.slots)
const press=(o,yes)=>o.setAttribute('aria-pressed',String(yes))
const draw=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true})
const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.01,40)
camera.position.z=6
const turn=new T.Group()
scene.add(turn)
scene.add(new T.HemisphereLight(0xfff1de,0xadc4d2,1.66))
for(const [color,power,x,y,z] of [[0xffe6c6,2.25,-3,5,4],[0xc3e6ff,1.15,5,1,2],[0xffdaa4,2.3,-4,2,-4]]){
 const l=new T.DirectionalLight(color,power)
 l.position.set(x,y,z);scene.add(l)
}
const win=$('window')
draw.setPixelRatio(Math.min(2,window.devicePixelRatio||1))
win.append(draw.domElement)
let slug='pleten',card,selected='heart',solo=null,spread=false,level='detail',pitch=-.08,yaw=-.27,scale=1,token=0
let meshes={},bounds={},center=new T.Vector3()
const cache=new Map(),loader=new GLTFLoader()
async function load(id){
 if(!cache.has(id)){
  let bytes=Uint8Array.from(atob(assets[id]),c=>c.charCodeAt(0))
  cache.set(id,loader.parseAsync(bytes.buffer,'').then(x=>x.scene.children[0]))
 }
 return (await cache.get(id)).clone()
}
function render(){
 const w=win.clientWidth,h=win.clientHeight
 if(!w||!h||!card||!meshes.board)return
 draw.setSize(w,h,false)
 const shape=card.size,ratio=w/h
 let span=shape[1]*.00116
 if(solo){const b=bounds[solo].getSize(new T.Vector3());span=Math.max(b.y,b.x/ratio,b.z,.13)*1.31}
 else span=Math.max(span,(spread?1.63:1.10)*.001*shape[0]/ratio)
 span/=scale
 Object.assign(camera,{top:span/2,bottom:-span/2,left:-span*ratio/2,right:span*ratio/2})
 camera.updateProjectionMatrix()
 turn.rotation.set(pitch,yaw,0,'YXZ')
 let z={board:0,face:.11,rim:.23,ties:.32,heart:.48,hold:-.29}
 center.set(0,0,0)
 if(solo)bounds[solo].getCenter(center)
 for(const s of slots){
  const node=meshes[s]
  node.visible=!solo||solo===s
  node.position.copy(center).multiplyScalar(-1)
  if(spread&&!solo)node.position.z+=z[s]*shape[1]*.001
 }
 draw.render(scene,camera)
}
function describe(){
 for(const s of slots)press($('eye-'+s),s===solo)
 press($('lod'),level==='lod')
 press($('apart'),spread)
 const {name,size}=card
 const original=slots.every(s=>card[s]===lib.recipes[slug][s])
 $('caption').textContent=original?name:'Своя сборка · '+lib.parts[card.board][1]
 $('metric').textContent=size.join(' × ')+' мм   /   '+(card.body?card.body==='orc_m'?'Орк · мужчина':'Человек · женщина':'Кулачный щит')+'   /   '+(level==='lod'?'Походная':'Подробная')
 $('flag').hidden=!solo&&!spread
 $('flag').textContent=solo?lib.parts[card[solo]][1]:'Разнесённые узлы'
 const id=card[selected],info=lib.parts[id],group=table[slug][selected][id][level]
 $('id').textContent=id
 $('about').textContent=info[1]+' · '+info[3]+'. Источник — '+info[2]+'.'
 $('take').href='stock/'+group+'/part.glb'
 $('take').download=id.replace('@','-')+'-'+level+'.glb'
 $('source').href='stock/'+group+'/kit.zip'
 $('source').download=id+'-'+level+'.zip'
 $('pieces').replaceChildren()
 for(const [leaf,title] of Object.entries(window.stock.details[group])){
  const link=document.createElement('a')
  link.textContent=title+' ↧';link.href='stock/'+group+'/'+leaf+'.zip'
  link.download=leaf+'-'+level+'.zip';link.title=leaf+' · Sculta, GLB, JSON'
  $('pieces').append(link)
 }
 $('edit').href='samples/'+slug+'/edit.blend'
 for(const el of $('presets').children)press(el,el.dataset.key===slug)
}
async function rebuild(){
 const current=++token
 $('export').disabled=true
 win.dataset.ready='no'
 const nodes=await Promise.all(slots.map(s=>load(table[slug][s][card[s]][level])))
 if(current!==token)return
 turn.clear();meshes={};bounds={}
 slots.forEach((s,i)=>{
  const o=nodes[i];o.name=s;o.userData={library_id:card[s]}
  bounds[s]=new T.Box3().setFromObject(o)
  meshes[s]=o;turn.add(o)
 })
 describe();render()
 $('export').disabled=false
 win.dataset.ready='yes'
}
function select(key){
 slug=key;card={...lib.recipes[key]}
 selected='heart';solo=null;spread=false;scale=1;pitch=-.08;yaw=-.27
 $('slots').replaceChildren()
 for(const s of slots){
  const div=document.createElement('div')
  div.className='part'
  const label=document.createElement('label')
  label.textContent=lib.slots[s]
  const sel=document.createElement('select')
  sel.id='choose-'+s
  for(const key in table[slug][s])sel.add(new Option(lib.parts[key][1],key))
  sel.value=card[s]
  sel.onfocus=()=>{selected=s;describe()}
  sel.onchange=()=>{
   card[s]=sel.value;selected=s
   if(solo)solo=s
   if(!spread){yaw=s==='hold'?Math.PI+.34:-.18;pitch=-.06;scale=1}
   rebuild()
  }
  label.append(sel)
  const eye=document.createElement('button')
  eye.id='eye-'+s;eye.title='Отдельно · '+lib.slots[s];eye.className='eye'
  eye.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M2 12Q12 -2 22 12Q12 26 2 12Z"/><circle cx="12" cy="12" r="3.1"/></svg>'
  eye.onclick=()=>{selected=s;solo=solo===s?null:s;scale=1;spread=false;yaw=s==='hold'?Math.PI+.46:-.32;pitch=-.11;describe();render()}
  div.append(label,eye);$('slots').append(div)
 }
 rebuild()
}
function save(data,type,name){
 const link=document.createElement('a')
 link.href=URL.createObjectURL(new Blob([data],{type}));link.download=name
 link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000)
}
$('recipe').onclick=()=>save(JSON.stringify(card,null,2),'application/json',slug+'-shield.json')
$('export').onclick=async()=>{
 const root=new T.Scene()
 const name=slug+'-'+level+'.glb'
 for(const s of slots){const o=meshes[s].clone();o.position.set(0,0,0);o.visible=true;root.add(o)}
 const data=await new GLTFExporter().parseAsync(root,{binary:true})
 save(data,'model/gltf-binary',name)
}
for(const [k,item] of Object.entries(lib.recipes)){
 const b=document.createElement('button')
 b.textContent=item.name;b.dataset.key=k;b.onclick=()=>select(k)
 $('presets').append(b)
}
$('count').textContent=stats.parts+' узлов · '+stats.details+' заготовок · '+stats.combinations+' сочетание'
for(const [key,a] of [['front',0],['rear',Math.PI],['side',Math.PI*.48],['reset',-.27]]){
 $(key).onclick=()=>{if(key==='reset')solo=null;scale=1;spread=false;yaw=a;pitch=key==='reset'?-.08:0;describe();render()}
}
$('apart').onclick=()=>{solo=null;spread=!spread;pitch=-.10;yaw=spread?-1.07:-.27;scale=1;describe();render()}
$('undo').onclick=()=>select(slug)
$('lod').onclick=()=>{level=level==='lod'?'detail':'lod';rebuild()}
win.onpointerdown=e=>{win.setPointerCapture(e.pointerId)}
win.onpointermove=e=>{if(win.hasPointerCapture(e.pointerId)){yaw+=e.movementX*.009;pitch=Math.max(-1.55,Math.min(1.55,pitch+e.movementY*.009));render()}}
win.onwheel=e=>{e.preventDefault();scale=Math.max(.5,Math.min(5,scale*Math.exp(-e.deltaY*.001)));render()}
new ResizeObserver(render).observe(win)
window.onunhandledrejection=e=>{$('note').textContent='Не удалось открыть деталь. '+e.reason}
select(slug)
