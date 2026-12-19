import assert from 'node:assert/strict'
import {places,things,loads,docked} from './common.mjs'
import {fieldPeople,here} from './scale.mjs'

export function balance(w,detail=false){
  const held=places.map(()=>0)
  let doses=w.supplies.returned+w.supplies.spent+w.supplies.spoiled
  let grams=0,value=0,parties=0
  const members=new Set(w.pool),pads=new Set()
  assert.equal(members.size,w.pool.length)
  for(const id of w.pool)assert.equal(w.people[id].state,'seeking')
  for(const id of w.active){
    const a=w.groups[id]
    assert.ok(a.at>w.t&&a.members.length<=6&&a.members.includes(a.leader))
    assert.ok(Number.isInteger(a.at))
    assert.equal(a.trip-a.returned,docked(a)?0:1)
    if(docked(a))assert.equal(a.bag.length+a.medical,0)
    else{
      assert.ok(a.members.length>=5&&w.t-a.left<=96&&a.sizeAtStart===a.members.length)
      assert.ok(a.dose>=0&&a.dose<=440)
    }
    for(const k of a.members){
      assert.ok(!members.has(k))
      members.add(k)
      assert.equal(w.people[k].team,id)
      assert.equal(w.people[k].state,'crew')
    }
    doses+=a.medical
    if(here(a)){
      const pad=a.i+'/'+a.pad
      assert.ok(!pads.has(pad));pads.add(pad)
    }
    let g=0,ml=0
    for(const lot of a.bag){
      assert.ok(a.members.includes(lot.owner))
      held[lot.i]++
      const type=things[places[lot.i].kind]
      g+=type.g;ml+=type.ml
    }
    if(a.bag.length){
      const room=loads[a.sizeAtStart][Math.min(3,Math.floor((w.t-a.left)/24))]
      assert.ok(g<=room[0]&&ml<=room[1])
    }
    if(detail){
      const actors=fieldPeople(w,a)
      assert.deepEqual(actors.map(x=>x.id),a.members)
      assert.deepEqual(actors.flatMap(x=>x.cargo.map(l=>l.id)).sort(),a.bag.map(l=>l.id).sort())
    }
  }
  for(const s of w.sites){
    doses+=s.store
    assert.ok(s.stock>=0&&s.stock<=s.limit&&s.store>=0&&s.store<=6)
    assert.equal(s.initial+s.grown,s.stock+s.taken)
    assert.equal(s.taken,w.delivered[s.i]+held[s.i])
    const type=things[places[s.i].kind]
    grams+=w.delivered[s.i]*type.g
    value+=w.delivered[s.i]*type.price
  }
  assert.equal(w.supplies.issued,doses)
  let actualG=0,actualQuote=0,returns=0
  for(const a of w.groups){
    actualG+=a.cargoG;actualQuote+=a.value;returns+=a.returned
    if(a.phase==='closed')assert.equal(a.members.length+a.bag.length,0)
    else parties++
  }
  assert.equal(actualG,grams)
  assert.equal(actualQuote,value)
  assert.equal(returns,w.totals.return||0)
  assert.equal(parties,w.active.length)
  if(detail){
    let quotes=0
    const kits=new Set()
    for(const p of w.people){
      quotes+=p.quote
      assert.ok(!kits.has(p.kit));kits.add(p.kit)
      assert.equal(members.has(p.id),['crew','seeking'].includes(p.state))
      if(p.state!=='crew')assert.equal(p.team,null)
      if(!w.c.fatal)assert.notEqual(p.state,'lost')
      for(const [id,n] of Object.entries(p.partners))assert.equal(w.people[id].partners[p.id],n)
      for(const m of Object.values(p.book))assert.ok(m.t<=m.received&&m.received<=w.t)
    }
    assert.equal(value,quotes)
  }
}

// Independent event consumer. No access to world mutations between snapshots.
export class Ledger{
  seq=0
  open=new Map()
  ids=new Set()
  teams=new Set()
  sold=0
  check(w){
    const n=w.seq-this.seq
    assert.ok(n<=w.events.length,'Check events more frequently')
    for(let i=w.events.length-n;i<w.events.length;i++){
      const e=w.events[i]
      assert.equal(e.n,++this.seq)
      const id=e.teams[0]
      if(e.key==='depart'){assert.ok(!this.teams.has(id));this.teams.add(id)}
      if(e.key==='take'){
        assert.ok(!this.ids.has(e.lot))
        this.ids.add(e.lot)
        this.open.set(e.lot,{id,owner:e.owner,g:e.grams})
      }
      if(e.key==='return'){
        assert.ok(this.teams.delete(id))
        let g=0
        for(const receipt of e.receipts){
          const parcel=this.open.get(receipt)
          assert.equal(parcel.id,id)
          g+=parcel.g
          this.open.delete(receipt)
        }
        assert.equal(e.grams,g)
        this.sold+=g
      }
    }
    let carried=0
    for(const j of w.active){
      const a=w.groups[j]
      assert.equal(this.teams.has(j),!docked(a))
      for(const lot of a.bag){
        assert.equal(this.open.get(lot.id).owner,lot.owner)
        carried++
      }
    }
    assert.equal(this.open.size,carried)
    assert.equal(this.sold,w.groups.reduce((s,a)=>s+a.cargoG,0))
  }
}
