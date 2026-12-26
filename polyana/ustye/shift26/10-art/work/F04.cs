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

 static int soot=0x3c3937, umber=0x534038, cream=0xe0ceac, bark=0x736054,rust=0xa26940,gold=0xd88f2b, ivory=0xbca887,coal=0x242120;
 static void face(bool back){
 shape(bark,-158,543,-160,592,-133,644,-63,675,0,680,68,674,135,645,163,587,151,519,110,462,0,422,-113,460);
 if(back){
 for(int s=-1;s<2;s+=2){g.ScaleTransform(s,1);
 shape(umber,0,640,85,625,148,597,126,531,81,490,0,461); g.ScaleTransform(s,1);}return;}
 for(int s=-1;s<2;s+=2){g.ScaleTransform(s,1);
 shape(umber,0,593,127,614,150,562,104,475,7,441);
 shape(cream,0,568,128,597,130,545,82,484,20,472);
 disc(umber,63,552,44,41,false);disc(gold,63,553,25,26);disc(eye,63,553,16,18);
 disc(cream,55,563,5,5,false);
 shape(soot,3,548,42,583,128,592,146,622,67,620,0,566);
 shape(ivory,1,577,45,621,140,623,92,643,35,627,0,602);
 g.ScaleTransform(s,1);}
 shape(coal,-16,511,-15,548,0,561,15,548,16,511,0,483);}
 static void feet(bool back){
 for(int s=-1;s<2;s+=2){g.ScaleTransform(s,1);
 disc(bark,75,111,35,77);disc(light,75,64,28,47);
 for(int j=-1;j<2;j++){int x=75+j*26;disc(ivory,x,28,14,16);
 shape(coal,x-6,29,x+6,25,x+7,8,x+4,0,x,14);}
 if(back)disc(umber,75,37,21,17);
 g.ScaleTransform(s,1);}}
 static void front(bool back){
 feet(back);
 shape(umber,-70,208,71,206,70,102,0,90,-70,103);
 line(ivory,14,-65,114,1,105,65,114);
 shape(back?bark:cream,-158,355,-131,434,-82,480,0,481,111,455,161,361,148,211,89,157,0,136,-99,165,-150,219);
 for(int s=-1;s<2;s+=2){g.ScaleTransform(s,1);
 shape(umber,114,446,161,416,189,324,168,228,108,151,87,156,121,253);
 if(back){shape(soot,29,395,118,437,160,397,181,300,88,153,23,113,29,217,5,314);
 line(ivory,15,51,255,90,281,145,306);line(rust,22,44,197,98,227,135,260);}
 else{line(umber,11,45,382,41,354,37,329);line(rust,12,81,378,81,355);}
 g.ScaleTransform(s,1);}
 face(back);}
 static void side(bool mirror){
 g.ScaleTransform(mirror?-1:1,1);
 shape(umber,80,265,186,252,297,100,277,88,182,117,105,148);
 line(ivory,12,270,115,262,103,248,99);
 disc(bark,12,136,54,93);disc(light,0,62,29,47);
 shape(ivory,-82,11,-63,29,-5,40,47,37,64,12,3,15);
 for(int s=-1;s<2;s+=2){int x=s==-1?-75:67;
 shape(soot,x,24,x+9,21,x+13*s,0,x,13);}
 shape(cream,-120,448,-148,361,-123,236,-56,151,32,140,153,174,157,340,125,424,-3,481);
 shape(umber,-66,427,-86,365,-52,272,18,212,247,114,191,295,101,419,36,448);
 line(ivory,17,-14,295,40,305,76,340);line(rust,23,29,241,88,257,135,297);
 line(bark,29,118,210,151,226,180,254);
 shape(bark,-172,566,-155,633,-94,679,0,670,86,621,107,558,87,473,-29,432,-130,468);
 shape(cream,-160,598,-120,604,-80,575,-81,512,-120,481,-152,505);
 disc(umber,-141,556,28,42);disc(gold,-157,554,13,22);
 disc(coal,-162,555,8,15);disc(cream,-167,561,3,4,false);
 shape(soot,-171,571,-194,611,-142,618,-93,599,-107,581);
 shape(ivory,-187,608,-149,633,-81,620,-49,579,-132,602);
 shape(coal,-169,549,-200,525,-201,483,-183,505,-155,515);
 }
 public static void Render(string dir){
 for(view=1;view<=4;view++){
 using var bmp=new Bitmap(1264,1536);
 g=Graphics.FromImage(bmp);g.SmoothingMode=SmoothingMode.AntiAlias;g.Clear(Color.White);
 g.TranslateTransform(view==2?536:view==4?728:632,1448);g.ScaleTransform(2f,-2f);
 if(view%2==1)front(view==3);else side(view==4);
 g.Dispose();bmp.Save(dir+"/"+view+".png",ImageFormat.Png);
 }}}
