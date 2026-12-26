'use strict';
const $=id=>document.getElementById(id);
const all=s=>Array.from(document.querySelectorAll(s));
const el=(tag,txt)=>{const a=document.createElement(tag);a.textContent=txt;return a};
const fmt=(x,n=2)=>Number(x).toLocaleString('ru-RU',{minimumFractionDigits:n,maximumFractionDigits:n});
const titles={portrait:'Гончая в движении',decisions:'Сухая развилка',family:'Перенос на Матёрую'};
function playback(){
  const loop=$('loop'),video=$('screen'),dialog=$('player'),p=$('pause');
  let resume=false;
  function refresh(){p.textContent=loop.paused?'▶':'Ⅱ';p.setAttribute('aria-label',loop.paused?'Включить бег':'Приостановить бег')}
  loop.onpause=loop.onplay=refresh;
  if(matchMedia('(prefers-reduced-motion: reduce)').matches){loop.autoplay=false;loop.pause()}
  refresh();
  p.onclick=()=>loop.paused?loop.play():loop.pause();
  for(const button of all('[data-film]')){
    button.onclick=()=>{
      const k=button.dataset.film; resume=!loop.paused;loop.pause();
      $('filmName').textContent=titles[k];
      video.src=$('direct').href='60-gallery/films/'+k+'.mp4';
      dialog.showModal();
      video.play().catch(()=>{});
    };
  }
  $('close').onclick=()=>dialog.close();
  dialog.addEventListener('click',e=>{if(e.target===dialog&&e.offsetX<0)dialog.close()});
  dialog.addEventListener('close',()=>{video.pause();video.removeAttribute('src');video.load();if(resume)loop.play().catch(()=>{})});
}
function controls(id,labels,first,fn){
  const buttons=[];
  for(const [key,name] of Object.entries(labels)){
    const b=el('button',name);
    b.dataset.choice=key;
    $(id).append(b);buttons.push(b);
    b.onclick=()=>{for(const t of buttons){
      t.classList.toggle('on',t===b);t.setAttribute('aria-pressed',String(t===b));
    }fn(key)};
  }
  buttons.find(b=>b.dataset.choice===first).click();
}
const opts={H:'H · 48 668',M:'M · 26 792',L:'L · 13 698'};
function compare(){
  let phase='close_strike';
  const frame=$('comparison');
  all('.mesh').forEach((menu,i)=>{
    for(const [k,v] of Object.entries(opts))menu.add(new Option(v,k));
    menu.value=i?'M':'H';
  });
  all('.texture').forEach(menu=>{
    for(const s of ['1','2','4'])menu.add(new Option(s+'K',s));
    menu.value='2';
  });
  function update(){
    const iso=['16','32'].includes(phase);
    $('view').disabled=!iso;
    $('view').parentNode.hidden=!iso;
    frame.classList.toggle('small',iso);
    if(!iso)frame.classList.remove('zoom');
    const take=iso?phase+'_224_'+$('view').value+'_strike':phase;
    for(const letter of ['A','B']){
      const k=$('mesh'+letter).value+$('size'+letter).value;
      $('image'+letter).src='50-trials/matrix08/'+k+'_'+take+'.png';
    }
    const note=$('compareNote');
    note.textContent=iso?'Центр кадра 1920 × 1080. Мерка человека занимает '+(phase==='16'?'77,5':'34,7')+' пикселя по высоте. ':'Вид с одной камеры. Масштаб одинаковый для обоих вариантов.';
    if(iso){
      const switcher=el('button',frame.classList.contains('zoom')?'Вернуть 1:1':'Увеличить вдвое');
      note.append(switcher);
      switcher.onclick=()=>{frame.classList.toggle('zoom');update()};
    }
  }
  controls('features',{close_strike:'Бросок',face:'Пасть',close_run:'Опора',close_prepare:'Присед',warm:'Факел','16':'16 м','32':'32 м'},'close_strike',value=>{phase=value;update()});
  $('wipe').oninput=e=>frame.style.setProperty('--cut',e.target.value+'%');
  for(const target of all('#studio select'))target.onchange=update;
  $('swap').onclick=()=>{for(const part of ['mesh','size']){
    const a=$(part+'A'),b=$(part+'B');[a.value,b.value]=[b.value,a.value]
  }update()};
}
function charts(){
  let field='16',kind='s';
  function repaint(){
    const variant=$('costpick').value;
    const series=profile.benchmark.filter(r=>r.span==field&&r.mode===kind&&(!r.n||r.model===variant));
    const labels=['Фон','1 зверь','6 зверей','12 зверей','24 зверя'];
    const table=$('results');table.replaceChildren();
    let first,last;
    [0,1,6,12,24].forEach((n,j)=>{
      const r=series.find(row=>row.n===n);
      if(!n)first=r;if(n===24)last=r;
      const tr=el('tr','');
      tr.append(el('td',labels[j]));
      for(const k of ['wall_ms','wall_ms_p95','animate_ms','viewport_cpu_ms','viewport_gpu_ms','calls']){
        const td=el('td',fmt(r[k],k==='calls'?0:3));
        if(k==='wall_ms'){const b=el('span','');b.style.width=(r[k]*53)+'px';td.prepend(b)}
        tr.append(td)
      }
      table.append(tr);
    });
    $('delta').textContent='Со стаей из 24 зверей кадр стал длиннее на '+fmt(last.wall_ms-first.wall_ms,3)+' мс. Общие карты заняли ещё '+fmt(last.texture_mib-first.texture_mib,1)+' МиБ видеопамяти.';
  }
  controls('distances',{'16':'16 м','32':'32 м'},field,k=>{field=k;repaint()});
  controls('cameras',{s:'Неподвижно',r:'Поворот'},kind,k=>{kind=k;repaint()});
  $('costpick').onchange=repaint;
}
function quiz(){
  const names={start:'Разгон',prepare:'Укус',stop:'Торможение'};
  const cues={start:'Таз поджат, хвост поднят, передние лапы готовы принять вес.',prepare:'Морда опущена между плечами, корпус сжат перед выпадом.',stop:'Голова поднята, вес уходит назад, передние лапы упираются в грунт.'};
  let i,seq,points;
  const answers=all('[data-response]');
  function present(){
    const q=seq[i];
    $('counter').textContent='Кадр '+(i+1)+' / '+seq.length+'　·　Угадано '+points;
    $('pose').src='60-gallery/study/'+q.blind;
    $('feedback').textContent='';
    $('next').disabled=true;
    $('next').textContent=i===seq.length-1?'Завершить':'Следующий кадр　→';
    for(const a of answers){a.classList.remove('chosen');a.disabled=false}
  }
  function fresh(){
    i=points=0;seq=profile.quiz.slice();
    for(let n=seq.length-1;n>0;n--){const j=Math.floor(Math.random()*(n+1));[seq[n],seq[j]]=[seq[j],seq[n]]}
    present();
  }
  for(const a of answers)a.onclick=()=>{
    for(const b of answers)b.disabled=true;
    const q=seq[i],yes=q.pose===a.dataset.response;
    if(yes)points++;
    a.classList.add('chosen');
    $('feedback').textContent=(yes?'Верно. ':'Это '+names[q.pose].toLowerCase()+'. ')+cues[q.pose];
    $('counter').textContent='Кадр '+(i+1)+' / '+seq.length+'　·　Угадано '+points;
    $('next').disabled=false;
  };
  $('next').onclick=()=>{
    if(++i===seq.length){$('feedback').textContent='Угадано '+points+' из '+seq.length+'.';$('next').disabled=true;return}
    present();
  };
  $('fresh').onclick=fresh;
  $('enlarge').onclick=()=>{$('enlarge').textContent=$('pose').classList.toggle('zoomed')?'Вернуть 1:1':'Увеличить'};
  fresh();
}
playback();compare();charts();quiz();
