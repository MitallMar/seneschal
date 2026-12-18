shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
uniform float actor;
void fragment() {
	// Linear HDR viewport. Orthographic camera orbits 1000 m from the target.
	ALBEDO=vec3(actor,(-VERTEX.z-1000.)/64.+.5,1.);
}
