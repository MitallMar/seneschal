shader_type spatial;
uniform sampler2D earth: source_color, repeat_enable,filter_linear_mipmap;
varying vec3 w;
void vertex(){w=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;}
void fragment(){
    vec2 p=w.xz;
    float t=.7+.59*texture(earth,p*.129).g;
    float valley=1.-smoothstep(.75,3.8,abs(p.y+.32));
    float grey=1.-smoothstep(.4,3.5,abs(p.x));
    float near=1.;
    for(int i=-1;i<2;++i){
        float d=distance(vec2(float(i)*1.57,0.),p);
        near*=.32+.68*smoothstep(.03,.56,d);
    }
    vec3 surface=mix(vec3(.015,.016,.018),vec3(.113,.094,.069),valley*(.54+.46*grey));
    ALBEDO=t*near*surface;
    ROUGHNESS=.96;
    SPECULAR=.08;
}
