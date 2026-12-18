shader_type spatial;
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz;
}

float hash3(vec3 p) {
	p = fract(p * vec3(.1031,.11369,.13787));
	p += dot(p,p.yzx + 19.19);
	return fract((p.x+p.y)*p.z);
}

float stone(vec3 p) {
	vec3 i = floor(p);
	vec3 t = smoothstep(vec3(0.), vec3(1.), fract(p));
	vec3 x = vec3(1,0,0), y = x.zxy, z = x.yzx;
	return mix(mix(mix(hash3(i),hash3(i+x),t.x),mix(hash3(i+y),hash3(i+x+y),t.x),t.y),
	           mix(mix(hash3(i+z),hash3(i+x+z),t.x),mix(hash3(i+y+z),hash3(i+1.),t.x),t.y),t.z);
}

void fragment() {
	vec3 p = world;
	p.y += dot(p.xz,vec2(.21,-.105));
	float body = stone(p*.46);
	float chip = stone(p*vec3(2.,5.,2.) + body);
	float grit = stone(p*14.);
	float h = p.y + .46*body + .086*chip + .021*grit;
	float bed = stone(vec3(p.x*.5,h*8.,p.z*.5));
	float layer = h*.69;
	float line = abs(fract(layer)-mix(.2,.8,hash3(vec3(floor(layer),1.,0.))));
	float width = max(.002,fwidth(h)*.55);
	float vein = (1.-smoothstep(.006,.022+width,line))*smoothstep(.43,.71,body)
		* (.014/(.022+width));
	float split = smoothstep(.49,.545,chip)*(1.-smoothstep(.53,.59,chip));
	float up = (INV_VIEW_MATRIX * vec4(NORMAL,0.)).y;
	float wet = 1.-smoothstep(-.04,.64,world.y+.32*chip);
	vec3 color = mix(vec3(.046,.084,.129),vec3(.212,.246,.262),body);
	color += vein*vec3(.42,.359,.245);
	color *= .48 - .13*split + .36*chip + .42*bed + .27*grit;
	color *= mix(.64,1.14,smoothstep(.0,6.,world.y)) * mix(.91,1.21,smoothstep(.22,.91,up));
	ALBEDO = color * COLOR.r * mix(vec3(1.),vec3(.32,.58,.59),wet);
	// Derivative-based relief keeps the mineral scale independent of instance scale.
	vec3 dx = dFdx(VERTEX), dy = dFdy(VERTEX);
	vec3 r = cross(dy,NORMAL), s = cross(NORMAL,dx);
	float det = dot(dx,r);
	float relief = .014*bed + .004*grit - .002*split + .032*chip;
	vec3 grad = dFdx(relief)*r + dFdy(relief)*s;
	NORMAL = normalize(NORMAL - (1.-smoothstep(.025,.105,length(dx)+length(dy)))*sign(det)*grad/max(abs(det),.000001));
	ROUGHNESS = mix(.84,.34,wet);
	SPECULAR = .24;
}
