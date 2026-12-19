const edition='Книга разработчика',extraGroups={scenes:'Разборы'}
const summary='Меняйте день возвращения и режим работ. Проследите, кому достался корм, куда переместилась стая и какой след заметит капитан.'
const startLink='<a class="chip" href="#browse?g=scenes">Разборы решений</a>'
let day=18
const bar=(label,value,max)=>`<div><b>${esc(label)}</b><span><i style="width:${value/max*100}%"></i></span><b>${value}/${max}</b></div>`
const line=(heads,rows)=>'<div class="table"><table><thead><tr>'+heads.map(h=>'<th>'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(([on,...cells])=>`<tr class="${on?'active':''}">${cells.map(c=>'<td>'+esc(c)+'</td>').join('')}</tr>`).join('')+'</tbody></table></div>'
let mode='atlas_strip'
function timeline(k){
 const w=d.web[k],data=d.results[mode][k],v=data.series[day/6]
 const rows=Object.entries(d.modes).map(([m,t])=>{
   const r=d.results[m][k].series[day/6]
   return [mode===m,t,r.quarry,r.root,r.prey,r.hunter,r.scavenger,r.shelter,r.crew,r.other]
 })
 const hints=[v.affected?w.scar:'',v.low?w.low_sign:'',mode==='atlas_loss'?w.after_loss:'',v.observed_rival?w.rival_sign:''].filter(Boolean)
 return note('Доли в шкалах показывают число партий или местных групп относительно предела. День 0 — сразу после первого решения. В базовом состоянии 5 и 6 партий, 8 групп собирателей, 2 охотников и 2 падальщиков.')+
  '<div class="choices">'+Object.entries(d.modes).map(([m,t])=>`<button type="button" aria-pressed="${m===mode}" data-mode="${m}" class="${m===mode?'on':''}">${esc(t)}</button>`).join('')+'</div>'+
  '<div id="phase">'+phase(k)+'</div>'+line(['Режим','Цель','Корм','Едоки','Охота','Падальщики','Ушли','Наши','Чужие'],rows)+
  note('Наши и чужие — накопленный вынос целевого материала в партиях. Ушли — группы едоков во временном убежище за ступенью. В число местных они не входят. В узком окне таблицу можно прокручивать.')+
  (hints.length?tip('Разбор на этот день',hints.join(' '),true):note('Изъятия в пределах порога, нет сценарного признака срыва. Отсутствие следа не доказывает безопасность.'))+
  `<details><summary>Откуда взялись числа</summary>${modelText()}${facts([['В этом районе','Приток за 6 суток до '+w.flux+' долей восстановления. Укрытий на переходе до '+w.shelter_cap+'.'],
  ['Баланс цели','Начальные 5 + восстановлено '+v.recovered+' − наши '+v.crew+' − соперники '+v.other+' = осталось '+v.quarry+'.'],
  ['Баланс корма','Начальные 6 + восстановлено '+v.root_recovered+' − наши '+v.crew_root+' − соперники '+v.other_root+' = осталось '+v.root+'.'],
  ['Временная конкуренция','К этому дню гостям на границе уступлено порций кроны · '+v.shared+'.']])}</details>`
}
function phase(k){
 const w=d.web[k],v=d.results[mode][k].series[day/6]
 return `<div class="bars">${bar(name(w.quarry),v.quarry,5)}${bar(name(w.root),v.root,6)}${bar(name(w.grazer),v.prey,10)}${bar(name(w.hunter),v.hunter,2)}${bar(name(w.scavenger),v.scavenger,3)}${bar('Убежище',v.shelter,w.shelter_cap)}</div>`+
 note('Качество первой доступной партии · '+(v.quality||'пусто')+'. Невыполненная часть всех заявок с начала пробы · '+v.unfilled+' партий.')
}
function modelText(){
 return facts([['Без работ','Те же кормовые ходы, только без экспедиций. Через 36 спокойных суток выдерживается одна партия.'],
 ['По заказу','Одна целевая партия в дни 0, 12, 24, 36, 48. Во всех районах одновременно.'],
 ['Сплошной сбор','По 5 партий цели и корма каждые 6 суток с 0 до 30 включительно. Уходит лишь доступное. Затем отдых до дня 72.'],
 ['Соперники','Обычный заказ. На 6-й день другие запрашивают 5 целевых и 4 кормовые партии перед нашим повторным визитом.'],
 ['Гибель охотников','Обычный заказ с гибелью двух групп в начале. Другие охотники в районе остаются за рамкой счётчика.'],
 ['Нет притока','Те же заявки, что при сплошном сборе. Восстановление отключено, у пограничных убежищ остаётся подстилка.'],
 ['Что считается','По одной цепи на район, в группах. Едоки потребляют съёмный прирост, целое основание остаётся. Голод ведёт к уходу за ступень или гибели. Без пары групп нет приплода. Остатки учитываются один раз.'],
 ['Граница','Проверка гипотезы на 72 суток. Перемены ландшафта по порогу — варианты для постановки сцен. Числа не утверждены автором.']])
}
function afterRender(k){
 const slider=$('#day')
 if(!slider)return
 const update=()=>{
   $('#dayValue').textContent=day
   $('#sim').innerHTML=timeline(k)
 }
 slider.oninput=()=>{day=Number(slider.value);update()}
 $('#sim').onclick=e=>{const m=e.target.dataset.mode;if(m){mode=m;update();$('#sim .on').focus({preventScroll:true})}}
 update()
}
function floorExtra(k){
 const w=d.web[k],r=d.sites[k],route=Object.values(d.routes).find(x=>x.floor===k)
 return title('Что поддерживает жизнь')+facts([['Вода',r.water],['Энергия и корм',r.energy],['Укрытия',r.refuge],['За что спорят',w.territory],['Предел выводка',w.limit],['Ход за ступень',w.migration]])+
 related('Корм, собиратель, охотник и падальщик',[w.root,w.grazer,w.hunter,w.scavenger])+
 related('Сосед, цель работ, риск и район перехода',[w.competitor,w.quarry,w.hazard,w.to])+
 title('Повторный поход')+
 block(`<label class="stamp" for="day">Сутки с первого визита · <span id="dayValue"></span> из 72</label><input id="day" type="range" min="0" max="72" step="6" value="${day}"><div id="sim"></div>`)+
 `<details><summary>Как меняется этот район</summary>${facts([['Ослабла кормовая кромка',w.low_sign],['Изъяли последнее',w.scar],['Охотники погибли',w.after_loss],['Соседи были здесь',w.rival_sign]])}</details>`+
 (route?tip('Путь без задержек',route.path+' · '+route.out_m.join(' + ')+' м в одну сторону. При скорости 1 м/с с добычей и возвратом '+route.base_s+' с, по боковой петле '+route.loop_s+' с. Без замедления и событий.')+chips([route.lot]):'')+
 related('Проверочные решения',items('scenes','floor',k))
}
function articleExtra(k,g,r){
 const w=r.floor?d.web[r.floor]:null
 const consumers=list('animals').filter(x=>d.animals[x].diet.includes(k))
 let s=''
 if(g==='families')s+=tip('Общий механизм',r.habit)
 if(g==='animals')s+=title('Вне поля зрения')+facts([['Роль',d.categories.animals[r.role]],['Без людей',r.idle],['Выводок',r.cycle]])+related('Корм',r.diet)
 if(g==='lots')s+=title('Источник и выход')+facts([['Происхождение',r.origin],['Пополнение',r.renew_days?'Не раньше чем через '+r.renew_days+' сут. В опыте нужен приток, проверка каждые 6 суток.':'Повторная выдача с того же источника запрещена.']])+
 line(['Навык','Вся работа, с','Единиц','г','мл'],d.jobs[k].map((j,i)=>[i===1,['Начальный','Обычный','Умелый'][i],j.scan_s+j.work_s+j.pack_s,j.count,j.g,j.ml]))+
 note('Начинающий теряет одну единицу до минимума одна, проба сомнительна. Умелый сохраняет сорт, если исходное сырьё позволяет.')
 if(g==='hazards')s+=tip('Условие',r.trigger)+metrics([[r.delay_s+' с','до начала'],[r.active_s+' с','длительность'],[d.events[k].anchors.length,'связанные точки']])+note('После активного окна могут остаться завал или повреждение. Отсчёт начинается с выполнения условия.')+
 related('Где действует',Array.from(new Set(d.events[k].anchors.map(a=>a.zone))))
 if(g==='scenes')return lead(r.seen)+tip('Что происходит',r.truth)+facts([['Первый путь',r.option_a],['Другой выбор',r.option_b]])+tip('Для переноса',r.conclusion,true)+related('Связанные статьи',r.links)
 if(w)s+=related('На этом кормятся',consumers)+related('В разборе решений',list('scenes').filter(x=>d.scenes[x].links.includes(k)))+note('Ключ · '+k)
 return s
}
const howExtra=()=>title('Шесть режимов')+modelText()+note('Пороговый опыт и полная сеть питания разделены. Число в таблице не предсказывает конкретную встречу.')
