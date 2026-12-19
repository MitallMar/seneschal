using System;
using System.Collections.Generic;
using System.Threading.Tasks;

namespace Dolya.Lab
{
    // Five scalar fields are carved continuously before classifying individual cells.
    // The thin protected thalweg belongs to the scaffold, not to the solver.
    internal sealed class Carving
    {
        readonly Map map;
        readonly Settings s;
        readonly Structure net;
        readonly double unit, gap;
        readonly float[] floor, core, water, drop, rift;
        readonly uint seed;
        readonly int w, h;
        const double Margin = 20;

        readonly int broadSide;

        // Zero retains the uniform distribution used by the original laboratory.
        double Spread(double x)
        {
            return 1 + .34 * broadSide * Math.Tanh((x / w - .5) * 5);
        }

        public Carving(Map m, int broadSide = 0)
        {
            this.broadSide = broadSide;
            map = m; s = m.Config; w = m.W; h = m.H;
            net = new Structure(m);
            unit = net.Unit; gap = net.Spacing;
            floor = Field(); core = Field(); water = Field(); drop = Field(); rift = Field();
            seed = Dice.Mix(unchecked((uint)(s.Seed + map.Variant * 1009)));
        }

        float[] Field()
        {
            var a = new float[map.Count];
            for (int i = 0; i < a.Length; ++i) a[i] = -(float)Margin;
            return a;
        }

        Dice Stream(int tag) { return new Dice(s.Seed, 100000 * map.Variant + tag); }

        // Union of tapered strokes and elongated pockets, stored as a signed distance
        // near the edge. Stamps are clipped, never wrapped around the canvas.
        void Stamp(float[] field, Point2 p, double radius, double fade)
        {
            double reach = radius + fade;
            int x0 = Math.Max(1, (int)(p.X - reach)), x1 = Math.Min(w - 2, (int)(p.X + reach + 1));
            int y0 = Math.Max(1, (int)(p.Y - reach)), y1 = Math.Min(h - 2, (int)(p.Y + reach + 1));
            for (int y = y0; y <= y1; ++y)
            {
                double dy = y - p.Y;
                int i = y * w + x0;
                for (int x = x0; x <= x1; ++x, ++i)
                {
                    double dx = x - p.X;
                    double d2 = dx * dx + dy * dy, d = radius - field[i];
                    if (d > 0 && d2 < d * d && d2 < reach * reach)
                        field[i] = (float)(radius - Math.Sqrt(d2));
                }
            }
        }

        void Pocket(float[] field, Point2 p, Point2 axis, double along, double across)
        {
            double r = Math.Max(along, across) + Margin;
            int x0 = Math.Max(1, (int)(p.X-r)), x1 = Math.Min(w-2, (int)(p.X+r+1));
            int y0 = Math.Max(1, (int)(p.Y-r)), y1 = Math.Min(h-2, (int)(p.Y+r+1));
            for (int y = y0; y <= y1; ++y)
            {
                int i = y * w + x0;
                double dy = y - p.Y;
                for (int x = x0; x <= x1; ++x, ++i)
                {
                    double dx = x - p.X;
                    double a = (dx * axis.X + dy * axis.Y) / along;
                    double b = (dy * axis.X - dx * axis.Y) / across;
                    double score = (1 - Math.Sqrt(a*a + b*b)) * Math.Min(along, across);
                    if (score > field[i]) field[i] = (float)score;
                }
            }
        }

        // Recursive displacement keeps large folds and small turns at different scales.
        static void Fold(List<Point2> points, Point2 a, Point2 b, double rough, int depth, Dice rnd)
        {
            if (depth == 0) { points.Add(b); return; }
            var mid = a + (b-a) * rnd.Range(.36,.64) + (b-a).Normal * rnd.Range(-rough, rough);
            Fold(points, a, mid, rough * .82, depth-1, rnd);
            Fold(points, mid, b, rough * .82, depth-1, rnd);
        }

