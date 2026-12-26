"use strict";
// One draw when the site is created, independent of the route, camera and party.
function visit(place=2,sign=4,skill=0) {
  return {place,sign,skill,scouted:false,phase:"path",time:0,metres:0,initiative:"",load:true,shield:true,result:"",history:[]};
}
function signal(s) {
  const x=s.sign+3*s.skill+(s.scouted?4:0);
  if(!s.place)return s.scouted?3:0;
  if(x>=9)return 2;
  if(x>=6)return 1;
  return 0;
}
function choices(s){
  const n=signal(s);
  switch(s.phase) {
    case "path":{
      const options=[];
      if(n===2)options.push(["flank","Зайти с торца","Оставить ранцы и ударить по шарниру"],["bait","Выманить","Ложный подход с края дуги"]);
      if(n!==2)options.push(["cross",n===3?"Перейти осыпь":"Идти через отвал","Короткий путь с поклажей"]);
      if(!s.scouted && n<2)options.push(["scout","Осмотреть камни","Потратить 1 деление времени"]);
      options.push(["bypass","Обогнуть по плите","Лишние 8 м на твёрдой породе"]);
      return options;
    }
    case "caught":return [["brace","Подставить щит","Потратить реакцию Радана"],["keep","Не ставить блок","Поберечь реакцию для следующей угрозы"]];
    case "bait":return [["step","Выйти из дуги","Сместиться на твёрдый пол"],["keep","Остаться перед клешнёй","Рискнуть ради прямого удара"]];
    case "opening":return [["finish","Бить в открытый сустав","Прогнать Осыпника под камень"],["leave","Отойти","Оставить добычу и выйти из боя"]];
    default:return [];
  }
}
function resolve(before,choice){
  const entry=choices(before).find(a=>a[0]===choice);
  if(!entry)throw Error("Unavailable action "+choice);
  const s={...before,history:[...before.history,entry[1]]};
  if(choice==="scout"){s.scouted=true;s.time+=1}
  if(choice==="bypass"){s.phase="end";s.metres=8;s.result="detour"}
  if(choice==="flank"){s.phase="end";s.load=false;s.initiative="party";s.result="flank"}
  if(choice==="bait"){s.phase="bait";s.initiative="party";s.load=false}
  if(choice==="cross"){
    if(s.place){s.phase="caught";s.initiative="enemy"}
    else{s.phase="end";s.result="clear"}
  }
  if(choice==="brace"){s.phase="opening";s.shield=false;s.result="guard"}
  if(choice==="step"){s.phase="opening";s.result="miss"}
  if(choice==="keep"){s.phase="end";s.result="wound"}
  if(choice==="leave"){s.phase="end";s.result="escape"}
  if(choice==="finish"){s.phase="end";s.result="finish";s.load=false}
  return s;
}
function describe(s){
  if(s.phase==="path"){
    const risk=signal(s);
    if(risk===2)return ["road","Осыпник под плитой","Под рваным краем щита сомкнуты пальцы правой клешни. Отряд заметил зверя первым. Можно снять рюкзаки и зайти со стороны малой клешни.","target"];
    if(risk===1)return ["road","Свежая борозда","Крошка сметена с внутреннего края дуги. В этой части осыпи кто-то недавно шевелился. Остановка даёт время осмотреться.","trace"];
    if(risk===3)return ["road","Осыпь свободна","У плит нет ни свежей дуги, ни подвижных стыков. Проверка заняла время.",""];
    return ["road",s.scouted?"Явной угрозы не видно":"Дорога под стеной",s.scouted?"Часть камней закрывает обзор. Разведчик не нашёл уверенного признака. Можно рискнуть или обойти по твёрдому полу.":"По россыпи путь короче. Подальше от стены пол твёрдый, но придётся сделать крюк. Решайте по тому, что видно с тропы.",""];
  }
  if(s.phase==="caught")return ["warn","Засада. Первый ход у зверя","Осыпник расправил ноги и отвёл правую клешню. Радан уже в зоне удара, ранец на спине. У него осталась одна реакция со щитом.","danger"];
  if(s.phase==="bait")return ["ready","Вы первым заметили взмах","Передний боец показался у кромки, отряд успел подготовиться. Клешня уже раскрылась. Ваш ход позволяет отступить до удара.","target"];
  if(s.phase==="opening"&&s.result==="guard")return ["block","Удар принят на щит","Реакция потрачена, поклажа цела. Пока зверь подтягивает клешню, у отряда есть ход.",""];
  if(s.phase==="opening")return ["evade","Клешня прошла мимо","На твёрдой плите лопата упёрлась в камень. Правый сустав открыт на один ход.",""];
  return ({
   detour:["go","Прошли по твёрдой кромке","Отряд прошёл ещё восемь метров без боя. На обратном пути осыпь стоит проверить снова."],
   clear:["go","Прошли через отвал","На этот раз в осыпи никого не было. Отряд сохранил строй и выбрал короткий путь."],
   wound:["hit","Радан сбит с шага","Лопата прошла у самых ног. Радан ранен и теряет устойчивость. Следующий ход уйдёт на восстановление строя."],
   flank:["attack","Первый удар за отрядом","С торца, за малой клешнёй, щит не закрывает сустав. Радан наносит удар. Зверь уходит под плиту."],
   finish:["attack","Осыпник отступает","Радан бьёт сбоку, пока зверь убирает клешню. Осыпник уступает дорогу."],
   escape:["retreat","Вышли из схватки","Отряд отступил на твёрдый пол. Осыпник не преследует далеко от каменной крошки."]
  })[s.result];
}
if(typeof module!=="undefined")module.exports={visit,signal,choices,resolve,describe};
