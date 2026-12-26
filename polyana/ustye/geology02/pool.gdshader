shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled;
uniform sampler2D depth_map:hint_depth_texture,filter_nearest,repeat_disable;
uniform sampler2D grit:filter_linear_mipmap,repeat_enable;
uniform vec3 source;
uniform float clock;
uniform float mist_distance=0.;
varying vec3 w;
void vertex(){ w=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz; }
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
void fragment(){
    vec2 uv=w.xz;
    float deepNoise=texture(grit,uv*.064).r;
    float sw=noise(uv*vec2(1.7,1.08)+clock*.047);
    uv.y+=(sw-.5)*.17+sin(uv.x*2.7+uv.y*1.52+clock*.45)*.046+(deepNoise-.6)*.23;
    vec4 floor_view=INV_PROJECTION_MATRIX*vec4(SCREEN_UV*2.-1.,texture(depth_map,SCREEN_UV).r,1.);
    float d=max(0.,VERTEX.z-floor_view.z/floor_view.w);
    float a=noise(uv*vec2(1.4,6.6)+clock*.12);
    float b=noise(uv*vec2(3.21,21.5)-clock*.18);
    float c=noise(uv*vec2(.233,.33)+.6);
    float v=.23*a+.32*b+.45*c;
    float bank=exp(-d*.99);
    vec3 ink=mix(vec3(.004,.024,.034),vec3(.012,.065,.069),smoothstep(.16,.88,v));
    ink*=.52+.22*sin(.45*uv.x+.18*uv.y)+.38*c;
    ink+=bank*vec3(.023,.078,.073);
    float wave=.28+.29*sin(uv.y*31.+6.*a+9.*c+clock)+.23*sin(uv.y*53.+9.*b+1.6*uv.x-clock*.8)+.12*sin(uv.y*80.+a*15.);
    float ridge=smoothstep(.694,.863,wave);
    float moon=exp(-pow(abs(uv.x+2.7+3.5*(v-.5))*.29,2.));
    float facing=smoothstep(.39,.84,b);
    ink+=vec3(.144,.262,.275)*(.22+1.45*moon)*ridge*facing;
    vec2 ray=normalize(INV_VIEW_MATRIX[2].xz);
    float across=dot(uv-source.xz,vec2(ray.y,-ray.x));
    float along=dot(uv-source.xz,ray);
    float flare=exp(-abs(across+(a-.54)*1.7+(b-.54)*.6)*1.31)*exp(-abs(along-2.7)*.34);
    ink+=vec3(1.,.52,.17)*flare*(.031+1.18*ridge+.28*smoothstep(.59,.82,wave));
    float foam=1.-smoothstep(.005,.21,abs(d-.11-.17*sw));
    ink+=foam*(.14+.23*b)*vec3(.3,.57,.53);
    ink*=1.-.56*(1.-smoothstep(.8,2.8,abs(w.z-4.1)))*(1.-smoothstep(5.,7.,abs(w.x+4.2)));
    ALBEDO=mix(ink,vec3(dot(ink,vec3(.29,.58,.13))),.24)*.88;
    if(mist_distance>.5){
        float fog=smoothstep(.0,1.,(length(VERTEX)-22.)/mist_distance);
        ALBEDO=mix(ALBEDO,vec3(.054,.102,.127),.85*fog);
    }
    ALPHA=.37+.61*smoothstep(.0,1.84,d);
}
