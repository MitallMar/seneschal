// UTF-8 with BOM, semicolon delimiter and decimal comma for Russian Excel.
const F=require('./fold.js');
const fs=require('node:fs');
const out=[['Ход','Фаза','Действие','Доля времени','Время, с','Ближайший кадр от 0 при 60 Гц',
  'Подъём створки, °','Плечо, °','Длинный в плане, °','Средний в плане, °','Короткий в плане, °',
  'Сгиб длинного, °','Сгиб среднего, °','Подъём конца длинного, см','Подъём конца среднего, см']];
for(const d of [0,1]){
  F.keys[d].forEach(([t,name],j)=>{
    const p=F.pose(d,t),s=t*F.duration[d];
    out.push([d?'Раскрытие':'Складывание',j+1,name,t,s,Math.round(s*60),
      71*p.lid,p.yaw,...p.blades.map(b=>b.bearing),...p.blades.slice(0,2).map(b=>b.bend),
      ...p.blades.slice(0,2).map(b=>b.tip[2]/10)]);
  });
}
fs.writeFileSync(process.argv[2],'\uFEFF'+out.map(row=>row.map(v=>typeof v==='number'?
 String(+v.toFixed(5)).replace('.',','):v).join(';')).join('\r\n')+'\r\n',{flag:'wx'});
