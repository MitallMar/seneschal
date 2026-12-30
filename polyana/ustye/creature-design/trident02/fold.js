/* Trident02. Distances in mm on a drawing, angles in degrees. The origin is at the
   anterior rim of the wing pocket. Each side is reflected, +u points toward the rump. */
const Fold=(()=>{
 const rad=Math.PI/180;
 const sin=x=>Math.sin(rad*x), cos=x=>Math.cos(rad*x);
 const clamp=x=>Math.max(0,Math.min(1,x));
 const ease=x=>(x=clamp(x),x*x*(3-2*x));
 const mix=(a,b,t)=>a+(b-a)*t;
 const rays=[
   {id:1,title:'Длинный',a:244,b:216,w:21,offset:12,yaw:22,rest:91,back:178},
   {id:2,title:'Средний',a:218,b:143,w:17,offset:0,yaw:1,rest:87,back:177},
   {id:3,title:'Короткий',a:199,b:0,w:14,offset:-12,yaw:-19,rest:82,back:0}
 ];
 const root=52,arm=56;
 const keys=[
   [[0,'Опора','Лапы принимают вес. Взмах гаснет, обе створки остаются подняты.'],
    [.17,'Сбор','Плечо отводит крыло назад. Лопасти сближаются, сохраняя просветы.'],
    [.308,'Средний луч','Конец среднего луча поднимается над своей лопастью. Длинный пока выпрямлен.'],
    [.433,'Длинный луч','Средний уже сложен. Конец длинного проходит верхнюю точку. Короткий остаётся прямым.'],
    [.54,'Кончики внутрь','Оба кончика смотрят к развилке. Лопасти уже коротки в проекции, плечо ещё отведено вбок.'],
    [.657,'Поворот','Плечо заводит укороченное крыло над спиной. Средний луч заходит поверх короткого, длинный ложится сверху.'],
    [.81,'В пазу','Длинный луч лежит у шва. Короткий ближе к боку. Концы уже под краями створок.'],
    [1,'Под защитой','Створки опускаются поверх уложенных лопастей. Лапы и жало остаются свободны.']],
   [[0,'Покой','Перепонка целиком укрыта. Трезубец пока держится лапами за опору.'],
    [.18,'Створки вверх','Задние края надкрылий поднимаются. Лопасти ещё лежат внутри.'],
    [.343,'Вынос','Плечо выводит сложенное крыло вбок. Лопасти расходятся по мере поворота.'],
    [.46,'Место для сгиба','Развилка уже сбоку. Кончики ещё подогнуты, теперь их можно поднять за краем створки.'],
    [.567,'Длинный луч','Длинный луч распрямляется первым. Его конец проходит верхнюю точку.'],
    [.692,'Средний луч','Следом раскрывается средний. Короткий поворачивается целиком вместе с основанием.'],
    [.87,'Развод','Оба сгиба выпрямлены. Три луча расходятся, между ними снова видны просветы.'],
    [1,'Готов к взмаху','Лучам возвращён полный размах. Отрыв от опоры и первый силовой взмах идут дальше.']]
 ];
 const duration=[1.20,.80];
 function pose(direction,t){
   // Direction 1 uses the same spatial route with another timing.
   t=clamp(t);
   const s=direction?1-t:t;
   const move=(a,b)=>ease((s-a)/(b-a));
   const lid=1-move(.822,1);
   const yaw=6+20*move(.012,.192)+64*move(.548,.800);
   const gather=.27*move(.025,.196)+.73*move(.56,.795);
   const wrist=[root+arm*cos(yaw),arm*sin(yaw)];
   const blades=rays.map((r,j)=>{
     let fan=mix(r.yaw-6,r.rest-90,gather);
     const bearing=yaw+fan;
     const bend=r.back*(j===0?move(.33,.534):j===1?move(.204,.410):0);
     const base=[wrist[0]-sin(yaw)*r.offset,wrist[1]+cos(yaw)*r.offset];
     const along=[cos(bearing),sin(bearing)],across=[-along[1],along[0]];
     // arc length along one ray -> top projection (x,u) and elevation above that ray.
     function point(d,side=0){
       const end=Math.max(0,d-r.a);
       const q=Math.min(d,r.a)+end*cos(bend);
       return [base[0]+along[0]*q+across[0]*side,base[1]+along[1]*q+across[1]*side,end*sin(bend)];
     }
     function width(d){
       const a=d/(r.a+r.b);
       return r.w*Math.pow(Math.max(0,Math.sin(Math.PI*Math.pow(a,1.53))),.84);
     }
     return {...r,base,bearing,bend,point,width,knee:point(r.a),tip:point(r.a+r.b)};
   });
   const span=2*Math.max(...blades.flatMap(b=>[b.knee[0],b.tip[0]]),wrist[0]);
   return {dir:direction,t,lid,yaw,gather,wrist,blades,span};
 }
 // Dorsal boundary of ONE elytron. Its curved margins are plot coordinates.
 function caseWidth(u){
   return 139*Math.sqrt(Math.max(0,1-((u-142)/205)**2));
 }
 function edge(u){return 6+caseWidth(u)}
 function nearest(dir,t){
    let best=0;
    for(let i=1;i<keys[dir].length;i++)if(Math.abs(keys[dir][i][0]-t)<Math.abs(keys[dir][best][0]-t))best=i;
    return best;
 }
 return {sin,cos,clamp,mix,ease,rays,root,arm,keys,duration,pose,caseWidth,edge,nearest};
})();
if(typeof module!=='undefined')module.exports=Fold;
