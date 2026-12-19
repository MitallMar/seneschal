shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, depth_test_disabled, shadows_disabled;
uniform sampler2D occluder : hint_depth_texture, repeat_disable, filter_nearest;
uniform vec4 pigment : source_color;
uniform bool hostile;
// Enabled only next to rock, and only for figures the party already knows.
// A metre of depth tolerance excludes the figure's own pack and shield.
void fragment(){
    float z=textureLod(occluder,SCREEN_UV,0.).x;
    vec4 point=INV_PROJECTION_MATRIX*vec4(SCREEN_UV*2.-1.,z,1.);
    float gap=point.z/point.w-VERTEX.z;
    if(gap<1.09) discard;
    float rim=1.-abs(dot(NORMAL,VIEW));
    ALBEDO=pigment.rgb*(.73+.42*rim);
    ALPHA=(hostile ? (.018+.54*rim*rim*rim) : (.139+.078*rim))*smoothstep(1.09,1.61,gap);
}
