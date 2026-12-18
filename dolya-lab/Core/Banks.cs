using System;
using System.Collections.Generic;

namespace Dolya.Lab
{
    // A lake may cut a reserved gallery. Connect its severed mouths by the cheapest
    // nearby bank. Digging costs more than walking, crossing water or a void is illegal.
    internal static class Banks
    {
        public static void Restore(Map m, float[] crest)
        {
            int w = m.W;
            var t = m.Tiles;
            int[] step = { 1, -1, w, -w };
            var seen = new bool[m.Count];
            var queue = new int[m.Count];
            var portals = new List<int>();
            var cost = new int[m.Count];
            var parent = new int[m.Count];
            for (int first = 0; first < t.Length; ++first)
            {
                if (t[first] < 2 || seen[first] || crest[first] < -1) continue;
                int x0 = first % w, x1 = x0, y0 = first / w, y1 = y0;
                int count = 1;
                portals.Clear(); seen[first] = true; queue[0] = first;
                for (int h = 0; h < count; ++h)
                {
                    int i = queue[h], x = i % w, y = i / w;
                    x0 = Math.Min(x0,x); x1 = Math.Max(x1,x);
                    y0 = Math.Min(y0,y); y1 = Math.Max(y1,y);
                    for (int k = 0; k < 4; ++k)
                    {
                        int n = i + step[k];
                        if (t[n] == 1 && crest[n] > -.75f && crest[i] > -1) portals.Add(n);
                        if (t[n] < 2 || seen[n]) continue;
                        seen[n] = true; queue[count++] = n;
                    }
                }
                if (portals.Count < 2 || !portals.Exists(p => m.Chebyshev(p, portals[0]) > 5)) continue;
                x0 = Math.Max(3, x0-24); x1 = Math.Min(w-4, x1+24);
                y0 = Math.Max(3, y0-24); y1 = Math.Min(m.H-4, y1+24);
                for (int y = y0-1; y <= y1+1; ++y)
                {
                    int baseId = y*w;
                    for (int x = x0-1; x <= x1+1; ++x)
                        cost[baseId+x] = (x < x0 || y < y0 || x > x1 || y > y1) ? -1 : int.MaxValue;
                }

                // Dial's algorithm for small positive integer weights. No global
                // search or preference for straight cuts through the obstacle.
                var buckets = new Queue<int>[9];
                for (int j = 0; j < buckets.Length; ++j) buckets[j] = new Queue<int>();
                int start = portals[0], left = 1;
                cost[start] = 0; parent[start] = start; buckets[0].Enqueue(start);
                for (int d = 0; left != 0; ++d)
                {
                    var q = buckets[d % 9];
                    while (q.Count != 0)
                    {
                        int i = q.Dequeue(); --left;
                        if (cost[i] != d) continue;
                        for (int k = 0; k < 4; ++k)
                        {
                            int n = i + step[k];
                            if (t[n] >= 2 || cost[n] <= d+1) continue;
                            int next = d + (t[n] == 0 ? 6 + (int)(Dice.Mix((uint)n) % 3) : 1);
                            if (next >= cost[n]) continue;
                            cost[n] = next; parent[n] = i;
                            buckets[next % 9].Enqueue(n); ++left;
                        }
                    }
                }
                foreach (int p in portals)
                {
                    if (cost[p] < 0 || cost[p] == int.MaxValue) continue;
                    for (int i = p; i != start && cost[i] > 0; i = parent[i])
                    {
                        cost[i] = 0;
                        if (t[i] != 0) continue;
                        int cx = i % w, cy = i / w;
                        int r = 3 + (int)((1 + Stone.Noise(318, cx/14.0, cy/14.0)) * 2.3);
                        for (int y = Math.Max(2, cy-r); y <= Math.Min(m.H-3,cy+r); ++y)
                            for (int x = Math.Max(2, cx-r); x <= Math.Min(w-3,cx+r); ++x)
                                if ((x-cx)*(x-cx)+(y-cy)*(y-cy) <= r*r && t[y*w+x] == 0) t[y*w+x] = 1;
                    }
                }
            }
        }
    }
}
