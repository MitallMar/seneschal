// Vesper's gallery. Static theatrical props and an oak display.
function box(name,mat,x,y,z,w,d,h,angle=0){
 use(name,mat,'block')
 grid(4,1,(u,v,i)=>{let a=w*(i<2?-.5:.5),b=h*(v-.5)
 return [x+a*cos(angle)+b*sin(angle),y+d*(i===0||i===3?-.5:.5),z+b*cos(angle)-a*sin(angle)]},true,true)
}
function relief(name,mat,x,y,z,pts,d=4){
 use(name,mat,'block')
 grid(pts.length,1,(u,v,i)=>[x+pts[i][0],y+(v-.5)*d,z+pts[i][1]],true,true)
}
function star(x,y,z,r,mat='Bright'){
 relief('Estoil',mat,x,y,z,seq(16,i=>{let k=i%2?r*.32:r*(i%4?.77:1);return [sin(i*P/8)*k,cos(i*P/8)*k]}),3)
}
function bead(x,y,z,r=5,mat='Gold'){
 line('Nail heads',mat);orb([x,y,z],[r,r*.68,r],12,7)
}
function medallion(x,y,z,r){
 line('Sunburst','Gold');orb([x,y,z],[r,6,r],32,16)
 line('Recess','Dark');orb([x,y-4,z],[r*.79,4,r*.79],32,16)
 star(x,y-9,z,r*.72)
 bead(x,y-12,z,r*.18,'Garnet')
}
group='01 Frame'
for(let s of [-1,1]){
 let x=690*s
 box('Sledge','Beam',x,0,50,118,570,94)
 box('Foot','Oak',x,0,106,108,173,55)
 box('Post','Oak',x,0,721,86,92,1226)
 for(let z of [166,1062,1269]){
 box('Bands','Iron',x,0,z,92,99,49)
 for(let t of [-1,1])bead(x+24*t,-51,z,6)
 }
 for(let a of [-1,1]){
 box('Shoes','Iron',x,223*a,51,123,49,98)
 line('Shoe nails','Gold');orb([x,223*a,101],[7,7,3])
 }
 box('Cap','Oak',x,0,1325,110,111,42)
 box('Cap moulding','Gold',x,0,1344,116,117,6)
 lathe('Finial',[[1346,41,41,x],[1354,40,40,x],[1369,23,23,x],[1380,29,29,x],[1410,35,35,x],[1434,22,22,x],[1461,2,2,x]],'Oak',null,8,'solid')
 relief('Spandrel','Beam',s*648,4,980,[[0,5],[-s*172,5],[-s*111,-14],[-s*64,-44],[-s*27,-90],[0,-171]],50)
 line('Scroll','Iron');arc(t=>[s*(648-156*t*t),-26,980-156*(1-t)**2],40,6,false)
 for(let t of [-1,1]){
 line('Foot scroll','Iron')
 arc(u=>[x, t*(40+154*u*u),97+183*(1-u)**2],24,13,false)
 }
 for(let z of [264,1146]){
 box('Boss plate','Iron',x,-55,z,68,16,68,P/4)
 medallion(x,-69,z,29)
 }
 for(let t of [-1,1])box('Reed','Oak',x+t*31,-48,663,6,9,735)
}
for(let z of [210,280,1037,1130,1223])box('Rails','Beam',0,22,z,1316,68,z<500?68:90)
for(let z of [166,323,984,1274])box('Moulding','Beam',0,19,z,1324,104,17)
for(let z of [332,1290])box('Capping','Beam',0,18,z,1328,116,10)
for(let i=-3;i<=3;i++){
 let x=i*181
 for(let s of [-1,1]){
 line('Ogee','Oak')
 arc(t=>[x+s*83*(1-t*t),-20,1005+226*(t-.16*sin(2*P*t))],40,10,false)
 line('Gilt line','Gold')
 arc(t=>[x+s*83*(1-t*t),-30,1005+226*(t-.16*sin(2*P*t))],40,1.3,false)
 }
 line('Quatrefoil','Iron');arc(t=>{let r=40+9*cos(4*T*t);return [x+r*sin(T*t),-21,1140+r*cos(T*t)]},64,6)
 medallion(x,-25,1140,24)
}
for(let x of [-596,-470,-344,-218,-92,34,160,286,412,538]){
 box('Diamonds','Iron',x,-18,244,56,14,56,P/4);bead(x,-27,244,8)
}
function peg(x,z,d=152){
 line('Pegs','Iron');tube([[x,0,z],[x,-d,z],[x,-d-5,z+24]],10,false,16)
 line('Ends');orb([x,-d-5,z+24],[11,11,11])
}
for(let x of [-467,-177])peg(x,1034,147)
for(let x of [51,151])peg(x,1023,145)
for(let x of [290,345])peg(x,991,124)
for(let x of [452,540])peg(x,989,148)
for(let x of [101,317,496]){
 for(let t of [-1,1]){
 let a=x+t*(x===317?36:29)
 line('Keepers','Iron');tube([[a,-7,245],[a,-144,245],[a-6*t,-147,257]],8,false,14)
 bead(a-6*t,-148,257,9)
 }
}
group='02 Vesper shield'
for(let x of [-467,-177]){line('Suspension','Leather');arc(t=>[x,-148+68*cos(T*t),975+89*sin(T*t)],48,10)}
function sh(u,v,h=0){
 let w=301*(.013+.987*(1-(1-v)**3.1))**.81,x=u*w
 return [-318+x,-179-67*(1-(x/304)**2)-h,344+757*v+13*v*u*u]
}
use('Painted field','Lacquer','shield')
grid(100,90,(u,v)=>sh(2*u-1,v),false)
for(let s of [-1,1]){
 for(let [q,h,r,mat] of [[1,0,8,'Leather'],[.947,3,3,'Gold'],[.92,3,1.35,'Bright']]){
 line('Welts',mat);arc(t=>sh(q*s,t,h),106,r,false)
 }
 for(let i=1;i<=18;i++) {let p=sh(.98*s,i/19,6);bead(...p,4.4)}
}
for(let [v,r,m] of [[1,8,'Leather'],[.978,3,'Gold'],[.966,1.35,'Bright']]){
 line('Border',m);arc(t=>sh(t*2-1,v,3),80,r,false)
}
for(let i=0;i<15;i++)bead(...sh((i-7)/7.6,.994,8),4)
for(let [v,w] of [[.562,.012],[.49,.059],[.464,.013]]){
 use('Chevron','Ochre','decal')
 grid(96,8,(u,t)=>sh((u*2-1)*.92,v+w*t-.154*abs(2*u-1),3),false)
}
function field(x,z,d=5){return [-318+x,-179-67*(1-(x/304)**2)-d,z]}
function paintedStar(x,z,r){
 use('Stars','Gesso','decal')
 for(let j=0;j<16;j++){
 let point=i=>{let f=i%2?.32:i%4?.75:1;return [sin(i*P/8)*r*f,cos(i*P/8)*r*f]}
 grid(5,9,(u,v)=>{let [a,b]=mul(lerp(point(j),point(j+1),u),.003+.997*v);return field(x+a,z+b)},false)
 }}
