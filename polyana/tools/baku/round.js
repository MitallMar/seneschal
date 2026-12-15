// Psychoscript. One operation per ba script invocation, timed by the caller.
const {op, dir, device, label} = params
const snap = device + '_base'
if (op === 'open') return await ba.session.open({path:dir+'/base.blend'})
if (op === 'snapshot') return await ba.snapshot.save({name:snap})
if (op === 'rollback') return await ba.snapshot.restore({name:snap})
if (op === 'save') return await ba.session.save({path:dir+'/'+label+'.blend',copy:true})
if (op === 'render') {
  const frames = []
  for (const camera of ['Front','Quarter','Profile']) {
    const frame = await ba.render.frame({path:dir+'/'+label+'_'+camera+'.png',camera,device})
    if (frame.device !== (device === 'GPU' ? 'OPTIX' : 'CPU') || frame.engine !== 'CYCLES' || frame.samples !== 16 ||
        frame.width !== 768 || frame.height !== 768 || frame.stats.is_blank) throw Error(JSON.stringify(frame))
    frames.push(frame)
  }
  return frames
}
const ob = D.objects.get('F02 | Orc'), mesh = ob.data
if (op === 'edit') {
  if (ob.modifiers.length) throw Error('Expected bare mesh')
  const md = ob.modifiers.new('Probe','DISPLACE')
  md.direction = 'NORMAL'
  md.mid_level = 0
  md.strength = .005 * params.height
  C.view_layer.update()
  return [md.name,md.direction,md.mid_level,md.strength]
}
if (op !== 'check') throw Error(op)
function values(data,key,k,Type) {
  const a = new Type(k*data.length)
  data.foreach_get(key,a)
  return a
}
function digest(a) {
  const bytes = new Uint8Array(a.buffer)
  let h = 2166136261
  for (let i=0;i<bytes.length;i++) h = Math.imul(h^bytes[i],16777619)
  return [bytes.length,h>>>0]
}
const raw = values(mesh.vertices,'co',3,Float32Array)
const ev = values(ob.evaluated_get(C.evaluated_depsgraph_get()).data.vertices,'co',3,Float32Array)
if (raw.length !== ev.length) throw Error('Vertex count')
let min = Infinity, max = -Infinity, moved = 0, sum = 0, lo = Infinity, hi = 0
for(let i=0;i<raw.length;i+=3) {
  min = Math.min(min,raw[i+2])
  max = Math.max(max,raw[i+2])
  const d = Math.hypot(raw[i]-ev[i],raw[i+1]-ev[i+1],raw[i+2]-ev[i+2])
  if(d>1e-7) moved++
  sum += d
  lo = Math.min(lo,d)
  hi = Math.max(hi,d)
}
const nt = ob.active_material.node_tree
return {
  objects:Array.from(D.objects,x=>[x.name,x.type,x.data.name,x.hide_render]),
  frame:C.scene.frame_current, camera:C.scene.camera.name, seed:C.scene.cycles.seed,
  vertices:mesh.vertices.length, edges:mesh.edges.length, faces:mesh.polygons.length,
  loops:digest(values(mesh.loops,'vertex_index',1,Int32Array)),
  raw:digest(raw), evaluated:digest(ev), height:max-min, moved, lo, hi, mean:sum*3/raw.length,
  uv:Array.from(mesh.uv_layers,x=>[x.name,digest(values(x.uv,'vector',2,Float32Array))]),
  modifiers:Array.from(ob.modifiers,x=>[x.name,x.type,x.direction,x.mid_level,x.strength]),
  armatures:D.armatures.length, keys:D.shape_keys.length, actions:D.actions.length,
  materials:Array.from(mesh.materials,x=>x.name),
  nodes:Array.from(nt.nodes,x=>[x.name,x.type,x.type==='TEX_IMAGE'?x.image.name:null]),
  links:Array.from(nt.links,x=>[x.from_node.name,x.from_socket.identifier,x.to_node.name,x.to_socket.identifier]),
  textures:Array.from(D.images,x=>[x.name,x.source,x.filepath,!!x.packed_file,x.colorspace_settings.name])
}
