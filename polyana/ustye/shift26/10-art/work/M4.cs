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

 public static int blue=0x203546,deep=0x101c29,ink=0x0d1520,ivory=0xc19a75,highlight=0x496577,copper=0xc47a53,warm=0x844539,amber=0xe6a24f,fold=0x37536c;
 static void sail(int s){
 g.ScaleTransform(s,1);
 if(view==1){
 shape(blue,24,235,118,174,257,39,531,-266,577,-364,453,-328,268,-183,164,-152,82,-188,66,33);
 shape(copper,523,-297,577,-364,458,-328,276,-185,161,-149,225,-130,403,-248);
 shape(fold,61,163,165,102,423,-134,251,54,94,197);
 line(ink,14,39,181,173,112,308,0,532,-276);
 line(highlight,9,38,141,192,68,335,-66);
 line(deep,12,59,101,171,44,327,-124,461,-274);}
 if(view==2){
 shape(blue,29,351,150,300,407,143,617,13,599,-84,370,-223,155,-379,50,-421,10,-212);
 shape(copper,592,58,652,-3,620,-106,414,-207,225,-320,167,-343,301,-229,492,-104);
 shape(warm,556,21,638,-4,524,-28,411,-88,483,-35);
 shape(fold,42,270,169,244,354,143,548,42,397,145,124,305);
 line(ink,13,44,219,174,189,321,135,579,32);
 line(deep,14,60,158,195,139,337,85,529,-30);
 line(highlight,8,66,188,213,167,397,112);
 line(deep,12,55,-155,113,-110,229,-159,380,-252);}
 if(view==3){
 shape(blue,22,279,172,270,375,212,498,85,573,-153,514,-89,393,12,291,54,119,63,52,16);
 shape(fold,24,262,205,268,387,193,461,117,302,199,147,210);
 shape(copper,536,-47,570,-158,452,-54,312,29,175,53,313,62,450,0);
 line(ink,14,40,208,186,219,369,161,493,-5);
 line(highlight,8,51,189,230,174,324,131);
 line(deep,10,40,156,246,140,374,83,484,-39);}
 g.ScaleTransform(s,1);}
 static void center(){
 if(view==3){
 shape(deep,-36,-17,30,-25,67,-233,51,-374,-57,-519,-39,-655,-12,-705,-39,-719,-108,-631,-124,-523,-9,-320,-16,-186);
 line(highlight,12,34,-100,9,-314,-88,-508,-81,-638,-29,-702);
 shape(copper,-39,-661,-17,-708,83,-768,180,-732,87,-721,21,-661);
 shape(copper,-72,-642,-96,-711,-65,-797,36,-848,-18,-788,-27,-719);}
 shape(deep,-32,259,-64,187,-49,17,-23,-186,0,-253,23,-186,49,17,64,187,32,259);
 line(fold,23,0,209,-4,140,0,-183);
 int root=213;
 for(int s=-1;s<2;s+=2){g.ScaleTransform(s,1);
 shape(ink,1,359,47,334,76,254,45,177,1,162,-8,242);
 shape(amber,26,209,59,241,123,271,140,229,92,178,42,183);
 shape(warm,49,210,106,253,118,228,86,201);
 line(ivory,7,9,168,4,104,11,-94);
 g.ScaleTransform(s,1);}
 shape(blue,0,364,-38,328,-55,283,-29,221,24,219,54,272,34,336);
 line(ink,10,-21,310,0,320,22,310);
 if(view==1){
 shape(ink,112,265,186,285,164,376,111,450,70,417,104,343,94,289,69,279);
 shape(ivory,87,382,140,415,187,465,170,559,130,482,73,453);
 shape(ivory,85,399,58,467,86,540,119,575,34,534,16,472,45,418);}
 else{
 for(int s=-1;s<2;s+=2){g.ScaleTransform(s,1);
 line(deep,27,65,root+59,115,306,95,358);
 shape(ivory,95,332,135,369,153,425,120,398,80,378);
 shape(ivory,83,362,105,407,90,454,76,421,62,379);g.ScaleTransform(s,1);}}
 }
 public static void Render(string dir){for(view=1;view<=3;view++){
 using var bmp=new Bitmap(1408,1408);g=Graphics.FromImage(bmp);g.SmoothingMode=SmoothingMode.AntiAlias;g.Clear(Color.White);
 g.TranslateTransform(view==3?669:view==1?623:700,view==3?891:700);g.RotateTransform(view==2?22:25);float s=view==3?.92f:1;g.ScaleTransform(s,s);
 sail(-1);sail(1);center();
 g.Dispose();bmp.Save(dir+"/"+view+".png",ImageFormat.Png);
 }}}