        void Stroke(float[] field, Point2 a, Point2 b, double width, double rough, Dice rnd,
                    double protect = 0, bool pointed = false)
        {
            var line = new List<Point2> { a };
            Fold(line, a, b, rough, 4, rnd);
            double phase = rnd.Turn(), phase2 = rnd.Turn();
            int last = line.Count - 1;
            for (int i = 1; i <= last; ++i)
            {
                var u = line[i-1]; var d = line[i] - u;
                int steps = Math.Max(1, (int)Math.Ceiling(d.Len / (protect > 0 ? 1.6 : Math.Min(3, width * .62))));
                for (int j = 0; j <= steps; ++j)
                {
                    double f = (double)j / steps, t = (i-1 + f) / last;
                    double k = 1 + .35 * Math.Sin(9*t + phase) + .21 * Math.Sin(21*t + phase2);
                    if (pointed) k *= .12 + .88 * Math.Sin(t * Math.PI);
                    Point2 q = u + d * f;
                    Stamp(field, q, k * width, field == rift ? 4 : 12);
                    if (protect > 0) Stamp(core, q, Math.Max(1.75, protect * k), 7);
                }
            }
        }

        void Halls()
        {
            double scale = .53 + s.Space * .009;
            var rnd = Stream(208);
            double tilt = rnd.Turn();
            var sites = net.Points;
            for (int i = 0; i < sites.Count; ++i)
            {
                Point2 p = sites[i];
                bool big = i >= 6 && i % 11 == 6;
                double r = gap * (big ? rnd.Range(.48,.74) : rnd.Range(.075,.35)) * scale;
                if (broadSide != 0) r *= Spread(p.X);
                if (i < 6) r = Math.Max(r, 18 * unit);
                var dir = Point2.Polar(tilt + rnd.Range(-1.3,1.3));
                Pocket(floor, p, dir, r * rnd.Range(.97,1.42), r * rnd.Range(.55,.95));
                int lobes = big ? 7 : 3;
                for (int j = 0; j < lobes; ++j)
                {
                    var q = p + dir * (r * rnd.Range(-1.2,1.2)) + dir.Normal * (r * rnd.Range(-.86,.86));
                    double axis = r * rnd.Range(.36,.86);
                    Pocket(floor, q, Point2.Polar(tilt + rnd.Range(-1.4,1.4)), axis, axis * rnd.Range(.36,.83));
                }
                if (i < 6) Stamp(core, p, (i < 4 ? 17 : 10) * unit, 10);
            }
        }

        void Galleries()
        {
            var degree = new int[net.Points.Count];
            foreach (var e in net.Edges)
            {
                if (!e.Keep) continue;
                ++degree[e.A]; ++degree[e.B];
                var rnd = Stream(1000 + e.A * 256 + e.B);
                double width = unit * (.49 + .011 * s.Width) * rnd.Range(4.5, 17.5);
                if (broadSide != 0) width *= Spread(.5 * (net.Points[e.A].X + net.Points[e.B].X));
                if (e.Spine) width *= 1.18;
                Stroke(floor, net.Points[e.A], net.Points[e.B], width, .055 + s.Bend * .0049,
                       rnd, e.Spine ? Math.Max(2.4, width * .28) : 0);
            }
            for (int i = 6; i < degree.Length; ++i)
                if (degree[i] == 1) map.Tips.Add(map.Id(net.Points[i]));
        }

        void SidePassages()
        {
            var rnd = Stream(609);
            int count = (int)Math.Round(s.Spurs * net.Points.Count * .009);
            for (int j = 0; j < count; ++j)
            {
                Point2 p = net.Points[rnd.Index(net.Points.Count)], best = p;
                double high = double.NegativeInfinity;
                for (int k = 0; k < 18; ++k)
                {
                    Point2 q = p + Point2.Polar(rnd.Turn()) * rnd.Range(.43, 1.03) * gap;
                    if (q.X < 24 || q.Y < 24 || q.X > w-24 || q.Y > h-24) continue;
                    double score = -floor[map.Id(q)] - .5 * floor[map.Id(q * .81 + p * .19)] + rnd.Unit() * 7;
                    if (score > high) { best = q; high = score; }
                }
                if (high < 6) continue;
                double neck = rnd.Range(3.2, 8.0) * (.7 + s.Width * .006) * unit;
                Stroke(floor, p, best, neck, .105 + .0036 * s.Bend, rnd);
                Stamp(floor, best, rnd.Range(6,16) * unit, 9);
                map.Tips.Add(map.Id(best));
            }
        }