paintedStar(0,967,56);paintedStar(0,590,75)
for(let s of [-1,1])paintedStar(s*180,890,69)
use('Moon','Gesso','decal')
grid(76,12,(u,v)=>{let a=(u-.5)*4.7,b=(u-.5)*3.14
 return field(100*((1-v)*sin(a)+v*.7115*sin(b)),893+100*(-(1-v)*cos(a)+v*(.702-.7115*cos(b))))},false)
for(let s of [-1,1]){
 line('Enarmes','Leather');arc(t=>[-318+s*125,-192+78*sin(P*t),660+250*t],40,13,false)
}

// Separate display silhouettes
group='03 Sword'
let x=101,y=-108
function axis(name,mat,x,y,rows,n=32){
 return lathe(name,rows.map(([z,w,d=w])=>[z,w,d,x,y]),mat,null,n,'solid')
}
use('Silver plane','Steel','facet')
let outline=[[144,1],[202,10],[520,18],[940,28],[1042,29]]
grid(12,4,(u,v,i,j)=>{let [z,w]=outline[j],a=[-1,-.82,-.22,0,.22,.82,1,.82,.22,0,-.22,-.82][i],d=[0,2,6,4,6,2,0,-2,-6,-4,-6,-2][i]
 return [x+a*w,y-d*min(1,w/14),z]},true,true)
