// Vesper, c.1390. Baku Psychoscript. Coordinates in mm, front -Y.
const {sin,cos,PI:P,sqrt,abs,pow,max,min,exp,atan2}=Math,T=2*P
const add=(a,b)=>a.map((v,i)=>v+b[i]),mul=(a,k)=>a.map(v=>v*k),sub=(a,b)=>add(a,mul(b,-1))
const norm=a=>mul(a,1/(Math.hypot(...a)||1)),cross=([x,y,z],[u,v,w])=>[y*w-z*v,z*u-x*w,x*v-y*u]
const lerp=(a,b,t)=>add(a,mul(sub(b,a),t)),seq=(n,f)=>Array.from({length:n},(_,i)=>f(i))
let parts={},group='Helm',piece
function use(name,mat='Steel',kind='plate'){let key=group+'|'+name+'|'+mat+'|'+kind
piece=parts[key]??(parts[key]={v:[],f:[],n:[]})}
function vert(a){if(!a.every(Number.isFinite))throw Error("Nonfinite "+group);piece.v.push(...a);return piece.v.length/3-1}
function face(...q){piece.f.push(...q);piece.n.push(q.length)}
function grid(n,m,fn,wrap=true,cap=false){
 let rows=seq(m+1,j=>seq(n+(!wrap?1:0),i=>vert(fn(i/n,j/m,i,j))))
 for(let j=0;j<m;j++)for(let i=0;i<n;i++){let k=(i+1)%rows[0].length;face(rows[j][i],rows[j][k],rows[j+1][k],rows[j+1][i])}
 if(cap){face(...rows[0].reverse());face(...rows[m])}
}
function orb(c,r,k=12,m=7){grid(k,m,(u,v)=>{let b=(v-.5)*3.11;return add(c,[r[0]*cos(b)*sin(T*u),-r[1]*cos(b)*cos(T*u),r[2]*sin(b)])},true,true)}
function tube(points,r,loop=false,k=8){
 let n=points.length, rows=[],prev
 for(let i=0;i<n;i++){
 let a=norm(sub(points[i===n-1?(loop?0:i):i+1],points[i===0?(loop?n-1:0):i-1]))
 let b=norm(cross(a,prev??(abs(a[2])<.9?[0,0,1]:[0,1,0]))),d=cross(a,b);prev=d
 rows.push(seq(k,j=>vert(add(points[i],mul(add(mul(b,cos(T*j/k)),mul(d,sin(T*j/k))),r)))))
 }
 for(let i=0;i<n-(loop?0:1);i++)for(let j=0;j<k;j++){let v=rows[i],w=rows[(i+1)%n],l=(j+1)%k;face(v[j],v[l],w[l],w[j])}
 if(!loop){face(...rows[0].reverse());face(...rows[n-1])}
}
function arc(fn,n=64,r=1.5,closed=true){tube(seq(n+(closed?0:1),i=>fn(i/n)),r,closed)}
function line(name,mat='Gold'){use(name,mat,'detail')}
function interp(rows,z){
 let j=0;while(j<rows.length-2&&rows[j+1][0]<z)j++
 let a=rows[j],b=rows[j+1],t=(z-a[0])/(b[0]-a[0])
 return lerp(a,b,t)
}
function lathe(name,rs,mat='Steel',deform=null,n=64,kind='plate'){
 use(name,mat,kind)
 let fn=(a,j,h=0)=>{let [z,w,d,x=0,y=0]=rs[j],p=[x+(w+h)*sin(a),y-(d+h)*cos(a),z];return deform?deform(p,a,j):p}
 grid(n,rs.length-1,(u,v,i,j)=>fn(T*u,j),true,kind==='solid')
 return fn
}
function trim(fn,j,r=1.6,mat='Gold',offset=0){line('Rolled edge',mat);arc(u=>fn(T*u,j,offset),64,r)}
function rivets(fn,j,n,r=2.3){line('Rivets');for(let i=0;i<n;i++)orb(fn((i+.5)*T/n,j,.7),[r,r,r],10,5)}
// Pointed skull, rear-swept apex
let skull=lathe('Skull',[[1565,105,107,0,12],[1576,109,112,0,12],[1612,113,120,0,11],[1660,114,128,0,9],[1705,114,133,0,8],[1731,113,131,0,9],[1758,109,126,0,12],[1784,100,116,0,16],[1806,86,101,0,22],[1828,66,79,0,28],[1848,43,53,0,33],[1863,20,28,0,36],[1871,6,9,0,37],[1873,.7,.8,0,37]],'Steel',(p,a,j)=>{p[1]-=max(0,cos(a))**16*max(0,1-abs(p[2]-1775)/105)*4;return p},96)
trim(skull,0,2.4,'Dark');rivets(skull,1,26,2.8)
lathe('Shadow',[[1580,102,108,0,8],[1670,111,125,0,9],[1726,110,130,0,9]],'Void',null,64,'solid')
// Visor sampled as a set of ruled surfaces. Real perforations, split oculars.
const prof=[[1572,77,137,40],[1582,89,158,39],[1600,103,179,35],[1620,112,202,29],[1642,116,221,22],[1654,118,225,18],[1672,119,197,14],[1691,120,175,10],[1702,120,169,9],[1714,119,164,9],[1723,118,156,11],[1732,116,141,16],[1742,111,135,22]]
function visor(a,z,h=0){
 let [q,w,d,e]=interp(prof,z), c=cos(a),f=max(0,1-abs(z-1654)/77)
 return [(w+h)*sin(a),-e-(d-e+h)*c*(1-.38*f*abs(sin(a))),z+abs(sin(a))**3*(1650-z)*.41]
}
function patch(a,b,z,y,n=32,m=5,h=0){grid(n,m,(u,v)=>visor(a+u*(b-a),z+v*(y-z),h),false)}
use('Blackened lining','Void','cloth');grid(80,30,(u,v)=>visor((u-.5)*2.5,1586+142*v,-9),false);use('Visor')
for(let j=0;j<prof.length-1;j++){
 let z=prof[j][0],y=prof[j+1][0]
 if(z>=1600&&z<1672)continue
 if(z===1702){for(let s of [-1,1])patch(s*.84,s*1.52,z,y,18,2);patch(-.055,.055,z,y,4,2)}
 else patch(-1.52,1.52,z,y,96,3)
}
for(let s of [-1,1]){
 for(let i=0;i<4;i++)patch(s*1.08,s*1.52,1600+i*18,1618+i*18,14,4)
 for(let row=0;row<5;row++)for(let col=0;col<9;col++){
 let a=(col+.5)*.12,z=1600+(row+.5)*14.4, hole=(s>0||col<3||row===0)
 if(!hole){patch(s*(a-.06),s*(a+.06),z-7.2,z+7.2,4,4);continue}
 grid(16,2,(u,v)=>{let t=T*u,b=cos(t),c=sin(t),k=max(abs(b),abs(c))
 return visor(s*(a+b*(.024*(1-v)+v*.06/k)),z+c*(3.25*(1-v)+v*7.2/k))})
 }
}
for(let z of [1702,1714,1742,1572]){
 line('Ocular rolls',z===1572?'Gold':'Edge')
 let end=(z===1702||z===1714)?.9:1.52
 arc(t=>visor((2*t-1)*end,z,1.2),80,z===1714?3.3:1.8,false)
}
line('Medial crest','Edge');arc(u=>visor(0,1573+168*u,1),50,1.45,false)
for(let s of [-1,1]){
 line('Pivot','Dark');orb([s*116,-9,1691],[9,32,32],36,18)
 line('Boss');orb([s*123,-9,1691],[8,24,24],36,18)
 line('Pin','Dark');orb([s*130,-9,1691],[5,11,11],24,12)
 line('Studs');for(let i=0;i<8;i++)orb([s*128,-9+17*cos(i*P/4),1691+17*sin(i*P/4)],[3,3,3])
 line('Brow studs');for(let i=0;i<8;i++)orb(visor(s*(.09+i*.18),1731,1),[2.2,2.2,2.2])
}

