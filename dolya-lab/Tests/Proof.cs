using System;
using System.Collections.Generic;

namespace Dolya.Lab
{
    // Independent checks use no generator flood, chamfer transform or witness code.
    internal static class Proof
    {
        public static int Pairs;
        public static long Cells;
        static void Require(bool ok, string error)
        {
            if (!ok) throw new InvalidOperationException(error);
        }

        static int Flood(Map m, int from, int barrier, int radius, int[] visited, int stamp, int[] stack)
        {
            int w = m.W;
            int[] d = { w, -w, 1, -1 };
            int n = 1, count = 0;
            visited[from] = stamp;
            stack[0] = from;
            while (n > 0)
            {
                int p = stack[--n]; ++count;
                foreach (int dir in d)
                {
                    int i = p + dir;
                    if (visited[i] == stamp || m.Tiles[i] != 1) continue;
                    if (barrier >= 0 && Math.Abs(i%w-barrier%w) <= radius && Math.Abs(i/w-barrier/w) <= radius) continue;
                    visited[i] = stamp; stack[n++] = i;
                }
            }
            return count;
        }

        public static void Check(Map m)
        {
            int w = m.W;
            Require(m.Marks.Count == 6 && m.Routes.Length == 3,"landmark count");
            Require(m.Marks[0].Id == "mouth","entrance");
            var ids = new HashSet<int>();
            foreach (var a in m.Marks)
            {
                Require(ids.Add(a.Cell) && m.Free(a.Cell),"landmark blocked/overlap");
                int x = a.Cell%w, y = a.Cell/w;
                for (int v = -a.Radius; v <= a.Radius; ++v)
                    for (int u = -a.Radius; u <= a.Radius; ++u)
                        if (u*u+v*v <= a.Radius*a.Radius)
                            Require(m.Fixed[(y+v)*w+x+u] != 0,"missing fixed disk");
            }
            var totals = new int[5];
            for (int i = 0; i < m.Count; ++i)
            {
                if (i < w || i >= m.Count-w || i%w == 0 || i%w == w-1) Require(m.Tiles[i] == 0,"open border");
                ++totals[m.Tiles[i]];
            }
            for (int i = 0; i < totals.Length; ++i) Require(totals[i] == m.Areas[i],"area counts");
            if (m.Config.Water == 0) Require(totals[2] == 0,"water off");
            if (m.Config.Drops == 0) Require(totals[3] == 0,"drops off");
            if (m.Config.Rifts == 0) Require(totals[4] == 0,"rifts off");
            int[] seen = new int[m.Count], stack = new int[m.Count];
            int pass = 1;
            Require(Flood(m,m.Start,-1,0,seen,pass,stack) == totals[1],"unreachable dry land");
            Cells += totals[1];
            foreach (var b in m.BlindEnds)
            {
                Require(m.Free(b.Tip) && m.Free(b.Neck) && b.Area >= 100,"false tip");
                Require(Flood(m,b.Tip,b.Neck,b.Radius,seen,++pass,stack) == b.Area,"pocket area");
                Require(seen[m.Start] != pass,"blind end connected after closure");
            }
            for (int i = 0; i < m.Routes.Length; ++i)
            {
                Pair p = m.Routes[i];
                int dest = m.Marks[i+1].Cell;
                Walk(m,p.Shortest,dest); Walk(m,p.A,dest); Walk(m,p.B,dest);
                Require(p.Shortest.Metres < Math.Min(p.A.Metres,p.B.Metres)+.0001,"shortest exceeded");
                Separation(m,p);
                ++Pairs;
            }
        }

        static void Walk(Map m, Path path, int dest)
        {
            int[] cells = path.Cells;
            Require(cells[0] == m.Start && cells[cells.Length-1] == dest,"path endpoints");
            var used = new HashSet<int>();
            double metres = 0;
            for (int k = 0; k < cells.Length; ++k)
            {
                int i = cells[k];
                Require(used.Add(i) && m.Free(i),"path cycle/blocked");
                if (k == 0) continue;
                int a = cells[k-1], x = i%m.W-a%m.W, y = i/m.W-a/m.W;
                Require(Math.Abs(x) <= 1 && Math.Abs(y) <= 1,"path jump");
                Require(m.Free(a+x) && m.Free(a+y*m.W),"corner cut");
                metres += Math.Sqrt(x*x+y*y) * Map.Step;
            }
            Require(Math.Abs(metres-path.Metres) < 1e-6,"distance");
        }

        static int Nearest(int[] ax, int[] ay, int x, int y)
        {
            int min = int.MaxValue;
            for (int j = 0; j < ax.Length; ++j)
            {
                int dx = Math.Abs(ax[j]-x);
                if (dx >= min) continue;
                min = Math.Min(min,Math.Max(dx, Math.Abs(ay[j]-y)));
            }
            return min;
        }

        static int TestCell(Map m, int[] ax, int[] ay, int x, int y)
        {
            int last = ax.Length-1;
            int ends = Math.Min(Math.Max(Math.Abs(ax[0]-x),Math.Abs(ay[0]-y)),
                                Math.Max(Math.Abs(ax[last]-x),Math.Abs(ay[last]-y)));
            int d = Nearest(ax,ay,x,y);
            Require(ends == 0 || d > Math.Min(18,ends/2),"path inside closed band");
            return d;
        }

