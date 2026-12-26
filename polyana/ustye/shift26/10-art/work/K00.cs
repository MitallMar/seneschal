using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
public static class Layout {
 static Graphics g;

 public static int dark=0x342d2a, eye=0x181310,body=0x786f65,light=0xad9880,ear=0x5f463f,buff=0xd9bf9f,skin=0xa26b58,under=0x584f47;
 static Brush br(int c){return new SolidBrush(Color.FromArgb(255,c>>16,(c>>8)&255,c&255));}
 static Pen pen=new Pen(br(dark),2){LineJoin=LineJoin.Round};
 static void disc(int c,int x,int z,int a,int b,bool stroke=true){
 g.FillEllipse(br(c),x-a,z-b,a*2,b*2);if(stroke) g.DrawEllipse(pen,x-a,z-b,a*2,b*2);}
 static Point[] pts(int[] coords){
 var p=new Point[coords.Length/2];for(int i=0;i<p.Length;i++) p[i]=new Point(coords[2*i],coords[2*i+1]);return p;}
 static void poly(int c,params int[] coords){var p=pts(coords);g.FillPolygon(br(c),p);g.DrawPolygon(pen,p);}
 static void shape(int c,params int[] coords){var p=pts(coords);g.FillClosedCurve(br(c),p);g.DrawClosedCurve(pen,p);}
 static void line(int c,float w,params int[] coords){using var p=new Pen(br(c),w){StartCap=LineCap.Round,EndCap=LineCap.Round,LineJoin=LineJoin.Round};g.DrawCurve(p,pts(coords));}

