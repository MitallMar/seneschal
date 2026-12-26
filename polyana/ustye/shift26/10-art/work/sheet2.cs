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

 static Bitmap stage(string p,string o){
 using var master=new Bitmap(dir+"/work/S02/common.png");
 var frame=new Bitmap(1671,941,PixelFormat.Format32bppArgb);using(var fg=Graphics.FromImage(frame)){fg.DrawImageUnscaled(master,0,0);}
 if(p!="common"){
 using var patch=new Bitmap(dir+"/work/S02/"+p+".png");
 bool cubs=p=="family2";
 using var region=new Bitmap(1671,941,PixelFormat.Format32bppArgb);
 using(var rg=Graphics.FromImage(region)){
 rg.InterpolationMode=InterpolationMode.HighQualityBicubic;rg.PixelOffsetMode=PixelOffsetMode.HighQuality;
 if(cubs)rg.DrawImage(patch,new RectangleF(805-805*.730f,649-671*.730f,1670*.730f,941*.730f));
 else rg.DrawImageUnscaled(patch,0,0);}
 int n=0,x0=2000,y0=2000,x1=0,y1=0;
 for(int y=0;y<941;y++)for(int x=0;x<1671;x++){
 var A=frame.GetPixel(x,y);var B=region.GetPixel(x,y);
 double w=0;
 if(cubs){
 // Restrict the family to the open approach above the jetty.
 double sx=Math.Abs(x-805)/115.0,sy=(y-604.0)/(y>604?52:69);
 w=Math.Clamp((1-Math.Pow(Math.Pow(sx,4)+Math.Pow(sy,4),.25))*6,0,1);
 double cut=x<758?645.0: x<767?645.0+(x-758): x<784?654.0: x<833?654.0-(x-784)*.164:646.0;
 w*=Math.Clamp((cut-y)/(x<777?4.0:14.0),0,1);
 }else{
 double edge=Math.Min(Math.Min(x-444,968-x),Math.Min(419-y,128-Math.Abs(x+1.09*y-905)));
 w=Math.Clamp(edge/25d,0,1);}
 if(w<=0)continue;
 w=w*w*(3-2*w);
 int blend(int a,int b){return (int)Math.Round(a+(b-a)*w);}
 frame.SetPixel(x,y,Color.FromArgb(blend(A.R,B.R),blend(A.G,B.G),blend(A.B,B.B)));}
 for(int y=0;y<941;y+=1)for(int x=0;x<1671;x+=1){
 if(frame.GetPixel(x,y).ToArgb()==master.GetPixel(x,y).ToArgb())continue;
 n++;x0=Math.Min(x0,x);y0=Math.Min(y0,y);x1=Math.Max(x1,x);y1=Math.Max(y1,y);}
 Console.WriteLine($"{p} changed {n} pixels in x {x0}..{x1}, y {y0}..{y1}");}
 frame.Save(dir+"/work/S02/v01/"+o+".png",ImageFormat.Png);return frame;}
 public static void Render(string a){
 dir=a;const int W=3492,H=2032;
 using var f1=stage("tracks","01_tracks");using var f2=stage("family2","02_family");using var f3=stage("common","03_quiet");
 using var sheet=new Bitmap(W,H);g=Graphics.FromImage(sheet);g.SmoothingMode=SmoothingMode.AntiAlias;g.PixelOffsetMode=PixelOffsetMode.HighQuality;g.InterpolationMode=InterpolationMode.HighQualityBicubic;
 paper(W,H);g.DrawImageUnscaled(f1,50,50);g.DrawImageUnscaled(f2,1771,50);g.DrawImageUnscaled(f3,50,1041);
 for(int j=0;j<2;j++){int y=j==0?1466:1931;bool b=j==0;int ppm=415;
 drawGround(1820,y,1573);put(path("F01","01_front","v02"),2210,y,620,ppm*1.804f,768,964,b,!b);
 put(path("F03","01_front","v02"),3000,y,620,ppm*1.804f,767,1129,b,!b);
 }
 g.Dispose(); save(sheet,dir+"/work/S02/v01/S02",1746);
 }}
