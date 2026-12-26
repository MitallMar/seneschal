using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public static class Actor {
 public const int N=1536;
 public static void Render(string dir,string dest,string[] spec){
 Directory.CreateDirectory(dest);
 using var vizmap=new Bitmap(512*spec.Length,512);using var viz=Graphics.FromImage(vizmap);
 viz.InterpolationMode=InterpolationMode.HighQualityBicubic;viz.Clear(Color.FromArgb(49,54,60));
 var report="file,source,left,top,right,bottom,bboxWidth,bboxHeight,srcScale,srcOffsetX,srcOffsetY,holes\n";
 for(int i=0;i<spec.Length;i++){
 var p=spec[i].Split(',');using var orig=new Bitmap(dir+"/"+p[0]+".png");
 int left=orig.Width,top=orig.Height,right=0,bottom=0;
 for(int y=0;y<orig.Height;y++)for(int x=0;x<orig.Width;x++){var c=orig.GetPixel(x,y);if(Math.Min(Math.Min(c.R,c.G),c.B)>204)continue;
 left=Math.Min(left,x);top=Math.Min(top,y);right=Math.Max(right,x);bottom=Math.Max(bottom,y);}
 double ratio=1396.0/Math.Max(right-left+1,bottom-top+1);
 double ox=(N-(left+right+1)*ratio)/2.0,oy=(N-(top+bottom+1)*ratio)/2.0;
 using var target=new Bitmap(N,N,PixelFormat.Format32bppArgb);
 using (var scene=Graphics.FromImage(target)){
 scene.Clear(Color.White);scene.InterpolationMode=InterpolationMode.HighQualityBicubic;scene.PixelOffsetMode=PixelOffsetMode.HighQuality;
 scene.DrawImage(orig,new RectangleF((float)ox,(float)oy,(float)(orig.Width*ratio),(float)(orig.Height*ratio)));}
 var raw=target.LockBits(new Rectangle(0,0,N,N),ImageLockMode.ReadWrite,PixelFormat.Format32bppArgb);
 byte[] bytes=new byte[N*N*4];Marshal.Copy(raw.Scan0,bytes,0,bytes.Length);
 bool[] found=new bool[N*N],edge=new bool[N*N];int[] fifo=new int[N*N];int end=0,holes=0;
 void add(int j){if(found[j])return;int k=j*4;if(bytes[k]<228||bytes[k+1]<228||bytes[k+2]<228)return;found[j]=true;fifo[end++]=j;}
 for(int c=0;c<N*N;c++){if(found[c])continue;end=0;add(c);
 for(int j=0;j<end;j++){
 int k=fifo[j],x=k%N,y=k/N;if(x>0)add(k-1);if(x+1<N)add(k+1);if(y>0)add(k-N);if(y+1<N)add(k+N);}
 if(end>=260){if(c>0)holes++;for(int j=0;j<end;j++)edge[fifo[j]]=true;}}
 bool[] border=new bool[N*N];
 for(int j=0;j<N*N;j++){if(!edge[j])continue;
 if(j%N<3||j%N>=N-3||j<3*N||j>=N*(N-3)){border[j]=true;continue;}
 if(edge[j-N]&&edge[j+N]&&edge[j-1]&&edge[j+1]){border[j]=true;continue;}
 for(int dy=-3;dy<=3;dy++)for(int dx=-3;dx<=3;dx++)border[j+dy*N+dx]=true;}
 int minx=N,miny=N,maxx=0,maxy=0,n=0;
 int clamp(double x){return Math.Max(0, Math.Min((int)Math.Round(x),255));}
 for(int j=0;j<N*N;j++){
 int k=4*j,white=Math.Min(Math.Min(bytes[k],bytes[k+1]),bytes[k+2]);
 int alpha=border[j]?clamp(255.0*(242-white)/75):255;
 bytes[k+3]=(byte)alpha;
 if(alpha<255)for(int c=0;c<3;c++)bytes[k+c]=(byte)(alpha==0?0:clamp(255.0-(255-bytes[k+c])*255.0/alpha));
 if(alpha>=128){int x=j%N,y=j/N;minx=Math.Min(minx,x);maxx=Math.Max(maxx,x);miny=Math.Min(miny,y);maxy=Math.Max(maxy,y);n++;}
 }
 Marshal.Copy(bytes,0,raw.Scan0,bytes.Length);target.UnlockBits(raw);
 var file=dest+"/"+p[1]+".png";target.Save(file,ImageFormat.Png);
 using var probe=new Bitmap(file);
 viz.DrawImage(probe,new Rectangle(i*512,0,512,512));
 report+=FormattableString.Invariant($"{p[1]}.png,{p[0]}.png,{minx},{miny},{maxx},{maxy},{maxx-minx+1},{maxy-miny+1},{ratio:0.0000},{ox:0.0000},{oy:0.0000},{holes}\n");
 }
 Console.WriteLine(report);File.WriteAllText(dest+"/bounds.csv",report);
 vizmap.Save(dest+"/qa.png",ImageFormat.Png);
 }}
