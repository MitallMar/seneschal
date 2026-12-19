using System;
using System.Collections.Generic;

namespace Dolya.Lab
{
    // A sparse scaffold supplies long-range continuity. It is not a navigation graph.
    internal sealed class Structure
    {
        internal sealed class Edge
        {
            public int A, B;
            public double Length, Weight;
            public bool Spine, Keep;
        }

        public readonly List<Point2> Points = new List<Point2>();
        public readonly List<Edge> Edges = new List<Edge>();
        readonly Map map;
        readonly Dice random;
        public readonly double Spacing;
        public readonly double Unit;

        public Structure(Map m)
        {
            map = m;
            random = new Dice(m.Config.Seed, 41);
            Unit = Math.Sqrt(m.W / 1440.0);
            int total = (int)Math.Round((38 + .68 * m.Config.Chambers) * Unit * Unit);
            Spacing = Math.Sqrt((double)m.Count / total);
            if (m.Marks.Count == 0) PlaceLandmarks();
            else
            {
                // A stratified map supplies its entrances, landings and permanent rooms.
                foreach (var mark in m.Marks) Points.Add(map.Pos(mark.Cell));
            }
            if (m.Variant != 0) random = new Dice(m.Config.Seed, unchecked(41 + m.Variant * 100));
            for (int i = Points.Count; i < total; ++i) Scatter();
            Triangulate();
            for (int dest = 1; dest <= 3; ++dest) Reserve(dest);
            Connect();
        }

        void Mark(string id, string name, double x, double y, int radius)
        {
            for (int i = 0; i < map.Config.Entrance; ++i)
            {
                double oldX = x; x = 1 - y; y = oldX;
            }
            int cell = map.Id((int)(x * map.W), (int)(y * map.H));
            Points.Add(map.Pos(cell));
            map.Marks.Add(new Landmark(id, name, cell, (int)Math.Round(radius * Unit)));
        }

        void PlaceLandmarks()
        {
            Mark("mouth", "Устье", random.Range(.32, .68), random.Range(.075, .16), 45);
            Mark("first", "Соляная лестница", random.Range(.085, .20), random.Range(.55, .81), 37);
            Mark("second", "Глухой колодец", random.Range(.40, .61), random.Range(.79, .925), 38);
            Mark("third", "Чёрный уступ", random.Range(.79, .915), random.Range(.56, .84), 36);
            Mark("camp", "Стоянка", random.Range(.23, .42), random.Range(.30, .47), 44);
            Mark("cache", "Тайник", random.Range(.62, .77), random.Range(.31, .49), 28);
        }

        void Scatter()
        {
            Point2 best = new Point2();
            double high = -1;
            for (int j = 0; j < 17; ++j)
            {
                double x = random.Range(-.92, .92), y = random.Range(-.90, .90);
                if (Math.Pow(x, 4) + Math.Pow(y, 4) > .84) { --j; continue; }
                var q = new Point2((x + 1) * .5 * map.W, (y + 1) * .5 * map.H);
                double score = double.MaxValue;
                foreach (var p in Points) score = Math.Min(score, (p - q).Len2);
                score *= random.Range(.65, 1.35);
                if (score > high) { high = score; best = q; }
            }
            Points.Add(best);
        }

        static double Cross(Point2 a, Point2 b) { return a.X * b.Y - a.Y * b.X; }
        static bool Intersects(Point2 a, Point2 b, Point2 c, Point2 d)
        {
            return Cross(b-a, c-a) * Cross(b-a, d-a) < 0 && Cross(d-c, a-c) * Cross(d-c, b-c) < 0;
        }

        // Greedy planar triangulation of irregular sites. Long hull edges are
        // expensive and are used only if a second approach actually needs one.
        void Triangulate()
        {
            var candidates = new List<Edge>();
            for (int i = 0; i < Points.Count; ++i)
                for (int j = i + 1; j < Points.Count; ++j)
                {
                    double len = (Points[i] - Points[j]).Len;
                    double penalty = Math.Max(1, len / (Spacing * 1.47));
                    candidates.Add(new Edge { A = i, B = j, Length = len,
                        Weight = len * random.Range(.81, 1.24) * penalty * penalty });
                }
            candidates.Sort((a, b) => a.Length.CompareTo(b.Length));
            foreach (var e in candidates)
            {
                bool ok = true;
                foreach (var f in Edges)
                {
                    if (e.A == f.A || e.A == f.B || e.B == f.A || e.B == f.B) continue;
                    if (Intersects(Points[e.A], Points[e.B], Points[f.A], Points[f.B]))
                    { ok = false; break; }
                }
                if (ok) Edges.Add(e);
            }
        }

