// Gesture study only. Coordinates in mm, +Y up, +Z towards the mandibles.
// Rays are integrated by arc length. Their tips are never hinged.
const rad=Math.PI/180, {sin,cos,exp,PI}=Math;
const smooth=(a,b,t)=>{const u=Math.max(0,Math.min(1,(t-a)/(b-a)));return u*u*(3-2*u)};
const bell=(t,c,r)=>exp(-((t-c)**2)/(r*r));
const span=32, rows=64, cols=span*3+1;
function design(length=308){
 const knots=[[-.50,.395,1.10],[-.42,.54,1.9],[-.29,.74,1.36],[-.15,.915,.82],[0,1,.04],
  [.085,.904,-1.15],[.28,.738,-.6],[.51,.635,0],[.65,.704,.67],[.82,.826,.42],[1,.93,0],
  [1.18,.78,-.77],[1.38,.63,-.44],[1.53,.59,0],[1.75,.682,.43],[1.90,.74,.36],[2,.789,0],
  [2.16,.672,-.52],[2.31,.565,-.85],[2.425,.461,-1.12],[2.50,.37,-1.30]];
 function edge(v){
   let i=1;while(knots[i][0]<v)i++;
   const [a,x,dx]=knots[i-1],[b,y,dy]=knots[i],t=(v-a)/(b-a);
   return (1-t)**2*((1+2*t)*x+t*(b-a)*dx)+t*t*((3-2*t)*y+(t-1)*(b-a)*dy);
 }
 const uv=[],f=[],params=[];
 for(let j=0;j<cols;j++){
   const v=j/span-.5, reach=edge(v)*length;
   const count=Math.ceil(rows*reach/length);
   params.push({v,reach,count});
   for(let i=0;i<=rows;i++)uv.push(Math.min(i/rows,reach/length),j/(cols-1));
   if(j){
     const n=j*(rows+1),m=n-rows-1,a=params[j-1].count;
     for(let i=1;i<=Math.max(a,count);i++){
       if(i<=a)f.push(m+i-1,n+Math.min(i,count),m+i);
       if(i>1 && i<=count)f.push(m+Math.min(i-1,a),n+i-1,n+i);
     }
   }
 }
 return {length,uv,f,params,rows,cols,span};
}
// A single gesture from rest to an open wing, a testing beat, then settling.
// The sides share a rest pose, with a small, transient lead on the left.
function motion(t,side){
 const a=t-.009*(side<0);
 const open=smooth(.164,.388,a), tuck=smooth(.575,.853,a);
 const free=open-tuck;
 const lid=23*(smooth(.058,.234,a)-smooth(.781,.955,a))
          +3*bell(a,.26,.061)+10*bell(a,.369,.057)+3*bell(a,.514,.064)+2*bell(a,.737,.071);
 const lift=bell(a,.36,.076)-.51*bell(a,.439,.043)+.44*bell(a,.506,.053)-.2*bell(a,.58,.04);
 const press=bell(a,.118,.053)+.73*bell(a,.809,.061);
 return {a,open,tuck,free,lid,lift,press};
}
function sample(d,t,side=1,p=new Float32Array(d.uv.length/2*3)){
 const state=motion(t,side),{a,free}=state;
 let k=0;
 for(const {v,reach,count} of d.params){
   let x=47,y=78,z=80;
   const cell=Math.abs(v-Math.round(v))*2;
   const valley=cell*.8+.1*(1-cos(PI*cell));
   for(let i=0;i<=rows;i++){
     if(i&&i<=count){
       const ds=Math.min(d.length/rows,reach-(i-1)*d.length/rows);
       const r=(i-1)/rows+ds*.5/d.length;
       const s=a-r*.022-.005*v*smooth(.28,.65,r);
       const fan=smooth(.197,.359,s)-smooth(.570,.813,s);
       const turn=smooth(.155,.366,s)-smooth(.595,.816,s);
       const swing=smooth(.066,.37,r);
       const up=bell(s,.354,.065)-.66*bell(s,.429,.043)+.48*bell(s,.49,.044)-.23*bell(s,.55,.04);
       const base=42-38*swing-9*bell(r,.94,.18);
       const spread=6+24*fan;
       const yaw=(85+(1-v)*5.5)*(1-turn)+turn*base
           +turn*((1-v)*spread*(.27+.73*swing)+4*sin(PI*r*1.35+v)*swing)
           +4*bell(s,.33,.06)-6*bell(s,.635,.066);
       const stow=(15*cos(PI*r)-4*r)*308/d.length;
       const pitch=stow*(1-free)+free*(1+swing*(11-12*v+7*sin(r*PI*1.5)-22*smooth(.67,1,r)
          +30*up*smooth(.28,.55,r)+11*(1-v)*smooth(.56,.74,r)))
          -valley*(1.9+10.2*Math.sqrt(Math.max(0,1-fan*fan)))*(.4+.6*smooth(0,.3,r))
          +7.2*bell(s,.68,.069)*swing;
       const horiz=ds*cos(rad*pitch);
       x+=horiz*cos(rad*yaw);y+=ds*sin(rad*pitch);z-=horiz*sin(rad*yaw);
     }
     p[k++]=x;p[k++]=y;p[k++]=z;
   }
 }
 return {p,...state};
}
// Both proposals keep the front of the carapace. Only its back grows.
const posterior=(z,length)=>z-(length-308)*smooth(15,-220,z);
module.exports={design,motion,sample,posterior,smooth};
