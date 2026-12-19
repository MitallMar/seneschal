import {readFileSync,writeFileSync} from 'node:fs'
import {Script} from 'node:vm'
const read=f=>readFileSync(new URL(f,import.meta.url),'utf8')
const source=['actors.mjs','world.mjs','ui.mjs','browser-check.mjs'].map(file=>read(file)
  .replace(/^(import |export \{).*$/gm,'').replace(/^export /gm,'')).join('\n')
new Script(source)
const html=read('index.html').replace('<script type="module" src="ui.mjs"></script>',
  ()=>'<script>\n(()=>{\n"use strict"\n'+source+'\n})()\n</script>')
writeFileSync(process.argv[2]||'world.html',html)
