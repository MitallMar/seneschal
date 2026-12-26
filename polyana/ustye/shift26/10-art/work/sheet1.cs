using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public static class Sheet{
 public static Graphics g;
 public static string dir;
 public static Random rng=new Random(26122026);
 public static Color ink(float opacity=1){return Color.FromArgb((int)(255*opacity),60,63,59);}
 public static void ruler(int x,int y,int steps,int ppm){
 g.DrawLine(new Pen(ink(.50f),3),x,y,x,y-steps*ppm/4);
 for(int j=0;j<=steps;j++){var off=j*ppm/4; g.DrawLine(new Pen(ink(.80f),3),x,y-off,x+(j%4==0?38:(j%2==0?25:15)),y-off);}}
 public static void drawGround(int x,int y,int w){g.DrawLine(new Pen(ink(.22f),2),x,y,x+w,y);}
 public static void paper(int w,int h){
 g.FillRectangle(new LinearGradientBrush(new Rectangle(0,0,w,h),Color.FromArgb(249,246,236),Color.FromArgb(236,232,218),120f),0,0,w,h);
 using var tx=new Bitmap(512,512);
 for(int x=0;x<512;x++)for(int y=0;y<512;y++){int v=rng.Next(0,11);tx.SetPixel(x,y,Color.FromArgb(v,85,66,34));}
 using var b=new TextureBrush(tx);g.FillRectangle(b,0,0,w,h);}
 public static string path(string id,string name,string v="v01"){return dir+"/ready/"+id+"/виды/"+v+"/"+name+".png";}
 public static void save(Bitmap sheet,string path,int width=1600){
 sheet.Save(path+".png",ImageFormat.Png);
 using var summary=new Bitmap(width,(int)(sheet.Height*width/(float)sheet.Width));
 using var vg=Graphics.FromImage(summary);vg.InterpolationMode=InterpolationMode.HighQualityBicubic;vg.DrawImage(sheet,new Rectangle(0,0,summary.Width,summary.Height));summary.Save(path+"_preview.png",ImageFormat.Png);}
 public static void put(string path,int cx,int y,float z,float plane,int tx,int ty,bool black=false,bool shadows=true){
 using var bmp=new Bitmap(path);float s=plane/1536f;
 if(shadows){
 int fw=(int)z;for(int j=0;j<20;j++){int ww=(int)(fw*(1.15-j*.035));g.FillEllipse(new SolidBrush(Color.FromArgb(3,68,48,31)),cx-ww/2,y-17+j*.62f,ww,34-j*.98f);}}
 var d=new Rectangle((int)Math.Round(cx-tx*s),(int)Math.Round(y-ty*s),(int)Math.Round(plane),(int)Math.Round(plane));
 if(!black)g.DrawImage(bmp,d);
 else {using var ia=new ImageAttributes();var cm=new ColorMatrix();cm.Matrix00=0;cm.Matrix11=0;cm.Matrix22=0;cm.Matrix40=.105f;cm.Matrix41=.128f;cm.Matrix42=.14f;ia.SetColorMatrix(cm);
 g.DrawImage(bmp,d,0,0,1536,1536,GraphicsUnit.Pixel,ia);}
 }

 public static void Render(string a){
 dir=a;const int ppm=620,W=4800,H=2540;
 for(int k=0;k<2;k++){
 bool b=k==1;using var sheet=new Bitmap(W,H);g=Graphics.FromImage(sheet);g.SmoothingMode=SmoothingMode.AntiAlias;g.PixelOffsetMode=PixelOffsetMode.HighQuality;g.InterpolationMode=InterpolationMode.HighQualityBicubic;
 if(!b)paper(W,H);else g.Clear(Color.White);
 g.FillRectangle(new SolidBrush(ink(.055f)),2530,1340,2150,1070);
 g.DrawRectangle(new Pen(ink(.35f),2),2530,1340,2150,1070);
 int row1=1220,row2=2310;
 for(int i=1;i<=7;i++){int off=i*ppm/4;using var hair=new Pen(ink(i%2==0?.1f:.055f),1.25f);g.DrawLine(hair,184,row1-off,4658,row1-off);
 if(i<=5)g.DrawLine(hair,184,row2-off,2410,row2-off);if(i<=6){g.DrawLine(hair,2620,row2-off,4620,row2-off);}}
 drawGround(158,row1,4500);drawGround(158,row2,2224);drawGround(2590,row2,2030);
 ruler(158,row1,7,ppm);ruler(158,row2,5,ppm);ruler(2590,row2,6,ppm);
 put(dir+"/work/S01/v01/01_seeker.png",450,row1,310,ppm*1.75f*1536f/1397,768,1466,b,!b);
 put(path("F06","02_nose_left"),1394,row1,788,ppm*2.42f,776,1095,b,!b);
 put(path("F04","01_front"),2400,row1,180,ppm*.748f,766,1466,b,!b);
 put(path("F02","02_nose_left","v02"),3000,row1,355,ppm*1.056f,771,993,b,!b);
 put(path("F01","01_front","v02"),4000,row1,929,ppm*1.804f,768,964,b,!b);
 put(path("F03","01_front","v02"),766,row2,929,ppm*1.804f,767,1129,b,!b);
 put(dir+"/ready/F05/выводок/v01/04_family.png",1881,row2,763,ppm*1.70f*1536/1395f,771,1093,b,!b);
 put(dir+"/work/S01/v01/02_elder.png",3626,row2,1145,ppm*1.47f*1536f/663,770,1099,b,!b);
 g.Dispose();save(sheet,dir+"/work/S01/v01/"+(b?"Silhouettes":"S01"));
 }}}
