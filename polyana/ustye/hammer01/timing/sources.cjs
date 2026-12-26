// Approximate stored source sizes only. No chat data is involved.
const path=require('node:path'),fs=require('node:fs');
const {getEncoding}=require(path.resolve(process.argv[2],'node_modules/js-tiktoken'));
const enc=getEncoding('o200k_base'),count=s=>enc.encode(s.replace(/\r\n/g,'\n')).length;
const src=path.resolve(__dirname,'..'),read=name=>fs.readFileSync(path.join(src,name),'utf8').replace(/\r\n/g,'\n');
const code=read('forge.py'),part=(a,b)=>code.slice(code.indexOf(a),code.indexOf(b));
const sc=part('def mm(','def circle(')+part('def loft(','def tidy(');
const dispatch=part('    def build(self):','def recipe(');
const cli=read('timing/timings.py');
const runner=cli.slice(cli.indexOf('def sc_pair('),cli.indexOf('def check('));
const backend=read('timing/native.py');
const wt=read('timing/worker.py');
const output=wt.slice(wt.indexOf('        if write:'),wt.indexOf('        end='));
const native=count(backend+output),sculta=count(sc+dispatch+runner);
const shared=code.slice(0,code.indexOf('def generate('))
  .replace(part('def mm(','def circle('),'')
  .replace(part('def loft(','def tidy('),'')
  .replace(dispatch,'');
const common=count(shared);
console.log({sculta, native,common,forge:count(code),params:count(read('family.json')),finish:count(read('finish/finish.py')),svod:count(part('    def svod(', '    def barrel('))});
for(const k of ['brus','svod2']){
 let n=0;for(const f of ['raw.sculta','raw_lod.sculta'])n+=count(fs.readFileSync(path.join(process.argv[3],'items',k,f),'utf8'));
 console.log(k,'machine-generated',n)
}
