using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

namespace Dolya.Lab
{
    internal partial class Window
    {
        float ScaleMap { get { return Math.Min((View.Width-34)/Current.W,(View.Height-32)/Current.H)*Zoom; } }
        float MidX { get { return View.Width*.5f; } }
        float MidY { get { return View.Y+View.Height*.5f; } }

        internal PointF ScreenAt(int cell)
        {
            return Ink.P(MidX+(cell%Current.W+.5f-CentreX)*ScaleMap,
                         MidY+(cell/Current.W+.5f-CentreY)*ScaleMap);
        }

        internal int CellAt(PointF p)
        {
            if (Current == null || !View.Contains(p)) return -1;
            int x = (int)Math.Floor(CentreX+(p.X-MidX)/ScaleMap);
            int y = (int)Math.Floor(CentreY+(p.Y-MidY)/ScaleMap);
            return x < 0 || y < 0 || x >= Current.W || y >= Current.H ? -1 : y*Current.W+x;
        }

        void Constrain()
        {
            float u = Math.Min(Current.W*.5f, (View.Width*.5f-26)/ScaleMap);
            float v = Math.Min(Current.H*.5f, (View.Height*.5f-26)/ScaleMap);
            CentreX = Ink.Clamp(CentreX,u,Current.W-u);
            CentreY = Ink.Clamp(CentreY,v,Current.H-v);
        }

        void Magnify(float factor, float x, float y)
        {
            float prev = ScaleMap;
            Zoom = Ink.Clamp(Zoom*factor,1,22);
            float correction = 1/prev - 1/ScaleMap;
            CentreX += (x-MidX)*correction; CentreY += (y-MidY)*correction;
            if (Zoom == 1) Fit();
            Constrain(); Invalidate();
        }

        void GoTo(int cell)
        {
            CentreX = cell%Current.W+.5f; CentreY = cell/Current.W+.5f;
            Constrain(); Invalidate();
        }

        void FromMini(PointF p)
        {
            CentreX = (p.X-Mini.X)/Mini.Width*Current.W;
            CentreY = (p.Y-Mini.Y)/Mini.Height*Current.H;
            Constrain(); Invalidate();
        }

        void DrawSurface(Graphics g, Bitmap bmp)
        {
            float k = ScaleMap;
            float x0 = Math.Max(0,CentreX-View.Width*.5f/k-1);
            float y0 = Math.Max(0,CentreY-View.Height*.5f/k-1);
            float x1 = Math.Min(Current.W,CentreX+View.Width*.5f/k+1);
            float y1 = Math.Min(Current.H,CentreY+View.Height*.5f/k+1);
            var dst = Ink.R(MidX+(x0-CentreX)*k,MidY+(y0-CentreY)*k,(x1-x0)*k,(y1-y0)*k);
            g.PixelOffsetMode = PixelOffsetMode.Half;
            g.InterpolationMode = k < 1 ? InterpolationMode.HighQualityBilinear :
                                  k > 4 ? InterpolationMode.NearestNeighbor : InterpolationMode.Bilinear;
            g.DrawImage(bmp,dst,Ink.R(x0,y0,x1-x0,y1-y0),GraphicsUnit.Pixel);
            g.PixelOffsetMode = PixelOffsetMode.Default;
        }

