shader_type spatial;
render_mode unshaded, depth_test_disabled, depth_draw_never, fog_disabled, cull_disabled;
uniform sampler2D actors : filter_nearest, repeat_disable;
uniform sampler2D scene_depth : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec3 guard : source_color;
uniform vec3 scout : source_color;
uniform vec3 mage : source_color;
uniform vec3 warning : source_color;
void vertex() { POSITION=vec4(VERTEX.xy,1.,1.); }

void fragment() {
    float depth=texture(scene_depth,SCREEN_UV).r;
    vec4 view=INV_PROJECTION_MATRIX*vec4(SCREEN_UV*2.-1.,depth,1.);
    float z=-view.z/view.w;
    vec4 amount=vec4(0.);
    // One shared mask. Blend coverage only, never interpolated actor numbers.
    for (int y=-1;y<=1;y++) {
        for (int x=-1;x<=1;x++) {
            vec3 p=texture(actors,SCREEN_UV+vec2(float(x),float(y))/VIEWPORT_SIZE).rgb;
            if (p.b<.5 || (p.g-.5)*64.+1000.-z<.85) continue;
            int id=clamp(int(round(p.r*4.))-1,0,3);
            amount[id]+=float((2-abs(x))*(2-abs(y)))/16.;
        }
    }
    float coverage=max(max(amount.r,amount.g),max(amount.b,amount.a));
    if (coverage<.01) discard;
    bool hostile=amount.a==coverage;
    vec3 fill=hostile?warning:(amount.r==coverage?guard:(amount.g==coverage?scout:mage));
    float edge=hostile?4.*coverage*(1.-coverage):0.;
    ALBEDO=fill;
    ALPHA=clamp(coverage*(hostile?.31:.57)+edge*.67,0.,.97);
}