        void Basins(float[] field, int amount, bool wet)
        {
            if (amount == 0) return;
            var rnd = Stream(wet ? 905 : 907);
            int count = (int)Math.Ceiling(amount * net.Points.Count * (wet ? .0037 : .0031));
            double tilt = rnd.Turn();
            for (int j = 0; j < count; ++j)
            {
                var p = net.Points[6 + rnd.Index(net.Points.Count-6)];
                var dir = Point2.Polar(tilt + rnd.Range(-.92, .92));
                double r = rnd.Range(.18,.50) * gap * (.65 + amount * .006);
                if (wet && broadSide != 0) r *= Spread(p.X);
                p += dir.Normal * rnd.Range(-.92, .92) * r;
                double breadth = rnd.Range(.24,.69) * r;
                Pocket(field, p, dir, r, breadth);
                for (int k = 0; k < 4; ++k)
                {
                    var q = p + dir * rnd.Range(-.94,.94) * r + dir.Normal * rnd.Range(-.96,.96) * breadth;
                    Pocket(field, q, Point2.Polar(tilt + rnd.Range(-1.2,1.2)), r * rnd.Range(.3,.7), breadth * rnd.Range(.35,.8));
                }
                if (wet && j % 4 == 0)
                    Stroke(field, p - dir * r, p + dir * (3.4*r), 6 * unit, .32, rnd, 0, true);
            }
        }

        void Faults()
        {
            var rnd = Stream(911);
            double angle = rnd.Turn();
            int count = (int)Math.Ceiling(s.Rifts * net.Points.Count * .0049);
            for (int i = 0; i < count; ++i)
            {
                Point2 p = net.Points[rnd.Index(net.Points.Count)];
                var d = Point2.Polar(angle + rnd.Range(-.66,.66)) * gap * rnd.Range(.46,1.31);
                p += d.Normal * rnd.Range(-.38,.38);
                double width = rnd.Range(2.7,7.1) * unit * (.62 + s.Rifts * .007);
                Stroke(rift, p - d * .83, p + d, width, .145, rnd, 0, true);
                if (i % 3 == 0)
                    Stroke(rift, p, p + d*.56 + d.Normal*.41, width * .65, .21, rnd, 0, true);
            }
        }

        void Classify()
        {
            Parallel.For(1, h-1, y =>
            {
                int row = y * w;
                for (int x = 1; x < w-1; ++x)
                {
                    int i = row + x;
                    if (floor[i] <= -Margin && core[i] < -7) continue;
                    double broad = Stone.Noise(seed, x/39.0, y/39.0);
                    double seam = Stone.Noise(seed+13, x/13.0, y/13.0);
                    double grain = Stone.Noise(seed+61, x/4.5, y/4.5);
                    double edge = Math.Min(Math.Min(x,w-1-x), Math.Min(y,h-1-y));
                    double f = floor[i] + (10*broad + 5.2*seam + 2.8*grain) * unit;
                    double cutoff = edge + 8*broad + 2*grain - 16 * unit;
                    if (cutoff < 0 && core[i] < 0) continue;
                    double keep = core[i] + .9 * seam + .46 * grain;
                    if (f < 0 && keep < 0) continue;
                    double flake = Stone.Noise(seed+131, x / 22.0, y / 22.0);
                    double shore = 6.7 * flake - 3.6 * seam + 2.1 * grain;
                    Ground g = Ground.Floor;
                    if (water[i] + shore > 0) g = Ground.Water;
                    else if (drop[i] - shore > 0) g = Ground.Drop;
                    else if (rift[i] + 1.35 * seam - 1.28 * grain > 0) g = Ground.Rift;
                    map.Tiles[i] = (byte)g;
                }
            });
        }

        public void Generate()
        {
            Halls(); Galleries(); SidePassages();
            Basins(water, s.Water, true); Basins(drop, s.Drops, false); Faults();
            Classify();
            foreach (var mark in map.Marks)
            {
                int r = (int)Math.Round((mark == map.Marks[0] ? 16 : 12) * unit);
                for (int y = -r; y <= r; ++y)
                    for (int x = -r; x <= r; ++x)
                        if (x*x + y*y <= r*r) map.Tiles[mark.Cell + y*w + x] = 1;
            }
            Banks.Restore(map, core);
        }
    }
}
