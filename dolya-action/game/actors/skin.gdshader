shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// Vertex colours are linear. Alpha stores the material band, never opacity.
// x injury, y fall, z frenzy, w frost or entanglement
instance uniform vec4 condition = vec4(0.);
instance uniform vec2 gait = vec2(0.);
instance uniform float variant = 0.0;
varying vec3 point;
void vertex(){
    point = VERTEX;
    // The hem sweeps with the advancing leg. Model space y=0 is the hip.
    if(gait.y<-.5 && VERTEX.y>-.196) {
        VERTEX.y=-.196+.31*(VERTEX.y+.196);
        VERTEX.xz*=.95;
    }
    if(gait.y>0. && VERTEX.y<-.12){
        float factor=smoothstep(.12,.49,-VERTEX.y)*gait.y;
        VERTEX.z+=factor*(VERTEX.z*.39+.118*gait.x*clamp(VERTEX.x*9.,-1.,1.));
        VERTEX.y+=factor*.044*abs(gait.x);
    }
}
void fragment(){
    vec3 dye = COLOR.rgb;
    float m = COLOR.a;
    float grain = fract(1041.717*fract(dot(floor(point*72.0), vec3(.1031,.0813,.2581))));
    float iron = 1.-step(.05,abs(.57-m));
    float lamp = 1.-step(.3,m);
    if(variant>0. && m>.965) {
        dye = vec3(dot(dye,vec3(.22,.58,.20)))*vec3(.72,.76,.98);
    }
    dye *= 1.18+grain*.14;
    float rage=condition.z*(1.-condition.y);
    float freeze=condition.w*(1.-condition.y);
    float fallen=condition.y;
    dye=mix(dye,dye*vec3(.69,.78,.85)*.41,fallen);
    ALBEDO = dye;
    ROUGHNESS = mix(.77,.37,iron)+grain*.077;
    METALLIC = iron*.51;
    SPECULAR = .33+iron*.13;
    float rim = pow(1.-clamp(dot(NORMAL,VIEW),0.,1.),3.);
    EMISSION = dye*(lamp*3.35*(1.-fallen)+.133) + rim*vec3(.055,.067,.088)
             + vec3(.32,.058,.019)*condition.x*condition.x*(.43+.75*rim)
             + vec3(1.,.091,.011)*rage*(.073+.25*rim+.46*dye.r)
             + vec3(.105,.422,.81)*freeze*(.037+.68*rim);
}
