// A field notebook belongs to a person. All time arguments here are world hours.
// Estimate *available* output after competition. Two visits cannot reveal biological growth.
export function record(book,i,s,cap,{source='self',received=s.t,visit=null}={}) {
  if(s.t>received || s.stock<0 || !Number.isInteger(s.stock))throw Error('Invalid sighting')
  const m=book[i], direct=source==='self'
  if(m && (m.t>s.t || (m.t===s.t && !direct)))return false
  const another=!m || !direct || visit==null || m.visit!==visit || m.source!=='self'
  // Reports carry a sighting, never the sender's model or a global incident number.
  const next={t:s.t,stock:s.stock,nest:s.nest,trace:s.trace??null,source,received,visit,
    rate:m?.rate??cap/20, samples:m?.samples??0, blanks:m?.blanks??0,
    own:m?.own??0, rumours:m?.rumours??0, low:m?.low??0, high:m?.high??0,
    gap:m?.gap??0,delta:m?.delta??0, changed:m?.changed??0,confidence:m?.confidence??0}
  if(another) {
    if(direct)next.own++
    else next.rumours++
    if(m && s.t>m.t && m.stock<cap) {
      const dt=s.t-m.t
      const gain=Math.max(0,s.stock-m.stock)
      // Quantised piles and contested visits are weak evidence. Full piles give a lower bound.
      const unit=24/dt
      const sample=Math.min(cap,gain*unit)
      const censored=s.stock===cap
      const trampled=s.trace!=null && s.trace>=m.t
      const quality=(direct?1:.5)*(trampled?.55:1)*Math.min(1,dt/24)
      const weight=(gain>0&&m.blanks>=2?.9:.64)*quality
      if(!censored || sample>m.rate)next.rate=m.rate+weight*(sample-m.rate)
      next.gap=dt
      next.delta=s.stock-m.stock
      next.samples++
      next.low=Math.max(0,sample-unit)
      next.high=(censored||trampled)?null:sample+unit
      if(gain>0 && m.blanks>=2)next.changed++
      next.confidence=Math.min(8,m.confidence+quality)
    }
    // A report may bring fresh evidence but a string of rumours cannot permanently close a site.
    if(direct)next.blanks=s.stock===0?next.blanks+1:0
    else if(s.stock>0)next.blanks=0
  }
  book[i]=next
  return true
}

export function sighting(m) {
  return {t:m.t,stock:m.stock,nest:m.nest,trace:m.trace}
}

export function outlook(m,t,cap,fixed=false) {
  if(!m)return {units:cap*.55,rate:null,age:null,probe:false,after:null}
  const age=Math.max(0,t-m.t)
  if(fixed)return {units:Math.min(cap,m.stock+age*cap/480),age,rate:cap/20,probe:false,after:null}
  // A deliberate survey is still possible when the rate is effectively zero.
  const after=m.t+24*Math.min(365,7*2**Math.min(6,Math.max(0,m.blanks-2)))
  const probe=m.blanks>=2 && age>=after-m.t
  const estimate=Math.min(cap,m.stock+age*m.rate/24)
  const units=m.blanks>=2&&!probe?0:probe?Math.max(1,estimate):estimate
  return {units,age,rate:m.rate,probe,after:m.blanks>=2?after:null}
}
