// Same imported animation and cameras as the interactive review. Offline and headless.
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict')
const {pathToFileURL}=require('node:url')
const [root,library,chrome,save,mode='check']=process.argv.slice(2)
const {chromium}=require(path.join(library,'playwright-core'))
const h=(a,k,v,m,t0,t1,speed,note,hold=0,spin=0)=>({actor:'hound',action:a,view:v,style:m,side:k,t0,t1,speed,note,hold,spin})
const k=(a,d,v,m,t0,t1,speed,note,hold=0,spin=0)=>({...h("K02_Pivot"+a,d,v,m,t0,t1,speed,note,hold,spin),actor:"crab"})
const leg='Бирюзовая — левая передняя лапа. В исходнике через неё проходит задняя, отмеченная оранжевым.'
const stride="Поворот на 90° за четыре секунды. В раннем варианте сгибы первых двух ног заходили друг в друга."
const clips=[
 h('start','L','home','skin',0,184,1,'Гончая разгоняется. Слева — исходная версия v11. Справа — та же последовательность опор после коррекции.'),
 h('run','L','home','skin',0,136,1,'Ритм бега, путь корпуса и положение головы остаются прежними.'),
 h('run','L','home','skin',0,136,1,'Ритм бега, путь корпуса и положение головы остаются прежними.'),
 h('runTrot','L','home','skin',0,152,1,'Бег сменяется рысью. Посмотрим, что происходит с левой парой лап.'),
 h('runTrot','L','close','marked',26,61,.125,leg),
 h('runTrot','L','close','marked',61,61,0,'Красным отмечены линии пересечения. В исходнике в этот момент пересекались 318 пар треугольников.',53),
 h('runTrot','L','close','marked',61,107,.125,'Передняя лапа уходит наружу, задняя проходит ближе к телу. Длительность и момент постановки лап сохранены.'),
 h('runTrot','L','close','isolate',40,93,.125,'Видна только левая пара. Между ключами движение проверено по деформированной поверхности обеих лап.',0,-.55),
 h('run','R','close','marked',61,66,.03125,'В беге справа пересечение целиком умещается между кадрами 16 и 17.',0,.08),
 h('run','R','close','marked',66,66,0,'На целых кадрах 16 и 17 эта пара проходит проверку и в исходнике. Нужны промежуточные положения.',41,.08),
 h('run','R','close','marked',66,76,.03125,'После коррекции отдельная проверка правой пары на частоте 960 Гц тоже не нашла пересечений.',0,.08),
 h('start','R','home','skin',72,144,.25,'В четырёх движениях Гончей устранены шесть эпизодов между разными лапами. Отдельные складки тела остаются.'),
 k('L','L','home','skin',0,480,1,stride),
 k('L','L','close','marked',0,20,.25,'Бирюзовая — первая ходильная нога, оранжевая — вторая. Смотрите на сгибы и концы ног.'),
 k('L','L','close','marked',20,20,0,'Плоскости сгиба разведены. Рабочие концы ног и клешни сохраняют исходную постановку.',47),
 k('L','L','close','marked',20,110,.25,'Слева и справа идут одни и те же фазы. Счётчик отмечает только пересечения выбранной пары.'),
 k('R','R','home','skin',0,480,1,'Обратное направление. В двух ранних поворотах Перевозчика устранены 48 эпизодов. Длительность каждого осталась четыре секунды.'),
 k('R','R','close','marked',135,207,.25,'Оба решателя дали практически одинаковую геометрию. Здесь справа показан результат SciPy.')
]
clips[clips.length-1].method="scipy"
function movieFrames(c){
 const step=(c.actor==='hound'?240:120)*c.speed/30
 if(c.hold)return Array(c.hold).fill(c.t0)
 return Array.from({length:Math.max(1,Math.round((c.t1-c.t0)/step))},(_,j)=>Math.round(c.t0+j*step))
}
const speed=new Map([[1,"Скорость 1×"],[.25,"Замедление 4×"],[.125,"Замедление 8×"],[.03125,"Замедление 32×"],[0,"Пауза"]])
async function main(){
 const b=await chromium.launch({executablePath:chrome,headless:true,args:['--disable-background-networking','--mute-audio','--enable-unsafe-swiftshader']})
 try{
    const p=await b.newPage({viewport:{width:1600,height:900}}),errors=[]
    p.on('pageerror',e=>errors.push(e.message))
    p.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
    p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('Needs network')})
    await p.goto(pathToFileURL(path.resolve(root,'index.html')).href)
    await p.waitForFunction(()=>window.ready,{},{timeout:20000})
    p.setDefaultTimeout(7500)
    const get=()=>p.evaluate(()=>studio.state())
    const shot=opt=>p.evaluate(q=>studio.shot(q),opt)
    if(mode==='check'){
        fs.mkdirSync(save,{recursive:true})
        assert.equal((await get()).hit,318)
        await p.locator('#next').click();assert.equal((await get()).tick,62)
        await p.locator('#prev').click();assert.equal((await get()).tick,61)
        await p.selectOption('#method','scipy');assert.equal((await get()).method,'scipy')
        await p.locator('#play').click();await p.waitForFunction(()=>studio.state().tick!==61)
        await p.locator('#play').click();assert.equal((await get()).playing,false)
        await p.locator('#crab').click();assert.equal((await get()).actor,'crab')
        await p.locator('#event').click();assert.ok((await get()).hit>0)
        await p.locator('#isolate').click();assert.equal((await get()).style,'isolate')
        await p.selectOption('#side','R');assert.equal((await get()).side,'R')
        await p.locator('#field').click();assert.equal((await get()).view,'field')
        await p.mouse.move(380,350);await p.mouse.down();await p.mouse.move(320,342);await p.mouse.up()
        assert.ok((await get()).spin!==0)
        await p.mouse.wheel(0,-95);await p.waitForFunction(()=>studio.state().zoom<1)
        let checked=0
        for(const actor of ['hound','crab']){
            for(const action of await p.evaluate(id=>Object.keys(MOTION[id].clips),actor)){
                for(const method of ['momentum','scipy'])for(const side of ['L','R']){
                    await shot({actor,action,method,style:"marked",view:"close",side})
                    const metrics=await p.evaluate(()=>{
                        const parts=atlas[actor], d=MOTION[actor], vtx=parts.geo.attributes.position
                        const pos=parts.geo.attributes.skinIndex,weights=parts.geo.attributes.skinWeight
                        const probe=new T.Vector3(),x=new T.Vector3(),y=new T.Vector3(),z=new T.Vector3()
                        let e=0
                        for(const [i,name] of ['original',method].entries()){
                            const m=parts.meshes[i]
                            for(let j=0;j<vtx.count;j+=167){
                                x.fromBufferAttribute(vtx,j)
                                y.copy(x);m.applyBoneTransform(j,y);z.set(0,0,0)
                                for(let b=0;b<4;b++){
                                    const joint=pos.array[4*j+b],w=weights.array[4*j+b]
                                    const mat=new T.Matrix4().fromArray(clip()[name].data,16*(d.n*tick+joint))
                                    z.addScaledVector(probe.copy(x).applyMatrix4(mat),w)
                                }
                                e=Math.max(e,z.distanceTo(y))
                            }
                        }
                        return {e,after:clip()[method].pairs[side].reduce((x,y)=>x+y),gl:renderer.getContext().getError()}
                    })
                    assert.ok(metrics.e<1.e-6&&metrics.after===0&&metrics.gl===0)
                    checked++
                }
            }
        }
        for(const width of [360,820,1220,1600]){
            await p.setViewportSize({width,height:930})
            await shot({actor:"hound",action:"runTrot",view:"close",style:"marked"})
            assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
            await p.screenshot({path:path.join(save,"page"+width+".png"),fullPage:true})
        }
        console.log('Checked',checked,'combinations, both selectors, playback, cameras and four viewport widths')
    }else{
        assert.ok(!fs.existsSync(save));fs.mkdirSync(save,{recursive:true})
        const cuts=[];let total=0
        for(const [i,c] of clips.entries()){
            const frames=movieFrames(c)
            await shot({...c,film:true,spots:c.style!=='skin',tick:frames[0],label:speed.get(c.speed)})
            const fits=await p.evaluate(()=>document.body.scrollHeight<=innerHeight+1)
            assert.ok(fits,'Caption cut '+i)
            const item={i,start:total,count:frames.length,...c};cuts.push(item)
            const points=mode==='preview'?[frames[Math.floor(frames.length/2)]]:frames
            let last=-1,buffer=null
            for(const tick of points){
                if(tick!==last){
                    await p.evaluate(n=>studio.frame(n),tick)
                    buffer=await p.screenshot({type:'jpeg',quality:94})
                    last=tick
                }
                fs.writeFileSync(path.join(save,String(total).padStart(5,'0')+'.jpg'),buffer)
                total++
            }
            console.log('shot',i,c.action,'through',total)
        }
        fs.writeFileSync(path.join(save,'cuts.json'),JSON.stringify({total,cuts},null,2))
    }
    assert.deepEqual(errors,[])
 }finally{await b.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
