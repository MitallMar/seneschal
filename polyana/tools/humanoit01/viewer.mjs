import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
const el=id=>document.getElementById(id)
async function openModel(){
 const stage=el('stage'),scene=new T.Scene(),camera=new T.PerspectiveCamera(31,1,.03,25)
 const renderer=new T.WebGLRenderer({antialias:true,alpha:true})
 renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.8))
 renderer.toneMapping=T.ACESFilmicToneMapping
 renderer.toneMappingExposure=1.04
 stage.prepend(renderer.domElement)
 const control=new OrbitControls(camera,renderer.domElement)
 control.enablePan=false
 control.minDistance=.36;control.maxDistance=8
 control.minPolarAngle=.36;control.maxPolarAngle=2.18
 function render(){renderer.render(scene,camera)}
 control.addEventListener('change',render)
 const buf=Uint8Array.fromBase64?Uint8Array.fromBase64(el('payload').textContent):Uint8Array.from(atob(el('payload').textContent),c=>c.charCodeAt(0))
 el('payload').remove()
 const imported=await new GLTFLoader().parseAsync(buf.buffer,'')
 const model=imported.scene
 scene.add(model)
 scene.add(new T.HemisphereLight(0xfffaff,0xd7d9de,1.48))
 function key(color,amount,x,y,z){
   const l=new T.DirectionalLight(color,amount)
   l.position.set(x,y,z);scene.add(l)
 }
 key(0xffe6d0,2.15,3.8,5.4,3.5)
 key(0xd0e6ff,.67,-5,2,2)
 key(0xffdcaf,2.8,-1.7,3,-4.2)
 const parts=[],bones=new Set()
 let tris=0
 model.traverse(o=>{
   if(o.isSkinnedMesh){
     if(parts.length===0){
       // The lightweight preview uses diffuse hair cards. No external HDR environment.
       o.material.anisotropy=0
       o.material.specularIntensity=.10
       o.material.roughness=.91
       o.material.alphaTest=.01
     }
     parts.push(o)
     tris+=o.geometry.index.count/3
     for(const b of o.skeleton.bones)bones.add(b)
     o.frustumCulled=false
   }
 })
 const head=model.getObjectByName('mixamorigHead')
 if(!head||bones.size!==52||tris!==41221||!parts.every(o=>o.morphTargetInfluences?.length===51))throw Error('Неожиданный скелет или число полигонов')
 const init=head.quaternion.clone()
 const world=head.getWorldQuaternion(new T.Quaternion())
 const inverse=world.clone().invert()
 const stages={full:[.858,3.57,.14,.045],near:[1.55,.724,.06,.025],back:[.858,3.57,Math.PI,.05]}
 let current='full'
 function view(id){
   current=id
   const [height,dist,yaw,alt]=stages[id]
   const d=dist*Math.max(1,(id==='near' ? .82 : .61)/camera.aspect)
   camera.position.set(d*Math.sin(yaw),height+alt*d,d*Math.cos(yaw))
   control.target.set(0,height,0)
   control.update()
   for(const key of Object.keys(stages))el(key).setAttribute('aria-pressed',String(key===id))
   render()
 }
 for(const id of Object.keys(stages))el(id).onclick=()=>view(id)
 const params=[
  ['turn','Поворот головы',-40,40,[]],
  ['blink','Закрыть глаза',0,100,['eyeBlinkLeft','eyeBlinkRight']],
  ['jaw','Открыть рот',0,100,['jawOpen']],
  ['smile','Улыбка',0,100,['mouthSmileLeft','mouthSmileRight']],
  ['brow','Поднять брови',0,100,['browInnerUp']]
 ]
 for(const [id,title,min,max,morphs] of params){
   const label=document.createElement('label')
   label.htmlFor=id
   const out=document.createElement('output'),input=document.createElement('input')
   input.id=id;input.type='range';input.min=min;input.max=max;input.value=0
   function change(){
     const val=Number(input.value)
     out.value=val+(id==='turn'?'°':'%')
     if(id==='turn'){
       const q=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),T.MathUtils.degToRad(val))
       head.quaternion.copy(init)
       if(val)head.quaternion.multiply(inverse).multiply(q).multiply(world)
     }else for(const mesh of parts)for(const m of morphs){
       const i=mesh.morphTargetDictionary[m]
       if(!Number.isInteger(i))throw Error(m)
       mesh.morphTargetInfluences[i]=val/100
     }
     render()
   }
   label.append(title,out,input);el('knobs').append(label)
   input.oninput=change;change()
 }
 el('reset').onclick=()=>{for(const [id] of params){el(id).value=0;el(id).oninput()}}
 const resize=()=>{
   const w=stage.clientWidth,h=stage.clientHeight
   camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h,false);view(current)
 }
 resize()
 new ResizeObserver(resize).observe(stage)
 el('tag').textContent='Потяните за модель, чтобы повернуть её'
 stage.dataset.ready='true'
}
openModel().catch(e=>{
 el('error').hidden=false
 el('error').textContent='Не удалось загрузить модель. Откройте страницу в Chrome или Edge с поддержкой WebGL 2. '+e.message
 console.error(e)
})
