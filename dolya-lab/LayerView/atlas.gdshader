shader_type canvas_item;
render_mode unshaded;
uniform sampler2D terrain : filter_nearest, repeat_disable;
uniform sampler2D original : filter_nearest, repeat_disable;
uniform sampler2D zones : filter_nearest, repeat_disable;
uniform sampler2D relief : filter_linear, repeat_disable;
uniform vec2 grid;
uniform bool show_change;
uniform bool show_fixed;
uniform float density;

float tile(vec2 at) {
	return floor(texture(terrain,at/grid).r*255.0+0.5);
}
float elevation(vec2 at) {
	return texture(relief,at/grid).r*25.5-9.6;
}
float line(float val,float width) {
	return 1.0-smoothstep(0.0,width,abs(fract(val+.5)-.5));
}

void fragment() {
	vec2 p = UV*grid;
	vec2 q = floor(p)+.5;
	vec2 side = vec2(1.,0.);
	float id = tile(q);
	float east = tile(q+side);
	float west = tile(q-side);
	float south = tile(q+side.yx);
	float north = tile(q-side.yx);
	float scale = max(.035,1./density);
	float fine = smoothstep(.7,3.8,density);
	float y = elevation(p);
	float bank = clamp(elevation(p-.7)-elevation(p+.7),-.4,.4);
	float ink = sin(p.y*.49+p.x*.29+sin(p.y*.18)*1.3);
	float broad = sin(p.x*.095+ink*.4+sin(p.y*.067))+sin(p.y*.078+ink*.2);
	float grain = fract(52.982*fract(dot(FRAGCOORD.xy,vec2(.06711,.005837))));
	float edge = max(max(step(.5,abs(id-north))*step(fract(p.y),scale),
		step(.5,abs(id-west))*step(fract(p.x),scale)),
		max(step(.5,abs(id-south))*step(1.-fract(p.y),scale),
		step(.5,abs(id-east))*step(1.-fract(p.x),scale)));
	vec3 col = vec3(.083,.136,.154) + broad*.008 + ink*.004;
	col += line(broad*2.6,.14)*.021*fine;
	if(id==1.) {
		col = mix(vec3(.24,.36,.36),vec3(.58,.55,.42),clamp(y*.085+.50,0.,1.));
		col += bank*.16 + broad*.008;
		col -= (1.-step(.5,min(north,west)))*.082;
		col += .066*line(y,.08)*fine;
		col = mix(col,vec3(.74,.74,.57),edge*(.14+.53*fine));
	} else if(id==2.) {
		col = vec3(.05,.37,.49)+ink*.025;
		col += line(p.y*.82+ink*.14,.12)*.090*fine;
		col += edge*vec3(.06,.3,.38)*(.35+fine*.65);
	} else if(id==5.) {
		col = vec3(.86,.61,.32) - .18*line(p.y*4.,.15)*fine;
	} else if(id>2.) {
		col = vec3(.034,.04,.055)+line((p.x+p.y)*.71,.15)*.055*fine;
		col += edge*vec3(.38,.23,.17)*(.38+fine*.62);
	} else {
		col += edge*.045*fine;
	}
	if(show_change) {
		float was = floor(texture(original,UV).r*255.+.5);
		if(was!=id) {
			vec3 tint = id==1.?vec3(.13,.92,.79):(was==1.?vec3(.92,.33,.23):vec3(.73,.55,.9));
			col = mix(col,tint,.67+line((p.x-p.y)*.7,.15)*.14*fine);
		}
	}
	if(show_fixed && texture(zones,UV).r>.001) {
		col = mix(col,vec3(.45,.82,1.),.43);
		col += line((p.x+p.y)*.35,.17)*.09;
	}
	float gridline = max(line(p.x/20.,.045*scale),line(p.y/20.,.045*scale));
	COLOR = vec4(col+(grain-.5)*.021+gridline*.04*fine,1.);
}
