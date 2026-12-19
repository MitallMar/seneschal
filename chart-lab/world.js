// The referee alone reads the crop and private obstacle placement.
// A sight packet can be inspected without creating or delivering a notebook entry.
function referee(fixture, seed) {
  const {rows, origin, step, traces} = fixture
  const fork = traces.neck.at(-1), camp = traces.home[0], lake = traces.west.at(-1)
  const barriers = seed === 0 ? {west:5} : seed === 1 ? {east:5} : {west:5,east:9}
  const dist = (a,b) => Math.hypot(a[0]-b[0], a[1]-b[1])
  const base = (x,y) => +(rows[y-origin[1]]?.[x-origin[0]] || 0)
  function tile(x,y,now) {
    if (now && Object.entries(barriers).some(([k,i])=>dist([x,y],traces[k][i])<=2.35 && base(x,y)===1)) return 5
    return base(x,y)
  }
  // Sample cell centres and stop at the first wall or fall of rubble.
  // This is a reduced visibility fixture, without Godot's 3D obstacles.
  function look(p,now=true) {
    const cells = {}
    for (let x=p[0]-24;x<=p[0]+24;x++) for (let y=p[1]-24;y<=p[1]+24;y++) {
      const n = Math.ceil(dist([x,y],p)*5)
      if (n*step>60*5) continue
      for(let j=0;j<=n;j++) {
        const a = Math.round(p[0]+(x-p[0])*j/(n||1)), b = Math.round(p[1]+(y-p[1])*j/(n||1))
        const v = tile(a,b,now)
        if (!v) break
        cells[b*200+a] = v
        if(v===5) break
      }
    }
    return {p,cells}
  }
  // A deliberately narrow transcription, including surveyed parts of the halls.
  function ink(line,now=false) {
    const cells={}
    for(const [i,p] of line.entries()) {
      const previous=line[i-1]||p, n=Math.max(1,Math.ceil(dist(previous,p)))
      for(let f=0;f<=n;f++) {
        const x=Math.round(previous[0]+(p[0]-previous[0])*f/n)
        const y=Math.round(previous[1]+(p[1]-previous[1])*f/n)
        for(let a=x-2;a<=x+2;a++) for(let b=y-2;b<=y+2;b++)
          if(tile(a,b,now)===1) cells[b*200+a]=1
      }
    }
    return {line,cells}
  }
  function hall(p,centre,radii) {
    const cells={}
    for(let x=centre[0]-radii[0];x<=centre[0]+radii[0];x++)
      for(let y=centre[1]-radii[1];y<=centre[1]+radii[1];y++)
        if (((x-centre[0])/radii[0])**2+((y-centre[1])/radii[1])**2<=1 && base(x,y))
          cells[y*200+x]=base(x,y)
    return {p,cells}
  }
  function survey(k,full) {
    const line=traces[k], stop=barriers[k]
    const end=full ? Math.min(line.length-1,stop ? stop-2 : Infinity) : 3
    const vision=look(line[end])
    const rubble=Object.values(vision.cells).includes(5)
    if (full && stop && !rubble) throw Error('Fixture stop outside sight')
    const record=ink(line.slice(0,end+1),true)
    Object.assign(record.cells,vision.cells)
    const result=rubble?'blocked':full?'crossed':'bend'
    if(result==='crossed') record.metres = Math.round(line.slice(1).reduce((s,p,i)=>s+dist(p,line[i])*step,0))
    return {result,vision,record}
  }
  return {
    initial:()=>({
      camp:hall(camp,[149,75],[15,16]), lake:hall(lake,[151,159],[22,17]),
      home:ink(traces.home), neck:ink(traces.neck), west:ink(traces.west),
      // A mistaken interpretation of the last visible approach, no hidden endpoint.
      east:{line:[fork,[163,128],[171,124],[176,123]]}, here:look(fork)
    }),
    survey
  }
}
