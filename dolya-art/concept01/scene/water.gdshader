shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled;
uniform sampler2D depth_map:hint_depth_texture,filter_nearest,repeat_disable;
uniform sampler2D grit:filter_linear_mipmap,repeat_enable;
uniform vec3 source;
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
    float deepNoise=texture(grit,uv*.068).r;
    float sw=noise(uv*vec2(1.7,1.08)+13.8);
    uv.y+=(sw-.5)*.105+sin(uv.x*2.7+uv.y*1.52)*.042+(deepNoise-.6)*.14;
    vec4 floor_view=INV_PROJECTION_MATRIX*vec4(SCREEN_UV*2.-1.,texture(depth_map,SCREEN_UV).r,1.);
    float d=max(0.,VERTEX.z-floor_view.z/floor_view.w);
    float a=noise(uv*vec2(1.4,6.6)+.19);
    float b=noise(uv*vec2(3.21,21.5)+.7);
    float c=noise(uv*vec2(.233,.33)+.6);
    float v=.22*a+.32*b+.46*c;
    float bank=exp(-d*1.9);
    vec3 ink=mix(vec3(.003,.008,.009),vec3(.007,.018,.018),smoothstep(.26,.64,v));
    ink*=.61+.19*sin(.41*uv.x+.18*uv.y)+.17*c;
    ink+=bank*vec3(.004,.008,.007);
    float wave=.28+.29*sin(uv.y*36.+6.*a+9.*c)+.23*sin(uv.y*63.+9.*b+1.6*uv.x)+.12*sin(uv.y*80.+a*15.);
    float ridge=smoothstep(.687,.874,wave);
    float moon=exp(-pow(abs(uv.x+9.+2.5*(v-.5))*.46,2.));
    float facing=smoothstep(.38,.83,b);
    ink+=vec3(.145,.213,.228)*(.12+.88*moon)*ridge*facing;
    vec2 lamp=source.xz;
    vec2 ray=normalize(INV_VIEW_MATRIX[2].xz);
    float across=dot(uv-lamp,vec2(ray.y,-ray.x));
    float along=dot(uv-lamp,ray);
    float flare=exp(-abs(across+(a-.54)*1.5+(b-.54)*.6)*2.7)*exp(-abs(along-3.7)*.39);
    ink+=vec3(1.,.461,.12)*flare*(.022+1.12*ridge+.32*smoothstep(.59,.82,wave))*(.4+.6*facing);
    ink*=mix(.32,1.,smoothstep(.0,.51,d));
    ink+=vec3(.032,.050,.05)*(1.-smoothstep(.0,.045,d))*(.13+.5*wave);
    ALBEDO=ink;
    ALPHA=.48+.51*smoothstep(.0,.62,d);
}
