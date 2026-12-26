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

 static int[] x={856,969,1006,882,735},y={682,718,770,653,1220};static double[] w={2.48,2.28,2.85,3.35,.72};
 static string[] files={"K01","K02","K03","K04","person"};
 static void lineup(int refH,double angle,int mid,int[] centers,bool bw,bool large){
 double ppm=refH/(1.75*Math.Cos(Math.PI*angle/180.0));
 for(int i=0;i<5;i++){
 double sc=i==4?refH/1396d:ppm*w[i]/(i==3?1395d:1396d);
 int cx=centers[i];if(large&&i!=4){
 float r=(float)(i==4?refH*.22:ppm*w[i]*.515);
 for(int j=0;j<20;j++){float dr=r*(1.07f-j*.034f);
 g.FillEllipse(new SolidBrush(Color.FromArgb(3,59,46,24)),cx-dr,mid-dr*.42f+refH*.01f,2*dr,.86f*dr);}}
 put(dir+"/work/K00/v01/"+files[i]+".png",cx,mid,0,(float)(sc*1536),x[i],y[i],bw,false);
 }}
 public static void Render(string a){
 dir=a;using var sheet=new Bitmap(4580,1450);g=Graphics.FromImage(sheet);g.SmoothingMode=SmoothingMode.AntiAlias;g.PixelOffsetMode=PixelOffsetMode.HighQuality;g.InterpolationMode=InterpolationMode.HighQualityBicubic;
 paper(sheet.Width,sheet.Height);lineup(366,51.5,605,new[]{927,1871,2913,4029,236},false,true);
 g.Dispose();save(sheet,dir+"/work/K00/v01/K00",1880);
 for(int k=0;k<2;k++){
 using var strip=new Bitmap(1152,412);
 g=Graphics.FromImage(strip);g.SmoothingMode=SmoothingMode.AntiAlias;g.PixelOffsetMode=PixelOffsetMode.HighQuality;g.InterpolationMode=InterpolationMode.HighQualityBicubic;
 g.Clear(k==0?Color.White:Color.FromArgb(241,235,219));
 foreach(int row in new int[]{0,1}){
 int h=row==0?78:35,cy=row==0?124:335;lineup(h,row==0?49:54,cy,new[]{253,475,752,1016,76},k==0,false);
 }
 g.Dispose();strip.Save(dir+"/work/K00/v01/"+(k==0?"K00_silhouette":"K00_color")+".png",ImageFormat.Png);
 }}}
