shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform vec2 target=vec2(0.);
uniform float pit=0.;
uniform float strength=0.;
uniform float dust=0.;
uniform float grid=1.;
uniform float rough=1.;
uniform float travel=0.;
uniform vec2 lanes=vec2(-1.);
uniform float half_width=2.1;
uniform float gauge=.60;
varying vec3 ground;
float hash(vec2 p){
    vec3 a=fract(vec3(p.xyx)*.1031);
    a+=dot(a,a.yzx+33.33);
    return fract((a.x+a.y)*a.z);
}
float noise(vec2 p){
    vec2 i=floor(p);
    vec2 f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}
void vertex(){
    VERTEX.xz+=sign(VERTEX.xz)*max(vec2(0.),abs(VERTEX.xz)-vec2(3.))*27.;
    vec2 p=VERTEX.xz;
    float r=length(p-target);
    float inner=1.-smoothstep(.365,.50,r);
    float lip=1.-smoothstep(.0,.046,abs(r-.47));
    VERTEX.y+=pit*(-.073*inner+lip*.018);
    ground=VERTEX;
}
void fragment(){
    vec2 p=ground.xz;
    float d=length(p);
    float r=length(p-target);
    p.x+=travel;
    vec2 k=p+vec2(.17*noise(p*4.),.12*noise(p*6.));
    float layer=.46*noise(p*2.7)+.21*noise(k*18.)+.11*noise(k*49.)+.22*noise(p*136.);
    float sand=1.-smoothstep(.32,.68,r+.18*(layer-.5));
    float crack=1.-smoothstep(.002,.016,abs(noise(k*1.1)-.37));
    vec3 base=mix(vec3(.052,.073,.080),vec3(.132,.162,.169),layer);
    base=mix(base,vec3(.165,.102,.056)*(.61+layer*.71),sand*rough*.83);
    base*=1.-.105*crack;
    float pit_r=1.-smoothstep(.34,.43,r);
    base*=1.-pit*.7*pit_r;
    base+=pit*(1.-smoothstep(.0,.062,abs(r-.46)))*vec3(.094,.049,.026);
    base*=.235+.78*(1.-smoothstep(1.32,3.70,d));
    vec2 cell=abs(fract(p*2.+.5)-.5)/max(fwidth(p*2.),vec2(.0001));
    float line=(1.-min(1.,min(cell.x,cell.y)))*.21;
    float ring=(1.-smoothstep(.002,.008,abs(d-1.97)));
    float tick=step(.945,cos(atan(p.y,p.x)*72.))*(1.-smoothstep(.006,.061,abs(d-1.98)));
    float range=1.-smoothstep(.001,.012,abs(r-.412));
    float halo=strength*range*(1.-pit*.45);
    float dash=smoothstep(.03,.24,sin(atan(p.y-target.y,p.x-target.x)*10.+.1));
    vec3 copper=vec3(.86,.43,.126);
    vec3 ink=vec3(.29,.48,.52)*(line*(1.-smoothstep(1.,2.7,d))*.45+.22*ring+.45*tick);
    ALBEDO=base+ink*grid+halo*copper*.76;
    EMISSION=ink*.14*grid+halo*copper*(.32+.42*dash)+vec3(.093,.054,.022)*strength*sand;
    if (lanes.x>=0. && grid>.5){
        float side_free=ground.x>0.?lanes.y:lanes.x;
        float from_wall=half_width-abs(ground.x);
        float wall=1.-smoothstep(.006,.021,abs(from_wall));
        float end=1.-smoothstep(2.4,3.,abs(ground.z));
        float fits=step(gauge,side_free);
        float width=clamp(min(gauge,side_free),0.,gauge);
        float interior=(1.-smoothstep(width-.02,width,from_wall))*smoothstep(.0,.02,from_wall);
        float ticks=(1.-smoothstep(.0,.016,abs(fract(ground.z*2.)-.5)));
        float ticks2=1.-smoothstep(.012,.036,abs(from_wall-width));
        vec3 highlight=mix(vec3(.77,.33,.083),vec3(.18,.93,.75),fits);
        float intensity=clamp(wall*.87+interior*(.082+.13*fits+.29*ticks)+ticks2*.31,0.,1.);
        EMISSION+=end*intensity*highlight;
    }
    ROUGHNESS=.89;
}
