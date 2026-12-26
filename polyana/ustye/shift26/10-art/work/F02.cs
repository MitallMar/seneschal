using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
public static class Layout {
 static Graphics g;
 static int view;
 static int dark=0x342d2a, eye=0x181310,body=0x786f65,light=0xad9880,ear=0x5f463f,buff=0xd9bf9f,skin=0xa26b58,under=0x584f47;
 static Brush br(int c){return new SolidBrush(Color.FromArgb(255,c>>16,(c>>8)&255,c&255));}
 static Pen pen=new Pen(br(dark),2){LineJoin=LineJoin.Round};
 static void disc(int c,int x,int z,int a,int b,bool stroke=true){
 g.FillEllipse(br(c),x-a,z-b,a*2,b*2);if(stroke) g.DrawEllipse(pen,x-a,z-b,a*2,b*2);}
 static Point[] pts(int[] coords){
 var p=new Point[coords.Length/2];for(int i=0;i<p.Length;i++) p[i]=new Point(coords[2*i],coords[2*i+1]);return p;}
 static void poly(int c,params int[] coords){var p=pts(coords);g.FillPolygon(br(c),p);g.DrawPolygon(pen,p);}
 static void shape(int c,params int[] coords){var p=pts(coords);g.FillClosedCurve(br(c),p);g.DrawClosedCurve(pen,p);}
 static void line(int c,float w,params int[] coords){using var p=new Pen(br(c),w){StartCap=LineCap.Round,EndCap=LineCap.Round,LineJoin=LineJoin.Round};g.DrawCurve(p,pts(coords));}

 static void tail(bool side){
 if(side){
 shape(under,264,151,302,157,360,117,430,72,500,35,517,25,469,23,409,45,344,80,286,105);
 shape(skin,462,52,510,31,557,23,597,27,600,22,578,14,546,12,490,20,461,32);}
 else{
 shape(under,-21,139,7,150,44,124,80,75,92,56,81,40,51,65,18,89,-8,103);
 shape(skin,75,67,108,52,122,35,135,26,135,20,117,22,101,38,77,44);}
 }
 static void hand(int u,bool front,bool hind){
 if(front){
 shape(hind?under:body,u-12,97,u+11,107,u+8,25,u-8,25);
 disc(skin,u,19,11,12);
 for(int j=-1;j<2;j++)disc(skin,u+j*6,9,4,8);}
 else{
 int d=hind?12:0;
 shape(skin,u-31-d,6,u-21-d,17,u+3,22,u+22+d,40,u+30+d,34,u+19,7);
 line(dark,2,u-36-d,6,u-26-d,8,u-13-d,8);}}
 static void face(){
 for(int s=-1;s<2;s+=2){
 disc(body,s*83,270,31,34);disc(ear,s*84,270,22,25);}
 shape(body,-106,153,-99,228,-63,276,0,292,66,273,102,224,106,155,74,118,0,102,-77,119);
 for(int s=-1;s<2;s+=2){
 disc(buff,s*55,138,49,35,false);disc(eye,s*61,213,13,14);
 disc(0xdac6a0,s*61-4,219,3,3,false);}
 g.TranslateTransform(0,-38);disc(ear,0,130,33,23);
 for(int s=-1;s<2;s+=2){
 poly(0xf0cd88,s*1,142,s*18,142,s*16,100,s*1,99);
 disc(0xbea68b,s*24,158,29,21,false);}
 shape(ear,-21,173,0,180,21,173,0,155);g.TranslateTransform(0,38);}
 static void front(bool back){
 int d=back?-1:1;
 g.ScaleTransform(d,1);
 if(!back)tail(false);
 for(int s=-1;s<2;s+=2){hand(s*108,true,true);hand(s*82,true,false);}
 if(back)for(int s=-1;s<2;s+=2){disc(body,s*83,270,31,34);}
 shape(body,-124,112,-118,202,-91,254,-29,306,30,306,93,252,117,202,124,112,83,60,0,54,-87,62);
 for(int s=-1;s<2;s+=2){disc(under,s*103,114,37,69,false);}
 if(back)tail(false);else face();}
 static void side(bool mirror){
 g.ScaleTransform(mirror?-1:1,1);
 tail(true);
 shape(body,-224,114,-229,201,-166,250,-72,271,25,301,126,309,234,279,288,231,296,141,264,88,187,68,91,54,-28,57,-140,76);
 shape(light,-184,137,-92,109,85,83,198,116,158,71,70,53,-107,75);
 shape(body,88,181,135,241,221,238,270,180,256,106,215,34,182,28,185,69,119,95);
 shape(body,-164,197,-112,205,-66,143,-83,107,-131,29,-157,30,-133,112);
 hand(-150,false,false);hand(176,false,true);
 shape(body,-325,118,-301,174,-256,256,-184,286,-129,268,-96,220,-109,157,-166,121,-245,88,-300,95);
 shape(buff,-323,103,-285,125,-221,120,-178,194,-133,195,-150,153,-216,92,-274,88);
 disc(body,-135,270,29,34);disc(ear,-139,269,20,25);
 disc(eye,-252,211,12,14);disc(0xdac6a0,-256,215,4,4,false);
 g.TranslateTransform(0,-44);poly(0xf0cd88,-312,139,-287,137,-297,102,-317,101);
 disc(light,-291,151,29,18,false);
 disc(ear,-323,165,10,9);
 }
 public static void Render(string dir){
 for(view=1;view<=4;view++){
 bool fb=view%2==1;
 using var bmp=new Bitmap(fb?1024:1792,fb?1024:896);
 g=Graphics.FromImage(bmp);g.SmoothingMode=SmoothingMode.AntiAlias;g.Clear(Color.White);
 if(fb){g.TranslateTransform(512,903);g.ScaleTransform(2.5f,-2.5f);front(view==3);}
 else{g.TranslateTransform(view==2?673:1119,710);g.ScaleTransform(1.7f,-1.7f);side(view==4);}
 g.Dispose();bmp.Save(dir+"/"+view+".png",ImageFormat.Png);
 }}}
