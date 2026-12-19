using System;
using System.Collections.Generic;

namespace Dolya.Lab
{
    public static class Engine
    {
        public static Map Generate(Settings settings)
        {
            settings.Validate();
            for (int attempt = 0; attempt < 16; ++attempt)
            {
                var m = new Map(settings, attempt);
                new Carving(m).Generate();
                if (!Measure(m, null)) continue;
                FixZones(m);
                return m;
            }
            throw new InvalidOperationException("Не удалось подтвердить независимые проходы. Измените параметры.");
        }

        internal static void FixZones(Map m)
        {
            // Fixed disks include all geology within them, not only the central point.
            for (int k = 0; k < m.Marks.Count; ++k)
            {
                Landmark a = m.Marks[k];
                if (a.Radius <= 0) continue;
                int x0 = a.Cell % m.W, y0 = a.Cell / m.W, r = a.Radius;
                for (int y = Math.Max(0,y0-r); y <= Math.Min(m.H-1,y0+r); ++y)
                    for (int x = Math.Max(0,x0-r); x <= Math.Min(m.W-1,x0+r); ++x)
                        if ((x-x0)*(x-x0) + (y-y0)*(y-y0) <= r*r) m.Fixed[m.Id(x,y)] = (byte)(k+1);
            }
        }

        internal static bool RetainConnected(Map m, Map baseline, out int[] queue, out int[] parent, bool keepFixedHazards = false)
        {
            queue = new int[m.Count]; parent = new int[m.Count];
            if (!m.Free(m.Start)) return false;
            int[] step = { 1, -1, m.W, -m.W };
            int n = 1;
            queue[0] = m.Start; parent[m.Start] = m.Start;
            for (int h = 0; h < n; ++h)
            {
                int i = queue[h];
                for (int k = 0; k < 4; ++k)
                {
                    int next = i + step[k];
                    if (parent[next] == 0 && m.Tiles[next] == 1)
                    {
                        parent[next] = i; queue[n++] = next;
                    }
                }
            }
            foreach (var mark in m.Marks)
                if (parent[mark.Cell] == 0) { m.Rejection = mark.Id; return false; }
            for (int i = 0; i < m.Count; ++i)
                if (m.Tiles[i] == 1 && parent[i] == 0) m.Tiles[i] = 0;
            CullHazards(m, queue, step, keepFixedHazards && baseline != null);
            for (int i = 0; i < m.Count; ++i)
            {
                if (baseline != null && m.Fixed[i] != 0 && m.Tiles[i] != baseline.Tiles[i])
                { m.Rejection = "fixed"; return false; }
            }

            return true;
        }

        // A four-connected flood is equivalent to our eight-way motion with no corner
        // cutting. Retain the full component, including long uneventful branches.
        internal static bool Measure(Map m, Map baseline, int additions = 0)
        {
            int[] queue, parent;
            if (!RetainConnected(m, baseline, out queue, out parent)) return false;
            int[] step = { 1, -1, m.W, -m.W };
            var toFloor = Survey.Distance(m, true);
            var nav = new Navigator(m);
            for (int j = 0; j < m.Routes.Length; ++j)
            {
                var pair = Survey.Verify(m, nav, m.Marks[1 + j].Cell, toFloor);
                if (pair == null)
                {
                    if (additions < 2 && Bypass(m, nav, m.Marks[1+j].Cell))
                        return Measure(m, baseline, additions+1);
                    m.Rejection = "pair" + (j+1); return false;
                }
                m.Routes[j] = pair;
            }

            foreach (byte tile in m.Tiles) ++m.Areas[tile];
            var wall = Survey.Distance(m, false);
            for (int i = 0; i < wall.Length; ++i)
                if (wall[i] > m.LargestRadius) { m.LargestRadius = wall[i]; m.LargestCell = i; }
            FindBlindEnds(m, parent, queue, wall, step);
            return true;
        }

        // A fold can merge two intended corridors. Search on a separate cost field
        // to link existing galleries across the least stone. Never convert a lake,
        // drop or fixed zone. Discard these planning costs before rechecking the map.
        internal static bool Bypass(Map m, Navigator nav, int goal)
        {
            var direct = nav.Find(m.Start, goal);
            byte[] distance;
            Survey.Close(m, direct, out distance);
            var cost = new byte[m.Count];
            int w = m.W;
            for (int i = w+1; i < m.Count-w-1; ++i)
            {
                if (m.Tiles[i] >= 2) continue;
                int x = i%w, y = i/w;
                if (x == 0 || x == w-1) continue;
                int ends = Math.Min(m.Chebyshev(i, m.Start), m.Chebyshev(i, goal));
                if (ends > 0 && distance[i] <= Math.Min(Survey.Far+6, 2*ends/3)) continue;
                if (m.Tiles[i] == 1) cost[i] = 1;
                else if (m.Fixed[i] == 0 && x > 12 && y > 12 && x < w-13 && y < m.H-13)
                    cost[i] = (byte)(6 + (int)(2.7 * Stone.Noise(531,x/26.0,y/26.0)));
            }
            return OpenCorridor(m, nav.Find(m.Start, goal, null, 0, null, cost));
        }

