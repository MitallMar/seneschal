using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;

namespace Dolya.Lab
{
    // One coordinate space (logical pixels) for drawing and hit testing.
    internal static class Ink
    {
        public static readonly Color Canvas = C(0x152328), Header = C(0x101b20), Panel = C(0x132126);
        public static readonly Color Text = C(0xf1ecdf), Faint = C(0xa6b8b8), Dim = C(0x80969a);
        public static readonly Color Gold = C(0xe4bd7a), Honey = C(0xffcf78), Teal = C(0x74d4bd);
        public static readonly Color Line = C(0x34474a), Soft = C(0x202f33), Hot = C(0x2a3d40);
        public static readonly Color Night = C(0x101b1e), Coral = C(0xf78369);
        public static readonly Color RouteA = C(0xffb637), RouteB = C(0x4eedcf);
        static readonly Dictionary<string, Font> fonts = new Dictionary<string, Font>();
        static readonly StringFormat[] formats = new StringFormat[3];

        static Ink()
        {
            for (int i = 0; i < 3; ++i)
            {
                var f = new StringFormat(StringFormat.GenericTypographic);
                f.Alignment = (StringAlignment)i;
                f.LineAlignment = StringAlignment.Center;
                f.FormatFlags = StringFormatFlags.NoWrap;
                f.Trimming = StringTrimming.EllipsisCharacter;
                formats[i] = f;
            }
        }

        public static Color C(int rgb) { return Color.FromArgb(unchecked((int)0xff000000) | rgb); }
        public static Color Alpha(Color c, int opacity) { return Color.FromArgb(opacity,c); }
        public static RectangleF R(float x, float y, float w, float h) { return new RectangleF(x,y,w,h); }
        public static PointF P(float x, float y) { return new PointF(x,y); }
        public static float Clamp(float x, float a, float b) { return Math.Min(b, Math.Max(a,x)); }

        public static Font Face(float size, int style)
        {
            string key = size + ":" + style;
            Font f;
            if (!fonts.TryGetValue(key,out f))
            {
                string family = style == 1 ? "Segoe UI Semibold" : style == 2 ? "Georgia" :
                    style == 3 ? "Consolas" : "Segoe UI";
                f = new Font(family, size, FontStyle.Regular, GraphicsUnit.Pixel);
                fonts.Add(key, f);
            }
            return f;
        }

        // y is the centre of the text line. Alignment: left, centre, right.
        public static void Type(Graphics g, string s, float x, float y, float width, float size,
                                Color color, int style = 0, int align = 0)
        {
            if (width <= 0) return;
            using (var b = new SolidBrush(color))
                g.DrawString(s, Face(size,style), b, R(x, y-size, width, size*2), formats[align]);
        }

        public static void Fill(Graphics g, RectangleF r, Color c)
        {
            using (var b = new SolidBrush(c)) g.FillRectangle(b,r);
        }

        public static void Rule(Graphics g, Color c, float x, float y, float u, float v, float width = 1)
        {
            using (var p = new Pen(c, width)) g.DrawLine(p,x,y,u,v);
        }

        public static void Frame(Graphics g, RectangleF r, Color c, float width = 1)
        {
            using (var p = new Pen(c,width)) g.DrawRectangle(p,r.X,r.Y,r.Width,r.Height);
        }

        public static void Disk(Graphics g, float x, float y, float r, Color c, Color border, float weight = 1)
        {
            if (c.A != 0) using (var b = new SolidBrush(c)) g.FillEllipse(b,x-r,y-r,2*r,2*r);
            if (border.A != 0) using (var p = new Pen(border,weight)) g.DrawEllipse(p,x-r,y-r,2*r,2*r);
        }

        public static void Polygon(Graphics g, PointF[] points, Color c, Color border, float weight = 1)
        {
            if (c.A != 0) using (var b = new SolidBrush(c)) g.FillPolygon(b,points);
            if (border.A != 0) using (var p = new Pen(border,weight)) g.DrawPolygon(p,points);
        }

        public static void Diamond(Graphics g, float x, float y, float r, Color c, Color border, float weight=1)
        {
            Polygon(g,new[]{P(x,y-r),P(x+r,y),P(x,y+r),P(x-r,y)},c,border,weight);
        }

        public static void Box(Graphics g, RectangleF r, Color fill, Color border, float radius=5)
        {
            using (var path = new GraphicsPath())
            {
                float d = radius * 2;
                path.AddArc(r.Left,r.Top,d,d,180,90); path.AddArc(r.Right-d,r.Top,d,d,270,90);
                path.AddArc(r.Right-d,r.Bottom-d,d,d,0,90); path.AddArc(r.Left,r.Bottom-d,d,d,90,90);
                path.CloseFigure();
                if (fill.A != 0) using (var b = new SolidBrush(fill)) g.FillPath(b,path);
                if (border.A != 0) using (var p = new Pen(border,1)) g.DrawPath(p,path);
            }
        }

        public static void RoutePen(Graphics g, PointF[] points, Color color, bool alt, float size)
        {
            if (points.Length < 2) return;
            using (var p = new Pen(Alpha(Night,232),size+3.1f))
            {
                p.LineJoin = LineJoin.Round;
                p.StartCap = p.EndCap = LineCap.Round;
                g.DrawLines(p,points);
            }
            using (var p = new Pen(color,size))
            {
                p.LineJoin = LineJoin.Round;
                if (alt) p.DashPattern = new[] { 3.4f, 1.6f };
                g.DrawLines(p,points);
            }
        }

        public static void Emblem(Graphics g, float x, float y, float r, Color c)
        {
            var state = g.Save(); g.TranslateTransform(x,y); g.ScaleTransform(r/22, r/22);
            using (var p = new Pen(c,1.8f))
            {
                g.DrawLines(p,new[] {P(-4,19),P(-19,10),P(-19,-11),P(0,-22),P(19,-11),P(19,10),P(4,19)});
                g.DrawLines(p,new[] {P(-13,6),P(-13,-7),P(0,-15),P(13,-7),P(13,6),P(5,11)});
                g.DrawLines(p,new[] {P(-13,6),P(-6,10),P(-6,-3),P(0,-7),P(6,-3),P(6,4)});
                g.DrawLine(p,0,4,0,18);
            }
            Diamond(g,0,19,3.8f,c,Color.Transparent);
            g.Restore(state);
        }
    }
}
