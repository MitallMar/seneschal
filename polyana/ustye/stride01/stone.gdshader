shader_type spatial;
render_mode cull_back, specular_disabled;
uniform bool sink = false;
uniform vec3 aim;
uniform vec3 center;
varying vec3 p;
void vertex(){p=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;}
void fragment(){
    vec2 d=p.xz-center.xz;
    float t=smoothstep(.62,3.95,length(d*vec2(.81,.93)));
    vec3 stone=mix(vec3(.092,.109,.114),vec3(.014,.023,.032),t);
    vec2 grid=abs(fract(p.xz*2.+.5)-.5)/max(fwidth(p.xz*2.),vec2(.001));
    float line=1.-clamp(min(grid.x,grid.y),0.,1.);
    stone*=1.+.16*line;
    stone*=1.-.56*exp(-dot(d,d)*1.57);
    if(sink){
        float r=length(p.xz-aim.xz);
        stone=mix(vec3(.057,.029,.015),stone,smoothstep(.38,.47,r));
    }
    ALBEDO=stone;
    ROUGHNESS=.91;
}
