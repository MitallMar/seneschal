import {createRequire} from "node:module";
import {readFileSync,writeFileSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {resolve,join} from "node:path";
const require=createRequire(import.meta.url);
let esbuild;
try{esbuild=require("esbuild");}
catch{esbuild=require(process.env.ESBUILD_LIB??"C:/Polyana/Tools/Seneschal/node_modules/esbuild");}
const dest=resolve(process.argv[2]??"../../../out/stage2");
const summary=JSON.parse(readFileSync(join(dest,"measures.json"),"utf8"));
const read=f=>readFileSync(new URL(f,import.meta.url),"utf8").replaceAll("\r\n","\n");
const {outputFiles}=esbuild.buildSync({
  entryPoints:[fileURLToPath(new URL("app.mjs",import.meta.url))],platform:"browser",bundle:true,format:"iife",
  define:{__MEASURED__:JSON.stringify(summary)},write:false,charset:"utf8",minify:true,target:"es2022"
});
const content=outputFiles[0].text;
if(/<\/script/i.test(content))throw Error("embedded end tag");
const page=read("book.html").replace("/* BOOK */",()=>read("book.css"))
  .replace('<script type="module" src="./app.mjs"></script>',()=>"<script>"+content+"</script>");
if(page.includes("src="))throw Error("nonlocal script");
const path=join(dest,"Life.html");
writeFileSync(path,page);
console.log(path,page.length);
