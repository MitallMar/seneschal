import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

const v = (x=0,y=0,z=0)=>new T.Vector3(x,y,z);
const clamp = T.MathUtils.clamp;
const models = new Map();
const loader = new GLTFLoader();
const q = s=>document.querySelector(s);
window.__hammerData = Object.create(null);

// Script payloads avoid file: fetch restrictions. Load only currently requested versions.
function bytes(meta) {
  return new Promise((resolve,reject)=>{
    const node = document.createElement('script');
    node.src=meta.script+'?'+meta.sha.slice(0,12);
    node.onload=()=>{
      try {
        const data = window.__hammerData[meta.key];
        delete window.__hammerData[meta.key];
        if (!data) throw Error('Нет данных '+meta.key);
        if (Uint8Array.fromBase64) resolve(Uint8Array.fromBase64(data).buffer);
        else {
          const text = atob(data), a = new Uint8Array(text.length);
          for(let i=0;i<text.length;i++)a[i]=text.charCodeAt(i);
          resolve(a.buffer);
        }
      }catch(e){reject(e)}finally{node.remove()}
    };
    node.onerror=()=>{node.remove();reject(Error('Не открывается '+meta.script))};
    document.head.append(node);
  });
}
function load(meta) {
  const existing = models.get(meta.key);
  if(existing){models.delete(meta.key);models.set(meta.key,existing);return existing.pending}
  const entry = {};
  models.set(meta.key,entry);
  entry.pending = bytes(meta).then(data=>loader.parseAsync(data,'')).then(result=>{
    entry.root = result.scene;
    return result.scene;
  }).catch(e=>{models.delete(meta.key);throw e});
  return entry.pending;
}
function limitCache(active) {
  for(const [key,item] of models) {
    if(models.size<=6)break;
    if(!item.root || active.has(key))continue;
    const all=new Set();
    item.root.traverse(node=>{
      if(!node.isMesh)return;
      all.add(node.geometry);
      for (const mat of [node.material].flat()) {
        all.add(mat);
        for(const x of Object.values(mat))if(x?.isTexture)all.add(x);
      }
    });
    for (const a of all){a.dispose();a.image?.close?.()}
    models.delete(key);
  }
}

// Grouped displacements in the coordinate frame of the grip. Copied parts may share geometry.
function offset(name, c) {
  const dx = Math.sign(c.x)||1, dz = Math.sign(c.z)||1;
  if (/^Wood_haft/.test(name))return v();
  if (/^Wrap_/.test(name))return v(.091,0,0);
  if (/^Hide_/.test(name))return v(-.091,0,0);
  if (/ferruledown/.test(name))return v(0,-.045,0);
  if (/ferruleup/.test(name))return v(-.09,.042,0);
  if (/gripstop/.test(name))return v(.09,.055,0);
  if (/_butt/.test(name))return v(0,-.076,0);
  if (/_end/.test(name))return v(0,-.117,0);
  if (/cheek/.test(name))return v(.043*dz,.004,.065*dz);
  if (/_pin|_lock/.test(name))return v(.073*dz,.004,.105*dz);
  if (/Bronze_neck/.test(name))return v(-.154,-.043,0);
  if (/Inlay_neck/.test(name))return v(-.154,-.009,0);
  if (/_socket/.test(name))return v(0,.081,0);
  if (/_tenon/.test(name))return v(.124,-.065,0);
  if (/_keycap/.test(name))return v(.192,-.068,0);
  if (/_key/.test(name))return v(.192,-.101,0);
  if (/_mark/.test(name))return v(dz*.146,.018,dz*.194);
  if (/_table/.test(name))return v(dz*.111,.018,dz*.137);
  if (/_seal/.test(name))return v(dz*.060,.018,dz*.081);
  if (/_strike|_poll|Edge_(left|right|cap|surf|face|back)/.test(name))return v(dx*.131,.154,0);
  if (/_stud/.test(name))return v(dx*.076,.154,dz*.058);
  if (/_cuff|_ring|_hoop|_collar|_lip/.test(name)){
    const distance = /_lip(high|low)/.test(name)?.09 : /^Bronze/.test(name)?.04:.081;
    return v(dx*distance,.154,0);
  }
  if (/_boss/.test(name))return v(dx*.081,.154+(c.y-.382)*.66,c.z*.87);
  if (/_ear/.test(name))return v(.041*dx,.205,.099*dz);
  if (/_foot/.test(name))return v(.04*dx,.201,0);
  if (/_jaw/.test(name))return v(-.059,.154,0);
  if (/_fork/.test(name))return v(-.059,.154,.072*dz);
  if (/_mid/.test(name))return v(-.029,.154,0);
  if (/Iron_step/.test(name))return v(name.endsWith('0')?-.077:-.031,.154,0);
  if (/Bronze_band/.test(name))return v(name.endsWith('0')?-.098:-.053,.154,0);
  if (/Bronze_step/.test(name))return v(/step[01]/.test(name)?-.077:-.031,.154,.082*dz);
  if (/_tail|Iron_back/.test(name))return v(/^Bronze/.test(name)?.101:.062,.154,0);
  if (/_wave/.test(name))return v(0,.154,.116*dz);
  if (/Iron_crest/.test(name))return v(0,.223,0);
  if (/Bronze_crest/.test(name))return v(0,.261,.075*dz);
  if (/_arch/.test(name))return v(0,.239,0);
  if (/^Steel_/.test(name))return v(0,.154,0);
  if (/_ridge/.test(name))return v(0,.274,dz*.069);
  return v(c.x*1.04,c.y*.37,c.z*2.7);
}
const grey = new T.MeshStandardMaterial({color:0x858d8b,roughness:.64,metalness:.2,flatShading:true});
const picked = new T.MeshStandardMaterial({color:0xf7b953,roughness:.38,metalness:.32,emissive:0x422305,flatShading:true});
const wire = new T.MeshBasicMaterial({color:0xa8dfce,wireframe:true});
const selectedWire = new T.MeshBasicMaterial({color:0xffbc53,wireframe:true});

