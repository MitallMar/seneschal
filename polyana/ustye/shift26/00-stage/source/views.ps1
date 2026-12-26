param([Parameter(Mandatory)][string]$Source,[Parameter(Mandatory)][string]$Review)
$ErrorActionPreference='Stop'
if(Test-Path "$Review/metrics.json"){throw "Choose a new review folder"}
New-Item $Review -ItemType Directory -Force | Out-Null
Add-Type -AssemblyName System.Drawing
if(-not ('CheckViews' -as [type])){
Add-Type -ReferencedAssemblies 'System.Drawing.Common','System.Drawing.Primitives','System.Private.Windows.Core','System.Windows.Extensions','System.Private.Windows.GdiPlus' -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public class CheckViews {
 public int n,x0,y0,x1,y1,area;
 public byte[] mask;
 public CheckViews(string path) {
  using(var b=new Bitmap(path)) {
   n=b.Width;
   if(n!=b.Height || n<512 || n>8192)throw new ArgumentException("Expected a square PNG of 512 to 8192 pixels");
   byte[] buf=new byte[n*n*4]; mask=new byte[n*n];
   var data=b.LockBits(new Rectangle(0,0,n,n),ImageLockMode.ReadOnly,PixelFormat.Format32bppArgb);
   Marshal.Copy(data.Scan0,buf,0,buf.Length);
   b.UnlockBits(data);
   x0=y0=n; x1=y1=-1;
   for(int y=0;y<n;y++) for(int x=0;x<n;x++){
    int i=y*n+x;
    if(buf[4*i+3]<128)continue;
    mask[i]=1;area++;
    x0=Math.Min(x0,x);y0=Math.Min(y0,y);x1=Math.Max(x1,x);y1=Math.Max(y1,y);
   }
   if(x0<1||y0<1||x1>=n-1||y1>=n-1||area<n*n*.005)throw new Exception("Border, missing transparency or empty subject in "+path);
  }
 }
 public double Compare(CheckViews opposite,string file){
  if(opposite.n!=n) throw new Exception("Canvas size mismatch");
  byte[] buf=new byte[n*n*4];int same=0,all=0;
  int[] colors={unchecked((int)0xfffaf7ef),unchecked((int)0xffbb4a2d),unchecked((int)0xff099ba3),unchecked((int)0xff242529)};
  for(int y=0;y<n;y++)for(int x=0;x<n;x++){
   int i=y*n+x;int k=mask[i]+2*opposite.mask[y*n+n-1-x];
   if(k==3)same++;
   if(k>0)all++;
   int rgb=colors[k]; buf[4*i]=(byte)rgb;buf[4*i+1]=(byte)(rgb>>8);buf[4*i+2]=(byte)(rgb>>16);buf[4*i+3]=255;
  }
  using(var b=new Bitmap(n,n,PixelFormat.Format32bppArgb)){
   var data=b.LockBits(new Rectangle(0,0,n,n),ImageLockMode.WriteOnly,PixelFormat.Format32bppArgb);
   Marshal.Copy(buf,0,data.Scan0,buf.Length);b.UnlockBits(data);
   b.Save(file,ImageFormat.Png);
  }
  return (double)same/all;
 }
}
"@
}
$views=@();$features=@()
foreach($fn in '01_front.png','02_nose_left.png','03_back.png','04_nose_right.png'){
 $file=Join-Path $Source $fn
 $f=[CheckViews]::new($file)
 $views+=$f
 $features+=[ordered]@{file=$fn;sha256=(Get-FileHash $file).Hash;side=$f.n;x=$f.x0;y=$f.y0;w=1+$f.x1-$f.x0;h=1+$f.y1-$f.y0;feet=$f.y1;area=$f.area}
}
if($views[0].n -ne $views[1].n){throw 'Mixed sizes'}
$data=[ordered]@{inputs=$features;front_back=$views[0].Compare($views[2],"$Review/front.png");profiles=$views[1].Compare($views[3],"$Review/side.png")}
$data | ConvertTo-Json -Depth 4 | Set-Content -Encoding utf8 "$Review/metrics.json"
$features | ForEach-Object {[pscustomobject]$_} | Format-Table file,side,x,y,w,h,feet,area
"Intersection / union   front and back $($data.front_back)   profiles $($data.profiles)"
