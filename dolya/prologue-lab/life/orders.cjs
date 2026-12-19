'use strict'
// Видимые предложения. Источники мира приходят готовыми, цены и длительности здесь условны.
const tasks={
  axle:{name:'Ось для мехов',client:'Кузнец',item:'ось',trigger:'У нижней смены вышел из строя привод. Кузнец помнит сухой уголь.',
    line:'Заберите на четвёртом старую ось. Не выправляйте, я по излому узнаю причину.',
    detail:'В корзине лежит тяжёлый стержень. На изломе виден тёмный венец, который нельзя стереть.',pay:8,
    win:'Кузнец поворачивает излом к свету. «Скажу хозяину, чтобы не вычитал с парней. Тут и до них была трещина».',
    loss:'Кузнец оставляет старую смену без работы до разбора. Хочет обратно хотя бы обломок.'},
  cup:{name:'Чашка синей крошки',client:'Гончарня',item:'образец',trigger:'В гончарне разобрали последнюю партию глазури. После вашего возвращения запросили пробу с глубины.',
    line:'Соскоб с внутренней стенки старой бадьи. Дороже заплачу за сухой, мокрый высыпайте обратно.',
    detail:'Чашка наполняется быстро. До воды под досками осталась ладонь.',pay:6,
    win:'От первой чашки глазури расходится звон, как от тонкого льда. На донышке гончар рисует вас с бадьёй.',
    loss:'Гончар открывает пустую форму. Остатки глазури уходят другому мастеру.'},
  lamp:{name:'Фонарь Уста',client:'Сестра Уста',item:'фонарь',trigger:'Нашёлся лист с последним привалом чужой смены. Имя на листе совпало с именем на фонаре.',
    line:'Брат дал фонарь напарнику. Напарник вернулся без света и теперь не выходит по ночам. Верните, если сможете.',
    detail:'На дужке фонаря вырезана скрипка. Вы оборачиваете стекло своей рубахой.',pay:5,
    win:'Хозяйка зажигает фонарь у порога напарника. Под утро он выходит сам и несёт его к воротам.',
    loss:'У порога по-прежнему темно. Сестра просит на следующий раз хотя бы сказать, в каком месте видели скрипку.'},
  survey:{name:'Заказать промер',client:'Вы',item:'свежая отметка',cost:3,
    line:'Запросить у ходоков промер боковой полки. Если успеют, увидим запасной путь к вороту.'},
  porter:{name:'Нанять обратного носильщика',client:'Вы',item:'свободные руки',cost:5,
    line:'Попросить свободную смену встретить нас у ворота. Можно вынести и человека, и хрупкий груз.'},
  repair:{name:'Вторая попытка',client:'Прежний заказчик',item:'оставленная вещь',pay:5,
    line:'Покажите на месте, где оборвалась цепь. Заодно заберём то, что осталось. Прежнюю плату пересмотрим.'},
  witness:{name:'Кому служил ворот',client:'Спасённый воротчик',item:'клеймо с оси',pay:7,
    line:'Без клейма у хозяина я всё ещё должник. Сойдите за оттиском. Ребят позову в свидетели.'},
  relay:{name:'Поручить другой группе',client:'Вы',item:'ответ от воротчика',cost:4,
    line:'Отправить поручение со сменой. Плата после передачи результата.'}
}
const status={offer:'Предложено',taken:'Ушло другим',pass:'Пропущено',accepted:'Принято',
  posted:'Объявлено',refused:'Отказ',sent:'В пути',met:'Выполнено',failed:'Сорвано',late:'Опоздание',returned:'Получено позже'}
const steps={offer:['pass','accepted','taken'],accepted:['met','failed'],posted:['refused','sent'],sent:['met','late'],late:['returned']}
function mark(s,id,next,why){
 const role=tasks[id]?.client==='Вы'?'issuer':'worker'
 const prev=s.orders[id]?.at(-1)?.state
 if(!tasks[id]||!(prev?steps[prev]?.includes(next):next===(role==='issuer'?'posted':'offer')))throw Error('Переход поручения '+id+' / '+prev+' / '+next)
 ;(s.orders[id]??=[]).push({state:next,role,scene:s.scene,why})
}
function open(s,env){
 for(const id of env.orders){
   if(id==='axle'&&s.p.job!=='coal')continue
   if(id==='cup'&&!s.positive)continue
   if(id==='lamp'&&!(s.held||s.origin==='ink'))continue
   mark(s,id,'offer',tasks[id].trigger)
 }
}
function offers(s){
 return Object.keys(s.orders).filter(id=>s.orders[id].at(-1).state==='offer')
}
function accept(s,chosen){
 if(chosen!=='free'&&!offers(s).includes(chosen))throw Error('Поручение недоступно')
 for(const id of offers(s))mark(s,id,id===chosen?'accepted':'pass',id===chosen?'Договорились у стола':'Уходите без этого обещания')
 s.task=chosen
}
function request(s,id,answer){
 mark(s,id,'posted',tasks[id].line)
 if(answer==='refused'||answer==='taken'){
   mark(s,id,'refused','Смена уже связана другим уговором. Деньги остались у вас.')
   return false
 }
 mark(s,id,'sent','Встреча назначена. Сумма отложена до получения.')
 return true
}
function result(s,id,answer,spend){
 if(!id||s.orders[id]?.at(-1).state!=='sent')return
 if(answer==='ready'){
   mark(s,id,'met','Результат получен к назначенному сроку')
   spend(-tasks[id].cost,'Плата исполнителю')
 }else mark(s,id,'late','К сроку никого. Можно продолжать своим ходом.')
}
module.exports={tasks,status,mark,open,offers,accept,request,result}
