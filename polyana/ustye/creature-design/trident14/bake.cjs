// Evaluate the actual V2 fragment program once in UV space. No custom material in the player.
const fs=require('node:fs'),path=require('node:path');
const {fitting}=require('./reference.cjs');
async function raster({book,charts,scale}){
 const c=document.createElement('canvas'),gl=c.getContext('webgl2',{antialias:false,premultipliedAlpha:false});
 const {parts}=studio;
 const source={uniforms:{},vertexShader:'',fragmentShader:'#include <emissivemap_fragment>'};
 parts.Body.trialMat.onBeforeCompile(source);
 const [preamble,finish]=source.fragmentShader.split('#include <emissivemap_fragment>');
 if(!finish.includes('vec3 stone')||!finish.includes('flaked'))throw Error('Missing mineral filter');
 const vs=`#version 300 es
 precision highp float;
 layout(location=0) in vec3 position;
 layout(location=1) in vec3 color;
 layout(location=2) in vec2 uv;
 layout(location=3) in vec4 tangent;
 layout(location=4) in vec3 chitin;
 layout(location=5) in vec3 restCoords;
 layout(location=6) in vec3 softDir;
 layout(location=7) in vec2 panelUV;
 layout(location=8) in vec4 newTangent;
 out vec3 vCarapace,vCoords,vNormal,vColor,vPosition,vT,vB,vNewT;
 out vec2 vUV;
 void main(){
   gl_Position=vec4(panelUV*2.-1.,0.,1.);
   vCarapace=chitin;vCoords=restCoords;vNormal=softDir;vPosition=position;
   vColor=color;vUV=uv;vT=tangent.xyz;vB=normalize(cross(softDir,vT))*tangent.w;
   vNewT=newTangent.xyz;
 }`;
 const frag=`#version 300 es
 precision highp float;
 precision highp sampler2D;
 ${preamble.replaceAll('varying vec3','in vec3')}
 in vec3 vNormal,vColor,vPosition,vT,vB,vNewT;
 in vec2 vUV;
 uniform sampler2D albedoTex,ormTex,normalTex;
 layout(location=0) out vec4 paint;
 layout(location=1) out vec4 orm;
 layout(location=2) out vec4 tilt;
 layout(location=3) out vec4 resin;
 vec3 encode(vec3 q){
   return mix(12.92*q,1.055*pow(max(q,vec3(0.)),vec3(1./2.4))-.055,step(.0031308,q));
 }
 void main(){
   bool inside=vCarapace.z>1.5;
   vec3 surf=inside?vec3(1.,.62,.035):texture(ormTex,vUV).rgb*vec3(1.,.91,.42);
   vec4 diffuseColor=vec4(vColor*(inside?vec3(1.):texture(albedoTex,vUV).rgb),1.);
   vec3 nonPerturbedNormal=normalize(vNormal);
   vec3 normal=nonPerturbedNormal;
   if(!inside){
     mat3 tbn=mat3(normalize(vT),normalize(vB),nonPerturbedNormal);
     normal=normalize(tbn*(2.*texture(normalTex,vUV).rgb-1.));
   }
   vec3 vViewPosition=-vPosition;
   float roughnessFactor=surf.g,metalnessFactor=surf.b;
   vec3 totalEmissiveRadiance=vec3(0.);
   ${finish.replace('float sidelight=smoothstep(.02,.91,1.-facing);','float sidelight=.27;')}
   vec3 t=normalize(vNewT-dot(vNewT,nonPerturbedNormal)*nonPerturbedNormal);
   vec3 b=cross(nonPerturbedNormal,t);
   vec3 mapped=vec3(dot(t,normal),dot(b,normal),dot(nonPerturbedNormal,normal));
   paint=vec4(encode(diffuseColor.rgb),diffuseColor.a);
   orm=vec4(surf.r,roughnessFactor,metalnessFactor,1.);
   tilt=vec4(mapped*.5+.5,1.);
   resin=vec4(coat*shellMix,.16+.43*rough,totalEmissiveRadiance.r/(.29*(.21+.75*.27)),1.);
 }`;
 const prog=gl.createProgram();
 function attach(type,src){
   const shader=gl.createShader(type);gl.shaderSource(shader,src);gl.compileShader(shader);
   if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));
   gl.attachShader(prog,shader);
 }
 attach(gl.VERTEX_SHADER,vs);attach(gl.FRAGMENT_SHADER,frag);gl.linkProgram(prog);
 if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
 gl.useProgram(prog);gl.uniform1f(gl.getUniformLocation(prog,'styleID'),5);
 const m=parts.Body.oldMat;
 for(const [i,[name,map]] of [['albedoTex',m.map],['ormTex',m.roughnessMap],['normalTex',m.normalMap]].entries()){
   gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
   gl.texImage2D(gl.TEXTURE_2D,0,i===0?gl.SRGB8_ALPHA8:gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,map.image);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
   gl.uniform1i(gl.getUniformLocation(prog,name),i);
 }
 gl.activeTexture(gl.TEXTURE3);
 gl.disable(gl.DITHER);
 const results={};
 for(const [key,{size}] of Object.entries(book)){
   const [w,h]=size.map(x=>Math.round(x*scale));
   gl.viewport(0,0,w,h);
   const target=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,target);
   const buffers=[0,1,2,3].map(i=>gl.COLOR_ATTACHMENT0+i);
   for(const at of buffers){
     const tex=gl.createTexture();
     gl.bindTexture(gl.TEXTURE_2D,tex);
     gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA8,w,h);
     gl.framebufferTexture2D(gl.FRAMEBUFFER,at,gl.TEXTURE_2D,tex,0);
   }
   gl.drawBuffers(buffers);
   if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Invalid targets');
   gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);
   for(const [tag,encoded] of Object.entries(charts)){
     if((key==='body')!==(tag==='Body'))continue;
     const geo=parts[tag].geometry,a=geo.attributes,n=a.position.count;
     const extra=new Float32Array(Uint8Array.from(atob(encoded),ch=>ch.charCodeAt(0)).buffer);
     if(extra.length!==6*n)throw Error(tag+' chart size');
     function upload(i,arr,n,stride=0,offset=0){
       gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,arr,gl.STATIC_DRAW);
       gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,n,gl.FLOAT,false,stride*4,offset*4);
     }
     for(const [i,k] of ['position','color','uv','tangent','chitin','restCoords','softDir'].entries()){
       if(a[k])upload(i,a[k].array,a[k].itemSize);
       else {gl.disableVertexAttribArray(i);gl.vertexAttrib4f(i,1,0,0,1)}
     }
     upload(7,extra,2,6);upload(8,extra,4,6,2);
     const triangles=geo.index.array;
     gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());
     gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,triangles,gl.STATIC_DRAW);
     gl.drawElements(gl.TRIANGLES,triangles.length,gl.UNSIGNED_INT,0);
     if(gl.getError()!==0)throw Error('Drawing '+tag);
   }
   const pixels=new Uint8Array(w*h*4);
   for(const [i,tag] of ['paint','orm','tilt','resin'].entries()){
     gl.readBuffer(buffers[i]);gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
     if(gl.getError()!==0)throw Error('Reading '+tag);
     let used=0;
     for(let j=3;j<pixels.length;j+=4)if(pixels[j])used++;
     if(!results[key])results[key]=[w,h,used];
     if(used<.12*w*h||used!==results[key][2])throw Error('Invalid coverage '+tag+' '+used);
     // No vertical flip: WebGL row zero represents glTF V=0, the first PNG row.
     const encoded=await new Promise(resolve=>{
       const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);
       reader.readAsDataURL(new Blob([pixels]));
     });
     await writePixels(key+'.'+tag,encoded);
   }
 }
 return results;
}
async function bake(file,folder,out,scale='1'){
 const book=JSON.parse(fs.readFileSync(path.join(folder,'atlas.json'),'utf8'));
 const charts={};
 for(const f of fs.readdirSync(folder).filter(s=>s.endsWith('.bin')))
   charts[f.slice(0,-4)]=fs.readFileSync(path.join(folder,f)).toString('base64');
 fs.mkdirSync(out);
 await fitting(file,async p=>{
   await p.exposeFunction('writePixels',(name,data)=>{
     if(!/^(body|cases)\.(paint|orm|tilt|resin)$/.test(name))throw Error('Invalid target');
     fs.writeFileSync(path.join(out,name),Buffer.from(data,'base64'),{flag:'wx'});
   });
   const result=await p.evaluate(raster,{book,charts,scale:+scale});
   console.log(result);
   fs.writeFileSync(path.join(out,'coverage.json'),JSON.stringify(result),{flag:'wx'});
 });
}
bake(...process.argv.slice(2)).catch(e=>{console.error(e);process.exitCode=1});
