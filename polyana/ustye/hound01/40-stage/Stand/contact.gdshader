shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
uniform vec3 sole[4];
varying vec2 p;
void vertex(){p=VERTEX.xz;}
void fragment(){
    vec2 h=(p-vec2(0.,-.02))*vec2(2.64,1.43);
    float occlusion=.28*exp(-dot(h,h)*1.8);
    for(int i=0;i<4;i++){
        vec2 v=(p-sole[i].xz+vec2(0.,.042))*vec2(11.,8.);
        occlusion+=.65*exp(-dot(v,v)-abs(sole[i].y)*24.);
    }
    ALBEDO=vec3(.004,.003,.008);
    ALPHA=min(occlusion,.81);
}