        void MapPanel(Graphics g)
        {
            var state = g.Save(); g.SetClip(View);
            Constrain();
            bool was = TabIndexNow == 2 && Comparison == 0;
            Bitmap art = was || Current == Basis ? baseArt : Comparison == 2 ? diffArt : nowArt;
            Ink.Fill(g,View,Ink.C(Relief.Rock));
            DrawSurface(g,art);
            if (Grid) GridOverlay(g);
            if (TabIndexNow == 2) Anchors(g);
            if (Tips && TabIndexNow != 2)
                foreach (var t in Current.BlindEnds)
                {
                    PointF p = ScreenAt(t.Tip);
                    if (!View.Contains(p)) continue;
                    Ink.Disk(g,p.X,p.Y,7.5f,Ink.Night,Ink.Coral,1.4f);
                    Ink.Rule(g,Ink.Coral,p.X-3.5f,p.Y,p.X+3.5f,p.Y,2.4f);
                }

            var pair = Current.Routes[Destination];
            bool showRoutes = TabIndexNow == 0 && Custom == null;
            if (showRoutes && ShowBlock)
            {
                if (closure == null) closure = Mask(pair);
                DrawSurface(g,closure);
                PointF p = ScreenAt(pair.IslandCell);
                float r = (pair.IslandRadius-.5f)*ScaleMap;
                Ink.Frame(g,Ink.R(p.X-r,p.Y-r,2*r,2*r),Ink.Alpha(Ink.Gold,205),1.3f);
                Ink.Diamond(g,p.X,p.Y,4,Ink.Gold,Ink.Night);
            }
            if (showRoutes)
            {
                if (ShowA && !ShowBlock) LineOfTravel(g,pair.A,Ink.RouteA,false,"А",.41);
                if (ShowB || ShowBlock) LineOfTravel(g,pair.B,Ink.RouteB,true,"Б",.59);
            }
            if (Custom != null && TabIndexNow == 0)
            {
                LineOfTravel(g,Custom,Ink.Honey,false,"",.5);
            }
            for (int k = 0; k < Current.Marks.Count; ++k)
            {
                var a = Current.Marks[k]; PointF p = ScreenAt(a.Cell);
                if (!View.Contains(p)) continue;
                if (k > 3 && Zoom < 1.65f && TabIndexNow != 2) continue;
                if (TabIndexNow == 0 && Custom != null && (a.Cell == OwnEnd || a.Cell == OwnStart)) continue;
                bool selected = showRoutes && (k == Destination+1);
                int tag = k;
                if (k == 0)
                {
                    Ink.Disk(g,p.X,p.Y,15,Ink.Night,Ink.Text,1.8f);
                    Ink.Emblem(g,p.X,p.Y,9.5f,Ink.Text);
                }
                else if (k <= 3)
                {
                    if (selected) Ink.Diamond(g,p.X,p.Y,22,Ink.Alpha(Ink.Night,160),Ink.Honey,1.4f);
                    Ink.Diamond(g,p.X,p.Y,17,selected ? Ink.Honey : Ink.Night,selected ? Ink.Night : Ink.Gold,1.6f);
                    Ink.Type(g,Roman[k-1],p.X-14,p.Y,28,14,selected ? Ink.Night : Ink.Gold,2,1);
                }
                else
                {
                    Ink.Diamond(g,p.X,p.Y,10,Ink.Header,Ink.Teal,1.4f);
                    Ink.Disk(g,p.X,p.Y,2.8f,Ink.Teal,Color.Transparent);
                }
                if (k == 0 || selected || Zoom >= 1.65f || TabIndexNow == 2)
                    Caption(g,a.Name,p,k == 0 || p.Y > View.Bottom-74, k > 3 ? Ink.Teal : Ink.Text);
                if (k <= 3 && TabIndexNow != 2)
                    Register("mark"+k,Ink.R(p.X-17,p.Y-17,34,34),
                        delegate
                        {
                            if (Custom != null && TabIndexNow == 0) Measure(Current.Marks[tag].Cell,false);
                            else if (tag == 0) { ResetMeasure(); ActiveTab(0); }
                            else Pick(tag-1);
                        },
                        k == 0 ? "Начало пути" : a.Name);
            }
            if (Custom != null && TabIndexNow == 0)
            {
                Pin(g,OwnStart,"А",Ink.Teal); Pin(g,OwnEnd,"Б",Ink.Honey);
            }
            Compass(g);
            ScaleBar(g);
            if (Zoom > 1.42f) MiniMap(g,art); else Mini = RectangleF.Empty;
            g.Restore(state);
        }

        Bitmap Mask(Pair pair)
        {
            byte[] distance;
            byte[] blocked = Survey.Close(Current,pair.A,out distance);
            var px = new int[blocked.Length];
            int w = Current.W;
            for (int i = w+1; i < px.Length-w-1; ++i)
            {
                if (blocked[i] == 0) continue;
                bool edge = blocked[i-1] == 0 || blocked[i+1] == 0 || blocked[i-w] == 0 || blocked[i+w] == 0;
                px[i] = unchecked((int)(edge ? 0xfff88365u : ((i%w+i/w)%10 < 3) ? 0xdaaa463du : 0x99792823u));
            }
            var bmp = new Bitmap(w,Current.H,PixelFormat.Format32bppArgb);
            var data = bmp.LockBits(new Rectangle(0,0,w,Current.H),ImageLockMode.WriteOnly,bmp.PixelFormat);
            Marshal.Copy(px,0,data.Scan0,px.Length); bmp.UnlockBits(data);
            return bmp;
        }

        void GridOverlay(Graphics g)
        {
            int pitch = Zoom < 2.4 ? 200 : Zoom < 6 ? 40 : 10;
            float left = MidX-CentreX*ScaleMap, top = MidY-CentreY*ScaleMap;
            float right = left+Current.W*ScaleMap, bottom = top+Current.H*ScaleMap;
            for (int x = 0; x <= Current.W; x += pitch)
            {
                float p = left+x*ScaleMap;
                if (p < 0 || p > View.Right) continue;
                Ink.Rule(g,Ink.Alpha(Ink.Text,65),p,top,p,bottom);
            }
            for (int y = 0; y <= Current.H; y += pitch)
            {
                float p = top+y*ScaleMap;
                if (p < View.Y || p > View.Bottom) continue;
                Ink.Rule(g,Ink.Alpha(Ink.Text,65),left,p,right,p);
            }
        }

