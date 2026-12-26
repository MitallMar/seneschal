shader_type spatial;
render_mode cull_disabled;
uniform sampler2D fine : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D fine_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D fine_r : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D broken : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D broken_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D broken_r : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 feet[4];
uniform vec3 bodies[5];
uniform vec3 dust_origin;
uniform vec3 threshold;
varying vec3 world;
void vertex(){world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;}
void fragment(){
    vec2 p=world.xz;
    float a=texture(fine_r,p*.044).r;
    float b=texture(broken_r,p*.18).r;
    vec2 q=vec2(dot(p,vec2(.65,.76)),dot(p,vec2(-.76,.65)))*.242;
    vec2 r=vec2(dot(p,vec2(.86,-.51)),dot(p,vec2(.51,.86)))*.357;
    float d=UV2.x;
    float margin=smoothstep(.69,3.41,abs(d)+1.51*(b-.74)+2.2*(a-.73));
    float wet=1.-smoothstep(-.183,.03,world.y+(b-.69)*.15);
    wet=max(wet,.6*smoothstep(1.05,3.4,abs(d))*(.45+.40*sin(p.x*1.35+p.y*.92+cos(p.x*2.7))));
    float mixstone=smoothstep(.18,.84,.42*a+.23*sin(.86*p.x-.96*p.y+.4)+.48*b-.28);
    float t=.13+.63*margin+.18*mixstone;
    t=clamp(t,.04,.999);
    vec3 n=texture(fine_n,q).rgb*2.-1.;
    vec3 m=texture(broken_n,r).rgb*2.-1.;
    vec3 f=texture(fine,q).rgb;
    vec3 g=texture(broken,r).rgb;
    vec3 c=mix(f*vec3(1.,.945,.84),g*vec3(.88,.9,.9),t);
    c=mix(c,vec3(dot(c,vec3(.21,.72,.07))),.43);
    c*=mix(.71,.331,margin)*(.69+.26*a)*vec3(1.,.85,.746);
    float stain=.86+.18*sin(p.x*1.18+p.y*.074+a*2.4)*cos(p.y*1.4+.83*p.x+b*.81);
    wet=max(wet,.87*smoothstep(.63,.704,mixstone+.1*t+(b-.8)*.04)*(.4+.6*margin));

    float far_bank=1.-smoothstep(-2.,7.,world.z);
    wet*=1.-far_bank*.98;
    float dust=1.-smoothstep(1.25,4.0,length((p-dust_origin.xz)*vec2(.68,1.))+(b-.75)*1.66+(a-.6)*.5);
    float threshold_dust=1.-smoothstep(.7,1.85,length((p-threshold.xz)*vec2(.56,1.))+(b-.65)*1.2);
    c*=mix(1.,1.24,far_bank);
    c=mix(c,c*vec3(1.42,1.22,1.09)+vec3(.032,.024,.015),max(dust,threshold_dust)*.93);
    c*=stain;
    for(int i=0;i<4;i++){
        float distance_to=length((world.xz-feet[i].xz)*vec2(.90,1.06));
        c*=.43+.57*smoothstep(.001,.58,distance_to);
    }
    for(int j=0;j<5;j++){
        float dist=length(p-bodies[j].xz);
        float size=j==1?.33:(j==4?.78:.69);
        c*=.39+.61*smoothstep(.04,size,dist);
    }
    ALBEDO=c*mix(vec3(1.),vec3(.27,.29,.30),wet);
    vec3 nn=normalize(mix(n,m,t));
    NORMAL_MAP=nn*.5+.5;
    NORMAL_MAP_DEPTH=mix(.44,.67,t)*(1.-wet*.32);
    ROUGHNESS=mix(max(.67,mix(texture(fine_r,q).r,texture(broken_r,r).r,t)),.292,wet);
    SPECULAR=mix(.16,.28,wet)*(1.-.68*smoothstep(.27,.415,-world.y));
}
