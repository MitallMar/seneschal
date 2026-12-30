// The new motion is part of the GLB. The optional switch restores three original
// rotation tracks from Trident15 without duplicating textures or geometry.
exports.stage=(src,swap)=>{
 let s=swap(src,'const cams={','const cams={close:[-1,.073,.11,.576],');
 s=swap(s,"[39,'Пике'],[56,'Укол'],[72,'Отход']","[39,'Пике'],[49,'Подготовка'],[53,'Толчок'],[56,'Укол'],[61,'Возврат брюшка']");
 s=swap(s,"[48,'Вынос жала'],[55,'Укол'],[58,'Выход из пике']",
      "[39,'Подготовка'],[50,'Толчок'],[56,'Укол'],[57,'Отдёргивание'],[62,'Выход из пике']");
 s=swap(s,"let action,dirty=true",`
 const previous=asset.animations.find(a=>a.name==='Dive').clone();
 previous.name='Previous';
 for(const [name,q] of Object.entries(RAW.previous)){
   const track=previous.tracks.find(t=>t.name===joints[name].name+'.quaternion');
   if(!track||track.values.length!==q.length)throw Error('Прежняя поза не найдена: '+name);
   track.values.set(q);
 }
 acts.Previous=mixer.clipAction(previous);
 acts.Previous.setLoop(T.LoopOnce,1);acts.Previous.clampWhenFinished=true;
 let action,dirty=true`);
 s=swap(s,'function evaluate(key,f){',"function evaluate(key,f){ if(key==='Dive'&&state.old)key='Previous';");
 s=swap(s,"else if(state.cam==='strike'){",`
   else if(state.cam==='close')aim=joints.Thorax.localToWorld(V(0,.154,-.118));
   else if(state.cam==='strike'){`);
 s=swap(s,'function sync(){',`function sync(){
   $('swap').hidden=state.plain;
   $('new').setAttribute('aria-pressed',String(!state.old));
   $('old').setAttribute('aria-pressed',String(!!state.old));
   $('section').setAttribute('aria-pressed',String(!!state.section));
 `);
 s=swap(s,"function set(opts){",`function set(opts){
   if(opts.clip&&opts.section==null)opts.section=false;
   if(opts.clip==='Dive'&&state.cam.startsWith('tact')&&opts.run&&opts.cam==='strike')opts.cam=state.cam;
 `);
 s=swap(s,'function seek(f){',`function seek(f){
   if(state.section&&(f<34||f>76)){state.section=false;$('section').setAttribute('aria-pressed','false')}
 `);
 s=swap(s,"$('run').onclick=play;",`
 $('old').onclick=()=>set({old:true});
 $('new').onclick=()=>set({old:false});
 $('section').onclick=()=>set({clip:'Dive',f:34,run:true,loop:true,section:true,speed:.25,
   ...(state.cam.startsWith('tact')?{}:{cam:'close',angle:0})});
 $('run').onclick=play;`);
 s=swap(s,"if(state.f>=end()){",`if(state.section&&state.f>=76){
       if(!state.loop){state.f=76;state.run=false}
       else state.f=34+(state.f-76)%42;
     }else if(state.f>=end()){`);
 s=swap(s,'f:state.f>=end()?0:state.f','f:state.section&&state.f>=76?34:state.f>=end()?0:state.f');
 s=swap(s,"size();set({cam:'shell'});","size();set({cam:'close',clip:'Dive',f:49,speed:.25,section:true,old:false});");
 s=swap(s,"$('stamp').textContent=name;",`$('stamp').textContent=(key==='Dive'&&state.old&&f>=39&&f<62)?(f===56?'Укол':'Прежнее пике'):name;`);
 return s;
};
exports.page=html=>html.replace('M4 &nbsp; / &nbsp; 14','M4 &nbsp; / &nbsp; 16')
 .replace('Трезубец · В2 «Сколы»','Толчок брюшком')
 .replace('Пикировщик M4 · В2 «Сколы»','Пикировщик M4 · Укол в пике')
 .replace('<button data-cam="strike">','<button data-cam="close">Брюшко</button><button data-cam="strike">')
 .replace('<div id="stamp">','<div id="swap"><button id="old">15 · Прежде</button><button id="new">16 · С толчком</button><button id="section">Повтор укола</button></div><div id="stamp">')
 .replace('max-width:1390px','max-width:1480px').replace('max-width:1170px','max-width:1270px')
 .replace('</style>',`
 #swap{position:absolute;left:50%;bottom:12px;transform:translateX(-50%);display:flex;gap:4px;white-space:nowrap;background:#faf6ecef;padding:4px;border-radius:10px;box-shadow:0 2px 6px #2222}
 #swap button{padding:7px 12px;font-size:15px}
 #swap #section[aria-pressed=true]{color:white;background:#9c441b;border-color:#9c441b}
 #caption{max-width:27vw}
 @media(min-width:821px) and (max-width:1420px){nav{flex-wrap:wrap;justify-content:center;padding:8px 14px}nav button,nav select{font-size:14px;padding:7px 8px}}
 @media(max-width:945px){#caption{display:none}}
 @media(max-width:540px){#swap button{font-size:12px;padding:7px 6px}#swap{gap:2px;bottom:6px}#frame{font-size:11px}#stamp{font-size:15px}}
 </style>`);
