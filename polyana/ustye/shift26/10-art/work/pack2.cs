using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public static class Pack {
 const int N=1536;
 static int Clamp(double x){return Math.Max(0, Math.Min((int)Math.Round(x),255));}
 public static void Render(string dir,string dest,string[] spec,double ortho,double mid){
 string[] names={"01_front","02_nose_left","03_back","04_nose_right"};
 Directory.CreateDirectory(dest);
 bool[][] masks=new bool[4][];
 using var summary=new Bitmap(1280,1280);
 using var viz=Graphics.FromImage(summary);
 viz.InterpolationMode=InterpolationMode.HighQualityBicubic;
 viz.Clear(Color.FromArgb(53,61,71));
 for(int i=0;i<4;i++){
 string[] vals=spec[i].Split(',');
 using var orig=new Bitmap(dir+"/"+vals[0]+".png");
 double origin=double.Parse(vals[1],System.Globalization.CultureInfo.InvariantCulture),baseline=double.Parse(vals[2],System.Globalization.CultureInfo.InvariantCulture), ratio=N/ortho/double.Parse(vals[3],System.Globalization.CultureInfo.InvariantCulture);
 using var target=new Bitmap(N,N,PixelFormat.Format32bppArgb);
 using (var scene=Graphics.FromImage(target)){
 scene.Clear(Color.White);scene.InterpolationMode=InterpolationMode.HighQualityBicubic;scene.PixelOffsetMode=PixelOffsetMode.HighQuality;
 scene.DrawImage(orig,new RectangleF((float)(N/2-origin*ratio),(float)(N*.5+mid*N/ortho-baseline*ratio),(float)(orig.Width*ratio),(float)(orig.Height*ratio)));}
 var raw=target.LockBits(new Rectangle(0,0,N,N),ImageLockMode.ReadWrite,PixelFormat.Format32bppArgb);
 byte[] bytes=new byte[N*N*4];Marshal.Copy(raw.Scan0,bytes,0,bytes.Length);
 bool[] edge=new bool[N*N];int[] fifo=new int[N*N];int end=0;
 void add(int j){if(edge[j])return;int k=j*4;if(bytes[k]<228||bytes[k+1]<228||bytes[k+2]<228)return;edge[j]=true;fifo[end++]=j;}
 add(0);
 for(int p=0;p<end;p++){
 int j=fifo[p],x=j%N,y=j/N;
 if(x>0)add(j-1);if(x+1<N)add(j+1);if(y>0)add(j-N);if(y+1<N)add(j+N);}
 bool[] border=new bool[N*N];
 for(int j=0;j<N*N;j++){if(!edge[j])continue;
 if(j%N<3||j%N>=N-3||j<3*N||j>=N*(N-3)){border[j]=true;continue;}
 if(edge[j-N]&&edge[j+N]&&edge[j-1]&&edge[j+1]){border[j]=true;continue;}
 for(int dy=-3;dy<=3;dy++)for(int dx=-3;dx<=3;dx++)border[j+dy*N+dx]=true;}
 int restored=0;int minx=N,miny=N,maxx=0,maxy=0,n=0;
 var mask=masks[i]=new bool[N*N];
 for(int j=0;j<N*N;j++){
 int k=4*j,white=Math.Min(Math.Min(bytes[k],bytes[k+1]),bytes[k+2]);
 int alpha=Clamp(255.0*(242-white)/75);
 if(alpha<255&&!border[j]){restored++;alpha=255;}
 bytes[k+3]=(byte)alpha;
 if(alpha<255)for(int c=0;c<3;c++)bytes[k+c]=(byte)(alpha==0?0:Clamp(255.0-(255-bytes[k+c])*255.0/alpha));
 if(alpha>=128){mask[j]=true;int x=j%N,y=j/N;minx=Math.Min(minx,x);maxx=Math.Max(maxx,x);miny=Math.Min(miny,y);maxy=Math.Max(maxy,y);n++;}
 }
 Marshal.Copy(bytes,0,raw.Scan0,bytes.Length);target.UnlockBits(raw);
 var file=dest+"/"+names[i]+".png";target.Save(file,ImageFormat.Png);
 using var probe=new Bitmap(file);
 viz.DrawImage(probe,new Rectangle(i%2*640,i/2*640,640,640));
 Console.WriteLine($"{names[i]} {orig.Width}x{orig.Height} => {minx},{miny}..{maxx},{maxy} size {maxx-minx+1}x{maxy-miny+1} occupied {n}, restored {restored}");
 Console.Write("foot x at y="+(maxy-5)+": ");
 bool prev=false;for(int x=0;x<N;x++){bool cur=mask[(maxy-5)*N+x];if(cur!=prev)Console.Write(cur?$"{x}-":$"{x-1} ");prev=cur;}Console.WriteLine();
 }
 for(int i=0;i<2;i++){int both=0,either=0;
 for(int y=0;y<N;y++)for(int x=0;x<N;x++){bool a=masks[i][y*N+x],b=masks[i+2][y*N+N-1-x];if(a&&b)both++;if(a||b)either++;}
 Console.WriteLine($"IoU {i+1}/{i+3} = {(double)both/either:0.0000}");}
 summary.Save(dest+"/qa.png",ImageFormat.Png);
 }}
