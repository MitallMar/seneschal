shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
instance uniform vec4 dye : source_color = vec4(1.,.89,.7,1.);
instance uniform float progress = 0.;
instance uniform float shape = 0.;
void fragment() {
    vec2 p = (UV-.5)*2.;
    float t = progress;
    float r = length(p);
    float a = 0.;
    if (shape<.5) {
        // A sword's sweep crosses the front of the attacker in the local -Z direction.
        float f = atan(p.x,-p.y+.0001)/2.75+.5;
        float falloff=smoothstep(t-.71,t-.09,f)*(1.-smoothstep(t+.29,t+.46,f));
        float w=abs(r-(.79-.055*f)-.13*t);
        a=falloff*(1.-smoothstep(.0,.022+.011*falloff,w)+.24*(1.-smoothstep(.013,.113,w)))*smoothstep(.0,.13,f)*(1.-smoothstep(.85,1.,f));
        a*=(1.-t*t)*.72;
        a+=.093*falloff*(1.-smoothstep(.0,.02,abs(r-.694-.07*t)))*(1.-t);
    } else if(shape<1.5) {
        // Expanding crest, used for a shield or a landing spell.
        float spread=.19+.763*t;
        float delta=abs(r-spread);
        float width=clamp(fwidth(r),.014,.055);
        a=(.63*(1.-smoothstep(.004,width+.008,delta))+
            .12*(1.-smoothstep(.002,width*2.7,delta)))*(1.-t*.87);
        a+=.093*(1.-smoothstep(.0,.41,r))*(1.-t);
    } else if (shape<2.5) {
        // Small radial impact splinters.
        float angle = atan(p.y,p.x+.0001);
        float rays = pow(abs(sin(angle*5.+sin(angle*7.))),13.);
        a=(rays*smoothstep(.02,.23,r)*(1.-smoothstep(.26,.86,r))
            + 1.-smoothstep(.0,.33,r))*(1.-t);
    } else {
        a = (1.-smoothstep(.0,1.,r))*(1.-t);
        a*=a;
    }
    ALBEDO=dye.rgb*1.37;
    ALPHA=clamp(a,0.,1.)*dye.a;
}
