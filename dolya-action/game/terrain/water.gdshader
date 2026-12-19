shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
#include "sight.gdshaderinc"
varying vec3 world;

void vertex(){
    world = (MODEL_MATRIX * vec4(VERTEX,1.)).xyz;
}
vec2 glints(vec2 p,float t,float angle,float haze,float eddy){
    // World anchored wave trains, selected by view. A camera turn blends
    // adjacent bands instead of rotating the lake UVs around the origin.
    vec2 k = vec2(cos(angle),sin(angle));
    vec2 uv = vec2(dot(p,k),dot(p,vec2(-k.y,k.x)));
    uv.y += (eddy-.5)*.24+sin(uv.x*2.7+uv.y*1.52-t)*.058+(haze-.6)*.14;
    float a = noise2(uv*vec2(1.4,6.6)+vec2(.19,t));
    float b = noise2(uv*vec2(3.21,17.5)+vec2(t,-2.*t));
    float wave = .32+.29*sin(uv.y*28.+6.*a+9.*haze+2.*t)
        +.23*sin(uv.y*43.+7.*b+1.6*uv.x-t)+.12*sin(uv.y*53.+eddy*15.);
    float ridge = smoothstep(.67,.87,wave);
    float facing = smoothstep(.41,.83,b);
    return vec2(ridge*facing,(ridge+.24*smoothstep(.57,.84,wave))*(.4+.6*facing));
}
void fragment(){
    vec2 p = world.xz;
    float light = light_reach(p,0.);
    float d = distance(p,center);
    float t = TIME*.21;
    float bank = UV2.x;
    float tint = UV2.y;
    float haze = noise2(p*.214+vec2(t*.4,0.));
    float eddy = noise2(p*.71+vec2(.0,t));
    vec2 ray = normalize(INV_VIEW_MATRIX[2].xz);
    vec2 side = vec2(ray.y,-ray.x);
    float axis = atan(side.y,side.x)/PI*4.;
    float low = floor(axis);
    vec2 a = glints(p,t,low*PI*.25,haze,eddy);
    vec2 b = glints(p,t,(low+1.)*PI*.25,haze,eddy);
    vec2 sparkle = mix(a,b,smoothstep(.05,.95,fract(axis)));
    vec3 lake = mix(vec3(.002,.007,.009),vec3(.008,.025,.024),haze);
    float moon = smoothstep(.4,.83,haze*.72+eddy*.28);
    lake += vec3(.141,.215,.228)*(.11+.85*moon)*sparkle.x;
    lake += bank*vec3(.004,.012,.014)*eddy;
    float across = dot(p-center,side);
    float along = dot(p-center,ray);
    float flare = exp(-abs(across+(eddy-.54)*1.5+(haze-.54)*.6)*2.7)*exp(-abs(along-3.7)*.39);
    lake += vec3(1.,.461,.12)*flare*(.022+1.12*sparkle.y);
    vec3 mist = mix(vec3(.0018,.004,.006),vec3(.009,.006,.007),tint);
    vec3 abyss = mist * (.27+.82*haze+.27*eddy);
    ALBEDO = mix(shadow_ink,tint < .01 ? lake : abyss,light * (1.-smoothstep(8.,41.,d)*.8));
}
