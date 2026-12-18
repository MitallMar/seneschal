using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Threading.Tasks;

namespace Dolya.Lab
{
    internal static class Relief
    {
        public const int Floor = 0xc3b89c, Rock = 0x18272c, Water = 0x237485;
        public const int Drop = 0x9b6b46, Rift = 0xc36751;

        static int Shade(int color, int light)
        {
            int r = (color >> 16) + light;
            int g = ((color >> 8) & 255) + light;
            int b = (color & 255) + light;
            return (Math.Max(0, Math.Min(255, r)) << 16) | (Math.Max(0, Math.Min(255,g)) << 8)
                 | Math.Max(0, Math.Min(255,b));
        }

        static int Blend(int a, int b, int weight)
        {
            int t = Math.Min(256, Math.Max(0, weight)), s = 256-t;
            return ((((a&0xff00ff)*s + (b&0xff00ff)*t) >> 8) & 0xff00ff)
                 | ((((a&0xff00)*s + (b&0xff00)*t) >> 8) & 0xff00);
        }

        // Chamfer distance in thirds of a cell to the nearest other material.
        static byte[] Rim(Map m)
        {
            byte[] d = new byte[m.Count];
            int w = m.W;
            byte[] t = m.Tiles;
            for (int i = 0; i < d.Length; ++i) d[i] = 196;
            for (int i = w+1; i < t.Length-w-1; ++i)
            {
                if (i%w == 0 || i%w == w-1) continue;
                if (t[i-1] != t[i] || t[i+1] != t[i] || t[i-w] != t[i] || t[i+w] != t[i]) d[i] = 1;
                else d[i] = (byte)Math.Min(196, Math.Min(3+Math.Min(d[i-w], d[i-1]), 4+Math.Min(d[i-w-1], d[i-w+1])));
            }
            for (int i = t.Length-w-2; i > w; --i)
            {
                if (d[i] == 1 || i%w == 0 || i%w == w-1) continue;
                d[i] = (byte)Math.Min(d[i], Math.Min(3+Math.Min(d[i+w],d[i+1]), 4+Math.Min(d[i+w-1],d[i+w+1])));
            }
            return d;
        }

        public static Bitmap Paint(Map m, Map then = null)
        {
            int w = m.W, h = m.H;
            var pixels = new int[m.Count];
            var rim = Rim(m);
            uint seed = Dice.Mix(unchecked((uint)m.Config.Seed));
            Parallel.For(0, h, y =>
            {
                for (int x = 0, i = y*w; x < w; ++x, ++i)
                {
                    int d = rim[i], rgb;
                    int grit = (int)(Dice.Mix((uint)i ^ seed) >> 28) - 8;
                    double longWave = Stone.Noise(seed+231, x/108.0, y/92.0);
                    double fault = Stone.Noise(seed+233, (x*.74+y*.61)/42.0, (x*.63-y*.78)/13.0);
                    double fine = Stone.Noise(seed+232, x/7.6, y/7.6);
                    int shade = (int)(14*longWave + 6*fault + 4*fine);
                    int slope = (x > 0 && x < w-1 && y > 0 && y < h-1)
                        ? rim[i+1] + rim[i+w] - rim[i-1] - rim[i-w] : 0;
                    slope = Math.Max(-8, Math.Min(8, slope));
                    switch ((Ground)m.Tiles[i])
                    {
                        case Ground.Floor:
                            rgb = Blend(0x958369, 0xd1c5a6, Math.Min(254, d*9+42));
                            rgb = Shade(rgb, shade + grit + (d < 21 ? -slope*2 : 0));
                            if (d == 1) rgb = Blend(rgb, 0x644d35, 92);
                            break;
                        case Ground.Water:
                            rgb = Blend(0x61b8b2, 0x11566b, Math.Min(256, d*9));
                            if (d == 1) rgb = 0x8bcfc1;
                            if ((y+(int)(fault*2)) % 6 == 0 && fine > .21) rgb = Blend(rgb,0x9de8d6,80);
                            rgb = Shade(rgb, shade/2 + grit/2);
                            break;
                        case Ground.Drop:
                            rgb = Blend(0x845331, 0x100f16, Math.Min(256, d*16));
                            if (d == 1) rgb = 0xe7a25b;
                            if (d > 1 && d < 18 && (x+y/2)%4 == 0) rgb = Blend(rgb,0x150f11,135);
                            rgb = Shade(rgb, grit/2 + (d < 17 ? slope : 0));
                            break;
                        case Ground.Rift:
                            rgb = d == 1 ? 0xe07862 : Blend(0x7d3830, 0x170f18, Math.Min(256,d*28));
                            rgb = Shade(rgb, grit/2);
                            break;
                        default:
                            rgb = Shade(Rock, shade/3 + grit/3);
                            double stratum = longWave * 3.2 + fault * .45 + fine * .15;
                            if (Math.Abs(stratum - Math.Round(stratum)) < .044) rgb = Shade(rgb, 6);
                            if (d < 42)
                            {
                                int band = (int)(d + fine * 2.3 + fault * 5);
                                if (band % 10 == 0) rgb = Shade(rgb, 9);
                                if (d < 17)
                                {
                                    rgb = Shade(rgb, (17 - d) + slope * 2);
                                    if ((x-y) % 4 == 0) rgb = Shade(rgb, -11);
                                }
                                if (d == 1) rgb = 0x0b1417;
                            }
                            break;
                    }
                    if (then != null && then.Tiles[i] != m.Tiles[i])
                    {
                        int tint = m.Free(i) ? 0x63ffe1 : then.Free(i) ? 0xff6354 : 0xe3aa5b;
                        rgb = Blend(rgb, tint, 208);
                    }
                    pixels[i] = rgb | unchecked((int)0xff000000);
                }
            });
            var image = new Bitmap(w,h,PixelFormat.Format32bppPArgb);
            var data = image.LockBits(new Rectangle(0,0,w,h),ImageLockMode.WriteOnly,PixelFormat.Format32bppPArgb);
            Marshal.Copy(pixels,0,data.Scan0,pixels.Length);
            image.UnlockBits(data);
            return image;
        }
    }
}