export class Studio {
  constructor(canvas, db, lookup) {
    this.db=db;
    this.lookup=lookup;
    this.canvas=canvas;
    this.frame=canvas.parentElement;
    this.renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true,powerPreference:'high-performance'});
    this.renderer.autoClear=false;
    this.renderer.setClearColor(0,0);
    this.renderer.toneMapping=T.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure=.88;
    this.renderer.outputColorSpace=T.SRGBColorSpace;
    const pmrem=new T.PMREMGenerator(this.renderer), room=new RoomEnvironment();
    this.env=pmrem.fromScene(room,.03);
    room.dispose();pmrem.dispose();
    this.camera=new T.OrthographicCamera(-1,1,1,-1,.01,18);
    this.unit=new T.Box3();this.head=new T.Box3();
    for (const item of db.items) for(const asset of Object.values(item.models)) {
      this.unit.union(new T.Box3(v(...asset.min),v(...asset.max)));
      if(asset.head)this.head.union(new T.Box3(v(...asset.head[0]),v(...asset.head[1])));
    }
    this.h = this.unit.getSize(v()).y;
    this.center = this.unit.getCenter(v());
    this.hand = false;
    this.wipe = window.innerWidth<590;
    this.percent=.5;
    this.comparing = false;
    this.sampleOnly = false;
    this.generation=0;
    this.frames = [];
    this.preset('hero');
    this.controls();
    this.observer=new ResizeObserver(()=>this.requestDraw());
    this.observer.observe(this.frame);
  }
  async slot(state, hand) {
    const info = this.lookup(state);
    const figure = hand && (state.stage==='far'?this.db.figures.far:this.db.figures.near);
    if(hand&&!figure)throw Error('Для этой версии не подготовлена фигура');
    const [weapon,actor] = await Promise.all([load(info),figure?load(figure):null]);
    const scene=new T.Scene();
    scene.environment=this.env.texture;
    const body=actor?.clone(true);
    if(body)scene.add(body);
    const root=weapon.clone(true);
    const anchor=body?.getObjectByName('SOCKET');
    if(body&&!anchor)throw Error('Не найдена точка SOCKET');
    root.updateMatrixWorld(true);
    const pieces=[];
    let tris=0;
    root.traverse(node=>{
      if(!node.isMesh)return;
      const bounds=new T.Box3().setFromObject(node);
      const name=node.name;
      const count = (node.geometry.index?.count||node.geometry.attributes.position.count)/3;
      const delta = offset(name,bounds.getCenter(v()));
      // Move in object space even if Sculta reused the mesh through a transformed node.
      if(node.parent){
        const inv=node.parent.matrixWorld.clone().invert();
        delta.applyMatrix4(inv).sub(v().applyMatrix4(inv));
      }
      pieces.push({node,name,count,material:node.material,base:node.position.clone(),delta});
      tris+=count;
    });
    if(tris!==info.tris)throw Error('Не совпало число треугольников '+info.key);
    (anchor||scene).add(root);
    scene.updateMatrixWorld(true);
    if(anchor&&!root.matrixWorld.equals(anchor.matrixWorld))throw Error('Смещена точка хвата '+info.key);
    const lights=[new T.DirectionalLight(),new T.DirectionalLight(),new T.DirectionalLight(),new T.HemisphereLight()];
    scene.add(...lights);
    return {scene, root, state:{...state}, pieces, keys:[info.key,figure?.key], anchor, lights, tris};
  }
  async replace(a,b,hand) {
    const id=++this.generation;
    this.frame.setAttribute('aria-busy','true');
    const busy=q('#busy');
    busy.textContent='Загружаем…';
    const delay=setTimeout(()=>{if(id===this.generation)busy.hidden=false},190);
    try {
      await new Promise(resolve=>requestAnimationFrame(resolve));
      if(id!==this.generation)return false;
      const fresh=await Promise.all([a?this.slot(a,hand):null,this.slot(b,hand)]);
      if(id!==this.generation)return false;
      const changed = hand!==this.hand;
      this.hand=hand;
      this.frames=fresh;
      if(changed)this.preset('hero');
      busy.hidden=true;
      this.decorate();
      this.draw();
      limitCache(new Set(fresh.flatMap(frame=>frame?.keys||[])));
      this.frame.setAttribute('aria-busy','false');
      this.frame.dataset.model=fresh[1].keys[0];
      this.frame.dataset.saved=fresh[0]?.keys[0]||'';
      this.frame.dataset.figure=fresh[1].keys[1]||'';
      return true;
    }catch(error){
      if(id!==this.generation)return false;
      busy.hidden=false;busy.textContent=error.message;
      this.frame.setAttribute('aria-busy','false');
      this.frame.dataset.model='error';
      console.error(error);
      return false;
    }finally{clearTimeout(delay)}
  }
  decorate() {
    for(const slot of this.frames)if(slot){
      const {state,scene,lights}=slot;
      const raw=state.stage==='raw';
      for(const [i,p] of slot.pieces.entries()) {
        const selected=raw && state.part===i;
        p.node.position.copy(p.base);
        if(raw)p.node.position.addScaledVector(p.delta,state.spread/100);
        p.node.material=this.wire?(selected?selectedWire:wire):(raw?(selected?picked:grey):p.material);
      }
      const [key,fill,rim,sky]=lights;
      scene.environmentIntensity=this.warm?.39:.89;
      key.color.setHex(this.warm?0xffba70:0xffdfb5);
      key.intensity=this.warm?3.38:2.1;
      fill.color.setHex(this.warm?0x8db1d4:0xacc8df);
      fill.intensity=this.warm?.51:.85;
      rim.color.setHex(this.warm?0xf9bf6f:0xfef5dc);
      rim.intensity=2.1;
      sky.color.setHex(0xfaf2d8);
      sky.groundColor.setHex(0x5d4931);
      sky.intensity=this.warm?.22:.51;
      scene.updateMatrixWorld(true);
    }
    this.requestDraw();
  }
  setSpread(spread,part) {
    if(!this.frames[1])return;
    Object.assign(this.frames[1].state,{spread,part});
    this.decorate();
  }
  pickPart(clientX,clientY) {
    const b=this.frames[1];
    if(!b||b.state.stage!=='raw'||this.sampleOnly||this.frame.getAttribute('aria-busy')==='true')return;
    const rect=this.canvas.getBoundingClientRect();
    const f=(clientX-rect.left)/rect.width;
    if(this.comparing&&f<this.fraction)return;
    const x=this.separate?(f-.5)*2:f;
    const y=(clientY-rect.top)/rect.height;
    const ray=new T.Raycaster();
    ray.setFromCamera(new T.Vector2(x*2-1,1-y*2), this.camera);
    const hit=ray.intersectObjects(b.pieces.map(p=>p.node),false)[0];
    const selected=b.pieces.findIndex(p=>p.node===hit?.object);
    this.onPart?.(selected===b.state.part?-1:selected);
  }
  preset(which) {
    this.view=which;
    this.zoom=1;
    this.panX=this.panY=0;
    const poses={
      hero:this.hand?[-.33,-.105,0]:[-.36,-.18,.54],
      front:[0,0,0],
      head:this.hand?[-.43,-.20,0]:[-.26,-.20,0],
      grip:this.hand?[-.85,-.22,.04]:[.30,-.10,.14],
      end:this.hand?[-1.42,-.07,0]:[-Math.PI/2,0,0]
    };
    [this.yaw,this.pitch,this.roll]=poses[which];
    this.mark(which);
    this.requestDraw();
  }
  mark(which){
    for(const btn of document.querySelectorAll('[data-preset]'))btn.setAttribute('aria-pressed',String(btn.dataset.preset===which));
  }
  requestDraw(){
    if(this.pending)return;
    this.pending=requestAnimationFrame(()=>{this.pending=0;this.draw()});
  }
  get separate(){return this.comparing&&!this.wipe&&!this.sampleOnly}
  get fraction(){return this.wipe?this.percent:.5}
  cameraSetup(w,h) {
    const cam=this.camera, mode=this.view;
    const aspect=w/h, y=this.h;
    const center=this.center.clone();
    const spread=Math.max(...this.frames.map((slot,i)=>slot && (i===1 || this.comparing || this.sampleOnly) &&
      slot.state.stage==='raw'?slot.state.spread/100:0));
    const head=(this.head.isEmpty()?this.unit.max.y-y*.116:this.head.getCenter(v()).y)+.171*spread;
    let height=y*1.135+.445*spread, width=y*.865+.495*spread;
    center.y+=spread*.084;
    if(mode==='front')width=y*.67+.38*spread;
    if(mode==='end')width=y*.50+.18*spread;
    if(this.hand){
      center.set(-.055,.9,.20);
      height=2.06; width=1.6;
    }
    if(mode==='grip'||mode==='head'){
      center.set(0,mode==='grip'?0:head,0);
      if(this.hand)center.applyMatrix4(this.frames[1].anchor.matrixWorld);
      width=mode==='grip'?.29:y*.64+spread*.41;
      height=mode==='grip'?.29:y*(this.hand?.62:.5)+spread*.235;
    }
    this.span=Math.max(height,width/aspect)/this.zoom;
    this.width=this.span*aspect;
    cam.left=-this.width/2;cam.right=-cam.left;cam.top=this.span/2;cam.bottom=-cam.top;
    cam.quaternion.setFromEuler(new T.Euler(this.pitch,this.yaw,this.roll,'YXZ'));
    cam.position.set(this.panX,this.panY,5).applyQuaternion(cam.quaternion).add(center);
    cam.updateProjectionMatrix();cam.updateMatrixWorld(true);
    this.canvas.dataset.camera=[...cam.position.toArray(),...cam.quaternion.toArray(),this.span].map(x=>x.toFixed(5)).join(',');
    const px=h/this.span;
    const desired=Math.max(26,Math.min(83,w*.19));
    const scale=q('#scale');
    const step=[.001,.002,.005,.01,.02,.05,.1,.2,.5,1].filter(t=>t*px<=desired).at(-1)||.001;
    scale.style.width=Math.round(step*px)+'px';
    scale.firstElementChild.textContent=step<.01?Math.round(step*1000)+' мм':Math.round(step*100)+' см';
  }
  draw() {
    if(!this.frames[1])return;
    const renderer=this.renderer, w=this.frame.clientWidth, h=this.frame.clientHeight;
    if(w<2||h<2)return;
    const dpr=Math.min(window.devicePixelRatio || 1,1.9);
    if(renderer.getPixelRatio()!==dpr)renderer.setPixelRatio(dpr);
    if(this.sw!==w||this.sh!==h){renderer.setSize(w,h,false);this.sw=w;this.sh=h}
    const pair = (this.comparing||this.sampleOnly)&&this.frames[0];
    const split=!!pair&&this.separate;
    const divide=Math.round(w*this.fraction);
    this.cameraSetup(split?Math.floor(w/2):w,h);
    const cut=q('#cut');
    cut.hidden=!pair||this.sampleOnly;
    cut.classList.toggle('draggable',this.wipe);
    cut.style.left=divide+'px';
    renderer.setScissorTest(false);
    renderer.clear();
    renderer.setScissorTest(true);
    const pass=(slot,x,width)=>{
      renderer.setViewport(split?x:0,0,split?width:w,h);
      renderer.setScissor(x,0,width,h);
      const [key,fill,rim]=slot.lights;
      key.position.set(-2.2,3.8,3.4).applyQuaternion(this.camera.quaternion);
      fill.position.set(3.2,1.4,1.6).applyQuaternion(this.camera.quaternion);
      rim.position.set(2,2.1,-3.3).applyQuaternion(this.camera.quaternion);
      renderer.render(slot.scene,this.camera);
    };
    if(pair && !this.sampleOnly) {
      pass(this.frames[0],0,divide);
      pass(this.frames[1],divide,w-divide);
    } else pass(pair ? this.frames[0]:this.frames[1],0,w);
    renderer.setScissorTest(false);
  }
  magnify(factor, clientX, clientY) {
    const old=this.zoom;
    this.zoom=clamp(old*factor,.48,10);
    if(this.width&&clientX!=null){
      const rect=this.canvas.getBoundingClientRect();
      const pane=rect.width/(this.separate?2:1);
      this.panX+=(((clientX-rect.left)%pane)/pane-.5)*this.width*(1-old/this.zoom);
      this.panY+=(.5-(clientY-rect.top)/rect.height)*this.span*(1-old/this.zoom);
    }
    this.requestDraw();
  }
  controls(){
    const c=this.canvas, cut=q('#cut'), pointers=new Map();
    let pinch=0,start=null;
    c.oncontextmenu=e=>e.preventDefault();
    c.onpointerdown=e=>{
      c.setPointerCapture(e.pointerId);
      pointers.set(e.pointerId,[e.clientX,e.clientY]);
      start=pointers.size===1&&e.button===0&&!e.shiftKey?[e.clientX,e.clientY]:null;
      if(pointers.size===2)pinch=0;
    };
    c.onpointercancel=c.onlostpointercapture=e=>{pointers.delete(e.pointerId);start=null};
    c.onpointerup=e=>{
      if(start&&Math.hypot(e.clientX-start[0],e.clientY-start[1])<4)this.pickPart(e.clientX,e.clientY);
      start=null;pointers.delete(e.pointerId);
    };
    c.onpointermove=e=>{
      const last=pointers.get(e.pointerId);
      if(!last||!this.span)return;
      pointers.set(e.pointerId,[e.clientX,e.clientY]);
      if(pointers.size>1) {
        const [[x,y],[a,b]]=[...pointers.values()];
        const distance=Math.max(1,Math.hypot(x-a,y-b));
        if(pinch)this.magnify(distance/pinch,(x+a)/2,(y+b)/2);
        pinch=distance;
        return;
      }
      const dx=e.clientX-last[0],dy=e.clientY-last[1];
      if((e.buttons&6)||e.shiftKey){
        this.panX-=dx*this.span/c.clientHeight;
        this.panY+=dy*this.span/c.clientHeight;
      }else{
        this.yaw-=dx*.009;
        this.pitch=clamp(this.pitch-dy*.009,-Math.PI/2,Math.PI/2);
        this.mark(null);
      }
      this.requestDraw();
    };
    c.addEventListener('wheel',e=>{
      e.preventDefault();
      this.magnify(Math.exp(-clamp(e.deltaY*(e.deltaMode===1?16:1),-300,300)*.00165),e.clientX,e.clientY);
    },{passive:false});
    c.ondblclick=()=>this.preset('hero');
    cut.onpointerdown=e=>{cut.setPointerCapture(e.pointerId);e.preventDefault()};
    cut.onpointermove=e=>{
      if(!cut.hasPointerCapture(e.pointerId))return;
      const rect=c.getBoundingClientRect();
      this.percent=clamp((e.clientX-rect.left)/rect.width,.017,.983);
      this.requestDraw();
    };
    cut.ondblclick=()=>{this.percent=.5;this.requestDraw()};
  }
}
