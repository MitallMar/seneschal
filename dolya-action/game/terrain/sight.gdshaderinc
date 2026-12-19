// Polar range to the first rock face. Distance is a property of the party,
// independent of camera yaw, zoom and altitude. No gameplay discovery here.
uniform sampler2D horizons : filter_linear, repeat_enable;
uniform vec2 observers[6];
uniform int eyes;
uniform vec2 center;
const vec3 shadow_ink = vec3(.0018, .0028, .0037);
float horizon_edge(float angle, float row, float d, float rim) {
    float limit = textureLod(horizons,vec2(angle,row),0.).r * 60.;
    return 1. - smoothstep(limit - .64 + rim * .15, limit + rim + .15, d);
}
float light_reach(vec2 p, float rim) {
    float exposure = 0.0;
    for (int i = 0; i < eyes; i++) {
        vec2 delta = p - observers[i];
        float d = length(delta);
        float angle = atan(delta.y,delta.x + .000001) / TAU;
        float row = (float(i)+.5)/6.;
        float edge = horizon_edge(angle,row,d,rim);
        // Soften the boundary from the lit side. Blocked areas stay dark.
        if (edge > .0) {
            float width = float(textureSize(horizons,0).x);
            float pixel = angle * width - .5;
            float base = floor(pixel);
            float phase = pixel-base;
            float edge_a = horizon_edge((base-5.5)/width,row,d,rim);
            float edge_b = horizon_edge((base+6.5)/width,row,d,rim);
            if (min(edge_a,edge_b) < .99) {
                float sum = 0.;
                for (int j = -5; j <= 6; j++) {
                    float weight = 6.-abs(float(j)-phase);
                    sum += weight*horizon_edge((base+float(j)+.5)/width,row,d,rim);
                }
                edge *= smoothstep(.44,.94,sum/36.);
            }
        }
        exposure = max(exposure, edge * (1.-smoothstep(20.,59.8,d)));
        if (exposure > .999) break;
    }
    return exposure;
}
float hash2(vec2 i){
    // Integer mixing keeps adjacent lattice samples identical at kilometre scale.
    // Floating point fract(dot(...)) amplified tiny interpolation differences.
    uvec2 key = uvec2(ivec2(i));
    uint value = key.x*1597334677u ^ key.y*3812015801u;
    value ^= value >> 16u;
    value *= 2246822519u;
    value ^= value >> 13u;
    value *= 3266489917u;
    return float(value ^ (value >> 16u)) / 4294967295.0;
}
float noise2(vec2 p){
    vec2 i=floor(p);
    vec2 t=fract(p);
    t=t*t*(3.-2.*t);
    return mix(mix(hash2(i),hash2(i+vec2(1,0)),t.x),mix(hash2(i+vec2(0,1)),hash2(i+1.),t.x),t.y);
}
