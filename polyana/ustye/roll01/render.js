// File-local WebGL2 renderer. Skinning uses the sampled joint matrices and original weights.
const vert=`#version 300 es
precision highp float;
layout(location=0) in vec3 position;
layout(location=1) in vec3 normal;
layout(location=2) in vec2 uv;
layout(location=3) in vec4 tangent;
layout(location=4) in vec4 bones;
layout(location=5) in vec4 weights;
uniform mat4 vp;
uniform vec4 rows[96];
uniform bool ground;
out vec3 N,T,P;
out float handed;
out vec2 st;
mat4 transform(int i){
    return transpose(mat4(rows[3*i],rows[3*i+1],rows[3*i+2],vec4(0.,0.,0.,1.)));
}
void main(){
    if(ground){
        P=position;N=vec3(0.,1.,0.);T=vec3(1.,0.,0.);st=P.xz;handed=1.;
    }else{
        mat4 m=transform(int(bones.x))*weights.x+transform(int(bones.y))*weights.y+
               transform(int(bones.z))*weights.z+transform(int(bones.w))*weights.w;
        P=(m*vec4(position,1.)).xyz;N=mat3(m)*normal;T=mat3(m)*tangent.xyz;
        handed=tangent.w;st=uv;
    }
    gl_Position=vp*vec4(P,1.);
}`
const frag=`#version 300 es
precision highp float;
precision highp sampler2DShadow;
in vec3 N,T,P;
in float handed;
in vec2 st;
uniform sampler2D pigments;
uniform sampler2D detail;
uniform sampler2D surface;
uniform sampler2DShadow depth;
uniform mat4 shadow;
uniform bool ground,clay,lines,extra,mapped;
uniform vec3 tint;
uniform float roughness;
uniform vec4 ao[32];
uniform vec3 sun,eye,centre;
uniform float span;
out vec4 color;
float shade(vec3 p){
    vec3 loc=(shadow*vec4(p,1.)).xyz*.5+.5;
    if(min(loc.x,loc.y)<0.004||max(loc.x,loc.y)>.996)return 1.;
    float s=0.;
    for(int i=-2;i<=2;++i)for(int j=-2;j<=2;++j){
        s+=texture(depth,vec3(loc.xy+vec2(float(i),float(j))*.00067,loc.z-.00036));
    }
    return s*.04;
}
float grid(vec2 p){
    vec2 g=abs(fract(p-.5)-.5)/max(fwidth(p),vec2(.0001));
    return 1.-min(min(g.x,g.y),1.);
}
void main(){
    vec3 n=normalize(N);
    float lit=shade(P+n*.003);
    vec3 rgb;
    if(ground){
        vec2 xz=P.xz-centre.xz;
        float a=0.;
        for(int i=1;i<32;i++){
            vec3 q=ao[i].xyz-P;
            float radius=ao[i].w;
            float h=max(q.y-radius,0.);
            float width=radius*1.25+.045+h*.6;
            a+=exp(-dot(q.xz,q.xz)/(width*width)-h/(radius+.06))*.6;
        }
        float vignette=exp(-dot(xz,xz)/(span*span*.42));
        float trace=lines?grid(st*4.)*.028+grid(st)*.044:0.;
        vec2 ticks=abs(fract(st*2.-.5)-.5);
        float plus=(1.-smoothstep(.004,.012,min(ticks.x,ticks.y)))*(1.-smoothstep(.035,.045,max(ticks.x,ticks.y)));
        float grain=fract(52.982*fract(dot(floor(gl_FragCoord.xy),vec2(.06711056,.00583715))))-.5;
        float m=(.40+.60*lit)*exp(-a*.9);
        vec3 base=mix(vec3(.014,.023,.036),vec3(.159,.211,.242),vignette);
        base+=grain*.008+(lines?.035:.016)*plus;
        rgb=(base+vec3(trace*.44,trace*.5,trace*.53))*m;
    }else{
        vec3 t=normalize(T-n*dot(n,T));
        vec3 map=texture(detail,st).rgb*2.-1.;
        vec3 orm=texture(surface,st).rgb;
        if(extra){map=vec3(0.,0.,1.);orm=vec3(1.,roughness,0.);}
        n=normalize(mat3(t,cross(n,t)*handed,n)*vec3(map.xy*.86,map.z));
        vec3 base=clay?vec3(.57,.53,.45):pow(texture(pigments,st).rgb,vec3(2.2));
        if(extra&&!clay)base=tint*(mapped?base:vec3(1.));
        float diff=max(dot(n,sun),0.);
        float rim=pow(1.-max(dot(n,eye),0.),3.);
        vec3 key=vec3(1.09,.996,.82)*1.82*diff*lit;
        vec3 fill=mix(vec3(.36,.31,.29),vec3(.61,.71,.86),n.y*.5+.5);
        float back=max(0.,dot(n,normalize(vec3(.32,.54,.79))));
        float spec=pow(max(0.,dot(n,normalize(eye+sun))),mix(68.,8.,orm.g));
        float occlusion=mix(.35,1.,orm.r)*mix(.59,1.,smoothstep(0.,.20,P.y));
        rgb=base*(key+fill+back*.36)*occlusion+(.02+.14*(1.-orm.g))*lit*spec;
        rgb+=vec3(.32,.43,.58)*rim*(.13+back);
    }
    rgb=rgb*(1.+rgb*.18)/(1.+rgb*.85);
    color=vec4(pow(max(rgb,vec3(0.)),vec3(1./2.2)),1.);
}`
function decode(a,T=Float32Array){
    let u=Uint8Array.fromBase64?Uint8Array.fromBase64(a):Uint8Array.from(atob(a),c=>c.charCodeAt(0))
    return new T(u.buffer)
}
function unit3(a){let d=Math.hypot(...a);return a.map(x=>x/d)}
function cross3([x,y,z],[u,v,w]){return [y*w-z*v,z*u-x*w,x*v-y*u]}
function dot3(a,b){return a.reduce((r,x,i)=>r+x*b[i],0)}
function ortho(eye,c,width,aspect){
    let r=unit3(cross3([0,1,0],eye)),u=cross3(eye,r)
    let rows=[r.map(x=>x*2/width),u.map(x=>x*2*aspect/width),eye.map(x=>-x/30)]
    return [0,1,2,3].flatMap(i=>[...rows.map(a=>i==3?-dot3(c,a):a[i]),i==3?1:0])
}
function camera(az,el){
    let a=az*Math.PI/180,e=el*Math.PI/180
    return [Math.sin(a)*Math.cos(e),Math.sin(e),-Math.cos(a)*Math.cos(e)]
}
class Theatre{
 constructor(canvas){
    let g=this.gl=canvas.getContext("webgl2",{alpha:false,antialias:true,preserveDrawingBuffer:true})
    if(!g)throw Error("Нужен WebGL 2")
    this.canvas=canvas
    const shader=(type,source)=>{
        let s=g.createShader(type);g.shaderSource(s,source);g.compileShader(s)
        if(!g.getShaderParameter(s,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(s))
        return s
    }
    const program=fragment=>{
        let p=g.createProgram()
        g.attachShader(p,shader(g.VERTEX_SHADER,vert));g.attachShader(p,shader(g.FRAGMENT_SHADER,fragment));g.linkProgram(p)
        if(!g.getProgramParameter(p,g.LINK_STATUS))throw Error(g.getProgramInfoLog(p))
        return p
    }
    this.main=program(frag)
    this.cast=program("#version 300 es\nprecision highp float;void main(){}")
    this.floor=g.createVertexArray()
    g.bindVertexArray(this.floor)
    g.bindBuffer(g.ARRAY_BUFFER,g.createBuffer())
    g.bufferData(g.ARRAY_BUFFER,new Float32Array([-90,0,-90,-90,0,90,90,0,90,90,0,-90]),g.STATIC_DRAW)
    g.enableVertexAttribArray(0);g.vertexAttribPointer(0,3,g.FLOAT,false,0,0)
    this.fb=g.createFramebuffer();g.bindFramebuffer(g.FRAMEBUFFER,this.fb)
    g.activeTexture(g.TEXTURE3)
    let tex=g.createTexture(),D=g.TEXTURE_2D
    g.bindTexture(D,tex)
    this.shadowSize=2048
    g.texStorage2D(D,1,g.DEPTH_COMPONENT24,this.shadowSize,this.shadowSize)
    g.texParameteri(D,g.TEXTURE_MIN_FILTER,g.LINEAR);g.texParameteri(D,g.TEXTURE_MAG_FILTER,g.LINEAR)
    g.texParameteri(D,g.TEXTURE_COMPARE_MODE,g.COMPARE_REF_TO_TEXTURE)
    g.texParameteri(D,g.TEXTURE_COMPARE_FUNC,g.LEQUAL)
    g.framebufferTexture2D(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,D,tex,0)
    g.drawBuffers([g.NONE]);g.readBuffer(g.NONE)
    if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error("shadow buffer")
    g.bindFramebuffer(g.FRAMEBUFFER,null)
    g.enable(g.DEPTH_TEST)
 }
 release(){
    let g=this.gl
    g.deleteBuffer(this.vb);g.deleteBuffer(this.ib)
    g.deleteVertexArray(this.mesh)
    this.textures.forEach(t=>g.deleteTexture(t))
    this.textures=null
 }
 async load(model,take){
    let g=this.gl
    this.model=model
    this.bones=decode(take.bones);this.cm=decode(take.cm);this.ao=decode(take.ao);this.joints=decode(take.joints)
    this.size=take.height
    this.mesh=g.createVertexArray();g.bindVertexArray(this.mesh)
    this.vb=g.createBuffer();g.bindBuffer(g.ARRAY_BUFFER,this.vb)
    g.bufferData(g.ARRAY_BUFFER,decode(model.vertices),g.STATIC_DRAW)
    let offset=0
    for(let [i,n] of [3,3,2,4,4,4].entries()){
        g.enableVertexAttribArray(i);g.vertexAttribPointer(i,n,g.FLOAT,false,80,offset);offset+=n*4
    }
    this.ib=g.createBuffer();g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,this.ib)
    let ids=decode(model.indices,Uint16Array);this.count=ids.length
    g.bufferData(g.ELEMENT_ARRAY_BUFFER,ids,g.STATIC_DRAW)
    this.textures=await Promise.all(model.textures.map(async(src,i)=>{
        let im=new Image();im.src=src;await im.decode()
        let tex=g.createTexture();g.activeTexture(g.TEXTURE0+(i==3?4:i))
        g.bindTexture(g.TEXTURE_2D,tex)
        g.pixelStorei(g.UNPACK_COLORSPACE_CONVERSION_WEBGL,g.NONE)
        g.texImage2D(g.TEXTURE_2D,0,g.RGBA,g.RGBA,g.UNSIGNED_BYTE,im)
        g.generateMipmap(g.TEXTURE_2D)
        return tex
    }))
 }
 draw(i,{cx=0,cy=.46,cz=0,az=38,el=18,width=3.5,clay=false,lines=true,show=true}={}){
    let g=this.gl,W=g.canvas.width,H=g.canvas.height,c=[cx,cy,cz]
    let eye=camera(az,el),sun=unit3([.52,1.,-.66]),vp=this.vp=ortho(eye,c,width,W/H)
    let cam=ortho(sun,[this.cm[i*3],0,this.cm[i*3+2]],this.size*5.2,1)
    const begin=(p,cam)=>{
       g.useProgram(p)
       let loc=n=>g.getUniformLocation(p,n)
       g.uniformMatrix4fv(loc("vp"),false,cam)
       g.uniform4fv(loc("rows"),this.bones.subarray(384*i,384*(i+1)))
       g.uniform1i(loc("ground"),0)
       return loc
    }
    const mesh=()=>{g.bindVertexArray(this.mesh);g.drawElements(g.TRIANGLES,this.count,g.UNSIGNED_SHORT,0)}
    g.bindFramebuffer(g.FRAMEBUFFER,this.fb);g.viewport(0,0,this.shadowSize,this.shadowSize)
    g.clear(g.DEPTH_BUFFER_BIT);begin(this.cast,cam);if(show)mesh()
    g.bindFramebuffer(g.FRAMEBUFFER,null);g.viewport(0,0,W,H)
    g.clearColor(.21,.25,.28,1);g.clear(g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT)
    let l=begin(this.main,vp)
    for(let [i,k] of ["pigments","detail","surface","depth"].entries())g.uniform1i(l(k),i)
    g.uniformMatrix4fv(l("shadow"),false,cam)
    g.uniform3fv(l("eye"),eye);g.uniform3fv(l("sun"),sun);g.uniform3fv(l("centre"),c)
    g.uniform1i(l("lines"),lines);g.uniform1i(l("clay"),clay);g.uniform1f(l("span"),this.size*4.4)
    g.uniform4fv(l("ao"),this.ao.subarray(i*128,(i+1)*128))
    g.uniform1i(l("extra"),0)
    if(show){
      let detail=this.model.extra
      if(!detail)mesh()
      else{
        g.bindVertexArray(this.mesh)
        g.drawElements(g.TRIANGLES,detail.first,g.UNSIGNED_SHORT,0)
        g.uniform1i(l("extra"),1);g.uniform1i(l("mapped"),detail.mapped)
        if(detail.mapped)g.uniform1i(l("pigments"),4)
        g.uniform3fv(l("tint"),detail.base);g.uniform1f(l("roughness"),detail.roughness)
        g.drawElements(g.TRIANGLES,this.count-detail.first,g.UNSIGNED_SHORT,detail.first*2)
      }
    }
    g.uniform1i(l("ground"),1);g.bindVertexArray(this.floor);g.drawArrays(g.TRIANGLE_FAN,0,4)
 }
}
