shader_type spatial;
render_mode unshaded, cull_disabled;
uniform sampler2D plan : filter_nearest, repeat_disable;
uniform vec2 cells;
uniform bool grid=true;
void fragment(){
    vec3 base=texture(plan,UV).rgb;
    vec2 d=abs(fract(UV*cells)-.5);
    vec2 px=fwidth(UV*cells);
    vec2 g=smoothstep(.5-px,.5*vec2(1.),d);
    ALBEDO=base*(1.-(grid?.27:0.)*max(g.x,g.y));
}
