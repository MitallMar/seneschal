shader_type canvas_item;
render_mode unshaded;
uniform sampler2D terrain : filter_nearest, repeat_disable;
uniform sampler2D knots : filter_linear, repeat_disable;
uniform vec2 grid;
uniform float density;
uniform float pitch;

float tile(vec2 at) {
	return floor(texture(terrain,at/grid).r*255.0+0.5);
}
vec3 xyz(vec2 at) {
	return texture(knots,(at+0.5)/(grid+1.0)).rgb;
}
float line(float val, float w) {
	return 1.0-smoothstep(0.0,w,abs(fract(val+0.5)-0.5));
}
void fragment() {
	vec2 p = UV*grid;
	// Invert small vertex displacements to keep the edge close to the surveyed lip.
	vec3 world = xyz(p);
	vec2 q = p + (p-world.xz/pitch);
	q = q + (p-xyz(q).xz/pitch);
	float id = tile(q);
	float east = tile(q+vec2(1,0));
	float west = tile(q-vec2(1,0));
	float south = tile(q+vec2(0,1));
	float north = tile(q-vec2(0,1));
	float y = xyz(q).y;
	float bank = xyz(q-vec2(0.7,0.65)).y-xyz(q+vec2(0.7,0.65)).y;
	float small = clamp(density/3.0,0.15,1.0);
	float scale = max(0.04,1.0/density);
	float ink = sin(p.y*0.49+p.x*0.29+sin(p.y*0.18)*1.3);
	float broad = sin(p.x*.095+ink*.4+sin(p.y*.067))+sin(p.y*.078+ink*.2);
	float grain = fract(52.982*fract(dot(FRAGCOORD.xy,vec2(.06711,.005837))));
	float edge = max(max(step(0.5,abs(id-north))*step(fract(q.y),scale),
		step(0.5,abs(id-west))*step(fract(q.x),scale)),
		max(step(0.5,abs(id-south))*step(1.0-fract(q.y),scale),
		step(0.5,abs(id-east))*step(1.0-fract(q.x),scale)));
	vec3 col = vec3(.083,.136,.154) + broad*.008 + ink*.004;
	col += line(broad*2.6,.14)*.021*small;
	if(id==1.0) {
		col = mix(vec3(.21,.32,.32),vec3(.47,.49,.39),clamp(y*.085+.50,0.,1.));
		col += clamp(bank,-0.5,0.5)*.16 + broad*.008;
		col -= (1.0-step(.5,min(north,west)))*.045;
		col += .057*line(y,.08)*small;
		col = mix(col,vec3(.65,.68,.55),edge*.56*small);
	} else if(id==2.0) {
		col = vec3(.065,.31,.405)+ink*.025;
		col += line(p.y*.82+ink*.14,.12)*.090*small;
		col += edge*vec3(.06,.3,.38)*small;
	} else if(id>2.0) {
		col = vec3(.037,.045,.065)+line((p.x+p.y)*.71,.15)*.055*small;
		col += edge*vec3(.34,.21,.17)*small;
	} else {
		col += edge*.045*small;
	}
	float gridline = max(line(p.x/20.0,.045*scale),line(p.y/20.0,.045*scale));
	COLOR = vec4(col+(grain-.5)*.019+gridline*.035*small,1.0);
}