        internal static bool OpenCorridor(Map m, Path route, byte[] allowed = null)
        {
            if (route == null) return false;
            int w = m.W;
            bool changed = false;
            foreach (int i in route.Cells)
            {
                int cx = i%w, cy = i/w;
                int radius = 4 + (int)(3 * Stone.Noise(838,cx/23.0,cy/23.0));
                for (int y = Math.Max(2,cy-radius); y <= Math.Min(m.H-3,cy+radius); ++y)
                    for (int x = Math.Max(2,cx-radius); x <= Math.Min(w-3,cx+radius); ++x)
                    {
                        int p = y*w+x;
                        if (m.Tiles[p] != 0 || m.Fixed[p] != 0 || (allowed != null && allowed[p] == 0)) continue;
                        if ((x-cx)*(x-cx)+(y-cy)*(y-cy) > radius*radius) continue;
                        m.Tiles[p] = 1;
                        changed = true;
                    }
            }
            return changed;
        }

        // A landlocked pool behind solid rock is not part of this explorable layer.
        static void CullHazards(Map m, int[] queue, int[] step, bool keepFixedHazards)
        {
            var seen = new bool[m.Count];
            for (int cell = 0; cell < m.Count; ++cell)
            {
                byte kind = m.Tiles[cell];
                if (kind < 2 || seen[cell]) continue;
                int size = 1;
                bool touches = false;
                seen[cell] = true; queue[0] = cell;
                for (int head = 0; head < size; ++head)
                {
                    int i = queue[head];
                    for (int k = 0; k < 4; ++k)
                    {
                        int next = i + step[k];
                        if (m.Tiles[next] == 1) touches = true;
                        if (m.Tiles[next] != kind || seen[next]) continue;
                        seen[next] = true; queue[size++] = next;
                    }
                }
                if (!touches || size < 12)
                {
                    // A change outside a protected room can sever a lake or rift.
                    // Only trim the unprotected remainder. Never restore floor here.
                    for (int j = 0; j < size; ++j)
                        if (!keepFixedHazards || m.Fixed[queue[j]] == 0) m.Tiles[queue[j]] = 0;
                }
            }
        }

        // A potential tip counts only if closing one narrow cross section strands
        // a real pocket of at least 100 cells. Two tips in that same pocket count once.
        static void FindBlindEnds(Map m, int[] parent, int[] queue, byte[] wall, int[] step)
        {
            var occupied = new bool[m.Count];
            var visited = new int[m.Count];
            int stamp = 0, cap = m.Count / 110;
            foreach (int tip in m.Tips)
            {
                if (!m.Free(tip) || occupied[tip]) continue;
                int at = tip;
                for (int d = 0; d < 145 && at != m.Start; ++d, at = parent[at])
                {
                    if (d < 26 || d % 5 != 0 || wall[at] > 9 || m.Chebyshev(tip, at) < 20) continue;
                    int r = Math.Min(13, wall[at] * 2 + 3);
                    int n = 1;
                    ++stamp; queue[0] = tip; visited[tip] = stamp;
                    bool duplicate = false;
                    for (int h = 0; h < n && n < cap; ++h)
                    {
                        int p = queue[h];
                        if (occupied[p]) { duplicate = true; break; }
                        for (int k = 0; k < 4; ++k)
                        {
                            int next = p + step[k];
                            if (visited[next] == stamp || m.Tiles[next] != 1) continue;
                            if (m.Chebyshev(next, at) <= r) continue;
                            visited[next] = stamp; queue[n++] = next;
                        }
                    }
                    if (duplicate) break;
                    if (n < 100 || n >= cap) continue;
                    bool named = false;
                    foreach (var a in m.Marks)
                        if (visited[a.Cell] == stamp || m.Chebyshev(a.Cell, at) <= r) named = true;
                    if (named) break;
                    m.BlindEnds.Add(new BlindEnd { Tip = tip, Neck = at, Radius = r, Area = n });
                    for (int j = 0; j < n; ++j) occupied[queue[j]] = true;
                    break;
                }
            }
        }
    }
}
