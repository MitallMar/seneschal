// The lookup encodes positions in the F6 rest shape, in two cropped UV islands.
float side = step(.5, UV.x);
// UE uses the top edge of the source image for V=0. The cropped rows start at 640/2048.
float2 atlas = UV * 4 - float2(.25 + side * 2.5, 1.25);
float2 window = float2(atlas.x * 2 - side, atlas.y);
float2 fade = smoothstep(0.01, 0.06, min(window, 1-window));
float3 P = Texture2DSampleLevel(Coords, CoordsSampler, saturate(atlas), 0).rgb / .006 + float3(60,-40,150);
float mask = fade.x * fade.y * smoothstep(79,106,P.x) * smoothstep(4,26,P.y) * smoothstep(186,221,P.z) * (1-smoothstep(289,306,P.z));
float3 dx = ddx(P), dy = ddy(P);
float footprint = max(length(dx),length(dy));
float level = clamp(log2(max(.01,footprint * 10.5)),0,6);
float3 w = abs(cross(dx,dy));
w = w * w + .000001;
w = w / (w.x + w.y + w.z);
float3 r = (P + float3(7,19,3) * side) / 49;
float3 q = abs(frac(r * .5)*2-1);
float3 detail = 0;
[branch] if(mask > .0001 && Strength > .0001) {
    // Mirrored coordinates keep the pore field continuous at the borders of the sample.
    float2 a=q.zy, b=q.xz, c=q.yx;
    float3 fine = w.x * Texture2DSampleLevel(Pores,PoresSampler,a,level).rgb
                + w.y * Texture2DSampleLevel(Pores,PoresSampler,b,level).rgb
                + w.z * Texture2DSampleLevel(Pores,PoresSampler,c,level).rgb;
    float coarse = max(4.5,level);
    float3 avg = w.x * Texture2DSampleLevel(Pores,PoresSampler,a,coarse).rgb
               + w.y * Texture2DSampleLevel(Pores,PoresSampler,b,coarse).rgb
               + w.z * Texture2DSampleLevel(Pores,PoresSampler,c,coarse).rgb;
    detail = clamp((fine-avg) / max(avg,.12),-.42,.42);
}
float3 skin = float3(.624,.272,.174);
float3 base = lerp(Col,skin,.68);
float3 refreshed = base * (1 + 1.13 * detail);
return lerp(Col,refreshed,saturate(mask * Strength));
