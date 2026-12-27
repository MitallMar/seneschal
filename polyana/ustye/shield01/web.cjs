// Build an offline 3D viewer, based on the Hammer01 disk transport. Never fetch over the network.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const modules=path.resolve(process.env.HAMMER_DEPS||'C:/Polyana/_work/Ustye/Gear26/view/node_modules');
const esbuild=require(path.join(modules,'esbuild'));
const root=path.resolve(process.argv[2]);
const read=file=>JSON.parse(fs.readFileSync(file,'utf8').replace(/^\uFEFF/,''));
const file=s=>path.join(root,s);
const family=read(path.join(__dirname,'family.json'));
const report=read(file('checks/proof.json')),cast=read(file('room/cast.json'));
const versions=fs.existsSync(file('catalog.json'))?read(file('catalog.json')).versions:{E11:'DI-0084@E11_model01',E35:'E35',E12:'E12',E36:'E36'};
const cards={},assets={};
const kind={E11:'Дощатый',E35:'Малый круглый',E12:'Выпуклый',E36:'Высокий'};
fs.mkdirSync(file('data'),{recursive:true});
for(const k of ['E35','E11','E12','E36']){
  let spec=family[k],w=484,h=691,angle=0,parts=[];
  const files={};
  if(k!=='E11'){
    const geo=read(file('items/'+k+'/geometry.json')),r=read(file('items/'+k+'/recipe.json'));
    w=Math.round(geo.detail.dimensions[0]);h=Math.round(geo.detail.dimensions[2]);angle=r.cant;
    parts=[geo.detail.parts,geo._lod.parts];
    for(const level of ['raw','raw_lod'])files[level]=file('items/'+k+'/'+level+'.glb')
  }else spec={title:'Спуск',note:'Первый щит Устья. Пять досок, стянутых светлой сыромятью, и круглый умбон. Сохранён для сравнения.',labels:['Дерево и железо']};
  cards[k]={title:spec.title,note:spec.note,labels:spec.labels,kind:kind[k],w,h,angle,parts,tris:report.mesh[k],
          area:[16,32].map(n=>report.visibility[k+'_orc_m_lod_field'+n].pixels)};
  for(const [slot,rel] of Object.entries(cast.pieces[k]))files[slot]=path.resolve(root,'room',rel);
  assets[k]={};
  for(const [slot,filename] of Object.entries(files)){
    const bytes=fs.readFileSync(filename);
    assert.equal(bytes.toString('ascii',0,4),'glTF');assert.equal(bytes.readUInt32LE(8),bytes.length);
    const key=k+'_'+slot+'_'+crypto.createHash('sha256').update(bytes).digest('hex').slice(0,12);
    assets[k][slot]=key;
    const dest=file('data/'+key+'.js'),body='window.shelfData["'+key+'"]="'+bytes.toString('base64')+'";';
    if(fs.existsSync(dest))assert.equal(fs.readFileSync(dest,'utf8')===body,true);
    else fs.writeFileSync(dest,body,{flag:'wx'});
  }
}
fs.writeFileSync(file('collection.js'),'window.SHIELDS='+JSON.stringify({cards,versions,assets})+';');
for(const f of ['index.html','hall.css'])fs.copyFileSync(path.join(__dirname,f),file(f));
fs.copyFileSync(path.join(modules,'three/LICENSE'),file('THREE-LICENSE.txt'));
esbuild.buildSync({entryPoints:[path.join(__dirname,'hall.js')],bundle:true,format:'iife',platform:'browser',target:'es2022',
                  minify:true,nodePaths:[modules],outfile:file('hall.js')});
console.log('WEB_OK',Object.keys(cards).length,Object.values(assets).flatMap(Object.keys).length);
