// Produce an offline viewer. Never modifies source GLBs, icons, field.html or catalog.json.
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const deps = path.resolve(process.env.HAMMER_DEPS || 'C:/Polyana/_work/Ustye/Gear26/view/node_modules');
const THREE = require(path.join(deps, 'three'));
const esbuild = require(path.join(deps, 'esbuild'));
const fail = msg => { throw Error(msg) };

function inspect(data, source, figure = false) {
  if (data.toString('ascii', 0, 4) !== 'glTF' || data.readUInt32LE(4) !== 2 ||
    data.readUInt32LE(8) !== data.length || data.toString('ascii', 16, 20) !== 'JSON') {
    fail('Нужен целый файл GLB 2.0 — '+source);
  }
  const json = JSON.parse(data.toString('utf8', 20, 20+data.readUInt32LE(12)));
  if ([...json.buffers, ...(json.images || [])].some(x => x.uri && !x.uri.startsWith('data:'))) {
    fail('Внешняя зависимость GLB — '+source);
  }
  const full = new THREE.Box3(), head = new THREE.Box3();
  let tris = 0, socketCount = 0;
  const components = [];
  function walk(id, parent, stack = new Set()) {
    if (stack.has(id)) fail('Циклическая связь узлов — '+source);
    stack.add(id);
    const node = json.nodes[id];
    const matrix = new THREE.Matrix4();
    if (node.matrix) matrix.fromArray(node.matrix);
    else matrix.compose(new THREE.Vector3(...node.translation || [0,0,0]),
      new THREE.Quaternion(...node.rotation || [0,0,0,1]), new THREE.Vector3(...node.scale || [1,1,1]));
    matrix.premultiply(parent);
    if (node.name === 'SOCKET') socketCount++;
    if (node.mesh !== undefined) {
      const mesh = json.meshes[node.mesh];
      for (const primitive of mesh.primitives) {
        const pos = json.accessors[primitive.attributes.POSITION];
        if (!pos?.min || !pos?.max || (primitive.mode ?? 4) !== 4) fail('Нужны границы треугольной сетки — '+source);
        const count = (primitive.indices === undefined ? pos : json.accessors[primitive.indices]).count;
        if (count%3) fail('Неверное число индексов — '+source);
        const bounds = new THREE.Box3(new THREE.Vector3(...pos.min), new THREE.Vector3(...pos.max)).applyMatrix4(matrix);
        full.union(bounds);
        if (/^(Steel_|Edge_|Iron_crest)/.test(node.name || mesh.name)) head.union(bounds);
        tris += count/3;
      }
      if (!figure) components.push(node.name || mesh.name || String(id));
    }
    for (const child of node.children || []) walk(child, matrix, stack);
    stack.delete(id);
  }
  for (const id of json.scenes[json.scene ?? 0].nodes) walk(id, new THREE.Matrix4());
  if (figure && socketCount !== 1) fail('В фигуре нужен один узел SOCKET — '+source);
  if (!tris || full.isEmpty()) fail('Пустая сцена — '+source);
  return {tris, min:full.min.toArray(), max:full.max.toArray(), components,
    head:head.isEmpty()?null:[head.min.toArray(),head.max.toArray()]};
}

function build(out, partial) {
  const file = k => path.join(out, k);
  const read = k => fs.readFileSync(file(k));
  const exists = k => fs.existsSync(file(k));
  const catalog = JSON.parse(read('catalog.json').toString('utf8').replace(/^\uFEFF/, ''));
  if (!Array.isArray(catalog.items)) fail('В catalog.json ожидается массив items');
  const available = [], payloads = [], figures = {};
  const keys = new Set();
  const add = (key, source, figure = false) => {
    const data = read(source);
    const facts = inspect(data, source, figure);
    const sha = crypto.createHash('sha256').update(data).digest('hex');
    const script = 'viewer-data/'+key+'.js';
    payloads.push({key, source, script, sha});
    return {key, script, sha, ...facts};
  };
  for (const line of catalog.items) {
    const {slug} = line;
    if (typeof slug !== 'string' || !/^[a-z][a-z0-9_-]*$/.test(slug) || keys.has(slug)) {
      fail('Проверьте код предмета — '+slug);
    }
    keys.add(slug);
    const dir = 'items/'+slug+'/';
    const modes = ['raw','steel','steel_lod','special','special_lod'];
    const files = [...modes.map(m => dir+m+'.glb'), dir+'steel.png', dir+'special.png'];
    const missing = files.filter(p => !exists(p));
    if (missing.length) {
      if (partial || missing.length === files.length) {
        console.warn('Пропущен неполный образец — '+slug);
        continue;
      }
      fail('Не хватает файлов — '+missing.join(', '));
    }
    for (const png of files.slice(-2)) {
      if (read(png).subarray(0,8).toString('hex')!=='89504e470d0a1a0a') fail('Проверьте PNG — '+png);
    }
    const models = {};
    for (const name of modes) models[name] = add('item_'+slug+'_'+name, dir+name+'.glb');
    const info = {};
    for (const k of ['slug','title','note','tier','di','rev']) info[k] = String(line[k] ?? '').trim();
    if (!info.title) info.title = slug;
    available.push({...info, models});
  }
  if (!available.length) fail('В каталоге нет ни одного полного образца');
  for (const version of ['near','far']) {
    const source = 'figure/'+version+'.glb';
    if (exists(source)) figures[version] = add('figure_'+version, source, true);
  }
  if (!figures.near || !figures.far) console.warn('«В руке» доступно только для готовых версий фигуры');
  const first = available.find(item => item.slug === catalog.default) || available[0];
  const metadata = {items:available, default:first.slug, figures};
  const bundle = esbuild.buildSync({
    entryPoints:[path.join(__dirname,'app.js')], nodePaths:[deps], platform:'browser', format:'iife',
    write:false, bundle:true, minify:true, legalComments:'inline', target:'chrome112',
    banner:{js:'window.__hammers='+JSON.stringify(metadata)+';'}
  });
  fs.mkdirSync(file('viewer-data'), {recursive:true});
  for (const {key,source,script,sha} of payloads) {
    const data = read(source);
    if (crypto.createHash('sha256').update(data).digest('hex') !== sha) fail('Источник изменился при сборке — '+source);
    fs.writeFileSync(file(script),'window.__hammerData['+JSON.stringify(key)+']="'+data.toString('base64')+'";\n');
  }
  fs.copyFileSync(path.join(deps,'three/LICENSE'),file('THREE-LICENSE.txt'));
  fs.writeFileSync(file('hammer-viewer.js'),bundle.outputFiles[0].contents);
  fs.copyFileSync(path.join(__dirname,'screen.css'),file('hammer-viewer.css'));
  fs.copyFileSync(path.join(__dirname,'index.html'),file('index.html'));
  console.log('VIEWER',JSON.stringify({items:available.map(i=>i.slug), first:first.slug,
    figures:Object.keys(figures), files:payloads.length, initial:first.models.steel.tris}));
}
if (!process.argv[2]) fail('node build.cjs <папка выдачи> [--partial]');
build(path.resolve(process.argv[2]),process.argv.includes('--partial'));
