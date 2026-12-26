using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
public static class Layout {
 static Graphics g;
 static int view;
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

 static int coat=0x5c3928,shade=0x422c26,cheek=0x9e663d,nose=0x261e1b,tooth=0xb65a24,paddle=0x383133;
 static void face(){
 for(int s=-1;s<2;s+=2){disc(shade,s*141,371,39,42);disc(ear,s*141,369,29,30);}
 shape(coat,-182,222,-148,331,-101,368,-18,387,93,371,147,325,184,222,128,157,24,124,-114,144);
 disc(shade,0,158,88,45);
 for(int s=-1;s<2;s+=2){
 disc(eye,s*102,289,16,15);disc(0xe4c498,s*102-3,296,4,4,false);
 disc(cheek,s*55,191,82,50,false);
 poly(tooth,s*2,149,s*28,148,s*23,108,s*1,109);}
 disc(nose,0,211,60,35);}
 static void tail(){
 shape(paddle,-51,202,-85,173,-127,104,-133,48,-90,26,0,15,99,26,134,54,121,117,74,185,42,207);
 for(int i=1;i<6;i++)line(dark,3,-95,i*22+14,-5,i*22,94,i*22+14);}
 static void foot(int u,bool back,bool hind){
 shape(hind?shade:coat,u-25,139,u+22,133,u+20,42,u+7,27,u-18,29);
 disc(nose,u,28,21,24);
 if(!back)for(int j=-2;j<3;j++)disc(shade,u+j*9,13,5,11);}
 static void front(bool back){
 if(!back)tail();
 for(int s=-1;s<2;s+=2){foot(s*142,back,false);foot(s*197,back,true);}
 shape(coat,-249,242,-238,345,-197,453,-117,515,31,530,150,500,219,420,249,284,218,118,121,86,-81,78,-202,103);
 for(int s=-1;s<2;s+=2){
 disc(shade,s*197,191,77,121,false);
 if(!back)disc(coat,s*141,142,48,75,false);}
 if(back)tail();else face();}
 static void side(bool mirror){
 g.ScaleTransform(mirror?-1:1,1);
 shape(paddle,489,223,609,178,714,110,848,84,1089,39,1060,15,832,35,692,59,546,104);
 shape(coat,-413,241,-321,386,-173,478,-71,508,152,529,307,513,470,429,550,288,517,152,325,87,27,73,-178,91,-380,139);
 shape(shade,141,281,242,400,381,420,483,308,470,199,391,91,334,48,294,46,287,100,168,158);
 shape(shade,-311,318,-232,341,-152,233,-194,133,-264,55,-306,50,-265,175);
 shape(nose,169,10,254,36,320,49,363,71,364,31,330,9,230,3);
 shape(nose,-359,10,-323,32,-278,59,-239,32,-258,6);
 shape(coat,-582,183,-545,285,-443,351,-325,375,-231,307,-241,206,-334,148,-501,139);
 poly(tooth,-575,148,-528,146,-539,106,-565,106);
 disc(cheek,-499,184,101,47,false);disc(nose,-582,214,29,26);
 disc(eye,-457,289,16,15);disc(0xe4c498,-461,296,4,4,false);
 disc(shade,-319,372,38,43);disc(ear,-326,372,27,30);}
 public static void Render(string dir){for(view=1;view<=4;view++){
 bool fb=view%2==1;
 using var bmp=new Bitmap(fb?1280:1920,fb?1280:960);
 g=Graphics.FromImage(bmp);g.SmoothingMode=SmoothingMode.AntiAlias;g.Clear(Color.White);
 if(fb){g.TranslateTransform(640,1170);g.ScaleTransform(2f,-2f);front(view==3);}
 else{g.TranslateTransform(view==2?720:1200,746);g.ScaleTransform(1,-1);side(view==4);}
 g.Dispose();bmp.Save(dir+"/"+view+".png",ImageFormat.Png);
 }}}
