// Forward pass for the four-layer quantized network in these materials.
// Weights are signed bytes expanded to FP32 coefficients. Accumulations stay in the exact integer range.
uniform sampler2DArray codes : filter_linear_mipmap,repeat_disable;
uniform vec4 net_w[2048];
uniform vec4 net_b[40];
uniform vec4 net_s[40];
uniform vec4 lod_info[12];
uniform int last_level;
vec4 features(vec2 p,float m,float layer) {
    vec4 raw=textureLod(codes,vec3(p,layer),m);
    return floor(raw.abgr*255.0-128.0);
}
vec4 quantize_nt(vec4 x) {
    vec4 f=min(x,vec4(3.0))*clamp(0.5+x*(1.0/3.0),vec4(0.0),vec4(1.0));
    return roundEven(80.0*f)-113.0;
}
vec4 pos_nt(vec2 p){
    return trunc(255.0*fract(p.xyxy+vec4(0.,0.,.25,.25))-127.5);
}
void infer_nt(vec2 pixel,vec4 level,out vec3 al,out vec3 no,out vec3 orm) {
    vec2 sample_uv=(pixel+.5)/level.x;
    vec4 v0[12];
    vec4 v1[16];
    vec4 v2[12];
    vec4 v3[8];
    vec4 v4[3];
    v0[0]=features(sample_uv,level.y,0.);
    v0[1]=features(sample_uv,level.y,1.);
    v0[2]=features(sample_uv,level.y,2.);
    v0[3]=vec4(0.);
    v0[4]=features(sample_uv,level.y+1.,0.);
    v0[5]=features(sample_uv,level.y+1.,1.);
    v0[6]=features(sample_uv,level.y+1.,2.);
    v0[7]=vec4(0.);
    vec2 phase=pixel*level.z;
    v0[8]=pos_nt(phase);
    v0[9]=pos_nt(phase*2.);
    v0[10]=pos_nt(phase*4.);
    v0[11]=vec4(vec2(trunc(level.w*127.5)),0.,0.);
    // LAYERS
    al=clamp(v4[0].xyz,vec3(0.),vec3(1.));
    no=clamp(vec3(v4[0].w,v4[1].xy),vec3(0.),vec3(1.));
    orm=clamp(vec3(v4[1].zw,v4[2].x),vec3(0.),vec3(1.));
}
