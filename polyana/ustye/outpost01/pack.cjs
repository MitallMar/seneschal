const fs=require('fs'),path=require('path'),zlib=require('zlib'),sharp=require('sharp')
const {MeshoptEncoder,MeshoptDecoder}=require('meshoptimizer')
const {bundle,reduce}=require('./rack.cjs')
const [root,work]=process.argv.slice(2)
const base=path.join(work,'build')
const get=(p,...names)=>fs.readFileSync(path.join(p,...names))
const json=(...args)=>JSON.parse(get(...args))
const pack=bytes=>zlib.gzipSync(bytes,{level:6}).toString('base64')
const media=buf=>'data:image/jpeg;base64,'+buf.toString('base64')
async function loadModels(){
 const meta=json(base,'surface.json'),data=get(base,'surface.bin')
 await Promise.all([MeshoptEncoder.ready,MeshoptDecoder.ready])
 let blocks=[],pos=0
 for(const item of meta.items){
    const src=new Uint8Array(data.buffer,data.byteOffset+item.at,item.v*16)
    const ix=new Uint32Array(data.buffer,data.byteOffset+item.at+item.v*16,item.f).slice()
    const [order,n]=MeshoptEncoder.reorderMesh(ix,true,true)
    if(n!==item.v)throw Error('unused vertex in '+item.g)
    const verts=new Uint8Array(src.length)
    for(let i=0;i<order.length;i++)verts.set(src.subarray(i*16,(i+1)*16),order[i]*16)
    const a=MeshoptEncoder.encodeVertexBuffer(verts,item.v,16)
    const b=MeshoptEncoder.encodeIndexBuffer(new Uint8Array(ix.buffer),item.f,4)
    const check=new Uint8Array(verts.length)
    MeshoptDecoder.decodeVertexBuffer(check,item.v,16,a)
    if(!Buffer.from(check).equals(Buffer.from(verts)))throw Error('vertex pack')
    const decoded=new Uint32Array(item.f)
    MeshoptDecoder.decodeIndexBuffer(new Uint8Array(decoded.buffer),item.f,4,b)
    for(let t=0;t<item.f;t+=3){
      const offset=decoded[t]===ix[t]?0:decoded[t]===ix[t+1]?1:2
      for(let j=0;j<3;j++)if(decoded[t+j]!==ix[t+(j+offset)%3])throw Error('rotated triangle')
    }
    item.at=pos;item.va=a.length;item.fa=b.length;blocks.push(a,b);pos+=a.length+b.length
 }
 const bytes=pack(Buffer.concat(blocks))
 console.log('mesh',pos,bytes.length)
 let textures={}
 for(let id of new Set(Object.values(meta.palette).map(m=>m[0]))){
    const size={Block:1280,Rock:1280,Loam:1024,Patina:448,Salt:768,Stream:256}[id]
    textures[id]=[]
    for(let map of ['Color','Normal']){
      let data=await sharp(get(root,'Source','Quarry',id+'_'+map+'.jpg')).resize({width:map==='Color'?size:Math.min(size,896)}).jpeg({quality:map==='Color'?87:84,chromaSubsampling:'4:2:0'}).toBuffer()
      textures[id].push(media(data))
    }
 }
 console.log('textures',JSON.stringify(textures).length)
 const body=await reduce('C:/Polyana/Dolya/art/Gear26/scene/team_lod.glb')
 console.log('body',body.length)
 fs.writeFileSync(path.join(base,'model.json'),JSON.stringify({meta:pack(JSON.stringify(meta)),bytes,textures,body:body.toString('base64')}))
}
const pictures=[
 ['Vista','Немая застава','Первое сооружение на пути отряда. Каменная дорога обрывается над провалившимся двором.'],
 ['Threshold','С порога','На входе видны две башни. Дальний проход завален до середины арки.'],
 ['March','На старой дороге','Три факела дают масштаб кладки. Фигуры отряда можно скрыть в режиме 3D.'],
 ['LeftSocket','Гнездо ворот','Плита 1,32 × 1,38 м. Бронзовая втулка уцелела, створка исчезла.'],
 ['Socket','Ось и цепь','В соседнем гнезде остался обломок оси. Камень вокруг неё стёрт неравномерно.'],
 ['Tablet','Три черты','На упавшей перемычке сохранилась медная накладка. Тот же знак есть над внутренними воротами.'],
 ['Footing','Первый рубеж','От передней стены местами осталось два ряда камня над наносами.'],
 ['Flank','Перевязка','Блоки одной длины повернуты к свету разными сторонами. Сколы и изгибы кромок заданы в объёме.'],
 ['Watch','Круглый дозор','Свод над башней осыпался. На внутренней стороне видны опоры двух перекрытий.'],
 ['Crypt','Провал','Двор держался на сводах. Открытая кромка показывает толщину настила и старую галерею.'],
 ['Vault','Нижняя галерея','Лестница справа от разлома спускается под двор. Из-под арок видны каменные опоры.'],
 ['Secret','Изнутри','Уцелевший свод, голая порода и рухнувшие плиты над нижним ходом.'],
 ['Stairs','Правая башня','У караульной сохранилась лестница на верхнюю площадку.'],
 ['Wear','Следы шагов','У края ступени видны мелкие выщербины. Середина проступи просела от износа.'],
 ['Gate','Внутренние врата','На замковом камне снова виден знак с тремя чертами. Кто поставил здесь заставу?'],
 ['Reverse','К выходу','Вид со стороны внутренних ворот. Отсюда хорошо виден узкий обход по левому краю двора.'],
 ['Gap','На глубине','За башнями тянется стена пещеры. В кладку вросли светлые натёки.'],
 ['Plan','Верхний план','Вид без потолка. Основной участок около 30 × 40 м.'],
 ['All','Четыре опоры','Слева направо — отдельные камни, швы на текстуре, канавки в сетке и облегчённая опора целиком.'],
 ['Economy','Полный и облегчённый варианты','Слева 3 526 треугольников. Справа 364 треугольника, один материал.'],
 ['EconomyFar','Игровой масштаб','Так меняется видимость деталей при высоте опоры около 110 пикселей.']
]
async function album(){
 let slides=[]
 for(let [key,title,desc] of pictures){
  const image=get(root,['All','Economy','EconomyFar'].includes(key)?'Study':'Views',key+'.png')
  const pic=await sharp(image).resize({width:key==='Vista'?2300:1600,height:1800,fit:'inside',withoutEnlargement:true}).jpeg({quality:key==='Vista'?92:87}).toBuffer()
  slides.push({key,title,desc,pic:media(pic)})
 }
 return slides
}
async function page(){
 const model=get(base,'model.json').toString()
 const slides=await album()
 const licence=[['three','LICENSE'],['fflate','LICENSE'],['meshoptimizer','LICENSE.md']].map(([d,f])=>get(process.env.NODE_PATH,d,f).toString()).join('\n')
 const script=bundle('visitor')
 const kit=pack(get(root,'Kit','Quarry.html'))
 const document=get(__dirname,'index.html').toString().replace('GALLERY',()=>JSON.stringify(slides)).replace('ROUTES',()=>get(root,'Models','site.json').toString()).replace('QUARRY',()=>JSON.stringify(kit)).replace('MESHES',()=>model).replace('BUNDLE',()=>script).replace('LICENSES',()=>licence)
 fs.writeFileSync(path.join(root,'XV.html'),document)
 console.log('page',Buffer.byteLength(document),'album',JSON.stringify(slides).length)
}
;(async()=>{
 if(!process.argv.includes('--reuse'))await loadModels()
 if(!process.argv.includes('--geometry'))await page()
})()
