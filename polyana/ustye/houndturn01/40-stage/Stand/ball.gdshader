shader_type spatial;
uniform float hit=0.;
varying vec3 local;
void vertex(){local=normalize(VERTEX);}
void fragment(){
    vec3 n=normalize(local);
    float seam=min(abs(n.y),abs(n.x));
    float brass=1.-smoothstep(.056,.067,seam);
    float thread=1.-smoothstep(.009,.014,abs(seam-.042));
    float edge=1.-smoothstep(.010,.015,abs(seam-.079));
    float grain=sin(n.z*159.)*sin(n.y*183.+n.x*17.);
    vec3 leather=mix(vec3(.022,.24,.205),vec3(.048,.45,.36),smoothstep(-.05,.05,n.z*n.x*n.y));
    ALBEDO=mix(leather,vec3(.91,.49,.136),brass)*(.98+grain*.055)*(1.-.4*edge)+thread*.13;
    ROUGHNESS=.53+.05*grain;
    METALLIC=.09;
    EMISSION=vec3(.88,.52,.11)*hit*.64;
}
