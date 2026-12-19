shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
instance uniform vec4 dye : source_color = vec4(1.,.75,.4,1.);
// 0 traveller, 1 highlighted, 2 controlled, 3 hostile, 4 pending impact.
instance uniform float state = 0.;
instance uniform float progress = 0.;
float band(float x, float center, float width, float feather){
    return 1.-smoothstep(width,width+feather,abs(x-center));
}
void fragment(){
    vec2 p = (UV-.5)*2.;
    float r = length(p);
    float aa = max(.001, fwidth(r)*.74);
    float shadow = (1.-smoothstep(.063,.76,length(p*vec2(1.11,.87))))*.92;
    float ink = 0.;
    vec3 col = dye.rgb;
    if (state>3.5) {
        shadow=0.;
        // Outer edge = actual blast radius. Advancing ring meets it on impact.
        ink = (1.-smoothstep(1.-aa,1.+aa,r))*(.13+.14*progress)
            + band(r,.976,.011,aa)*.73
            + band(r,progress*.967,.012,aa)*.64;
        col = mix(vec3(1.,.059,.024),vec3(1.,.24,.043),progress);
    } else if (state>2.5) {
        shadow = (1.-smoothstep(.046,.95,length(p*vec2(1.3,.91))))*.94;
    } else if (state>.5) {
        // Ring, two ferrules on each side and a brass heading diamond.
        float badge = (1.-smoothstep(.091,.091+aa,abs(p.x)*1.21+abs(p.y+.83)));
        float bars = band(abs(p.x),.655,.067,aa)*band(abs(p.y),.071,.011,aa);
        ink=band(r,.639,.013,aa)*.78 + bars*.79;
        if (state>1.5) {
            ink+=band(r,.548,.006,aa)*.394+.89*badge;
            ink+=(1.-smoothstep(.05,.62,r))*.062;
            col=mix(col,vec3(1.,.89,.68),.139)*1.187;
        }
    } else if (dye.a>.5){
        ink=band(r,.51,.012,aa)*.55*smoothstep(.03,.25,p.y);
    }
    ALBEDO=mix(vec3(.008,.012,.017),col,clamp(ink*1.6,0.,1.));
    ALPHA=clamp(shadow+ink,0.,.97);
}