        static void Separation(Map m, Pair p)
        {
            int w = m.W, n = p.A.Cells.Length;
            var ax = new int[n]; var ay = new int[n];
            for (int i = 0; i < n; ++i)
            { ax[i] = p.A.Cells[i]%w; ay[i] = p.A.Cells[i]/w; }
            double far = 0;
            int x = ax[0], y = ay[0], prev = 0;
            foreach (int cell in p.B.Cells)
            {
                int u = cell%w, v = cell/w;
                int d = TestCell(m,ax,ay,u,v);
                if (prev >= 48 && d >= 48) far += (x != u && y != v ? Math.Sqrt(2) : 1) * 2.5;
                if (x != u && y != v)
                {
                    TestCell(m,ax,ay,x,v); TestCell(m,ax,ay,u,y);
                }
                prev = d; x = u; y = v;
            }
            Require((int)(far * 100 / p.B.Metres) == p.FarPercent && p.FarPercent >= 45,"far fraction");
            int r = p.IslandRadius, c = p.IslandCell;
            Require(r >= 16,"thin core");
            // Winding by summing signed angles, independent of generator scan conversion.
            double angle = Turn(m,p.A,c) - Turn(m,p.B,c);
            Require(Math.Abs(Math.Abs(angle) - 2*Math.PI) < 1e-5,"core is outside the routes");
            for (int dy = 1-r; dy < r; ++dy)
                for (int dx = 1-r; dx < r; ++dx)
                    Require(!m.Free(c+dx+dy*w),"hole in solid core");
        }

        static double Turn(Map m, Path p, int c)
        {
            Point2 prev = m.Pos(m.Start)-m.Pos(c);
            double angle = 0;
            foreach (int id in p.Cells)
            {
                var a = m.Pos(id)-m.Pos(c);
                angle += Math.Atan2(prev.X*a.Y-prev.Y*a.X,prev.X*a.X+prev.Y*a.Y);
                prev = a;
            }
            return angle;
        }

        public static void Fixed(Map basis, Map changed)
        {
            int immutable = 0, delta = 0, gain = 0, loss = 0;
            for (int i = 0; i < basis.Marks.Count; ++i)
            {
                var a = basis.Marks[i]; var b = changed.Marks[i];
                Require(a.Cell == b.Cell && a.Radius == b.Radius && a.Id == b.Id,"moved landmark");
            }
            for (int i = 0; i < basis.Count; ++i)
            {
                Require(basis.Fixed[i] == changed.Fixed[i],"zone id changed");
                if (basis.Fixed[i] != 0)
                { ++immutable; Require(basis.Tiles[i] == changed.Tiles[i],"fixed terrain changed"); }
                if (basis.Tiles[i] != changed.Tiles[i])
                {
                    ++delta;
                    if (basis.Free(i)) ++loss;
                    if (changed.Free(i)) ++gain;
                }
            }
            Require(immutable > 10000 && delta > 0,"no fixed cells or no change");
            Require(delta == changed.Changes && gain == changed.Opened && loss == changed.Closed,"drift counts");
        }

        public static void Fixtures()
        {
            var m = new Map(new Settings(),0,460,340);
            int start = m.Id(45,170), dest = m.Id(415,170);
            m.Marks.Add(new Landmark("a","",start,4));
            var nav = new Navigator(m);
            for (int y = 10; y < 330; ++y)
                for (int x = 10; x < 450; ++x) m.Tiles[m.Id(x,y)] = 1;
            Require(Survey.Verify(m,nav,dest,Survey.Distance(m,true)) == null,"wide empty hall false positive");
            for (int k = 0; k < 5; ++k)
            {
                if (k == 1) continue;
                for (int y = 93; y <= 246; ++y)
                    for (int x = 132; x <= 327; ++x) m.Tiles[m.Id(x,y)] = (byte)k;
                var pair = Survey.Verify(m,nav,dest,Survey.Distance(m,true));
                Require(pair != null,"missed split around material "+k);
                Separation(m,pair);
            }
            for (int y = 1; y < m.H-1; ++y)
                for (int x = 215; x <= 246; ++x) m.Tiles[m.Id(x,y)] = (byte)(y >= 60 && y <= 68 ? 1 : 0);
            Require(nav.Find(start,dest) != null,"missing neck control");
            Require(Survey.Verify(m,nav,dest,Survey.Distance(m,true)) == null,"shared neck false positive");
            Array.Clear(m.Tiles,0,m.Count);
            for (int x = 29; x < 430; ++x)
                for (int y = 164; y <= 177; ++y) m.Tiles[m.Id(x,y)] = 1;
            Require(Survey.Verify(m,nav,dest,Survey.Distance(m,true)) == null,"parallel lanes false positive");
            Array.Clear(m.Tiles,0,m.Count);
            m.Tiles[start] = m.Tiles[start+461] = 1;
            Require(nav.Find(start,start+461) == null,"diagonal corner");
            Require(nav.Find(start,start).Metres == 0,"same point");
            Require(nav.Find(start,start+1) == null,"solid destination");
            Console.WriteLine("Fixtures passed. Hall, single neck, adjacent lanes, 4 island types, corner and endpoints.");
        }
    }
}
