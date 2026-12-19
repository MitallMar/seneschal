// Original cut-paper illustration for the logbook. No external image files.
export function cave(scene="fork"){
  const camp=scene==="home", danger=scene==="rescue";
  const amber=danger?"#ff9859":"#f2c774", deep="#082829";
  const rock=(d,fill)=>'<path d="'+d+'" fill="'+fill+'"/>';
  const stroke=(d,color,width=1)=>'<path d="'+d+'" stroke="'+color+'" stroke-width="'+width+'" fill="none"/>';
  const lamp=(x,y,n)=>`<g transform="translate(${x} ${y}) scale(${n})">
    <circle r="49" fill="url(#glow)"/><circle r="14" fill="url(#glow)"/>
    <path d="M-3 -5 -1 -9 H1 L3 -5 V5 H-3Z" fill="#ffe2a0" stroke="#99632a"/>
    <path d="M-4 -5H4 M-4 5H4" stroke="#382f21" stroke-width="2"/></g>`;
  function seeker(x,y,k,mirror=false){
    return `<g fill="${deep}" transform="translate(${x} ${y}) scale(${mirror?-k:k} ${k})">
      <path d="M-9 -32 -11 -17 -16 -2 -12 0 -7 0 -8 -4 -2 -15 3 -23 5 -11 11 -3 12 0 19 0 19 -3 15 -5 11 -16 8 -34Z"/>
      <path d="M-5 -64Q-15 -57 -15 -45L-21 -23 -4 -24 12 -29 9 -49 17 -44 30 -47 30 -51 18 -51 8 -62Z"/>
      <path d="M-4 -64 -10 -67 -7 -76 3 -81 10 -77 14 -68 9 -68 9 -60Z"/>
      <path d="M-13 -60 -26 -56 -28 -44 -23 -36 -11 -37 -6 -56Z"/>
      <path d="M-22 -62 -6 -30 M21 -65 30 -50 31 -6" stroke="${deep}" stroke-width="2.5" fill="none"/>
      <path d="M-19 -58 -10 -61 -5 -57 M-15 -39 -16 -47 M1 -79 10 -77 13 -70 M11 -40 17 -44 27 -47" stroke="${amber}" stroke-width="1" opacity=".8" fill="none"/>
      <path d="M30 -51 L39 -39" stroke="${deep}" stroke-width="1.3"/>${lamp(39,-34,.83)}</g>`;
  }
  let out=`<svg class="land" viewBox="0 0 510 224" preserveAspectRatio="xMaxYMid slice" aria-hidden="true">
  <defs>
   <radialGradient id="stone" cx=".62" cy=".52" r=".65">
   <stop stop-color="${camp?"#ecbd77":"#8ec9aa"}"/><stop offset=".48" stop-color="${camp?"#95754a":"#367670"}"/><stop offset="1" stop-color="#103636"/></radialGradient>
   <radialGradient id="glow"><stop stop-color="#ffdc8c" stop-opacity=".93"/><stop offset=".28" stop-color="#e7a544" stop-opacity=".38"/><stop offset="1" stop-color="#f0ac49" stop-opacity="0"/></radialGradient>
  </defs><rect width="510" height="224" fill="url(#stone)"/>`;
  out+=rock("M0 103 170 62 221 83 255 73 291 127 323 116 362 74 422 87 510 20V200H0Z","#35716b");
  out+=rock("M0 149 130 118 203 112 247 140 287 148 350 131 382 115 510 146V224H0Z","#245c59");
  out+=rock("M20 200 181 149 221 150 280 164 322 162 380 155 510 138V224H0Z","#8bc2a5");
  out+=rock("M490 179 289 178 234 184 296 188 384 181 510 183 510 224H22Z","#396e66");
  if(camp){
    out+=rock("M272 131 272 109 315 76 351 103 352 139Z","#215452")+
      rock("M257 111 315 69 364 104 351 108 315 83 270 114Z","#103733")+
      rock("M292 76V51H302V80 M277 139V117H290V139","#193f3c")+
      rock("M308 108H320V123H308Z M330 114H340V127H330Z",amber)+lamp(291,131,.58);
  }else{
    out+=rock("M0 0H510V75L463 111 421 62 395 90 382 42 356 44 346 80 341 42 317 32 289 41 277 73 272 62 245 68 206 130 169 143 121 132 0 152Z","#1c514e");
    out+=rock("M0 0H510V38L465 19 413 25 391 61 378 20 329 22 316 10 227 36 201 78 193 66 178 119 165 82 133 102 0 50Z","#143e3f");
    out+=stroke("M215 133 Q311 177 407 118 M216 124 Q307 157 410 108","#163e3e",2);
    for(let i=0;i<17;i++){
      const n=i/16, x=217+187*n, y=133+2*n*(1-n)*44-15*n*n;
      out+=stroke(`M${x} ${y}v-12`,"#1e4945",1.3);
    }
    out+=stroke("M353 35V119 L354 125 349 128","#143e3e",1);
    if(danger)out+=seeker(329,146,.37,true);
  }
  out+=rock("M510 0V224H355L367 197 405 177 403 157 390 136 411 123 423 82 454 56 458 40Z","#173f3b");
  out+=rock("M510 38V224H414L429 195 455 181 443 133 473 101 487 64Z",deep);
  for(let i=0;i<7;i++)out+=stroke(`M${422+i*6} 200l17 -20 -6 -45 31 -40 10 -35`,"#31584e",.6);
  out+=rock("M0 178 169 126 222 157 243 171 296 177 332 185 322 202 250 224H0Z",deep);
  out+=rock("M266 224 347 201 411 210 468 159 510 139V224Z","#092b2b");
  for(let i=0;i<28;i++){
    const x=150+(i*137)%291,y=36+(i*71)%136;
    out+=`<circle cx="${x}" cy="${y}" r="${i%3===0?1.12:.6}" opacity=".68" fill="${amber}"/>`;
  }
  out+=stroke("M223 157 245 171 296 177 331 185 M494 160 459 179 432 202 406 209",amber,1);
  if(danger)out+=seeker(213,157,.86);
  out+=seeker(282,177,camp?.95:1.13);
  out+=rock("M0 0H140L174 98 133 180 167 224H0Z","#103636");
  return out+"</svg>";
}

