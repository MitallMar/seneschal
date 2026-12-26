shader_type spatial;
uniform int facies;
uniform vec3 tint : source_color;
uniform sampler2D face : source_color, repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D detail : hint_normal,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D grit : repeat_enable,filter_linear_mipmap;
uniform float water;
uniform float dip;
uniform float course;
uniform float breadth=1.;
uniform bool neck=false;
uniform bool strata=true;
uniform bool trace=true;
uniform float unit_scale=1.;
uniform float softness=.84;
uniform float lining=0.;
uniform float bore=0.;
uniform float wear_depth=0.;
uniform float ravine=0.;
uniform float accent=1.;
varying vec3 w;
varying vec3 n;
float hash(vec2 p) {
    vec3 a=fract(vec3(p.x,p.y,p.x)*.1031);
    a+=dot(a,a.yzx+33.33);
    return fract((a.x+a.y)*a.z);
}
float noise(vec2 p){
    vec2 h=floor(p);
    vec2 t=fract(p);
    t=t*t*(3.-2.*t);
    return mix(mix(hash(h),hash(h+vec2(1,0)),t.x),mix(hash(h+vec2(0,1)),hash(h+1.),t.x),t.y);
}
void vertex(){
    if(neck){
        float t=VERTEX.x/7.;
        float mid=.99*(1.-t*t)+.18*sin(5.*t);
        VERTEX.z+=(VERTEX.z-mid)*(breadth-1.)*(1.-smoothstep(.0,.94,abs(t)));
    }
    w=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
    n=MODEL_NORMAL_MATRIX*NORMAL;
}
void fragment(){
    vec3 a=normalize(n);
    vec3 q=pow(abs(a),vec3(3.));
    q/=dot(q,vec3(1.));
    vec3 v=w/unit_scale;
    vec3 p=v*.203;
    vec3 tex=texture(face,p.zy).rgb*q.x+texture(face,p.xz).rgb*q.y+texture(face,p.xy).rgb*q.z;
    vec2 dx=texture(detail,p.zy).rg-.5;
    vec2 dy=texture(detail,p.xz).rg-.5;
    vec2 dz=texture(detail,p.xy).rg-.5;
    vec3 bump=vec3(0,dx.y,dx.x)*q.x+vec3(dy.x,0,dy.y)*q.y+vec3(dz,0)*q.z;
    vec2 axis=vec2(cos(course),sin(course));
    float run=dot(v.xz-vec2(4.,-7.),axis);
    float cross_axis=dot(v.xz,vec2(-axis.y,axis.x));
    float u=.91*cross_axis+run*.49;
    float h=v.y*cos(dip)-run*sin(dip);
    vec2 wall=vec2(u,h);
    float cloud=noise(wall*vec2(.123,.193)+.17*vec2(run+v.y,v.x));
    float grit_a=texture(grit,p.xy*.34+p.z*.21).r;
    float micro=noise(wall*.93+vec2(run*.2,cloud));
    float fold=h+1.54*(noise(wall*.165+vec2(-51.,.08*run))-.5)+.47*(micro-.5)+.28*(grit_a-.45);
    float bed=noise(vec2(.15*u+.27*cloud,fold*.85));
    float strata_detail=noise(vec2(u*.44+grit_a*.25,fold*2.15+cloud*.67));
    float washed=smoothstep(.22,.82,noise(v.xz*.19+.10*v.y+vec2(7.5,2.1)));
    float shelf=mix(bed,strata_detail,.22+.12*micro);
    float wear=clamp(softness+.22*(cloud-.5),0.,1.);
    float shade=dot(tex,vec3(.29,.55,.16));
    float hue=dot(tint,vec3(.36,.43,.21));
    vec3 chalk=mix(vec3(.453,.472,.465),vec3(.648,.61,.535),smoothstep(.09,.55,hue));
    chalk*=mix(vec3(.88,.96,1.02),vec3(1.1,1.035,.93),cloud);
    chalk*=mix(.88,1.09,smoothstep(.02,.58,hue));
    float frequency=1.-smoothstep(.27,1.,fwidth(fold));
    float lens=smoothstep(.58,.93,strata_detail)*smoothstep(.48,.85,micro)*washed;
    float value=1.+.33*(cloud-.5)+.19*(micro-.5);
    if(strata){
        value*=1.+accent*frequency*((shelf-.5)*(.35+.56*washed)+.22*lens);
        chalk+=vec3(.036,.024,.01)*(shelf-.45);
    }
    float wash=1.-smoothstep(water-.22,water+.27+.66*cloud+.41*(micro-.5),w.y);
    float damp=wash*(1.-smoothstep(11.,14.,w.x));
    float echo=1.-smoothstep(.0,.25+.24*micro,abs(w.y-1.36+(grit_a-.55)*.17));
    float mark=(trace?1.:0.)*echo*(1.-smoothstep(10.,14.,w.x))*smoothstep(.2,.82,cloud)*.16;
    float floor_wear=lining*smoothstep(.42,.93,a.y);
    vec3 base=mix(tex,vec3(shade),.64+.23*wear)*chalk*value;
    base=mix(base,vec3(.165,.146,.114)*(shade+.58),floor_wear*.34);
    base=mix(base,vec3(.30,.298,.255),mark);
    ALBEDO=base*(1.-damp*.34);
    vec3 normal=normalize(a+mix(1.19,.67,wear)*(bump-dot(bump,a)*a));
    NORMAL=normalize((VIEW_MATRIX*vec4(normal,0.)).xyz);
    ROUGHNESS=mix(.91,.42,damp)-floor_wear*.086;
    SPECULAR=.245;
    FOG=vec4(0.);
    if(lining>.1){
        float x0=bore*(3.22*sin(w.z*.143)+1.16*sin(w.z*.23+.48)+.45*sin(w.z*.41));
        float dx0=w.x-x0+.85+.62*sin(w.z*.35);
        float pool=(1.-smoothstep(.0,.69,abs(dx0+.25*(micro-.5))+.35*(grit_a-.5)))*floor_wear;
        float gloss=pool*wear_depth*smoothstep(.15,.55,cloud+.21*micro);
        ALBEDO=mix(ALBEDO,ALBEDO*vec3(.29,.40,.41),gloss);
        ROUGHNESS=mix(ROUGHNESS,.29,gloss);
        float d=smoothstep(24.,41.,abs(w.z));
        FOG=vec4(vec3(.006,.011,.014),d*.96);
    }
    if(ravine>.5){
        float depth=length(VERTEX);
        float mist=smoothstep(0.,1.,(depth-22.)/max(16.,ravine));
        FOG=vec4(vec3(.054,.102,.127),.85*mist);
    }
}
