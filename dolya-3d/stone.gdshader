shader_type spatial;
render_mode cull_disabled;
varying vec3 world;
uniform bool geology=false;
uniform bool bank=false;
uniform bool chambers=false;
uniform bool show_zones=false;
uniform sampler2D districts : filter_linear, repeat_disable;
uniform sampler2D contact : hint_default_black, filter_linear_mipmap, repeat_disable;
uniform float rise=0.;
uniform bool cutaway=false;

void vertex() {
	if (bank && UV.y>.5) {
		float h=max(0.,VERTEX.y-.85);
		VERTEX.y+=cutaway?-.6*h:rise*smoothstep(0.,10.,h);
	} else if (cutaway && COLOR.a<.999) VERTEX.y=.55+(VERTEX.y-.55)*.40;
	else VERTEX.y+=rise*(1.-COLOR.a);
	world = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz;
}

float hash(vec2 p) {
	vec3 v = fract(p.xyx * vec3(.1031,.11369,.13787));
	v += dot(v,v.yzx + 19.19);
	return fract((v.x+v.y)*v.z);
}

float grain(vec2 p) {
	vec2 f=fract(p);
	f=f*f*(3.-2.*f);
	vec2 i=floor(p);
	return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),
	           mix(hash(i+vec2(0.,1.)),hash(i+1.),f.x),f.y);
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
	vec2 p=world.xz+world.y*vec2(.16,.29);
	float a=grain(p*.115);
	float b=grain(p*.53 + a);
	float c=grain(p*2.7 + b);
	float grit=grain(p*12.);
	float detail=.58+.34*a+.26*b+.16*c+.10*grit;
	float height=world.y*.82+dot(world.xz,vec2(.052,.031))+a*.93+.17*b;
	float seam=smoothstep(.72,.93,fract(height));
	float slope=1.-abs((INV_VIEW_MATRIX*vec4(NORMAL,0.)).y);
	float band=mix(1.,.84+.18*grain(vec2(floor(height),a))-.21*seam,slope);
	vec3 base=pow(COLOR.rgb,vec3(2.2));
	ALBEDO=base*detail*band*mix(vec3(.84,.91,1.),vec3(1.05,1.,.92),a);
	if (bank && UV.y>.5) {
		vec3 n=normalize(cross(dFdx(VERTEX),dFdy(VERTEX)));
		NORMAL=normalize(mix(NORMAL,n*sign(dot(n,NORMAL)),mix(.25,.56,UV.x)));
		vec3 q=world*vec3(.69,1.3,.69);
		float cloud=stone(q*.38);
		float chip=stone(q*1.6+cloud);
		float dust=stone(q*8.+chip*.23);
		float depth=smoothstep(.15,12.,-world.y);
		float up=(INV_VIEW_MATRIX*vec4(NORMAL,0.)).y;
		float flake=stone(q*vec3(3.,7.,3.)+chip*.86);
		vec3 tint=base*(.49+.42*cloud+.31*chip+.17*dust+.15*flake);
		tint*=mix(vec3(.83,.9,1.04),vec3(1.11,1.01,.92),smoothstep(.15,.83,cloud));
		float relief=.036*chip+.006*dust+.014*flake;
		vec3 dx=dFdx(VERTEX),dy=dFdy(VERTEX);
		vec3 rx=cross(dy,NORMAL),ry=cross(NORMAL,dx);
		float det=dot(dx,rx);
		vec3 grad=dFdx(relief)*rx+dFdy(relief)*ry;
		NORMAL=normalize(NORMAL-(1.-smoothstep(.045,.19,length(dx)+length(dy)))*sign(det)*grad/max(abs(det),.000001));
		if (UV.x<.5) tint*=1.-.78*texture(contact,world.xz/500.).r;
		float band_h=q.y+.36*q.x+.22*q.z+.71*cloud+.13*chip;
		float grain_bed=stone(vec3(q.x*.68,band_h*4.,q.z*.68));
		tint*=.875+.25*grain_bed;
		tint*=mix(vec3(.74,.78,.85),vec3(1.09,1.06,1.),smoothstep(-.4,.85,up));
		ALBEDO=tint*mix(vec3(1.),vec3(.22,.23,.3),depth);
	} else if (geology && (UV.y>.5 || COLOR.a<.001)) {
		vec3 n=normalize((INV_VIEW_MATRIX*vec4(NORMAL,0.)).xyz);
		vec3 q=world;
		q.y+=dot(world.xz,vec2(.21,-.105));
		float body=stone(q*.46);
		float chip=stone(q*vec3(2.,5.,2.)+body);
		float grit3=stone(q*14.);
		float h=q.y+.46*body+.086*chip+.021*grit3;
		float bed=stone(vec3(q.x*.5,h*8.,q.z*.5));
		float crack=stone(q*vec3(.92,.17,.85)+chip*.13);
		float split=1.-smoothstep(.006,.055,abs(crack-.50));
		float wet=(1.-smoothstep(-.04,.64,world.y+.32*chip))*smoothstep(-2.,-.3,world.y);
		float down=smoothstep(.0,13.,-world.y);
		float mixrock=UV.y>.5?UV.x:.36;
		float layer=h*.69;
		float line=abs(fract(layer)-mix(.2,.8,hash3(vec3(floor(layer),1.,0.))));
		float width=max(.002,fwidth(h)*.55);
		float vein=(1.-smoothstep(.006,.022+width,line))*smoothstep(.46,.78,body)*(.014/(.022+width));
		vec3 albedo=base*(.24+.52*body+.32*chip+.32*bed+.23*grit3);
		albedo*=1.-split*(.09+.37*mixrock);
		albedo+=vec3(.32,.259,.175)*vein*(1.-mixrock*.75);
		albedo*=mix(.68,1.05,smoothstep(-.18,.88,n.y));
		ALBEDO=albedo*mix(vec3(1.),vec3(.34,.52,.56),wet)*mix(vec3(1.),vec3(.23,.23,.33),down);
		vec3 dx=dFdx(VERTEX),dy=dFdy(VERTEX);
		vec3 r=cross(dy,NORMAL),s=cross(NORMAL,dx);
		float det=dot(dx,r);
		float relief=.017*bed+.006*grit3-.011*split+.057*chip;
		vec3 grad=dFdx(relief)*r+dFdy(relief)*s;
		NORMAL=normalize(NORMAL-(1.-smoothstep(.025,.16,length(dx)+length(dy)))*sign(det)*grad/max(abs(det),.000001));
	}
	if (rise>0.) ALBEDO=mix(ALBEDO,vec3(.006,.011,.021),smoothstep(3.,rise*.95,world.y));
	if (chambers && world.y < .45 && UV.y < .5 && slope > .91) {
		// Exposed cuts follow a broken bedding plane, fading into the pit.
		vec3 rock=world*vec3(.39,.66,.39);
		float faults=stone(rock);
		float bed=stone(rock*vec3(1.,3.,1.)+faults*.65);
		float fleck=stone(rock*5.+bed);
		float face=.36+.55*faults+.52*bed+.41*fleck;
		ALBEDO=base*face*(1.-.67*smoothstep(.35,11.,-world.y));
	}
	if (show_zones) {
		float region=texture(districts,(world.xz/2.5+.5)/201.).r;
		vec3 hue=mix(vec3(.09,.76,.68),vec3(1.,.43,.055),smoothstep(.18,.8,-region));
		hue=mix(hue,vec3(.54,.28,1.),smoothstep(.18,.8,region));
		ALBEDO=hue*(.14+dot(ALBEDO,vec3(.3,.55,.15)));
	}
	ROUGHNESS=.93;
	SPECULAR=.18;
}