 public static int v;
 static int joint,leg,elbow,core,rim,edge,stone,bright,mark;
 static double angle,el,scale,half,zh;
 static int R(double val){return (int)Math.Round(val);}
 static Point P(double x,double y,double z){
 return new Point(R(scale*(Math.Cos(angle)*x-Math.Sin(angle)*y)),R(scale*(Math.Sin(el)*(Math.Sin(angle)*x+Math.Cos(angle)*y)+Math.Cos(el)*z)));}
 static void blob(int c,Point p,int a,int b,bool stroke=true){disc(c,p.X,p.Y,a,b,stroke);}
 static void plaque(int c,params Point[] points){g.FillPolygon(br(c),points);g.DrawPolygon(pen,points);}
 static void limb(int c,Point a,Point b,int r0,int r1){
 var st=g.Save();g.TranslateTransform(a.X,a.Y);
 double dx=b.X-a.X,dy=b.Y-a.Y;
 int L=R(Math.Sqrt(dx*dx+dy*dy));g.RotateTransform((float)(180*Math.Atan2(dy,dx)/Math.PI));
 poly(c,-4,-r0/2,L/5,-r0,L*3/4,-r1,L,-r1/2,L,r1/2,L*3/4,r1,L/5,r0,-4,r0/2);
 g.Restore(st);}
 static int size(double sz){return R(scale*sz);}
 static void legset(int s){
 double[] x={.88,.994,.85,.39},y={-.32,.17,.63,.94},basey={-.23,-.063,.09,.264},kn={.671,.719,.542,.296},ky={-.23,.039,.334,.527},h={.62,.75,.73,.60};
 for(int i=3;i>=0;i--){
 if(s<0&&v>=2){x=new double[]{.855,.914,.742,.33};y=new double[]{-.17,.225,.685,.95};kn=new double[]{.666,.672,.475,.25};ky=new double[]{-.10,.096,.37,.513};}Point a=P(s*.27*half,basey[i]*half,zh*.35),b=P(s*kn[i]*half,ky[i]*half,zh*h[i]),
 c=P(s*(x[i]*.84+kn[i]*.16)*half,(y[i]*.77+ky[i]*.23)*half,zh*.245),
 d=P(s*x[i]*half,y[i]*half,3);
 int r=size(half*(v==4?.091:.074));
 blob(joint,b,r,r);limb(elbow,a,b,R(r*1.11),r-4);limb(leg,b,c,r-3,R(r*.81));
 blob(joint,c,R(r*.73),R(r*.67));Point dx=new Point(R(d.X-(d.X-c.X)*.48),R(d.Y-(d.Y-c.Y)*.48)-R(r*.96));limb(edge,c,dx,R(r*.56),2);
 }}
 static void bodyplate(){
 int n=12;
 var top=new Point[n];var bottom=new Point[n];var belt=new Point[n];
 for(int j=0;j<n;j++){double t=(15+30*j)*Math.PI/180;double x=Math.Cos(t)*half*.56,y=Math.Sin(t)*half*.484;
 top[j]=P(x*.70,y*.74,zh*(.895+.06*Math.Sin(3*t)));
 belt[j]=P(x,y,zh*.675);bottom[j]=P(x*.97,y*.96,zh*.39);}
 blob(core,P(0,0,zh*.39),size(.498*half),size(.398*half));
 plaque(leg,bottom);
 for(int j=6;j<12;j++){int k=(j+1)%n;plaque(j%2==0?leg:core,bottom[j],bottom[k],belt[k],belt[j]);}
 plaque(edge,belt);
 for(int j=0;j<n;j++){int k=(j+1)%n;plaque(j%3==0?rim:stone,belt[j],belt[k],top[k],top[j]);}
 plaque(stone,top);
 Point crest=P(-.04*half,.02*half,zh);
 plaque(rim,top[0],top[1],top[2],top[3],top[4],crest);
 if(v==3){var a=P(-.29*half,-.26*half,zh*.90);var b=P(.15*half,-.05*half,zh*.945);var c=P(-.12*half,.03*half,zh*.973);
 g.DrawLines(new Pen(br(joint),8),new[]{belt[7],a,b,c,top[3],belt[3]});}
 foreach(int s in new int[]{-1,1}){
 var p=P(s*.157*half,-.093*half,zh*.933);
 int w=size((s==-1?.091:.057)*half);
 shape(mark,p.X-w,p.Y-12,p.X-R(.3*w),p.Y+R(w*.4),p.X+w,p.Y+14,p.X+R(w*.2),p.Y-R(.37*w));
 var e=P(s*.19*half,-.44*half,zh*.505);
 blob(joint,e,size(.056*half),size(.036*half));blob(eye,e,size(.035*half),size(.023*half));blob(bright,new Point(e.X-10,e.Y+4),6,4,false);}
 }
 static void claw(int s){
 var a=P(.215*half*s,-.30*half,zh*.435);var b=P(.575*half*s,-.553*half,zh*.49);
 var c=P(.49*half*s,-.815*half,zh*.31);
 if(s<0&&v==2){b=P(-.646*half,-.72*half,zh*.46);c=P(-1.184*half,-.24*half,834);}
 if(s<0&&v==3){b=P(-.56*half,-.72*half,zh*.41);c=P(-1.138*half,-.31*half,1089);}
 if(v==4)c=P(.583*half*s,-.822*half,zh*.48);
 var t=size(half*(v==4?.13:s<0&&v==3?.115:.089));
 blob(joint,b,t,t);limb(leg,a,b,t,t-4);limb(elbow,b,c,t,t-5);blob(joint,c,t-5,t-5);
 var st=g.Save();g.TranslateTransform(c.X,c.Y);
 if(s<0&&v==2){
 float sz=(float)scale;g.ScaleTransform(sz,sz);
 poly(stone,-52,-42,-176,39,-209,215,-136,371,-5,451,184,464,352,353,404,206,364,151,284,261,175,310,64,302,-22,240,-57,144,31,77,51,2);
 poly(bright,7,67,92,102,211,89,346,28,424,-57,315,-21,224,-24,119,3,16,-56);
 disc(joint,39,22,32,31);}
 else if(s<0&&v==3){
 float sz=(float)scale;g.ScaleTransform(sz,sz);
 poly(leg,-190,-74,-421,88,-435,355,-252,529,114,558,321,462,318,104,224,-46,32,-145);
 poly(stone,-435,355,-252,529,114,558,321,462,144,302,-219,231);
 poly(edge,-435,355,-219,231,-202,-22,-415,86);
 poly(rim,-219,231,144,302,321,462,318,104,237,17,-202,-22);
 poly(bright,144,302,321,462,318,104,237,17);
 }
 else if(v==4){
 g.ResetTransform();g.TranslateTransform(800,800);g.ScaleTransform(1,-1);
 Point D(double x,double y,double z){return P(s*x*half,(y-.18)*half,z*zh);}
 plaque(elbow,D(.71,-.68,.36),D(.67,-1.03,.22),D(.025,-1.12,.14),D(.035,-.875,.60),D(.169,-.708,.84),D(.61,-.643,.81));
 plaque(bright,D(.72,-.74,.81),D(.561,-.98,.8),D(.03,-1.1,.71),D(.025,-.75,.95),D(.201,-.654,.97),D(.558,-.598,.96));
 plaque(edge,D(.72,-.74,.81),D(.58,-.986,.8),D(.03,-1.1,.71),D(.024,-1.123,.13),D(.358,-1.133,.09),D(.646,-1.075,.23));
 plaque(mark,D(.03,-1.1,.71),D(.024,-1.123,.13),D(.142,-1.13,.124),D(.123,-1.079,.712));}
 else{
 float sz=(float)(scale*(s<0?1.06:v==3?.75:.71));
 g.ScaleTransform(-s*sz,sz);g.RotateTransform(s<0?-40:8);
 poly(s<0?0xc68a48:leg,-85,41,-164,-81,-90,-213,102,-252,332,-222,476,-83,529,-28,373,-66,298,-34,221,-56,107,6,6,66);
 poly(s<0?0xd5a663:edge,-43,124,71,203,219,196,362,157,490,85,312,110,246,81,151,115,53,45,-54,34);}
 g.Restore(st);}
 public static void Render(string dir){
 for(v=1;v<=4;v++){
 angle=-24*Math.PI/180;el=51.5*Math.PI/180;half=new double[]{0,1240,1140,1425,1675}[v];zh=new double[]{0,690,630,980,1140}[v];
 scale=(v==2?575:v==3?512:632)/half;pen.Width=4;
 using var bmp=new Bitmap(1600,1600);g=Graphics.FromImage(bmp);g.SmoothingMode=SmoothingMode.AntiAlias;g.Clear(Color.White);
 g.TranslateTransform(v==2?900:v==3?948:800,800);g.ScaleTransform(1,-1);
 joint=0x251f1e;leg=v==2?0x435049:0x594434;elbow=v==2?0x31423e:0x77523e;core=0x382f2a;
 stone=new int[]{0,0x64594e,0x415e56,0x633832,0x5d5547}[v];rim=new int[]{0,0x816956,0x61776c,0x8c4c34,0x73644d}[v];
 mark=0xe6d6aa;edge=v==4?0xb99c71:0x937557;bright=v==4?0xe0c897:0xd9b877;
 legset(-1);legset(1);bodyplate();claw(-1);claw(1);
 g.Dispose(); bmp.Save(dir+"/"+v+".png",ImageFormat.Png);
 }}}
