shader_type spatial;
varying vec3 p;
uniform float style=0.;
void vertex(){p=VERTEX;}
void fragment(){
    vec3 a=vec3(.033,.13,.16);
    vec3 b=vec3(.28,.92,.79);
    if(style==1.){a=vec3(.16,.064,.02);b=vec3(1.,.55,.14);}
    if(style==2.){a=vec3(.068,.063,.17);b=vec3(.59,.53,.98);}
    float z=clamp((p.y-.39)*.9,0.,1.);
    float growth=pow(abs(sin(p.y*44.+p.x*5.)),21.)*.075;
    float shard=dot(NORMAL,normalize(vec3(-.25,.78,.42)))*.5+.5;
    float edge=pow(1.-abs(dot(VIEW,NORMAL)),4.);
    vec3 quartz=mix(a,b,z*.85+shard*.21+growth);
    quartz=mix(quartz,vec3(.90,.99,.96),.54*pow(shard,6.)+edge*.35);
    quartz*=.34+.44*shard+.11*edge;
    ALBEDO=quartz; EMISSION=quartz*(.058+z*.14+shard*.038);
    ROUGHNESS=.23; SPECULAR=.55; METALLIC=.09;
}
