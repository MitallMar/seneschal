using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
public static class Layout {
 static Graphics g;
 public static int view;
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

 public static int brown=0x613f2d,cinnamon=0xac6733,straw=0xe6c896,taupe=0xb6a189,soot=0x392827,coffee=0x50342b;
 static void feather(int c,int ox,int oy,int x,int y,int r){var st=g.Save(); g.TranslateTransform(ox,oy);int dx=x-ox,dy=y-oy;
 int l=(int)Math.Sqrt(dx*dx+dy*dy);
 g.RotateTransform((float)(180*Math.Atan2(dy,dx)/Math.PI));
 shape(c,0,0,l/3,-r,l*3/4,-r,l-8,-r/2,l,0,l-10,r/2,l*3/4,r,l/3,r);
 line(dark,1,16,0,l*3/4,0,l-17,0);
 g.Restore(st);}
 static void wing(bool below){
 int field=below?straw:coffee,edge=below?taupe:soot;
 int[] px={470,532,595,660,718,773,808,819,799,760};
 int[] py={265,259,248,227,195,152,91,36,-27,-79};
 for(int j=0;j<12;j++){
 int x=j*34;
 feather(edge,68+21*j,12-j*6,x+20,(int)(212+56*Math.Sin(j*.157)),35);}
 for(int j=0;j<10;j++)feather(edge,311+15*j,-38-j*8,px[j],py[j],40);
 shape(field,11,-41,101,-59,187,-65,314,-120,411,-153,558,-144,685,-125,740,-104,703,-62,568,-14,431,68,263,141,104,121,18,119);
 line(below?brown:straw,21,31,86,159,115,288,113,452,66,536,7,633,-49,697,-74);
 line(below?coffee:cinnamon,33,31,155,168,181,300,179,452,137,566,74,673,-6,739,-45);
 }
 public static void Render(string dir){for(view=1;view<=2;view++){
 using var bmp=new Bitmap(1792,1024);g=Graphics.FromImage(bmp);g.SmoothingMode=SmoothingMode.AntiAlias;g.Clear(Color.White);
 bool below=view==2;g.TranslateTransform(below?114:1678,405);g.ScaleTransform(below?1.9f:-1.9f,1.9f);wing(below);
 int[] xx={9,185,389,516,814},yy={0,42,-81,-68,36};
 for(int i=1;i<5;i++){g.DrawLine(new Pen(br(0x1d3039),6),xx[i-1],yy[i-1],xx[i],yy[i]);g.DrawLine(new Pen(br(0x75e7ea),3),xx[i-1],yy[i-1],xx[i],yy[i]);}
 for(int i=0;i<5;i++){disc(0x75e7ea,xx[i],yy[i],11,11);disc(0x1d3039,xx[i],yy[i],5,5,false);}
 g.Dispose();bmp.Save(dir+"/"+view+".png",ImageFormat.Png);
 }}}
