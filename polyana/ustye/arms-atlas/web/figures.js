// Авторская сравнительная схема. Шаг сетки в режиме 100 px равен пикселю CSS.
function figure(slug,kind){
const g=(x,y,r,d)=>'<g transform="translate('+x+' '+y+') rotate('+r+')">'+d+'</g>';
const p=(d,c="i",stroke="")=>'<path class="'+c+'" d="'+d+'" '+stroke+'/>';
const line=(d,c="l",n=1)=>'<path d="'+d+'" class="'+c+'" fill="none" stroke-width="'+n+'" stroke-linejoin="round" stroke-linecap="round"/>';
const circ=(x,y,r,c="i")=>'<circle class="'+c+'" cx="'+x+'" cy="'+y+'" r="'+r+'"/>';
const stick=(a,b,c="i",n=2.7)=>line('M0 '+a+'V'+b,c==='i'?'il':'l',n);
const moon='M-1 -5 Q6 -2 14 -14 Q11 1 17 12 Q6 3 -1 4Z';
const main={
hatchet:stick(-20,10)+g(0,-19,0,p('M-3 -2 L13 -5 Q15 1 13 6 L-1 2 H-3Z')),
beard:stick(-24,14)+g(0,-23,0,p('M-4 -3H16 Q16 6 11 12 Q10 2 2 2 H-4Z')),
pick:stick(-24,11)+g(0,-23,0,p('M-17 6 Q-9 -4 0 -2 L12 -5 L11 6 Q5 1 0 2 Q-6 -1 -17 6Z')+circ(0,-2,2)),
moon:stick(-32,15)+g(0,-30,0,p('M-3 -2 H4 Q9 -4 10 -15 Q16 0 10 15 Q8 3 4 2 H-3Z')),
bard:stick(-33,49)+g(0,-33,0,p('M-2 -3 H6 Q10 -9 3 -28 Q23 -6 0 25 Q10 -1 4 1 L-2 2Z')+line('M0 24h1','il',3)),
double:stick(-34,43)+g(0,-34,0,p(moon)+'<g transform="scale(-1 1)">'+p(moon)+'</g>'+circ(0,0,3)),
short:stick(-6,5)+p('M-3 -5L-2 -28L0 -32L2 -28L3 -5ZM-4 -7H4V-5H-4Z')+circ(0,6,2),
leaf:stick(-6,5)+p('M-1 -5Q-11 -18 0 -32 Q9 -17 2 -5ZM-2 3L5 9L-4 5Z'),
falc:stick(-5,5)+p('M-2 -5 Q-3 -15 5 -25 L6 -32 Q12 -27 4 -14 L1 -4Z M-1 3 Q7 9 5 1 Q10 8 3 8 H-1Z'),
cross:stick(-6,6)+p('M-2.6 -6 L-1.6 -45L0 -53 L1.6 -45 L2.6 -6Z M-7 -7H7V-5H-7Z')+circ(0,6,2.2),
rapier:stick(-6,5)+line('M0 -7L0 -60','il',1.45)+p('M-6 -4 Q0 -15 6 -4Z')+line('M-10 -5H10 M0 4 Q10 3 4 -5','il',1.4),
twohand:stick(-7,19)+p('M-2.5 -6V-63L0 -72 L2.5 -63V-6Z M-15 -8Q0 -6 15 -8L14 -5H-14Z M-7 -20L0 -16L7 -20L6 -16H-6Z')+circ(0,20,2.8),
slight:stick(-5,6)+p('M-2 -5 Q1 -46 -6 -66 Q3 -52 1.7 -5 Z M-5 -6H5V-4H-5Z')+circ(-1,6,2),
falchion:stick(-6,5)+p('M-1.8 -5 Q1 -33 -7 -53 Q0 -50 2 -33V-5Z')+line('M-6 -10Q-6 -5 0 -5T7 -2','il',1.7),
tip:stick(-6,6)+p('M-1.5 -5 Q-2 -28 -6 -34 L-14 -50 Q-3 -47 -1 -33 Q3 -20 2 -5Z M-6 -6H6V-4H-6Z')+circ(-1,6,2),
shamshir:stick(-6,5)+p('M-1.5 -5 Q-2 -32 -23 -51 Q-1 -39 2 -5Z M-6 -6H6V-4H-6Z')+line('M0 4l-3 2','il',2.4),
yata:stick(-6,5)+p('M-1.6 -5 Q-3 -12 2 -22 L4 -32 Q6 -29 3 -17 Q1 -10 1.5 -5 Z')+circ(0,5,1.8),
kukri:stick(-6,4)+p('M-2 -5 L-3 -14 L5 -27 Q8 -18 2 -13 L2 -5Z')+p('M-3 6H2L2 2Z'),
mace:stick(-26,12)+circ(0,-25,5.4)+circ(0,-30,1.5)+circ(0,12,1.7),
flange:stick(-26,12)+g(0,-25,0,p('M-2 -9L-4 -4L-8 -1L-4 1L-3 7H3L4 1L8 -1L4 -4L2 -9Z')+line('M0 -6V5','etch',1)),
toto:stick(-17,10)+line('M0 -16Q0 -33 10 -33','il',3.6)+circ(10,-33,5)+p('M13 -36L23 -33L13 -30Z'),
hammer:stick(-20,11)+g(0,-20,0,p('M-10 2Q-8 -2 0 -1L7 -3V3L0 1Q-6 0 -10 2Z M-1 -6H1V3H-1Z')),
beak:stick(-19,10)+g(0,-18,0,p('M-15 8Q-12 -4 1 -2 L6 -2V2H0Q-8 1 -15 8Z')+circ(5,0,3)),
chain:stick(-19,6)+line('M0 -19 Q8 -16 13 1','il',1.3)+circ(14,4,4),
spear:stick(-55,55)+p('M0 -70L3 -59L0 -54L-3 -59Z M-2 -55L-3 -49L2 -50L2 -55Z'),
yari:stick(-56,55)+p('M0 -69L2 -65V-58Q6 -57 10 -61L9 -56L0 -54L-9 -56L-10 -61Q-6 -57 -2 -58V-65Z'),
luz:stick(-51,55)+p('M-1.5 -47V-57L0 -71L1.5 -57L10 -59L9 -55L11 -52L1 -54V-47Z M0 -57Q-5 -57 -13 -50Q-6 -53 0 -53Z'),
halb:stick(-49,55)+p('M-1 -45L-2 -55L-9 -52L-5 -57L-2 -58L1 -70L2 -60L13 -64L11 -47L2 -50L2 -45Z'),
glaive:stick(-44,55)+p('M-1 -43Q-1 -65 -6 -70Q7 -66 4 -44L1 -41Z M0 -53L-7 -58Q-4 -52 -7 -48Z M-4 -43H5V-41H-4Z'),
hook:stick(-44,55)+p('M-2 -43L-1 -70L1 -59Q15 -68 14 -54Q10 -62 4 -54V-43Z M0 -52L-8 -51L0 -48Z')
};
const shields={
buckler:circ(0,0,11.3),small:circ(0,0,14.4),targe:circ(0,0,14.4),round:circ(0,0,23.5),
oval:'<ellipse class="i" rx="26" ry="33"/>',
zulu:p('M0 -39Q38 -3 0 38Q-38 -3 0 -39')+stick(-44,42),
kite:p('M-21 -20C-19 -41 19 -41 21 -20Q22 -2 0 37Q-22 -2 -21 -20Z'),
pav:p('M-16 29V-24Q-15 -33 -3 -33L0 -36L3 -33Q15 -33 16 -24V29Q0 31 -16 29Z')+line('M0 -30V27','etch',2),
notch:p('M-17 -20Q0 -16 17 -20 L15 -14 Q3 -17 5 -9Q8 -5 16 -8L18 17 Q0 25 -17 17Q-13 0 -17 -20Z'),
wing:p('M-19 -35Q7 -27 15 -11L17 14Q6 28 -15 19Z'),
fork:p('M-9 -35H-6Q0 -5 6 -35H9V35H7Q4 6 1 35H-1Q-4 6 -7 35H-9Z'),
stand:p('M-23 45V-43Q0 -48 23 -43V45L20 50L19 45H-19L-20 50Z')
};
const hats={
bowl:p('M-8 0Q-8 -9 0 -9Q8 -9 9 0H5L3 8H-4L-6 1Z'),
spike:p('M-9 1Q-8 -6 0 -12Q6 -9 9 0L5 -1L-9 4Z')+line('M0 -10V-15','il',1.8)+circ(0,-15,1.5),
brim:p('M-15 2L-8 -1Q-7 -9 0 -9Q7 -9 8 -1L16 2L5 1L-15 4Z'),
tail:p('M-18 5L-8 -5Q0 -13 8 -6L11 -2L5 -1L11 0L9 6L2 5L-5 4Z'),
mail:p('M-11 0Q-11 -6 -2 -11L0 -16L2 -11 Q9 -6 10 0L9 1L8 16L-13 16L-9 4Z')+line('M3 1L9 0','etch',1.6),
wave:p('M-12 8L-8 0Q-6 -6 -8 -12Q-10 -25 2 -24Q10 -24 7 -15L3 -14Q6 -22 0 -19Q-2 -17 5 -11L9 -2L13 0L5 0L2 7Z')
};
const side=slug==='packs',body=slug==='set',hat=slug==='helm',shield=shields[kind],pole=slug==='pole'||['bard','double','twohand'].includes(kind),bow=slug==='bow'&&!['case','quiver'].includes(kind),xbow=slug==='cross'&&kind!=='bolts',grip=!!main[kind]||bow;
const legs=p('M42 93L57 91L57 101L48 117L45 132L36 133L36 124L39 113Z M55 94L72 94L76 112L76 124L79 132L68 132L64 116L55 103Z','b')+
 p('M35 116L49 115L46 120L43 132L45 137L43 139H27L26 136L34 131L36 121Z M63 115L77 114L76 119L79 131L87 136V139H68L67 135L66 130Z','d')+
 line('M38 120L45 122 M38 124L44 126 M67 121L75 118 M68 125L75 123','seam',1.6);
const torso=p('M51 53L64 53L66 58L75 62L69 81L76 102L61 104L55 99L51 105L36 101L41 82L39 63L49 57Z','b')+
 p('M40 62L52 56L66 57L72 63L66 79L45 81Z','j')+
 p('M43 78L68 79L69 84L42 84Z M49 56L54 56L68 78L64 78Z','d')+
 p('M56 79H62V83H56Z','se')+p('M46 85L54 86L50 100L44 99Z','j');
const head=p('M50 46L52 40L63 41L66 46L68 49L65 50L64 55L59 58L54 56L53 53L50 54Z','skin')+
 p('M49 53L50 49L48 45L49 41L53 39H62L67 43L65 45L57 44L56 49L53 49L54 52Z M56 49L62 52L66 51L65 56L61 59L56 55Z','d')+
 line('M62 46.5L64 46.5','face',1.2);
const hand=(x,y)=>g(x,y,0,p('M-4 1L-3 -3L1 -4L4 -2L4 2L2 4H-3Z','d')+line('M-2 -2H2','seam',1));
const shoulder=p('M38 60L46 58L48 66L41 79L37 92L30 92L30 81L33 66Z','b')+
 p('M35 63L43 59L48 61L46 68L32 71Z','j')+
 p('M29 79L40 81L37 92L30 93Z','d')+hand(33,94);
const front=p('M67 60L74 61L84 76L79 84L69 80L64 66Z','b')+
 p('M65 61L71 59L78 62L80 69L66 68Z','j');
let kit='',arm=shoulder,fore=front,under='',helm='',angle=slug==='curve'?22:slug==='impact'?24:kind==='twohand'?17:pole?5:21;
if(grip)fore+=p('M73 76L85 74L88 81L77 85L73 83Z','d');
if(!shield&&!grip&&!xbow)fore=front+p('M73 73L82 72L84 94L78 96L73 84Z','d')+hand(81,94);
if(pole)arm=p('M38 62L43 61L48 80L68 88L79 88L79 95L67 97L37 88L33 69Z','b')+p('M34 65L42 59L47 63L47 71H32Z','j')+line('M59 90L82 92','face',7);
if(main[kind])kit=g(85,77,angle,main[kind])+hand(85,77)+(pole?hand(kind==='twohand'?81:84,91):'');
if(shield)kit=g(kind==='stand'?94:kind==='wing'?88:kind==='oval'?85:kind==='zulu'?83:80,kind==='stand'?89:82,0,shield+(['buckler','small','targe','round'].includes(kind)?circ(0,0,kind==='buckler'?3:4,'boss'):''));
if(hat)helm=g(58,46,0,hats[kind]);

if(bow){
 const [shape,string]={
  longbow:['M-10 -52Q11 0 -10 52','M-10 -52V52'],
  yumi:['M-10 -71Q10 -17 -7 48','M-10 -71L-7 48'],
  lakota:['M-3 -33Q-9 -30 -4 -21Q5 -3 0 0Q3 6 -5 24Q-9 29 -3 33','M-3 -33L-7 -29V29L-3 33'],
  reflex:['M1 -28L-7 -21Q2 -9 0 0Q2 9 -7 21L1 28','M1 -28L-7 -21V21L1 28']
 }[kind];
 kit=g(86,77,kind==='yumi'?8:12,line(shape,'il',kind==='reflex'?3.2:2.4)+line(string,'il',.95))+hand(85,77);
}
if(xbow){
 let thick=kind==='heavy';
 arm=p('M35 64L43 63L49 79L63 75L68 83L46 89L36 85L32 73Z','b')+line('M47 85L69 80','face',7);
 fore=front+line('M79 80L92 78','face',7);
 kit=g(83,75,-8,p(kind==='pellet'?'M-28 -1L-14 -1Q2 8 15 0V4Q0 12 -16 3H-28Z':'M-29 -2H15V2H-19L-29 5Z')+
 line('M-3 -13Q19 -6 22 17','il',thick?5:2)+line('M-3 -13L-8 0L22 17','il',1)+
 (kind==='repeat'?p('M-12 -9H15V1H-12Z')+line('M-12 -2L-19 -14H1V-7','il',2):'')+
 (kind==='wind'?circ(-9,-4,4)+line('M-9 -2L-6 -11L-11 -14','il',2):'')+
 (thick?line('M-9 2H10','il',6):''))+hand(65,79)+hand(93,78);
}
if(body){
 const upper='M46 58L66 58L72 66L70 79L43 79L40 65Z';
 const skirt='M43 81H69L76 99L58 102L56 97L52 102L36 99Z';
 const sleeve='M28 72Q24 57 45 56L50 71ZM66 56Q83 56 85 72L65 70Z';
 const roll=(n,y,gap,w)=>Array.from({length:n},(_,i)=>line('M'+(56-w)+' '+(y+i*gap)+'q'+w+' 2 '+2*w+' 0','etch',1)).join('');
 kit={
  padded:p('M52 56H63L81 62L84 77L73 80L70 73L70 84L75 105L40 105L43 84L41 73L40 81L30 78L32 62Z')+line('M58 62V104','etch',1.8),
  shirt:p('M51 56L64 56L78 62L84 89L76 90L70 73L70 82L78 109L58 109L55 103L52 109L35 109L42 82L40 75L37 91L29 90L32 62Z')+line('M43 82H70','face',3.3),
  lam:p(upper+skirt)+roll(6,61,3,12)+roll(4,84,4,14)+line('M40 100V104M46 101V105M52 101V105M60 101V105M67 101V105M73 100V104','il',4.2),
  piker:p(upper+'M41 79H55L53 100L35 98Z M57 79H71L78 98L60 100Z')+line('M42 79H70M57 81L56 92','etch',1.5),
  yoroi:p('M41 59L69 59L70 83L78 102L60 105L55 100L51 105L34 102L42 83Z M42 56L27 61L24 83L42 82Z M70 56L86 62L91 83L72 82Z')+roll(4,65,4,11)+line('M43 81H70 M31 67L40 64M29 73L40 70M76 64L84 67M77 70L86 73M47 85L44 106M64 85L68 106','etch',1.6),
  plate:p(sleeve+upper+'M42 81L55 81L56 96L49 117L35 115L36 102Z M56 81L71 81L77 104L79 116L64 117L57 97Z')+line('M57 63L57 79M40 80H71M40 90H70M39 96H52M60 96H74M37 106H52M63 106H76','etch',1.1)+line('M36 73L33 89M76 73L80 90','il',8)
 }[kind];
}
if(kind==='case'||kind==='quiver'||kind==='hip'||kind==='bolts'||kind==='pouch'){
 let q=kind==='case'?p('M-2 0L22 -8L19 3L-2 27L-8 25Z'):kind==='bolts'?p('M-5 0L6 0L9 25L-9 25Z')+line('M-5 5H6','etch',1):
 kind==='pouch'?p('M-5 1L4 0L9 9L4 15H-5L-9 9Z'):p('M-5 0H6L8 38L-8 38Z')+line('M-3 1L-5 -14 M0 1L0 -16M3 0L5 -12','il',1.7);
 kit=g(side?48:64,81,kind==='case'?-19:kind==='quiver'||kind==='hip'?27:7,q);
}
if(kind==='pack'||kind==='box'||kind==='bedroll'||kind==='high'){
 under=kind==='high'?p('M28 38H40L45 57H62L67 92L30 94Z M28 38L23 34L19 39L22 90L33 91Z'):
 kind==='pack'?p('M24 64 Q19 61 24 57L46 55L47 84Q39 92 20 85L18 76Z') :
 p('M17 56L46 54L47 87L18 89Z')+line('M18 65L40 63M24 56V88','etch',1.3)+
 (kind==='bedroll'?p('M14 48L42 45L45 56L14 59Z')+circ(16,54,7)+circ(16,54,4,'boss'):'');
}
if(side){
 return '<svg class="man" viewBox="0 0 122 149" aria-hidden="true">'+g(9,0,0,
 line('M12 139H91','ground')+legs+under+
 p('M54 55L64 58L70 76L66 83L70 102L39 104L45 76L45 63Z','b')+head+
 p('M46 58Q65 47 67 72L66 81H62L58 62L44 63Z M42 80H68V84H42Z','d')+
 kit+p('M53 60Q59 55 63 64L60 79L66 94L59 96L51 80Z','j')+line('M56 80L62 95','face',6.5)+hand(63,96))+'</svg>';
}
return '<svg class="man" viewBox="0 0 122 149" aria-hidden="true">'+g(-3,0,0,line('M21 139H108','ground')+under+legs+torso+head+arm+fore+kit+helm)+'</svg>';
}
