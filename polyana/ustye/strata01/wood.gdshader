shader_type spatial;
uniform sampler2D grain : source_color, repeat_enable,filter_linear_mipmap;
uniform int axis=0;
varying vec3 p;
void vertex(){ p=VERTEX; }
void fragment(){
    vec2 uv=axis==1?p.yx+vec2(p.z,0.):p.xy+vec2(p.z,0.);
    uv*=vec2(2.7,.24);
    vec3 t=texture(grain,uv).rgb;
    float warp=.06*texture(grain,uv*.53).r;
    float fiber=sin((uv.x+warp)*74.+t.g*9.)*(1.-smoothstep(.006,.026,fwidth(uv.x)));
    ALBEDO=vec3(.227,.114,.046)*(.21+2.65*t.g+.107*fiber)*(.69+.31*smoothstep(.15,.83,p.y));
    vec3 offset=p-vec3(-1.09,1.9,.35);
    EMISSION=ALBEDO*vec3(2.4,1.13,.37)*exp(-2.39*length(offset));
    ROUGHNESS=.88;
}
