shader_type spatial;
varying vec3 p;
void vertex(){p=VERTEX;}
void fragment(){
    vec2 a=p.xz*1000.;
    float d=abs(a.x);
    float seam=(1.-smoothstep(.42,.88,abs(d-13.)))*(1.-smoothstep(.48,.62,abs(fract(a.y/7.)-.5)*1.57));
    float thread=dot(sin(a.xy*vec2(4.,2.)),vec2(.06,.03))+.08*sin(.45*a.y+sin(.7*a.x));
    vec3 base=mix(vec3(.24,.044,.014),vec3(.44,.114,.036),smoothstep(8.,18.,d));
    base=mix(base,vec3(.08,.02,.012),smoothstep(16.7,17.4,d));
    ALBEDO=mix(base*(1.+thread),vec3(.85,.51,.22),seam);
    ROUGHNESS=.71;
}
