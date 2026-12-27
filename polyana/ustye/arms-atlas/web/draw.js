// Схемы связей и контуров. Никаких обмеров по фотографии.
function sketch(key){
 const ink='#344541',red='#aa462a',pale='#e6d9bb',paper='#f7f3e8';
 const p=(d,f=pale,s=ink,w=1.8)=>'<path d="'+d+'" stroke="'+s+'" fill="'+f+'" stroke-width="'+w+'"/>';
 const l=(d,s=red,w=2)=>p(d,'none',s,w);
 const o=(x,y,r,f=paper,s=ink)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+f+'" stroke="'+s+'" stroke-width="1.7"/>';
 const rep=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('');
 const g=(v,transform)=>'<g transform="'+transform+'">'+v+'</g>';
 const b=(x,y,w,h,fill=pale)=>p('M'+x+' '+y+'h'+w+'v'+h+'h-'+w+'Z',fill);
 const r=(x,y,w,h,rx=4,fill=pale)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+rx+'" stroke="'+ink+'" fill="'+fill+'" stroke-width="2"/>';
 const ring=(x,y)=>o(x,y,4,'none',red);
 const belt=l('M68 79Q110 87 152 79',red,6);
 const jacket=p('M96 23Q110 36 124 23L146 35L141 57L149 128Q110 138 71 128L79 57L74 35Z');
 const chest=p('M91 28Q110 35 129 28Q125 54 150 61L143 111L150 129Q110 140 70 129L77 111L70 61Q95 54 91 28Z');
 const straps=l('M83 47L95 20M137 47L125 20',ink,4);
 const dome=p('M61 84Q66 27 109 26Q156 26 162 84Z');

 const soft=p('M90 26L71 36Q60 43 51 84L70 87L78 62L72 128L98 132L110 113L122 132L148 128L142 62L150 87L169 84Q160 43 149 36L130 26Q110 40 90 26Z');
 const drop=p('M110 12C151 12 164 39 150 78Q140 109 110 147Q81 109 70 78C56 39 69 12 110 12Z');
 const bowstring=l('M26 92L194 92',ink,1.3);
 const pom=o(26,82,6);
 const handle=r(29,78,44,8);
 const cross=l('M74 61V102',red,5);
 const pack=r(67,36,86,99,10)+l('M68 66H152M82 36V133M138 36V133',red,4);
 const coat=p('M83 35H137L146 131H74Z');
 const path={
  oval:p('M107 13C136 14 150 31 152 73C154 119 141 143 107 146C73 143 60 119 62 73C64 31 78 14 107 13Z')+
   l('M92 16V142M107 14V145M122 16V142',ink,.8)+l('M53 39H161M53 119H161',red,1.5),
  scutum:p('M38 26Q74 9 110 26V137Q73 122 38 137Z')+o(74,76,11)+l('M132 100Q162 22 192 100',red,4)+l('M132 105H192',ink,1),
  round:o(110,80,61,pale)+rep(5,i=>{let x=74+i*18;let y=Math.sqrt(60**2-(110-x)**2);return l('M'+x+' '+(80-y)+'v'+2*y,ink,.9)})+o(110,80,17)+l('M64 80H156',red,5),
  kalkan:rep(12,i=>o(95,80,61-i*4.4,i?'none':pale,i%3?ink:red))+o(95,80,12,ink)+l('M171 19Q210 80 171 141',red,3),
  dane:g(b(95,29,9,119)+p('M87 31Q123 36 157 14Q172 52 151 92Q140 52 110 50L87 52Z')+l('M157 15Q172 52 151 92'), 'rotate(11 110 80)'),
  frank:p('M37 87 Q69 83 92 56Q127 30 180 38Q171 74 175 110Q116 77 94 93L40 110Z')+l('M176 44Q167 83 172 104')+o(65,92,7,'none'),
  nagi:g(p('M23 76H86Q143 79 205 49Q192 90 87 88H23Z')+l('M84 78Q148 82 199 56')+o(33,82,1.8),'rotate(-18 110 80)'),
  pilum:l('M50 110L120 81L137 60L171 51',ink,6)+l('M32 117L191 55',red,1.3),
  pike:l('M14 135L190 34',ink,4)+p('M175 37L209 24L183 44Z',red)+o(88,80,7)+l('M88 89L82 112L71 137M82 112L101 137M86 92L114 78M86 93L66 104',ink,5),
  iklwa:g(b(27,78,100,6)+p('M117 77L139 64L202 81L139 98L117 85Z')+l('M116 81H200')+l('M95 76L100 86M103 76L108 86M111 76L116 86'),'rotate(-25 110 80)'),
  zulu:p('M110 17Q177 82 110 143Q43 82 110 17Z')+l('M110 6V154',ink,4)+rep(8,i=>l('M102 '+(48+i*9)+'h16',red,3)),
  longbow:l('M21 98Q110 36 199 98',ink,4)+l('M20 98H200',red,1)+p('M99 35V20Q130 27 99 35Z'),
  lakota:l('M23 76Q30 100 48 89Q92 57 110 68Q128 57 172 89Q190 100 197 76',ink,5)+bowstring+l('M96 67Q110 71 124 67',red,6),
  inuit:l('M22 96L55 70L108 57L165 70L198 96',ink,7)+l('M21 90L55 63L108 50L165 63L199 90')+rep(3,i=>l('M'+(54+55*i)+' '+(i===1?46:58)+'v20',red,4))+bowstring,
  maruki:l('M12 109Q91 32 208 95',ink,4)+l('M12 109L208 95',ink,1)+l('M69 75L86 70',red,6),
  bracer:g(r(80,29,60,101,21)+l('M81 51H52Q40 51 40 62H80M140 51H180V63H141M80 96H44V109H79M141 96H175V109H141',red,3),'rotate(26 110 80)'),
  zhuge:b(36,87,135,11)+p('M102 32L167 90L113 134Q157 86 102 32Z')+b(78,63,93,22)+l('M95 74L67 41L137 39L148 68',red,5),
  gladius:handle+p('M73 70L160 71L201 82L160 93L73 94Z')+l('M30 82H199')+p('M108 122L135 113L162 122L135 131Z')+o(28,82,4,red),
  shash:p('M19 54L28 45L61 56Q134 95 205 79Q149 116 60 71L29 59L20 65Z')+l('M65 70Q142 108 201 81')+l('M68 103Q130 130 188 115',ink,6),
  knife:r(48,75,52,12)+p('M100 75L167 61L196 90H100Z')+o(36,81,10,'none')+l('M101 90H196'),
  cheek:p('M74 29H135V57Q115 80 151 96L126 135Q75 134 72 92Z')+l('M77 26H134',red,7)+ring(115,123),
  great:p('M62 50Q66 24 110 24Q154 24 158 50L152 132Q110 147 68 132Z')+l('M67 64H153M110 42V129',ink,4)+rep(4,i=>l('M'+(121+i*7)+' 86v20',red,2.5)),
  hound:p('M47 125V77Q44 39 88 16Q134 24 143 63L193 102L118 136Z')+o(90,72,5)+l('M93 70L143 63M116 70L157 72',ink,4)+l('M175 97L111 72M177 97L108 98',red,1.5),
  gamb:soft+rep(9,i=>l('M'+(80+7.5*i)+' 44v77',red,1.1)),
  doublet:soft+o(78,65,10,red)+o(142,65,10,red)+l('M110 36V109',ink),
  jib:soft+rep(7,i=>l('M78 '+(52+i*11)+'H142',red,1.3))+l('M110 31V114M92 44V121M128 44V121',ink,1.3),
  peti:b(60,79,100,58)+l('M110 79V137',ink)+rep(4,i=>l('M98 '+(88+i*12)+'l22 4',red))+g(dome+l('M93 29L84 83M127 29L136 83M110 28V82',red,3),'translate(45 0) scale(.6)')+b(80,50,12,23)+b(130,50,12,23),
  yang:chest+rep(6,i=>l('M74 '+(63+i*10)+'h72',ink,1))+l('M83 55L140 114M135 55L80 114',red,4),
  jack:jacket+rep(6,i=>l('M80 '+(47+i*12)+'l7 6 8 -6 8 6 8 -6 8 6 8 -6 8 6 7 -6',red,1.5)),
  mail:soft+rep(7,j=>rep(9,i=>o(82+i*7+(j%2)*2,54+j*7,4,'none',ink)))+l('M87 26Q110 44 132 26',red,6),
  cuirass:chest+straps+belt+l('M110 36V127',ink,1.5)+o(130,55,11,ink,red),
  chest:rep(10,i=>r(81-i*1.35,27+i*10,58+i*2.7,12))+b(90,31,40,44,red)+l('M82 34L75 119M138 34L145 119',red),
  cap:dome+o(109,30,11,paper,red)+b(60,85,24,39)+b(138,85,24,39)+l('M67 77V96 M147 77V96',red,4),
  kir:b(66,16,88,103)+chest+l('M75 58H145 M74 114H146 M104 54L92 85L104 116L116 85Z',red),
  jerk:jacket+l('M110 31V115',red,3)+b(82,73,21,24)+l('M81 75H104',ink,4),
  caliga:p('M47 99Q74 78 70 57L39 49Q33 74 27 109Q53 129 173 116Q215 100 172 92L136 92L88 71Z')+l('M29 109Q76 123 172 108L191 103 M81 76L70 110M94 83L86 111M111 89L101 112M129 91L116 112M145 92L131 112',red,4)+rep(12,i=>o(45+i*11,116+Math.sin(i/4)*4,1.1,ink)),
  boot:p('M74 25H133L125 95Q135 113 172 116L175 135H68L80 95Z')+l('M74 31V15H92V32 M111 32V15H130V33 M72 130H174',red,3),
  bag:r(63,39,94,92,24)+l('M73 45Q45 13 40 77Q35 123 73 113M147 45Q175 13 180 77Q185 123 147 113',red,5)+l('M64 58Q110 73 156 58',ink),
  boxpack:pack+straps,
  march:p('M81 33L139 48V131L81 123Z')+l('M82 45Q29 15 38 89L78 113 M139 48Q158 54 169 99',red,4)+o(169,109,17),
  roll:pack+r(48,24,124,22,10)+l('M75 23V51 M145 23V51',red,4),
  flask:b(101,12,18,24)+o(110,86,55,pale)+o(110,86,40,'none')+o(110,86,29,'none')+l('M75 14L52 69Q46 99 74 128L110 143L146 128Q174 99 168 69L145 14',red,3),
  hone:g(r(98,36,24,108,5)+o(110,45,4)+l('M110 45C50 0 170 0 110 45',red,3),'rotate(22 110 80)'),
  lamp:o(110,85,57,pale)+o(110,85,19)+b(96,17,28,41)+b(102,23,16,21,red)+l('M110 65V104',ink,5),
  gunshield:o(110,80,62,pale)+rep(10,i=>g(l('M110 80V19',ink,1.3),'rotate('+i*36+' 110 80)'))+o(110,80,22)+o(110,80,9,red)+b(99,34,22,12,ink),
  tube:b(36,67,148,27)+rep(5,i=>r(46+i*31,62,7,37,2,red)),
  hail:p('M35 68H187V94H94V87H35Z')+l('M126 94Q128 123 99 104',red,5),
  rifle:p('M18 86L56 75L178 72V82H95L53 88L18 104Z')+l('M98 71H203',ink,4)+o(79,92,7,'none',red),
  bayonet:b(24,62,49,22)+l('M64 77L78 100H94',red,6)+p('M85 95L202 100L85 105Z'),
  bullet:rep(3,i=>g(p('M-16 87V56Q0 20 16 56V87Z')+l('M-12 87Q0 78 12 87',red,2)+o(0,116,15)+o(0,116,8,red),'translate('+(58+i*52)+' 0)')),
  kite:drop+o(110,62,10)+l('M110 76V130',red),
  cone:o(82,80,54,pale)+o(82,80,43,'none')+o(82,80,12,red)+p('M157 22L194 80L157 138Q148 139 145 133L151 131L181 80L151 29L145 27Q148 21 157 22Z'),
  kaskara:p('M64 72H182L201 81L182 90H64Z')+handle+pom+l('M67 56V107',red,5)+l('M69 81H185',ink,1),
  boom:p('M29 122Q60 47 102 36Q130 35 191 110Q198 123 186 118Q132 63 102 60Q77 71 36 129Z')+l('M45 115Q88 28 120 56L179 106',red,1.6),
  midla:p('M36 76L74 76Q133 49 197 80Q137 111 74 85L36 85Z')+circ2()+l('M174 75L188 77L179 62',red,3),
  tai:g(p('M21 79L95 78L179 72L203 81L179 90L95 85L21 84Z')+o(56,81,8)+l('M68 74V91M74 76V89',red,3),'rotate(-23 110 80)'),
  mex:b(27,75,65,11)+r(76,60,114,42,6)+rep(6,i=>b(81+18*i,54,13,6,red)+b(81+18*i,102,13,6,red)),
  dart:r(86,28,30,110)+b(83,22,36,22)+rep(4,i=>l('M'+(130+i*6)+' 32v93',red,2)),
  flail:o(110,98,36,pale)+b(104,43,12,24)+o(110,44,12,pale)+o(110,44,6)+l('M110 43Q71 0 42 21',red,4)+rep(6,i=>o(110+26*Math.cos(i*1.05),98+26*Math.sin(i*1.05),5)),
  peak:p('M52 119Q58 67 110 40Q162 67 168 119Q110 103 52 119Z')+l('M110 48V24',ink,5)+o(110,23,7,red),
  baid:rep(5,i=>rep(6,j=>o(47+j*23+10*(i%2),38+i*21,14,'none',i===2?red:ink))),
  polov:coat+g(dome,'translate(66 0) scale(.4)')+b(82,45,56,48)+ring(110,65)+belt+l('M79 81L60 112M140 81Q161 97 155 127',ink,4),
  goryt:coat+belt+g(b(95,87,9,47)+b(86,89,18,14),'rotate(-21 95 87)')+p('M137 64Q174 56 152 134L132 82Z',red),
  long:p('M61 74H167L206 81L167 88H61Z')+r(23,76,41,10)+l('M64 68V94M24 72V90',red,4),
  chukbow:l('M20 97Q101 29 200 97',ink,5)+l('M25 85Q101 23 195 85',red,3)+bowstring+rep(5,i=>l('M'+(94+i*8)+' 47v18',ink,2)),
  stiletto:handle+pom+cross+p('M75 77L205 82L75 86Z')+l('M114 126L144 103L174 126Z')
 };
 function circ2(){return o(35,81,8,red)}
 if(!path[key])throw Error('Не найдена схема '+key);
 return '<svg class="sketch" viewBox="0 0 220 160" aria-label="Условная схема" role="img" stroke-linecap="round" stroke-linejoin="round">'+path[key]+'</svg>';
}
