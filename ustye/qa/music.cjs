// Run the same score engine in a browser's offline audio graph. No microphone or
// speaker access. The optional excerpt is streamed on stdout, never written.
const {visit}=require('./browser.cjs')
const {build}=require('esbuild')
const assert=require('node:assert/strict')
const path=require('node:path')
async function main(){
  const standalone=await build({entryPoints:[path.resolve(__dirname,'../ui/score.ts')],write:false,bundle:true,
    platform:'browser',format:'iife',globalName:'AutumnScore',target:'es2022'})
  const {page,browser,check}=await visit()
  try{
    await page.addScriptTag({content:standalone.outputFiles[0].text})
    const output=await page.evaluate(async audition=>{
      const {Ensemble,rooms,initial}=window.AutumnScore
      const info=[]
      const tests=audition?[audition]:rooms.concat('quiet')
      for(const location of tests){
        const rate=24000,duration=audition?8:7
        const offline=new OfflineAudioContext(2,rate*duration,rate)
        const score=new Ensemble(offline,location==='quiet'?{tune:0,world:0,click:0}:initial)
        const where=location==='quiet'?'snow':location
        score.scene(where,.01)
        score.phrase(where,.01,2)
        score.surroundings(where,.3,0)
        score.cue('seal','',3.24)
        if(!audition){
          score.scene('lake',4)
          score.surroundings('lake',4.4,1)
          score.cue('seal','won',5.04)
        }
        const buffer=await offline.startRendering()
        const l=buffer.getChannelData(0),r=buffer.getChannelData(1)
        if(audition){
          const bytes=new Uint8Array(rate*duration*2),data=new DataView(bytes.buffer)
          for(let i=0;i<l.length;i++){
            const limit=Math.min(1,(l.length-i)/12000)
            data.setInt16(i*2,Math.max(-32767,Math.min(32767,Math.round((l[i]+r[i])*3*32767*limit))),true)
          }
          let str=''
          for(let i=0;i<bytes.length;i+=32000)str+=String.fromCharCode(...bytes.slice(i,i+32000))
          return btoa(str)
        }
        let power=0,stereo=0,peak=0,zeroes=0
        for(let i=0;i<l.length;i++){
          power+=(l[i]*l[i]+r[i]*r[i])*.5
          stereo+=Math.abs(l[i]-r[i])
          peak=Math.max(peak,Math.abs(l[i]),Math.abs(r[i]))
          if(l[i]===0&&r[i]===0)zeroes++
        }
        info.push({location,peak,rms:Math.sqrt(power/l.length),stereo:stereo/l.length,zeroes})
      }
      return info
    },process.argv[5]||'')
    if(typeof output==='string'){
      const buf=Buffer.from(output,'base64'),header=Buffer.alloc(44)
      header.write('RIFF');header.writeUInt32LE(buf.length+36,4);header.write('WAVEfmt ',8)
      header.writeUInt32LE(16,16);header.writeUInt16LE(1,20);header.writeUInt16LE(1,22)
      header.writeUInt32LE(24000,24);header.writeUInt32LE(48000,28);header.writeUInt16LE(2,32);header.writeUInt16LE(16,34)
      header.write('data',36);header.writeUInt32LE(buf.length,40)
      process.stdout.write(Buffer.concat([header,buf]).toString('base64'))
    }else{
      for(const report of output){
        const {peak,rms,stereo,location,zeroes}=report
        if(location==='quiet'){assert.equal(peak,0);continue}
        assert.ok(peak>.01&&peak<.85,JSON.stringify(report))
        assert.ok(rms>.001&&rms<.15)
        assert.ok(stereo>.0001&&zeroes<14000)
      }
      assert.equal(new Set(output.map(x=>Math.round(x.rms*1e7))).size,output.length)
      console.table(output)
    }
    await check()
  } finally {await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
