using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
public static class Layout {
 static Graphics g;
 static int view;
 static int dark=0x202822,rim=0xc4b988,cap=0x566961,joint=0x263839,arm=0x526460,light=0xb3ba9a;
 static Brush br(int c){return new SolidBrush(Color.FromArgb(255,c>>16,(c>>8)&255,c&255));}
 static Pen pen=new Pen(br(dark),4){LineJoin=LineJoin.Round};
 static void disc(int c,int x,int z,int a,int b,bool stroke=true){
 g.FillEllipse(br(c),x-a,z-b,a*2,b*2);if(stroke) g.DrawEllipse(pen,x-a,z-b,a*2,b*2);}
 static void poly(int c,params int[] pts){
 var p=new Point[pts.Length/2];for(int i=0;i<p.Length;i++) p[i]=new Point(pts[2*i],pts[2*i+1]);
 g.FillPolygon(br(c),p);g.DrawPolygon(pen,p);}
 static int X(int x,int y){return view==1?x:view==2?y:view==3?-x:-y;}
 static int R(double v){return (int)Math.Round(v);}
 static void Link(int c,int x,int z,int xx,int zz,int a,int b){
 double ang=Math.Atan2(zz-z,xx-x),len=Math.Sqrt((xx-x)*(xx-x)+(zz-z)*(zz-z));
 var st=g.Save();g.TranslateTransform(x,z);g.RotateTransform((float)(ang*180/Math.PI));
 int L=R(len);
 poly(c,4,-a/2,L/5,-a,L-7,-b,L,0,L-8,b,L/4,a,4,a/2);
 g.Restore(st);}
 static void legs(int s){
 int[] feet={710,820,800,650}, ys={-390,-140,180,420}, roots={-190,-70,70,190}, knees={524,657,609,465}, hs={318,307,280,254};
 for(int h=0;h<4;h++){
 int i=view==1?3-h:h;
 int k=X(s*knees[i],R(ys[i]*.69)), f=X(s*feet[i],ys[i]), u=X(s*280,roots[i]),j=X(s*(R(feet[i]*.75+knees[i]*.25)),R(ys[i]*.91)),z=hs[i];
 disc(joint,k,z,40,40);
 Link(arm,u,200,k,z,47,38);
 Link(cap,k,z,j,105,38,28);
 disc(joint,j,105,26,24);
 Link(arm,j,110,f,5,21,3);}}
 static void eye(int x){
 disc(dark,x,337,29,26);disc(0x140f0b,x,343,21,22);
 disc(rim,x-8,350,5,4,false);}
 static void carapace(){
 bool fb=view%2==1;
 int w=fb?435:320;
 disc(joint,0,234,w-76,105);
 if(fb){
 for(int i=-2;i<=2;i++)disc(arm,i*95,222,63,59);
 poly(cap,-435,302,-385,375,-273,403,-140,443,6,460,182,436,312,391,403,355,435,292,350,262,0,256,-362,269);
 poly(rim,-429,302,-225,310,0,296,210,310,428,297,409,273,0,269,-410,277);
 if(view==1){disc(0xd3c79c,-124,399,39,12,false);disc(0xd3c79c,99,408,25,11,false);
 eye(-200);eye(200);
 poly(joint,-103,263,104,263,76,164,1,147,-77,163);
 for(int i=-1;i<=1;i+=2)Link(arm,i*81,224,i*16,178,24,16);
 }else{
 poly(0x3c5451,-265,313,-125,374,130,375,271,315,198,294,-173,294);
 poly(rim,-131,202,130,202,90,166,0,141,-87,166);}}
 else{
 int d=view==2?1:-1;g.ScaleTransform(d,1);
 poly(cap,-320,305,-270,365,-128,430,10,460,143,424,245,391,320,301,245,259,0,248,-296,267);
 poly(rim,-315,312,-200,306,25,283,312,303,296,278,12,256,-299,279);
 disc(0xd3c79c,-182,369,view==2?25:38,10,false);
 eye(-330);
 g.ScaleTransform(d,1);
 }}
 static void hook(){
 int root=X(-250,-235),pivot=X(-480,-320),wrist=X(-610,-370);
 disc(joint,pivot,240,54,54);Link(arm,root,210,pivot,240,48,44);
 Link(arm,pivot,240,wrist,660,43,33);disc(joint,wrist,660,37,35);
 var st=g.Save();g.TranslateTransform(wrist,660);
 g.ScaleTransform(view==1||view==4?1:-1,1);
 poly(arm,-32,-12,-64,52,-54,125,1,180,66,188,128,165,155,138,178,78,144,106,108,124,62,132,27,118,7,85,11,45,43,31,34,-1,-1,-22);
 poly(rim,5,10,49,38,77,24,124,36,151,35,182,0,131,12,114,-1,50,-25,19,-22);
 disc(joint,26,10,15,14);
 g.Restore(st);}
 static void chela(int s){ if(s==-1){hook();return;}
 bool big=s==-1;
 var st=g.Save();
 int v=big?160:222; int u=X(s*260,-218),k=X(s*480,-320),p=X(s*465,-474);
 disc(joint,k,240,46,43);Link(arm,u,210,k,240,49,42);Link(arm,k,240,p,v,40,46);
 if(view%2==1){
 g.TranslateTransform(p,v);g.ScaleTransform((view==1?1:-1)*s,1);
 if(!big){g.ScaleTransform(.66f,.65f);}
 poly(big?light:arm,53,64,100,24,91,-45,53,-76,-124,-80,-185,-67,-144,-50,-118,-41,-89,-43,-55,-28,-35,-16,-41,10,0,52);
 poly(big?rim:arm,-8,44,-62,61,-122,37,-187,-9,-151,-8,-114,2,-86,-5,-26,-5);
 }else{
 g.TranslateTransform(p,v);g.ScaleTransform(view==2?1:-1,1);
 if(!big)g.ScaleTransform(.62f,.60f);
 poly(big?light:arm,81,39,50,-51,0,-80,-190,-80,-205,-61,-157,-41,-137,-44,-104,-24,-84,-28,-48,-1,-64,28,5,61);
 poly(big?rim:arm,15,48,-59,65,-143,32,-185,-3,-132,4,-106,-4,-57,8,-20,4);}
 g.Restore(st);}
 public static void Render(string dir){
 for(view=1;view<=4;view++){
 using var bmp=new Bitmap(1792,1194);
 g=Graphics.FromImage(bmp);g.SmoothingMode=SmoothingMode.AntiAlias;g.Clear(Color.White);
 g.TranslateTransform(896,1020);g.ScaleTransform(1,-1);
 if(view==3){chela(-1);chela(1);}
 if(view%2==1){legs(-1);legs(1);carapace();}
 else{int s=view==2?1:-1;legs(-s);chela(-s);carapace();legs(s);chela(s);}
 if(view==1){chela(-1);chela(1);}
 g.Dispose();bmp.Save(dir+"/"+view+".png",ImageFormat.Png);
 }}}