// Mail guides are expanded into alternating rows of links at finishing.
group='Neck'
let avent=lathe('Aventail',[[1386,251,181,0,-12],[1398,248,178,0,-12],[1427,227,163,0,-9],[1458,188,144,0,-6],[1480,152,130,0,-4],[1509,123,118],[1547,111,118],[1584,109,117,0,6],[1605,109,115,0,8]],'Under',(p,a,j)=>{
 p[2]+=sin(a)**2*[55,53,43,29,18,8,2,0,0][j]
 p[1]-=max(0,cos(a))**4*max(0,j-4)*9
 return p},96,'mail')
trim(avent,0,3.8,'Gold',2)
group='Jupon'
const body=[[829,214,158,0,6],[842,213,158,0,6],[873,208,156,0,6],[930,201,153,0,5],[981,192,147,0,4],[1030,174,136,0,3],[1080,161,131,0,0],[1120,160,132,0,-3],[1165,170,145,0,-7],[1220,192,164,0,-11],[1285,211,175,0,-11],[1336,222,174,0,-9],[1380,225,164,0,-5],[1415,222,148,0,0],[1445,204,120,0,6],[1460,128,100,0,7]]
function coat(a,z,h=0){
 let [q,w,d,x,y]=interp(body,z),l=max(0,(995-z)/166),wa=exp(-(((z-1080)/100)**2))
 let r=h+(l*4+.9)*sin(a*23+sin(z/70)*.55)+l*2.7*cos(38*a+z/160)+wa*2.6*sin(z/8+4*sin(3*a)+a)
 return [(w+r)*sin(a),y-(d+r)*cos(a),z-l**4*(7+7*cos(24*a))]}