export function chart(series,{labels=[],max=100,suffix="",focus=-1,height=218,title="",mobile=false,bands=[]}={}){
  const W=mobile?355:790, x0=37,w=W-x0-13,y0=15,h=height-45;
  const N=series[0].line.length, x=i=>x0+i*w/Math.max(1,N-1),y=v=>y0+h-v/max*h;
  const line=(x1,y1,x2,y2,stroke)=>`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}"/>`;
  const label=(X,Y,v,a="middle")=>`<text x="${X}" y="${Y}" fill="#536763" font-size="${mobile?11:13}" text-anchor="${a}">${v}</text>`;
  let svg=`<div class="legend">${series.map(s=>'<span><i style="background:'+s.color+'"></i>'+s.name+'</span>').join("")}</div>
    <svg role="img" aria-label="${title}" class="graph" viewBox="0 0 ${W} ${height}">`;
  for(const [a,b] of bands)svg+=`<rect x="${x(a)}" y="${y0}" width="${x(b)-x(a)}" height="${h}" fill="#efe9d7"/>`;
  for(let n=0;n<=4;n++){
    const value=n*max/4;
    svg+=line(x0,y(value),x0+w,y(value),"#d8dfd3")+label(x0-7,y(value)+4,Number(value.toFixed(1))+suffix,"end");
  }
  for(const [i,t] of labels)svg+=label(x(i),height-6,t,i===0?"start":i===N-1?"end":"middle");
  if(focus>=0)svg+=line(x(focus),y0,x(focus),h+y0,"#8c996f");
  for(const s of series){
    const pts=s.line.map((v,i)=>x(i).toFixed(2)+","+y(v).toFixed(2)).join(" ");
    svg+=`<polyline fill="none" stroke="${s.color}" stroke-width="${mobile?2:2.7}" points="${pts}" stroke-linejoin="round" stroke-linecap="round"/>`;
    if(focus>=0)svg+=`<circle cx="${x(focus)}" cy="${y(s.line[focus])}" r="4.3" fill="${s.color}" stroke="#fffdf5" stroke-width="2"/>`;
  }
  return svg+"</svg>";
}
