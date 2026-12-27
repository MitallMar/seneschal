shader_type spatial;
render_mode cull_disabled;
varying vec3 world;
uniform vec3 origin;
void vertex() {
    world=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}
float line(float scale) {
    vec2 pos=world.xz/scale;
    vec2 d=abs(fract(pos+0.5)-0.5)/max(fwidth(pos),vec2(0.00005));
    return 1.-min(min(d.x,d.y),1.);
}
void fragment() {
    float r=length(world.xz-origin.xz);
    float fade=1.-smoothstep(0.6,3.8,r);
    vec3 surface=mix(vec3(.055,.078,.10),vec3(.175,.21,.23),fade);
    surface-=fade*(.02*line(.25)+.026*line(1.));
    ALBEDO=surface;
    ROUGHNESS=1.;
    SPECULAR=.15;
}
