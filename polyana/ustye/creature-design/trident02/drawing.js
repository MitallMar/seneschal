/* Two-dimensional projection plates for a concept study. No 3D assets or raster warping. */
const Draw=(()=>{
 const {sin,cos,arm,root,caseWidth}=Fold;
 const n=v=>Number(v.toFixed(2)),pt=([x,y])=>n(x)+','+n(y);
 function path(d,fill='none',stroke='none',w=1,extra=''){
   return '<path d="'+d+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+w+'" '+extra+'/>';
 }
 const line=(arr,c,w,more='')=>path('M'+arr.map(pt).join('L'),'none',c,w,more);
 const dot=(x,y,r,c,s='none',w=1)=>'<circle cx="'+n(x)+'" cy="'+n(y)+'" r="'+r+'" fill="'+c+'" stroke="'+s+'" stroke-width="'+w+'"/>';
 const g=(v,transform='',extra='')=>'<g transform="'+transform+'" '+extra+'>'+v+'</g>';
 const grad=id=>'url(#tr-'+id+')';
 const xform=(p,d)=>[p[0],-p[1]-p[2]*d];
 const poly=(ps,f,s='none',w=1,attr='')=>path('M'+ps.map(pt).join('L')+'Z',f,s,w,attr);
 function mirror(a){return g(a,'scale(-1 1)')+a}
 function defs(){
   const list={
    shell:['#121d2b','#3e5264','#6f818c','#344455','#1c2633','#393b44'],
    hood:['#18232e','#364759','#637480','#263442','#182430'],
    horn:['#422b25','#b37338','#d79550','#925127','#562e22','#2a1c19'],
    bone:['#141820','#5e6263','#ad906a','#4d443d','#252633'],
    pit:['#151c25','#303338','#494239','#1b2025'],
    foil:['#a84c18','#f9a53e','#ffe098','#ffbc52','#c55512'],
    ember:['#883313','#d46319','#f2a74e','#c05418','#8e3915'],
    red:['#301a19','#bd4122','#de6836','#701a15','#291714']
   };
   return '<defs>'+Object.entries(list).map(([k,cs])=>'<linearGradient id="tr-'+k+'" x2="'+(['foil','ember'].includes(k)?'0':'1')+'" y2="'+(['foil','ember'].includes(k)?'1':'0')+'">'+cs.map((c,i)=>'<stop offset="'+i/(cs.length-1)+'" stop-color="'+c+'"/>').join('')+'</linearGradient>').join('')+'</defs>';
 }
 function leg(x,y,angle,size){
   let a=path('M-3 -10 Q19 -14 42 -7 L45 1 Q33 12 1 11 Z',grad('bone'),'#282327',3);
   a+=dot(42,-3,10,grad('horn'),'#2d2424',3);
   a+=path('M39 -9 Q64 -17 78 -3 L82 13 L72 18 Q61 3 39 5 Z',grad('bone'),'#1e2026',3);
   a+=path('M71 12 Q87 5 88 17 Q88 42 61 47 Q77 34 71 12',grad('horn'),'#241d1c',3);
   a+=path('M45 -7 Q64 -9 72 -2','none','#dac49b',2);
   return g(a,'translate('+x+' '+y+') rotate('+angle+') scale('+size+')');
 }
 function body(){
   let a=leg(113,-115,-34,1.10)+leg(112,-42,6,1.13)+leg(101,65,21,1.08);
   a+=path('M0 -347 Q69 -345 108 -278 Q154 -204 143 -87 Q140 -13 104 66 L0 105',grad('pit'),'#1a1b22',4);
   a+=path('M0 -334 C63 -327 141 -250 136 -120 Q134 -27 92 43 L0 36',grad('hood'),'#775737',3);
   a+=path('M3 -337 C69 -329 135 -242 135 -132 Q132 -38 90 -7 L4 -3Z',grad('pit'),'#0c1820',4);
   for(let j=0;j<8;j++){
    const u=35+34*j,x=caseWidth(u)*.87;
    a+=path('M5 '+(-u)+' Q'+x*.62+' '+(-u-15)+' '+x+' '+(-u+3),'none','#9f8966',1.8,'opacity=".36"');
   }
   a+=path('M0 -342 L7 -315 L9 -44 L0 0',grad('bone'),'#23242b',2);
   return mirror(a);
 }
 function head(){
   let a=path('M0 -39 C78 -46 130 -5 134 72 Q116 127 72 147 L0 160',grad('hood'),'#131a23',4);
   a+=path('M1 78 Q69 19 124 59 C125 120 80 157 12 147Z','#161822','#3e3025',3);
   a+=path('M0 128 L20 121 L10 178 L0 159','#5b4632','#151719',2);
   a+=path('M70 95 C126 91 122 163 75 182 Q44 192 6 182 L26 163 Q56 167 57 143 Q57 130 40 127 Z',grad('horn'),'#2d1f1b',4);
   a+=path('M10 181 Q57 191 77 176 M25 164 Q70 166 53 130','none','#eab572',2.4);
   a+=path('M76 101 Q105 100 110 124 Q76 106 54 130Z',grad('bone'),'#3b2a23',3);
   for(const [x,y,r] of [[47,91,16],[82,73,11]]){
    a+=dot(x,y,r+5,'#2c2020','#72553e',2.5)+dot(x,y,r,grad('red'),'#170e10',3);
    a+=dot(x+1,y,r*.54,'#2c1413')+dot(x-3,y-5,r*.22,'#fff0c1');
   }
   a+=path('M0 -46 Q80 -61 118 -6 Q147 26 151 69 Q118 50 91 52 Q49 55 0 124',grad('hood'),'#182332',4);
   a+=path('M0 119 Q50 51 91 49 Q125 49 150 66','none','#b79261',3);
   a+=path('M4 -44 Q59 -47 102 -20 L51 3 L6 92Z','#9bb0b7','none',1,'opacity=".25"');
   a+=path('M8 106 L49 6 L108 -13 L82 26 L102 34 Q52 38 8 106','#bcc9c3','none',1,'opacity=".17"');
   a+=path('M20 6 L29 19 L53 0 L41 -2Z M84 21 L96 14 L115 36 L97 26Z','#d4b68f','none',1,'opacity=".37"');
   return g(mirror(a)+path('M0 -42 L5 7 L0 109 L-5 7Z','#94a1a1','none',1,'opacity=".5"'),'translate(0 26) scale(.91 .94)');
 }
 function cover(p,ghost,depth){
   // Foreshortening of a hard cap. Opening is an illustrative view, not a clearance test.
   const a=p.lid*71,ds=cos(a)+depth*sin(a);
   let rim=[];
   for(let i=0;i<=64;i++){let u=347*i/64;rim.push([caseWidth(u),-u])}
   let shape='M0 4 L'+rim.map(pt).join('L')+' L0 4Z';
   let value=path(shape,grad('shell'),'#141f2b',4);
   value+=line(rim.map(([x,y])=>[x*.98,y+1]),'#c6a26b',3);
   value+=path('M8 -2 Q14 -170 5 -334 M14 -7 Q52 -172 19 -334','none','#c4c6bf',2.4,'opacity=".35"');
   value+=path('M27 -17 Q57 -112 39 -319 Q69 -297 80 -257 L63 -227 L81 -178 L55 -136Z','#c6d5dc','none',1,'opacity=".22"');
   value+=path('M117 -37 Q158 -192 90 -296 Q132 -211 100 -36Z','#101b29','none',1,'opacity=".44"');
   let flecks='';
   for(let i=0;i<47;i++){
     const u=18+(i*79)%285,x=12+(caseWidth(u)-30)*((i*37)%57)/57;
     flecks+=path('M'+x+' '+(-u)+'l6 -9 5 2 -3 9Z',i%3?'#dce4df':'#cc9f6b','none',1,'opacity="'+(.04+.045*(i%4))+'"');
   }
   value+=flecks;
   value+=path('M0 3 Q46 -10 110 2','none','#e0c599',4);
   const sh=p.lid*.12;
   const tr='matrix('+(1-.2*p.lid)+' 0 '+(-sh)+' '+ds+' '+(1+p.lid*8)+' -3)';
   const pane=g(value,tr,ghost?'opacity="'+(1-.87*Number(ghost))+'"':'');
   const outline=ghost?g(path(shape,'none','#526463',2.6,'stroke-dasharray="9 6"'),tr,'opacity="'+Number(ghost)+'"'):'';
   return mirror(pane+outline);
 }
 const shade=['#13665e','#6b40a5','#795a19'];
 function ray(b,depth,marks){
   const a=b.a,both=b.a+b.b;
   const P=(d,y=0)=>xform(b.point(d,y),depth);
   function part(lo,hi,distal){
     const left=[],right=[],v=[];
     for(let i=0;i<=34;i++){
       let d=mixD(lo,hi,i/34),w=b.width(d);
       left.push(P(d,w));right.push(P(d,-w));v.push(P(d,-w*.68));
     }
     let k=poly([...left,...right.slice().reverse()],grad(distal&&b.bend>30?'ember':'foil'),'#a55021',1.85);
     const z=1.5+3*(1-lo/both);
     k+=line(right,'#3b3028',z)+line(v,'#ffe7a9',1.4,'opacity=".83"');
     for(let i=5;i<33;i+=5){
       let d=mixD(lo,hi,i/34),f=mixD(lo,hi,(i-5)/34);
       k+=line([P(f,-.76*b.width(f)),P(d,.76*b.width(d))],'#a3541b',1.3,'opacity=".42"');
       k+=line([P(f,-.64*b.width(f)),P(d,.15*b.width(d))],'#fff4c9',1.3,'opacity=".65"');
     }
     if(distal&&b.bend>20)k+=line(left,'#8e3919',2.1);
     return k;
   }
   let v=part(0,a,false);
   v+=line([P(0),P(a*.17,-.55*b.width(a*.17)),P(a*.32,-b.width(a*.32))],'#373034',6);
   if(b.b){
     if(marks){
       const end=b.point(both),start=b.point(a);
       if(b.bend>14 && b.bend<164){
         const projected=[end[0],-end[1]];
         v+=line([projected,xform(end,depth)],shade[b.id-1],2,'stroke-dasharray="6 6"');
         v+=dot(...projected,3,'#c8af84');
       }
     }
     v+=part(a,both,true);
     v+=line([P(a,-b.width(a)),P(a,b.width(a))],'#75381d',2.2);
     if(marks)v+=dot(...P(a),7,shade[b.id-1],'#fff3d4',2.4);
   }
   if(marks)v+=dot(...P(both),5.5,'#fef8e8',shade[b.id-1],2.7);
   return v;
 }
 const mixD=Fold.mix;
 function wing(p,depth,marks){
   let v=path('M36 -16 L56 -13 L56 13 L36 16Z',grad('bone'));
   const pt0=[root,0],pt1=[p.wrist[0],-p.wrist[1]];
   v+=line([pt0,pt1],'#2a2a2d',32)+line([pt0,pt1],'#7a7772',22)+line([pt0,pt1],'#343f4e',16);
   v+=dot(...pt0,17,grad('bone'),'#282224',3);
   for(const b of p.blades.slice().reverse()){
     v+=ray(b,depth,marks);
     v+=dot(...xform(b.base,0),6.4,grad('horn'),'#2b1d1b',2);
   }
   return v;
 }
 function main(p,opt={}){
   const d=opt.depth??.34;
   const v=body()+mirror(wing(p,d,opt.marks))+cover(p,opt.ghost,d)+head();
   return v;
 }
 function side(b,marks=true){
   const h=b.tip[2], x=b.a+b.b*cos(b.bend);
   let v='';
   if(b.b&&marks){
     v+=path('M'+(b.a+b.b)+' 0 A'+b.b+' '+b.b+' 0 0 0 '+(b.a-b.b)+' 0','none','#b2a18c',2,'stroke-dasharray="6 5"');
     v+=line([[b.a,-b.b],[b.a,0]],'#c9b9a2',1.4,'stroke-dasharray="4 4"');
     v+=line([[0,0],[b.a+b.b+6,0]],'#8f8c7e',1.8,'stroke-dasharray="4 4"');
   }
   v+=path('M-50 -7Q-23 -21 0 -7L0 6 Q-25 16 -50 7Z',grad('bone'),'#3e342c',2);
   v+=path('M0 0 Q'+.44*b.a+' -8 '+b.a+' 0 Q'+.65*b.a+' 14 0 0Z',grad('foil'),'#5b402a',2.5);
   v+=dot(0,0,9,grad('bone'),'#4b382d',2);
   if(b.b){
      v+=g(path('M0 0 Q'+b.b*.54+' -9 '+b.b+' 0 Q'+b.b*.47+' 5 0 0Z',grad('ember'),'#79351e',2.7),'translate('+b.a+' 0) rotate('+(-b.bend)+')');
      v+=dot(b.a,0,7.3,shade[b.id-1],'#fcf5e1',2);
      v+=dot(x,-h,5.6,'#fff6de',shade[b.id-1],2.5);
   }
   return v;
 }
 return {main,defs,side,shade};
})();
if(typeof module!=='undefined')module.exports=Draw;
