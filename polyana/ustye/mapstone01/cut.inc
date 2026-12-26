uniform vec3 lead;
uniform vec3 mage_pos;
uniform vec3 tail;
uniform bool reveal = true;

float cover(vec3 p,vec3 target,vec3 eye){
    vec3 span=target-p;
    vec3 across=span-eye*dot(span,eye);
    float t=clamp(dot(w-p,across)/max(.0001,dot(across,across)),0.,1.);
    vec3 rel=w-mix(p,target,t);
    float near=dot(rel,eye);
    return smoothstep(.33,.86,near)*(1.-smoothstep(1.02,1.64,length(rel-eye*near)));
}
void fragment(){
    vec3 eye=INV_VIEW_MATRIX[2].xyz;
    if(reveal){
        float cut=max(cover(lead,mage_pos,eye),cover(mage_pos,tail,eye));
        float dither=fract(52.982*fract(dot(floor(FRAGCOORD.xy),vec2(.06711056,.00583715))));
        if(cut>dither)discard;
    }
    float brow=smoothstep(2.4,7.8,w.y);
    float warmth=noise(w.xz*.08+vec2(.04,-.15)*w.y);
    vec3 stone_bias=mix(vec3(.81,.98,1.09),vec3(1.18,1.02,.86),smoothstep(.18,.83,warmth));
    stone_bias*=mix(1.14,.18,brow);
