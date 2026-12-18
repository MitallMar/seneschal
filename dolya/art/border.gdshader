shader_type canvas_item;
render_mode unshaded;
uniform bool planning = false;
void fragment() {
	vec2 p=UV*2.-1.;
	float v=pow(clamp(dot(p,p)*.52,.0,1.),2.07);
	float bottom=smoothstep(.804,1.,UV.y);
	float top=1.-smoothstep(.0,.158,UV.y);
	float alpha=clamp(.39*v+.54*bottom+.38*top,.0,.87);
	if (planning) alpha+=.136;
	COLOR=vec4(.014,.046,.09,alpha);
}