use('Fitted silk','Wine','cloth')
grid(240,110,(u,v)=>coat(u*T,829+v*631))
for(let z of [830,842,847,856]){
 line('Hem braid',z===847?'Ochre':'Thread')
 arc(u=>coat(T*u,z,1.2),288,z===842?2.3:1.3)
}
for(let i=0;i<24;i++){
 line('Hem pearls','Thread')
 for(let j=0;j<7;j++)orb(coat(T*(i+(j+.5)/7)/24,834,1),[1.1,1.1,1.1],6,4)
}
for(let i=0;i<12;i++){
 let a=T*i/12;line('Tailored seams','Piping')
 arc(t=>coat(a,858+t*572,.45),90,1.15,false)
}
// House of Vesper, twin chevrons, stars and cusped crescent.
for(let back of [0,P]){
 for(let j=0;j<4;j++){
 let z=[1190,1203,1240,1253][j],h=[4,33,4,3][j]
 use('Chevron '+j,'Thread','cloth')
 grid(128,5,(u,v)=>{let a=(u-.5)*3.14;return coat(a+back,z-99*abs(sin(a))+v*h,2.4)},false)
 }
 function badge(a,z,r,shape){
 use('Embroidery','Thread','cloth')
 let map=(x,y)=>coat(back+a+x/(interp(body,z)[1]),z+y,3)
 if(shape==='moon'){
 grid(72,10,(u,v)=>{let t=(u-.5)*2.28
 let x=sin(t)*r,y=-cos(t)*r
 let t2=(u-.5)*1.59
 return map(x*(1-v)+v*.759*r*sin(t2),y*(1-v)+v*(.638*r-.759*r*cos(t2)))},false)
 }else{
 grid(64,7,(u,v,i)=>{let t=T*u;let k=r*(.015+.985*v)*([1,.76,.53,.38,.31,.38,.53,.76][i%8])*(i%16===0?1.12:1)
 return map(k*sin(t),k*cos(t))})
 }
 }
 badge(0,1322,48,'moon');badge(0,1344,19,'star')
 for(let a of [-.79,.79])badge(a,1295,33,'star')
 badge(0,1117,31,'star')
 for(let j=0;j<12;j++)badge((j-5.5)*.255,883,10,'star')
}
group='Skirt'
let skirt=lathe('Hauberk',[[783,211,153,0,6],[802,209,152,0,6],[836,204,149,0,6],[890,194,139,0,4]],'Under',(p,a,j)=>{p[2]+=cos(a*8)*3+sin(a*3+1)*4;return p},120,'mail')
trim(skirt,0,2,'Dark')
group='Girdle'
function belt(a,z,h=0){let l=960+z+17*sin(a)-6*cos(a*2)
 let [q,w,d,x,y]=interp(body,l);return [(w+7+h)*sin(a),y-(d+7+h)*cos(a),l]}
