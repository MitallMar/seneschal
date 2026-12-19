shader_type canvas_item;
render_mode unshaded;
uniform sampler2D rock : source_color,filter_linear_mipmap,repeat_enable;
uniform vec3 swatches[4] : source_color;
void fragment(){
    vec2 p=UV;
    bool upper=p.y<.532;
    int column=clamp(int(p.x*4.),0,3);
    vec2 q=vec2(p.x,p.y+(upper?.201:-.271));
    vec4 figure=texture(TEXTURE,q);
    vec2 scale=vec2(1920.,1080.);
    vec2 local=vec2(fract(4.*p.x)-.5,q.y-.5);
    float h=texture(rock,p*vec2(1.64,.925)).g;
    float halo=exp(-dot(local,local*vec2(8.,31.)));
    vec3 bg=vec3(.048,.062,.066)+vec3(.020,.022,.021)*(2.*h-.32)+vec3(.105,.092,.081)*halo;
    if (upper){
        COLOR=vec4(mix(bg,figure.rgb,figure.a),1.);
    }else{
        float f=0.;
        for(int i=-3;i<=3;i++){
            for(int j=-3;j<=3;j++){
                f+=float((4-abs(i))*(4-abs(j)))*texture(TEXTURE,q+vec2(float(i),float(j))*2.4/scale).a;
            }
        }
        f/=256.;
        float rim=4.*f*(1.-f);
        vec3 pigment=swatches[column];
        vec3 fill=column==3?mix(pigment*.48,pigment,rim):pigment;
        float a=column==3?min(1.,.74*f+.81*rim):f*.85;
        COLOR=vec4(mix(bg,fill,a),1.);
    }
}