for(let s of [-1,1]){
 line('Glint','Edge');arc(t=>[x+s*(5+19*t),y-2,210+819*t],40,.62,false)
}
relief('Quillons','Steel',x,y,1042,[[-120,-24],[-114,3],[-37,9],[-21,16],[21,16],[37,9],[114,3],[120,-24],[101,-20],[93,-10],[29,-9],[0,-25],[-29,-9],[-93,-10],[-101,-20]],30)
medallion(x,y-17,1041,19)
for(let s of [-1,1])bead(x+s*109,y-16,1034,6)
axis('Cord','Cord',x,y,[[1054,18,14],[1071,17,14],[1154,14,12],[1176,16,14]])
line('Winding','Leather');arc(t=>[x+(17-3*t)*sin(T*24*t),y-(14-2*t)*cos(T*24*t),1063+103*t],490,1.35,false)
for(let z of [1060,1169])axis('Collars','Gold',x,y,[[z-4,19],[z+4,19]])
line('Wheel','Steel');orb([x,y,1203],[37,21,37],48,24);medallion(x,y-18,1203,29)
group='04 Scabbard'
x=317
axis('Oxhide','Cord',x,y,[[108,5,5],[148,16,11],[540,24,14],[980,34,17],[1026,35,18]])
axis('Chape','Gold',x,y,[[102,3,3],[110,10,9],[142,18,13],[193,20,14]])
for(let z of [792,951,1014]){
 let w=z<900?34:38
 axis('Mounts','Gold',x,y,[[z-14,w,20],[z-10,w+1,21],[z+10,w+1,21],[z+14,w,20]])
 medallion(x,y-18,z,15)
}
for(let s of [-1,1]){
 line('Tooling','Ochre');arc(t=>[x+s*(10+14*t),y-12-4*t,196+807*t],60,1.2,false)
}
group='05 Raven'
x=496
axis('Ash','Oak',x,y,[[315,15],[380,17],[762,15],[1018,20]],20)
axis('Binding','Leather',x,y,[[323,19],[527,19]])
for(let z of [323,521,905,961,1032])axis('Collars','Gold',x,y,[[z-6,21],[z+6,21]])
line('Lacing','Cord');arc(t=>[x+19*sin(T*28*t),y-19*cos(T*28*t),332+180*t],540,1.55,false)
relief('Raven','Steel',x,y,1029,[[-104,-30],[-106,28],[-91,31],[-76,19],[-31,18],[-18,34],[20,35],[35,25],[70,19],[101,6],[129,-20],[149,-62],[115,-35],[88,-25],[61,-19],[24,-18],[15,-29],[-22,-29],[-34,-15],[-76,-17],[-93,-32]],43)
box('Poll','Dark',x-100,y,1028,16,52,65)
medallion(x,y-22,1029,24)
line('Line','Edge');arc(t=>[x+29+112*t,y-22,1036-55*t*t],24,1.7,false)
group='06 Purse'
x=-687;y=-159
line('Loop','Leather');arc(t=>[x+38*cos(T*t),y,878+101*sin(T*t)],64,9)
group='01 Frame';peg(x,960,180);group='06 Purse'
lathe('Bag',[[645,35,26,x,y],[651,85,41,x,y],[678,112,64,x,y],[738,110,66,x,y],[777,96,55,x,y],[801,79,43,x,y],[812,66,33,x,y]],'Leather',(p,a,j)=>{p[1]+=sin(a*14)*max(0,j-2)*1.6;return p},80,'solid')
use('Flap','Cord','flap')
function flap(u,v){return [x+u*(74+20*v),y-72+26*u*u+24*v*v,704+105*v+32*u*u*(1-v)]}
grid(44,18,(u,v)=>flap(2*u-1,v),false)
line('Piping','Ochre');arc(t=>flap(t*2-1,.04),48,1.3,false);medallion(x,y-74,721,14)
for(let i=0;i<5;i++)bead(x-48+i*24,y-49,800,4)
