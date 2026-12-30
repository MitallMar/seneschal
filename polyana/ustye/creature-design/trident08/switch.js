(function init(){
 if(!window.studio){requestAnimationFrame(init);return}
 const {parts,set,state}=window.studio;
 const wings=[parts['Membrane.L'],parts['Membrane.R']];
 const base=wings.map(m=>m.geometry);
 const forms=[base,...setting.slice(1).map(pair=>pair.map((txt,i)=>{
   const g=base[i].clone(),n=g.attributes.position.count;
   const data=Uint8Array.from(atob(txt),ch=>ch.charCodeAt(0)).buffer;
   if(data.byteLength!==48*n)throw Error('Размер перепонки');
   for(const [a,dt,k,start] of [['position',Float32Array,3,0],['normal',Float32Array,3,12],['skinIndex',Uint16Array,4,24],['skinWeight',Float32Array,4,32]]){
     const attr=g.attributes[a];attr.array.set(new dt(data,n*start,n*k));attr.needsUpdate=true;
   }
   return g;
 }))];
 const messages=['А · Исходная перепонка. Три узких зубца.','Б · Половина прежней глубины. Площадь больше примерно на 20%. При укладке складки приподнимаются.','В · Пятая часть прежней глубины. Площадь больше примерно на 33%. При укладке есть пересечения.'];
 function choose(n){
   wings.forEach((m,i)=>m.geometry=forms[n][i]);
   document.querySelectorAll('[data-form]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.form===n)));
   document.getElementById('amount').textContent=messages[n];
   set({form:n});
 }
 document.querySelectorAll('[data-form]').forEach(b=>b.onclick=()=>choose(+b.dataset.form));
 document.addEventListener('keydown',e=>{if(['1','2','3'].includes(e.key)&&!e.altKey&&!e.ctrlKey&&!e.metaKey)choose(+e.key-1)});
 window.choose=choose;
 choose(1);set({cam:'top',clip:'Unfurl',f:116,lid:'off'});
})();
