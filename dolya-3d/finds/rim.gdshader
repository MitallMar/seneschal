shader_type spatial;
render_mode unshaded, cull_front;
void vertex() {
	VERTEX.xz *= 1.10;
	VERTEX.y = VERTEX.y * 1.06 + 0.035;
}
void fragment() {
	ALBEDO = vec3(1.,.69,.19);
}
