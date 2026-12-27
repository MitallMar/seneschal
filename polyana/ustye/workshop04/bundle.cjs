const path=require('node:path'),fs=require('node:fs')
const dest=process.argv[2],deps=process.env.HAMMER_DEPS||'C:/Polyana/_work/Ustye/Gear26/view/node_modules'
require(path.resolve(deps,'esbuild')).buildSync({entryPoints:[path.join(__dirname,'shelf.js')],outfile:path.join(dest,'shelf.js'),bundle:true,minify:true,nodePaths:[deps],legalComments:'inline',platform:'browser',format:'iife'})
fs.copyFileSync(path.resolve(deps,'three/LICENSE'),path.join(dest,'THREE-LICENSE.txt'))
