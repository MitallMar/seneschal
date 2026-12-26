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

 public static int hide=0x66505a,shade=0x422f3e,horn=0xbc8248,ridge=0x392e3c,bone=0xd4b489,nose=0x28232c,amber=0xecaa3f;
 static void foot(int x,bool fromBack){
 disc(ridge,x,42,45,38);
 if(!fromBack)for(int j=-1;j<2;j++){disc(nose,x+j*23,28,16,19);poly(bone,x+j*23-9,24,x+j*23+10,23,x+j*23+8,1,x+j*23-4,9);}
 else disc(nose,x,28,31,25);}
 static void pair(bool hind,bool back){
 for(int s=-1;s<2;s+=2){g.ScaleTransform(s,1);
 int x=hind?212:112;
 shape(hind?hide:shade,x-37,719,x+43,715,x+65,581,x+25,334,x+25,84,x-18,59,x-19,307,x-83,567);
 disc(hide,x,555,hind?77:62,142,false);
 disc(ridge,x,hind?179:345,38,47);foot(x,back);g.ScaleTransform(s,1);}}
 static void earFront(){
 for(int s=-1;s<2;s+=2){g.ScaleTransform(s,1);
 poly(ridge,79,837,198,1031,189,895,152,808);
 poly(shade,115,872,187,1002,161,891);
 g.ScaleTransform(s,1);}}
 static void face(){
 earFront();
 shape(hide,-145,799,-138,858,-44,914,65,913,152,840,120,727,73,605,3,571,-76,607);
 for(int s=-1;s<2;s+=2){g.ScaleTransform(s,1);
 poly(horn,3,875,48,914,139,845,122,802,61,837,23,826);
 poly(nose,48,791,135,826,107,771,74,763);
 disc(amber,87,795,18,11);
 poly(bone,84,654,43,639,57,554);g.ScaleTransform(s,1);}
 shape(ridge,-91,692,-54,758,61,756,92,688,46,646,-49,645);
 shape(nose,-72,723,0,749,67,718,46,685,0,669,-42,686);}
 static void front(bool back){
 if(back)earFront();
 if(back)pair(false,back);else pair(true,back);
 shape(hide,-187,578,-160,763,-39,883,141,799,191,612,114,421,-13,380,-134,445);
 for(int s=-1;s<2;s+=2){g.ScaleTransform(s,1);
 poly(horn,9,848,119,992,136,905,236,940,214,830,275,829,255,721,283,700,239,611,170,526,103,620);
 poly(bone,113,794,252,853,226,783,153,707);
 poly(ridge,127,774,244,732,225,691,123,705);
 poly(horn,111,686,268,686,236,615,130,617);
 if(back)poly(shade,2,801,132,882,106,647,46,621);
 g.ScaleTransform(s,1);}
 if(!back){pair(false,back);face();}
 else{
 pair(true,back);disc(hide,0,585,195,181);disc(ridge,0,723,93,61);
 shape(ridge,-39,696,-58,634,-5,519,68,494,102,528,45,540,29,610,47,684);}}
 static void feetSide(int x){
 shape(ridge,x+55,29,x+38,74,x-28,67,x-109,41,x-97,14,x-35,3);
 poly(bone,x-91,38,x-125,4,x-59,16);}
 static void side(bool mirror){
 g.ScaleTransform(mirror?-1:1,1);
 shape(ridge,440,745,577,686,807,535,1020,451,1170,484,1099,413,917,406,730,479,529,596,434,603);
 shape(hide,-651,684,-588,838,-401,851,-89,776,265,771,475,710,524,610,447,492,312,487,110,509,-131,426,-367,384);
 for(int i=0;i<6;i++)disc(ridge,i*96-30,738+22-(i>3?24:0),65,42);
 shape(hide,204,630,360,756,472,684,477,598,320,403,263,350,460,201,446,133,408,64,351,63,378,164,159,334,178,415);
 disc(ridge,416,179,44,51);feetSide(383);
 shape(hide,-420,659,-290,637,-186,391,-187,316,-314,102,-327,62,-380,72,-297,315,-386,435,-442,541);
 disc(ridge,-238,347,53,48);feetSide(-349);
 shape(hide,-829,781,-732,884,-524,867,-324,816,-392,574,-513,531,-658,631,-814,579,-979,605,-1037,691);
 poly(ridge,-735,831,-527,1030,-570,893,-640,796);
 poly(horn,-874,773,-763,872,-708,842,-771,774);
 disc(amber,-797,755,24,13);
 shape(nose,-1058,709,-1036,754,-985,742,-982,693,-1035,669);
 line(nose,22,-1007,628,-876,644,-770,664);
 poly(bone,-973,650,-931,644,-920,562);
 for(int i=0;i<3;i++){int x=-485+i*113;
 poly(ridge,x-60,807,x,922,x+173,841,x+77,752);
 poly(horn,x-6,938-i*18,x+187,1010-i*31,x+108,867-i*26,x+3,839-i*23);}
 poly(horn,-586,766,-452,848,-235,755,-460,700);
 poly(bone,-399,744,-276,790,-64,721,-304,671);
 poly(horn,-564,693,-338,728,-144,615,-388,613);
 poly(ridge,-444,632,-282,655,-64,579,-255,553);
 poly(horn,-416,593,-279,609,-111,546,-273,530);
 }
 public static void Render(string dir){for(view=1;view<=4;view++){
 bool fb=view%2==1;
 using var bmp=new Bitmap(fb?1024:2048,fb?1536:1120);
 g=Graphics.FromImage(bmp);g.SmoothingMode=SmoothingMode.AntiAlias;g.Clear(Color.White);
 if(fb){g.TranslateTransform(512,1441);g.ScaleTransform(1.3f,-1.3f);front(view==3);}
 else{g.TranslateTransform(view==2?976:1072,1004);g.ScaleTransform(.86f,-.86f);side(view==4);}
 g.Dispose();bmp.Save(dir+"/"+view+".png",ImageFormat.Png);
 }}}
