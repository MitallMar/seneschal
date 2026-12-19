shader_type spatial;
render_mode cull_disabled;

uniform sampler2D grain : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grit : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 party[6];
uniform int people;
instance uniform float role = 0.;
varying vec3 world;
varying vec3 local;

void vertex(){
    world = (MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
    local = VERTEX;
}
float mottling(vec2 p){
    vec2 k = floor(p);
    vec2 u = smoothstep(vec2(0.),vec2(1.),fract(p));
    vec4 x = vec4(k.x,k.x+1.,k.x,k.x+1.);
    vec4 y = vec4(k.y,k.y,k.y+1.,k.y+1.);
    vec4 v = fract(sin(x*13.172+y*73.42)*9172.);
    return mix(mix(v.x,v.y,u.x),mix(v.z,v.w,u.x),u.y);
}
void fragment(){
    // Clear just the part of a prop that is actually in front of a party
    // member. Rings and boots remain legible on either side of the platform.
    float cover = 0.;
    vec3 up = VIEW_MATRIX[1].xyz;
    for(int i = 0; i < people; i++){
        vec3 delta = world-party[i];
        if(delta.y < .062 || dot(delta,delta) > 79.) continue;
        vec3 test = (VIEW_MATRIX*vec4(delta,0.)).xyz;
        float height = clamp(test.y/max(.001,up.y),0.,1.8);
        float forward = test.z-up.z*height;
        if(forward < -.08) continue;
        float dst = length(test.xy-up.xy*height);
        cover = max(cover,1.-smoothstep(.42,.89,dst));
    }
    float grain_mask = fract(52.982*.999*fract(dot(floor(FRAGCOORD.xy),vec2(.06711,.005837))));
    if(cover*.93 > grain_mask) discard;
    vec2 p = UV;
    float surface = floor(COLOR.a*10.+.5);
    float scar = texture(grit, p * vec2(.45,1.33)).r;
    float dust = texture(grain, p*.39).r;
    float tone = texture(grit, world.xz*.19 + vec2(world.y*.07)).r;
    vec3 base = COLOR.rgb;
    float metal = 0.;
    float rough = .77;
    float sheen = .25;
    if (surface < .5){
        // Tangential grain, long splits and growth rings. The grain follows
        // each timber independently, including braces at arbitrary angles.
        float wrinkle = mottling(p*vec2(1.7,4.2));
        float run = p.y + sin(p.x*2.7+p.y*.92)*.012 + (scar-.66)*.031 + wrinkle*.024;
        vec2 uv = vec2(p.x*.26,run*2.26);
        vec3 streak = texture(grain,uv).rgb;
        float fiber = texture(grit,uv*.47).r;
        float ring = .5+.5*sin(run*96.+1.2*sin(run*23.)+fiber*6.);
        float chip = smoothstep(.72,.93,ring)*smoothstep(.36,.86,fiber);
        float splits = smoothstep(.59,.79,texture(grain,vec2(p.x*.34,run*4.4)).r);
        float aged = mix(.77,1.27,clamp(fiber+streak.r-.39,0.,1.));
        float wear = mottling(world.xz*1.6+vec2(world.y*1.37,world.y*.28));
        float soot = mottling(world.xz*4.6+vec2(world.y*4.37,world.y*.39));
        float grime = smoothstep(.16,.76,.44*wear+.31*soot+.25*scar);
        base *= aged * (.49+streak*.94+.36*dust) * (1.-.29*chip) * (1.-splits*.39);
        base *= (.43+.67*grime) * (.71+.43*wrinkle);
        base = mix(base,vec3(dot(base,vec3(.3,.6,.1))),.13+.22*grime);
        base = mix(base,vec3(dot(base,vec3(.3,.6,.1))),.34*smoothstep(.57,.84,scar));
        rough = .48+.37*grime;
        sheen = .13+.17*wear;
    } else if(surface < 1.5){
        // Forged iron or brass. Preserve a little oak dust in the recesses.
        float oxide = smoothstep(.57,.88,scar) * smoothstep(.34,.81,tone);
        base *= (.65+dust+.42*scar) * mix(vec3(1.),vec3(.85,.58,.41),oxide);
        rough = mix(.34,.66,oxide);
        metal = .56;
        sheen = .47;
    } else if(surface < 2.5){
        float lay = .77+.23*sin(p.x*90.-p.y*38.);
        base *= lay*(.86+.44*dust);
        rough = .84;
    } else if(surface < 3.5){
        base *= .58+.79*dust+.12*scar;
        rough = .91;
    } else if(surface < 4.5){
        EMISSION = base*(2.85+.22*sin(TIME*9.+world.x));
    } else {
        base *= .78+.48*dust;
        EMISSION = base*.17;
    }
    if(surface < 3.5) {
        float contact = 1.;
        if(role == 1.) {
            vec2 closest = vec2(abs(local.x)-2.7,abs(local.z-4.525)-2.125);
            float pin = .35+.65*smoothstep(.03,1.,length(closest));
            float axle = .52+.48*smoothstep(.19,1.52,abs(local.z-6.22));
            contact = mix(pin*axle,1.,smoothstep(.08,1.53,local.y));
        } else if(role == 2.) {
            float rail = smoothstep(.07,.88,abs(abs(local.x)-2.37));
            float mud = mottling(local.xz*1.38);
            contact = mix(.45+.34*rail+.23*mud,1.,smoothstep(.12,.77,local.y));
            contact *= 1.-.34*smoothstep(1.54,2.77,abs(local.z))*(.5+.5*scar);
        }
        base *= contact;
    }
    ALBEDO = base;
    ROUGHNESS = rough;
    METALLIC = metal;
    SPECULAR = sheen;
}
