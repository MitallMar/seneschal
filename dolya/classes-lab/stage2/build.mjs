// Сборка без зависимостей. На входе только локальные модули с явно названными экспортами.
import {readFileSync,writeFileSync,mkdirSync} from "node:fs"
import {fileURLToPath} from "node:url"
import {resolve,dirname,join} from "node:path"
import {Script} from "node:vm"
import {createHash} from "node:crypto"
import {arts} from "./arts.mjs"
import {checkpoints} from "./checkpoints.mjs"
import {openSession,serialize} from "./session.mjs"
import {people,tracks,fieldjobs,gear,marks,limits,lessons,modes} from "./world.mjs"
import {cases,defaultRules} from "./cases.mjs"
import {trainingLabel,needLabel,priceLabel,yieldLabel,requirements,prices,outputs} from "./arts.mjs"
const dir=dirname(fileURLToPath(import.meta.url))
const output=resolve(process.argv.slice(2).find(a=>!a.startsWith("--"))||join(dir,"../../../../out/stage2"))
const verify=process.argv.includes("--check")
const read=name=>readFileSync(join(dir,name),"utf8").replace(/\r\n/g,"\n")
const modules=["world","arts","heroes","cases","field","bridge","witnesses","variants","session","visual","parts","roster","school","orders","trials","archive","app"]
const known=new Set()
function bundle(name){
 const source=read(name+".mjs")
 const exports=[]
 const code=source.replace(/^import \{([^}]+)\} from "\.\/(\w+)\.mjs"$/gm,(_,items,id)=>{
  if(!known.has(id))throw Error("Недоступная зависимость "+id)
  return `const {${items}}=modules.${id}`
 }).replace(/^export (const|function) ([A-Za-z0-9_]+)/gm,(_,type,key)=>{
  exports.push(key)
  return type+" "+key
 })
 if(/^export |^import /m.test(code))throw Error("Неподдерживаемый модуль "+name)
 // Экспорты нескольких констант объявляются по одной строке для этой сборки.
 if(name==="heroes")exports.push("professions")
 known.add(name)
 return `modules.${name}=(()=>{\n${code}\nreturn {${exports.join(",")}}\n})()\n`
}
const script=`(()=>{"use strict"\nconst modules={}\n${modules.map(bundle).join(";\n")}\n})()`
new Script(script)
const html=`<!DOCTYPE html>
<html lang="ru"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light"><meta name="theme-color" content="#153d3b">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; object-src 'none'; form-action 'none'; base-uri 'none'">
<title>Доля искателя · Полевая книга</title>
<style>${read("style.css")}</style></head>
<body>
<a class="skip" href="#app">К содержанию</a>
<header><div class="wrap top"><button type="button" class="brand" id="brand" data-act="page" data-val="roster" aria-label="Доля искателя. К отряду"></button><div id="tools" class="actions"></div></div></header>
<div class="navigation"><div class="wrap bar"><nav aria-label="Разделы" id="nav"></nav><span id="edition"></span></div></div>
<main id="app" class="wrap" tabindex="-1"><noscript>Для расчёта включите JavaScript в браузере.</noscript></main>
<footer class="wrap"><span>Устье · Доля искателя · 04.2</span><span>Автономная проба. Правила и числа подлежат проверке.</span></footer>
<input type="file" id="file" accept=".json,application/json" hidden>
<dialog id="popup" aria-label="Действия с отрядом"></dialog>
<div id="toast" role="status" hidden></div>
<script>${script.replace(/<\/script/gi,"<\\/script")}</script></body></html>
`
const data={version:"classes.catalog.2",people,tracks,gear,marks,limits,lessons,modes,fieldjobs,cases,defaultRules,
 requirements,prices,outputs,arts:arts.map(a=>({...a,acquisition:trainingLabel(a),needs:needLabel(a),cost:priceLabel(a),outcome:yieldLabel(a)}))}
if(!verify)mkdirSync(join(output,"saves"),{recursive:true})
const checks=Object.entries(checkpoints()).map(([name,s])=>{
 const line=serialize(s)
 if(serialize(openSession(line))!==line)throw Error("Потери при загрузке "+name)
 return ["saves/"+name+".json",line+"\n"]
})
for(const [file,text] of [["Classes04-stage2.html",html],["catalog.json",JSON.stringify(data,null,2)+"\n"],...checks]){
 const path=join(output,file)
 if(verify){
  if(readFileSync(path,"utf8")!==text)throw Error("Сборка отличается · "+file)
 }else writeFileSync(path,text)
 console.log(file,Buffer.byteLength(text),"B",createHash("sha256").update(text).digest("hex"))
}