        sealed class Arc
        {
            public int Tail, Head, Price, Capacity;
            public Edge Source;
            public Arc Reverse;
        }

        static void Link(List<Arc> arcs, int tail, int head, int price, Edge source)
        {
            var a = new Arc { Tail = tail, Head = head, Price = price, Capacity = 1, Source = source };
            var back = new Arc { Tail = head, Head = tail, Price = -price, Reverse = a };
            a.Reverse = back;
            arcs.Add(a); arcs.Add(back);
        }

        // Two units of min-cost flow, capacity 1 at each interior site. The second
        // augmentation can undo a bad first choice. The final raster has its own test.
        void Reserve(int dest)
        {
            var arcs = new List<Arc>();
            int count = 2 * Points.Count;
            for (int i = 0; i < count; i += 2) Link(arcs, i, i+1, 0, null);
            foreach (var e in Edges)
            {
                int weight = 1 + (int)(e.Weight * 100);
                Link(arcs, 2 * e.A + 1, 2 * e.B, weight, e);
                Link(arcs, 2 * e.B + 1, 2 * e.A, weight, e);
            }
            for (int pass = 0; pass < 2; ++pass)
            {
                var prev = new Arc[count];
                var cost = new int[count];
                for (int i = 0; i < count; ++i) cost[i] = int.MaxValue;
                cost[1] = 0;
                for (int step = 0; step < count; ++step)
                {
                    bool changed = false;
                    foreach (var a in arcs)
                    {
                        if (a.Capacity == 0 || cost[a.Tail] == int.MaxValue) continue;
                        int next = cost[a.Tail] + a.Price;
                        if (next >= cost[a.Head]) continue;
                        prev[a.Head] = a; cost[a.Head] = next; changed = true;
                    }
                    if (!changed) break;
                }
                for (int v = 2 * dest; v != 1; )
                {
                    var a = prev[v];
                    if (a == null) throw new InvalidOperationException("Disconnected scaffold");
                    --a.Capacity; ++a.Reverse.Capacity; v = a.Tail;
                }
            }
            foreach (var a in arcs) if (a.Source != null && a.Capacity == 0) a.Source.Spine = true;
        }

        static int Root(int[] tree, int i)
        {
            while (tree[i] != i) { tree[i] = tree[tree[i]]; i = tree[i]; }
            return i;
        }

        void Connect()
        {
            var tree = new int[Points.Count];
            for (int i = 0; i < tree.Length; ++i) tree[i] = i;
            Edges.Sort((a, b) => a.Weight.CompareTo(b.Weight));
            foreach (var e in Edges)
                if (e.Spine) { tree[Root(tree, e.A)] = Root(tree, e.B); e.Keep = true; }
            foreach (var e in Edges)
            {
                int a = Root(tree, e.A), b = Root(tree, e.B);
                if (a != b) { tree[a] = b; e.Keep = true; }
                else if (!e.Spine && e.Length < Spacing * 1.66)
                    e.Keep = random.Unit() < map.Config.Loops * .0057;
            }

            // Both stationary sites need a gallery even at minimum width. Connect
            // them to the spine, allowing optional branches elsewhere to collapse.
            var links = new Edge[Points.Count];
            var joined = new bool[Points.Count];
            var queue = new Queue<int>();
            foreach (var e in Edges)
            {
                if (!e.Spine) continue;
                if (!joined[e.A]) { joined[e.A] = true; queue.Enqueue(e.A); }
                if (!joined[e.B]) { joined[e.B] = true; queue.Enqueue(e.B); }
            }
            while (queue.Count != 0)
            {
                int at = queue.Dequeue();
                foreach (var e in Edges)
                {
                    if (!e.Keep || (e.A != at && e.B != at)) continue;
                    int next = e.A == at ? e.B : e.A;
                    if (joined[next]) continue;
                    joined[next] = true; links[next] = e; queue.Enqueue(next);
                }
            }
            for (int site = 4; site < map.Marks.Count; ++site)
                for (int at = site; links[at] != null; )
                {
                    var e = links[at]; e.Spine = true;
                    at = e.A == at ? e.B : e.A;
                }
        }
    }
}
