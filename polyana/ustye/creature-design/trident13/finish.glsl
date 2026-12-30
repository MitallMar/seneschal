if(styleID>3.5){
 float strong=step(4.5,styleID);
 vec3 stone=vCoords+vec3(29.,98.,-94.);
 float mass=detail(stone*.013);
 float warp=detail(stone*.043+1.6);
 float grit=detail(stone*.21);
 vec3 field=stone+vec3(warp,mass,grit)*vec3(28.,24.,6.);
 vec2 chip=fragments(field*vec3(.039,.032,.024));
 vec2 bits=fragments(field*.102);
 float clump=detail(field*vec3(.021,.026,.014));
 float ridgelet=smoothstep(.04,.23,chip.x);
 float plate=mix(.38,chip.y,ridgelet);
 float shale=.50*mass+.25*clump+.14*warp+.11*grit+(plate-.45)*(.10+.11*strong);
 float maskStone=smoothstep(.33,.63,shale);
 vec3 base=mix(vec3(.009,.015,.017),vec3(.103,.109,.098),maskStone);
 float ochre=smoothstep(.47,.67,clump*.45+warp*.18+grit*.17+plate*.20);
 base=mix(base,vec3(.192,.111,.040),ochre*.77);
 float chalk=smoothstep(.59,.71,grit*.36+mass*.19+bits.y*.21+plate*.24);
 base=mix(base,vec3(.36,.306,.214),chalk*(.46+.33*strong));
 float split=(1.-smoothstep(.007,.088,chip.x))*smoothstep(.38,.62,warp);
 float pits=smoothstep(.65,.78,grit*.53+fine*.47);
 if(strong>.5){
   float band=detail(field*vec3(.022,.032,.011)+vec3(19.,5.,32.));
   float vein=smoothstep(.525,.608,band+.15*(grit-.5)+.12*(plate-.5));
   float copper=smoothstep(.566,.64,warp*.44+grit*.17+band*.26+bits.y*.13);
   base=mix(base,vec3(.006,.011,.014),.61*(1.-vein)*smoothstep(.42,.66,1.-clump));
   base=mix(base,vec3(.217,.171,.101),vein*(.27+.54*plate));
   base=mix(base,vec3(.30,.13,.033),.84*copper);
 }
 base*=shade*(1.-(.17+.37*strong)*split-.52*pits)*mix(1.,relief,.62);
 base=mix(base,vec3(.048,.026,.014),invertSide*.67);
 float amberMask=smoothstep(.24,.69,warp+.24*(bits.y-.5)+.19*(mass-.5));
 float ragged=1.-smoothstep(.15,3.3+8.*amberMask,edgeDist+(grit-.5)*8.+split);
 ragged*=.19+.78*amberMask;
 ragged*=mix(1.,smoothstep(.23,.67,clump+.23*warp),strong);
 vec3 sap=mix(vec3(.215,.054,.006),vec3(.64,.214,.026),borderBand);
 ink=mix(base,sap*(.44+.68*warp),ragged);
 glow=vec3(.29,.089,.009)*ragged*(.21+.75*sidelight);
 diffuseColor.a=(1.-.33*ragged*(1.-hood));
 rough=mix(.43+.12*warp+.07*strong-.095*plate,.31,ragged);
 metal=.075;coat=.14+.15*ragged;detailWeight=.37;
 float topography=(plate-.45)*.38+grit*.57+.60*warp-.23*split-.13*pits;
 normal=flaked(normal,topography*(.00085+.00142*strong)*shellMix,-vViewPosition);
}