        void Anchors(Graphics g)
        {
            foreach (var a in Current.Marks)
            {
                PointF p = ScreenAt(a.Cell);
                float r = a.Radius*ScaleMap;
                Ink.Disk(g,p.X,p.Y,r,Ink.Alpha(Ink.Teal,32),Ink.Header,3.8f);
                Ink.Disk(g,p.X,p.Y,r,Color.Transparent,Ink.Teal,1.6f);
            }
        }

        void Caption(Graphics g, string label, PointF p, bool above, Color c)
        {
            float width = g.MeasureString(label,Ink.Face(14,1)).Width + 16;
            float x = Ink.Clamp(p.X-width/2,8,View.Right-width-8);
            float y = p.Y + (above && p.Y > View.Top+56 ? -35 : 37);
            var box = Ink.R(x,y-12,width,25);
            Ink.Box(g,box,Ink.Alpha(Ink.Header,237),Ink.Alpha(Ink.Faint,68),3);
            Ink.Type(g,label,x,y,width,14,c,1,1);
        }

        void Pin(Graphics g, int id, string label, Color c)
        {
            PointF p = ScreenAt(id);
            if (!View.Contains(p)) return;
            Ink.Disk(g,p.X,p.Y,11,c,Ink.Night,2);
            Ink.Type(g,label,p.X-10,p.Y,20,13,Ink.Night,1,1);
        }

        void LineOfTravel(Graphics g, Path path, Color c, bool dashed, string key, double where)
        {
            int[] ids = path.Cells;
            if (ids.Length < 2) return;
            var pts = new List<PointF> { ScreenAt(ids[0]) };
            for (int i = 1; i < ids.Length-1; ++i)
                if (ids[i]-ids[i-1] != ids[i+1]-ids[i]) pts.Add(ScreenAt(ids[i]));
            pts.Add(ScreenAt(ids[ids.Length-1]));
            Ink.RoutePen(g,pts.ToArray(),c,dashed,Ink.Clamp(2.8f*(float)Math.Sqrt(Zoom),2.8f,5.5f));
            if (key.Length > 0) Pin(g,ids[(int)(ids.Length*where)],key,c);
        }

        void Compass(Graphics g)
        {
            float x = 37, y = TopBar+47;
            Ink.Disk(g,x,y,23,Ink.Alpha(Ink.Night,148),Ink.Alpha(Ink.Faint,86));
            Ink.Rule(g,Ink.Faint,x-15,y,x+15,y);
            Ink.Polygon(g,new[]{Ink.P(x,y-15),Ink.P(x+5,y+5),Ink.P(x,y+2),Ink.P(x-5,y+5)},Ink.Gold,Ink.Gold);
            Ink.Polygon(g,new[]{Ink.P(x,y+14),Ink.P(x-3,y+6),Ink.P(x+3,y+6)},Ink.Faint,Ink.Faint);
            Ink.Type(g,"С",x-10,y-31,20,12,Ink.Gold,1,1);
        }

        void ScaleBar(Graphics g)
        {
            float metres = 1;
            foreach (int d in new[] {5,10,20,25,50,100,200,250,500,1000,2000})
                if (d * ScaleMap / Map.Step <= 156) metres = d;
            float len = metres*ScaleMap/(float)Map.Step;
            float x = 25, y = View.Bottom-24;
            Ink.Box(g,Ink.R(14,y-28,len+23,39),Ink.Alpha(Ink.Header,211),Color.Transparent,4);
            Ink.Type(g,metres+" м",x,y-15,len+4,12,Ink.Text,1);
            Ink.Fill(g,Ink.R(x,y-3,len,3),Ink.Text);
            Ink.Fill(g,Ink.R(x+len/2,y-3,len/2,3),Ink.Dim);
            for (int i = 0; i < 3; ++i) Ink.Rule(g,Ink.Text,x+i*len/2,y-6,x+i*len/2,y+2,1.2f);
        }

        void MiniMap(Graphics g, Bitmap art)
        {
            Mini = Ink.R(View.Right-180,View.Bottom-130,162,108);
            Ink.Fill(g,RectangleF.Inflate(Mini,4,4),Ink.Header);
            g.InterpolationMode = InterpolationMode.HighQualityBilinear;
            g.DrawImage(art,Mini);
            Ink.Frame(g,Mini,Ink.Line);
            float r = Mini.Width/Current.W;
            var b = Ink.R(Mini.X+(CentreX-View.Width/2/ScaleMap)*r,Mini.Y+(CentreY-View.Height/2/ScaleMap)*r,
                          View.Width*r/ScaleMap,View.Height*r/ScaleMap);
            b.Intersect(Mini);
            Ink.Fill(g,b,Ink.Alpha(Ink.Honey,38)); Ink.Frame(g,b,Ink.Honey,1.6f);
            foreach (var a in Current.Marks)
                Ink.Disk(g,Mini.X+a.Cell%Current.W*r,Mini.Y+a.Cell/Current.W*r,2.1f,Ink.Gold,Ink.Night);
        }
    }
}