use('Oxhide','Leather','cloth');grid(160,6,(u,v)=>belt(T*u,61*(v-.5)))
for(let z of [-29,29]){line('Border');arc(u=>belt(T*u,z,1),160,2)}
for(let i=0;i<22;i++){
 let a=i*T/22,k=i===0?1.19:1
 let pl=(t,h,r)=>belt(a+t*k/196,h*k,r)
 use('Plaques','Gold');grid(10,8,(u,v)=>pl((u-.5)*45,(v-.5)*49,4+1.5*sin(P*u)*sin(P*v)),false)
 line('Filigree','Dark')
 arc(t=>pl(17*sin(T*t),18*cos(T*t),6),36,1.9)
 for(let s of [-1,1])for(let f of [-1,1])orb(pl(17*s,19*f,6),[2.2,2.2,2.2],8,5)
 line('Rosettes','Bright')
 arc(t=>{let b=T*t,r=12+3.7*cos(6*b);return pl(r*sin(b),r*cos(b),7)},48,1.65)
 line('Cabochons',i%3===0?'Garnet':'Dark');orb(pl(0,0,8),[6,6,6])
}

// Limb shells, borders and suspension. Each side has its own moving groups.
for(let s of [-1,1]){
 const side=s>0?'.L':'.R'
 function limb(name,rows,mat='Steel',style=0,kind='plate'){
 let fn=lathe(name,rows.map(([z,w,d,x,y=0])=>[z,w,d,s*x,y]),mat,(p,a,j)=>{
 if(style===1)p[1]-=7*max(0,cos(a))**32
 if(style===2)p[2]+=s*sin(a)*(1-j/(rows.length-1))*-22
 return p},48,kind)
 if(kind==='plate'){trim(fn,0,1.8,'Edge');trim(fn,rows.length-1,1.65,'Edge')}
 return fn}
 function band(z,w,d,x,y,b=12,mat='Leather'){
 let fn=limb('Strap',[[z-b/2,w,d,x,y],[z+b/2,w,d,x,y]],mat,0,'cloth')
 for(let j=0;j<2;j++)trim(fn,j,.85,'Piping')
 line('Strap buckle');let p=[s*(x+w+2),y,z]
 tube([[-1,-1],[1,-1],[1,1],[-1,1]].map(([a,b1])=>add(p,[0,13*a,b1*b*.66])),1.7,true)
 for(let a of [-1,1])orb(add(p,[-s*3,a*21,0]),[2,2,2])}
 group='Upper arm'+side
 limb('Sleeve',[[1083,49,56,301,6],[1150,46,51,285,8],[1290,55,61,254],[1384,78,87,224],[1425,67,76,218],[1441,43,56,214]],'Under',0,'mail')
 let arm=limb('Rerebrace',[[1146,57,65,289,6],[1194,58,66,280,4],[1260,67,76,264,3],[1333,72,80,246]])
 rivets(arm,0,11)
 band(1221,64,72,273,3,14)
 group='Shoulder'+side
 for(let j=0;j<4;j++){
 let z=1267+j*37,w=74+j*4,x=265-j*10
 let spaul=limb('Spaulder '+j,[[z,w,87+j*5,x],[z+6,w,87+j*5,x],[z+32,w-4,83+j*5,x-8],[z+56,w-9,79+j*5,x-13]],'Steel',2)
 trim(spaul,1,1.15,'Gold')
 line('Flush pins');for(let a of [-.24,.32,1.23,1.9,2.85,3.38])orb(spaul(a*s,1,1),[3,3,3])
 }
 let shoulder=limb('Shoulder cap',[[1406,94,111,225],[1414,94,111,225],[1442,87,103,220],[1464,72,86,213],[1479,52,63,205],[1489,28,34,197],[1492,3,5,193]],'Steel',2)
 trim(shoulder,1,1.7);rivets(shoulder,1,16,2.8)
 group='Elbow'+side
 limb('Joint lining',[[1042,43,49,312,-6],[1112,55,59,298,9],[1165,51,58,287,8]],'Under',0,'solid')
 let elbow=limb('Couter',[[1068,58,62,309,9],[1086,69,77,305,16],[1115,74,90,299,23],[1143,68,78,294,16],[1164,60,69,287,9]])
 function fan(c,w,d,h){
 let fn=(a,t,r=0)=>{let b=(1+.14*cos(3*a)-.06*cos(2*a))*t
 return add(c,[s*(w*(1-t*t)+r),b*d*sin(a),b*h*cos(a)])}
 use('Wing');grid(64,14,(u,v)=>fn(T*u,.012+.988*v))
 line('Turned border');arc(t=>fn(T*t,1),64,2);line('Flute','Edge')
 arc(t=>fn(T*t,.9),64,1.2)
 line('Pivot');orb(fn(0,0,1),[6,9,9])
 }
 fan([s*347,3,1118],32,80,73)
 group='Forearm'+side
 let vam=limb('Vambrace',[[855,38,38,345,-75],[899,40,44,340,-63],[941,44,49,335,-48],[1005,56,59,324,-24],[1046,58,60,317,-11],[1080,54,56,311,-3]],'Steel',1)
 rivets(vam,4,10)
 band(978,53,56,329,-35,12)
 group='Hand'+side
 let glove=limb('Hourglass',[[766,40,56,356,-105],[781,42,59,356,-103],[802,39,55,353,-97],[840,34,42,349,-85],[858,34,39,346,-77],[876,41,46,345,-72],[915,57,63,339,-57],[922,59,65,338,-55]])
 trim(glove,6,2.5);trim(glove,7,2.5);trim(glove,0,2.2);rivets(glove,6,16,2.1)
 for(let i=0;i<4;i++){
 let y=-142+i*24,z=776-[0,4,7,14][i],len=[82,90,85,69][i]
 let fn=t=>[s*(377-44*t*t),y-13*t,z-t*len]
 line('Glove','Leather');tube(seq(13,j=>fn(j/12)),10.6,false,12)
 for(let j=0;j<4;j++){
 let t=j/4,p=fn(t)
 use('Digit '+i,'Steel')
 grid(14,5,(u,v)=>{let a=(u-.5)*3.63,l=t+v*.28
 return add(fn(l),[s*14*cos(a),12*sin(a),-9*l*cos(a)])},false)
 line('Knuckles',j===0?'Gold':'Edge')
 orb(add(p,[s*9,0,0]),[10,12,10])
 }
 }
 line('Palm','Leather');orb([s*355,-109,777],[35,52,39],32,16);line('Thumb','Leather');tube([[s*350,-132,803],[s*335,-163,780],[s*323,-169,746],[s*315,-162,735]],14)
 for(let i=0;i<3;i++){line('Thumb scales','Steel');orb([s*(342-10*i),-159-7*i,785-19*i],[17,17,19],18,10)}
 group='Thigh'+side
 limb('Hose',[[480,43,45,139],[625,65,68,122],[779,84,86,104],[866,92,104,97]],'Under',0,'solid')
 let cuisse=limb('Cuisse',[[552,69,73,136],[584,70,78,133],[660,83,89,121],[742,94,104,111],[806,97,109,102],[848,95,108,98]],'Steel',1)
 rivets(cuisse,1,12)
 band(704,92,101,115,0,17)
 group='Knee'+side
 limb('Lining',[[411,54,53,143],[500,64,68,139],[600,60,60,131]],'Under',0,'solid')
 for(let j of [-1,1]){
 let z=502+57*j
 limb('Lame',[[z-23,72,74,139-j*4],[z-14,73,76,139-j*4],[z+16,73,77,137-j*4],[z+24,71,76,137-j*4]])
 }
 let knee=limb('Poleyn',[[451,73,75,142,-1],[464,76,84,141,-6],[487,79,91,139,-12],[507,80,94,138,-13],[528,79,90,137,-10],[544,74,82,136,-5],[553,72,80,135,-3]],'Steel',1)
 trim(knee,0,1.4);trim(knee,6,1.4)
 fan([s*195,6,505],32,90,79)
 group='Shin'+side
 let greave=limb('Greave',[[86,48,57,158,1],[115,44,53,158,4],[163,41,49,156,9],[207,44,53,154,10],[263,51,61,151,14],[325,64,74,148,19],[368,67,76,147,18],[412,63,69,145,10],[447,61,65,143,4]],'Steel',1)
 trim(greave,1,1.35);rivets(greave,1,10)
 for(let a of [-1,1]){
 line('Seam','Dark');tube(seq(9,i=>greave(a*1.63,i,.2)),1.2)
 for(let j of [2,3,5,6]){line('Hinge');orb(greave(a*1.63,j,1),[4,5,7])}
 }
 group='Foot'+side
 function foot(t,a,k=0){
 let [q,w,h]=interp([[0,6,14],[.07,30,27],[.18,49,37],[.32,58,41],[.45,62,46],[.58,58,60],[.72,53,93],[.8,53,100],[.91,49,81],[.98,29,60],[1,5,32]],t)
 return [s*(158+40*(.8-t)+(w+k)*sin(a)), -247+t*325,14+(h+k)*cos(a)+10*max(0,1-t*6)]}
 line('Toe','Steel');orb([s*190,-233,21],[25,24,20],28,14);use('Leather shoe','Leather','solid')
 grid(32,64,(u,v)=>{let a=(u-.5)*P*2,p=foot(v,a,-2);p[2]=max(3,p[2]);return p},true,true)
 for(let j=0;j<9;j++){
 let l=[0,.18,.27,.36,.44,.52,.6,.68,.77,.88]
 let start=l[j],end=l[j+1]+.037
 let f=(a,t)=>foot(start+(end-start)*t+.019*cos(a),a,4+4*(1-t))
 use('Sabaton '+j);grid(28,9,(u,v)=>f((u-.5)*P,v),false)
 line('Shoe rolls',j===0?'Gold':'Edge');arc(u=>f((u-.5)*P,0),28,1.45,false)
 line('Shoe rivets');for(let a of [-1.22,1.22])orb(f(a,.33),[2.2,2.2,2.2])
 }
}
group='Jupon'
for(let side of [0,P]){
 line('Couched braid','Ochre')
 for(let j=0;j<68;j++){
  const a=(j-34)*.046
  function loc(x,y){return coat(side+x,1219-99*abs(sin(x))+y,3.8)}
  tube([loc(a,0),loc(a+.023,10),loc(a+.046,0),loc(a+.023,-10)],.86,true,6)
 }
 line('Braid pearls','Bright')
 for(let j=0;j<68;j++){
  let a=(j-33.5)*.046
  orb(coat(side+a,1219-99*abs(sin(a)),4),[1.6,1.6,1.6],8,5)
 }
}
line('Seam stitches','Ochre')
for(let j=0;j<12;j++)for(let i=0;i<62;i++){
 let z=865+i*8.6,a=(j+.028)*T/12
 tube([coat(a,z,1.1),coat(a,z+4,1.1)],.44,false,5)
}
group='Helm'
line('Vervelles','Gold')
for(let j=0;j<=30;j++){
 let a=1.02+j*(T-2.04)/30
 orb(skull(a,2,2),[2.8,2.8,2.8])
}
line('Lacing','Leather')
arc(u=>skull(1.02+u*(T-2.04),2,.5),90,1.55,false)
for(let s of [-1,1]){
 line('Visor brass pins','Gold')
 for(let j=0;j<5;j++)orb(visor(s*(1.17+j*.066),1678,1.2),[2,2,2])
}
let count=0
for(let [name,p] of Object.entries(parts)){
 let m=D.meshes.new(name),o=D.objects.new(name,m);C.collection.objects.link(o)
 let positions=new Float32Array(p.v.map(x=>x*.001))
 await bulk.mesh_upload({object:o.name,positions,face_vertices:new Int32Array(p.f),face_sizes:new Int32Array(p.n)})
 count+=p.v.length/3
}
await ba.session.save({path:params.path,copy:true})
return [count,Object.keys(parts).length]
