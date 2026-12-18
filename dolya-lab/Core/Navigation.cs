using System;
using System.Collections.Generic;

namespace Dolya.Lab
{
    // Eight-way A*. Only a closed, rock-bordered Map is accepted. A diagonal needs
    // both adjacent cardinal cells, including when a whole route has been closed.
    public sealed class Navigator
    {
        const double Root2 = 1.4142135623730951;
        readonly Map map;
        readonly int w;
        readonly double[] cost, rank;
        readonly int[] parent, heap, slot, seen, delta;
        int n, turn;
        public Navigator(Map m)
        {
            map = m; w = m.W;
            delta = new[] { -1, 1, -w, w, -w-1, -w+1, w-1, w+1 };
            cost = new double[m.Count]; rank = new double[m.Count];
            parent = new int[m.Count]; heap = new int[m.Count + 1];
            slot = new int[m.Count]; seen = new int[m.Count];
        }

        bool Before(int i, int j)
        {
            return rank[i] < rank[j] || (rank[i] == rank[j] && cost[i] > cost[j]);
        }

        void Raise(int cell, int index)
        {
            while (index > 1 && Before(cell, heap[index / 2]))
            {
                heap[index] = heap[index / 2]; slot[heap[index]] = index; index /= 2;
            }
            heap[index] = cell; slot[cell] = index;
        }

        int Pop()
        {
            int best = heap[1], end = heap[n--], i = 1;
            slot[best] = -1;
            if (n == 0) return best;
            while (i * 2 <= n)
            {
                int k = i * 2;
                if (k < n && Before(heap[k + 1], heap[k])) ++k;
                if (!Before(heap[k], end)) break;
                heap[i] = heap[k]; slot[heap[i]] = i; i = k;
            }
            heap[i] = end; slot[end] = i;
            return best;
        }

        public Path Find(int start, int end, byte[] shut = null, int side = 0, byte[] avoid = null,
                         byte[] excavation = null)
        {
            if (!map.Free(start) || !map.Free(end) || (shut != null && (shut[start] | shut[end]) != 0))
                return null;
            int ex = end % w, ey = end / w;
            double vx = ex - start % w, vy = ey - start / w;
            double bias = side / (Math.Max(1, Math.Sqrt(vx * vx + vy * vy)) * 100.0);
            ++turn; n = 0;
            seen[start] = turn; rank[start] = cost[start] = 0;
            Raise(start, ++n);
            byte[] t = excavation ?? map.Tiles;
            while (n > 0)
            {
                int at = Pop();
                if (at == end)
                {
                    int size = 1;
                    for (int p = at; p != start; p = parent[p]) ++size;
                    var path = new int[size];
                    double length = 0;
                    for (int p = at; ; p = parent[p])
                    {
                        path[--size] = p;
                        if (p == start) break;
                        int d = Math.Abs(p - parent[p]);
                        length += d == 1 || d == w ? 1 : Root2;
                    }
                    return new Path { Cells = path, Metres = length * Map.Step };
                }

                for (int k = 0; k < 8; ++k)
                {
                    int next = at + delta[k];
                    if ((excavation == null ? t[next] != 1 : t[next] == 0) || (shut != null && shut[next] != 0)) continue;
                    bool known = seen[next] == turn;
                    if (known && slot[next] < 0) continue;
                    if (k >= 4)
                    {
                        int along = at + delta[k & 1], across = at + delta[k >> 1];
                        if ((excavation == null ? t[along] != 1 || t[across] != 1 : t[along] == 0 || t[across] == 0) ||
                            (shut != null && (shut[along] | shut[across]) != 0)) continue;
                    }
                    int dx = next % w - ex, dy = next / w - ey;
                    double factor = excavation == null ? 1 : t[next];
                    if (side != 0)
                        factor += Math.Max(0, Math.Min(4, .85 + bias * (dx * vy - dy * vx)));
                    if (avoid != null && avoid[next] < 68) factor += (68 - avoid[next]) * .026;
                    double g = cost[at] + (k < 4 ? 1 : Root2) * factor;
                    if (known && g >= cost[next]) continue;
                    int ax = Math.Abs(dx), ay = Math.Abs(dy);
                    rank[next] = g + Math.Max(ax, ay) + (Root2 - 1) * Math.Min(ax, ay);
                    cost[next] = g; parent[next] = at; seen[next] = turn;
                    Raise(next, known ? slot[next] : ++n);
                }
            }
            return null;
        }
    }

    public static class Survey
    {
        public const int Buffer = 18;   // 45 m at 2.5 m/cell
        public const int Island = 16;   // at least 31 x 31 blocked cells
        public const int Far = 48;      // 120 m
        public const int RequiredFar = 45;

        // Exact chessboard distance, saturated at 254. Border remains at its input
        // value: closed terrain on floor measurements, never a route or floor cell.
        public static void Transform(byte[] d, int w)
        {
            for (int i = w + 1; i < d.Length - w - 1; ++i)
            {
                if (d[i] == 0 || i % w == 0 || i % w == w - 1) continue;
                int v = Math.Min(Math.Min(d[i-1], d[i-w-1]), Math.Min(d[i-w], d[i-w+1]));
                if (v < d[i]) d[i] = (byte)(v + 1);
            }
            for (int i = d.Length - w - 2; i > w; --i)
            {
                if (d[i] == 0 || i % w == 0 || i % w == w - 1) continue;
                int v = Math.Min(Math.Min(d[i+1], d[i+w+1]), Math.Min(d[i+w], d[i+w-1]));
                if (v < d[i]) d[i] = (byte)(v + 1);
            }
        }

        public static byte[] Distance(Map m, bool toFloor)
        {
            var d = new byte[m.Count];
            for (int i = 0; i < d.Length; ++i) d[i] = (byte)((m.Tiles[i] == 1) == toFloor ? 0 : 254);
            Transform(d, m.W);
            return d;
        }

        public static byte[] Close(Map m, Path path, out byte[] distance)
        {
            int[] p = path.Cells;
            int a = p[0], b = p[p.Length - 1];
            var d = new byte[m.Count];
            for (int i = 0; i < d.Length; ++i) d[i] = 254;
            foreach (int i in p) d[i] = 0;
            Transform(d, m.W);
            var barrier = new byte[m.Count];
            for (int i = 0; i < d.Length; ++i)
            {
                if (d[i] > Buffer || i == a || i == b) continue;
                // The two paths share only their endpoints. Clearance grows to
                // full strength at 90 m from either landmark.
                int ends = Math.Min(m.Chebyshev(i, a), m.Chebyshev(i, b));
                if (d[i] <= ends / 2) barrier[i] = 1;
            }
            distance = d;
            return barrier;
        }

        static void Crossings(Map m, Path p, List<int>[] rows)
        {
            int prev = p.Cells[0];
            foreach (int i in p.Cells)
            {
                int y = i / m.W, py = prev / m.W;
                if (py != y)
                {
                    int row = Math.Min(y, py);
                    if (rows[row] == null) rows[row] = new List<int>();
                    rows[row].Add(prev % m.W + i % m.W);
                }
                prev = i;
            }
        }

        // Even-odd fill of the closed walk A + reverse(B). Measure an inaccessible
        // interior, not just polygon area. Two lines in a hall fail this test.
        public static bool Witness(Map m, Pair pair, byte[] toFloor, byte[] distance)
        {
            double far = 0;
            int previous = pair.B.Cells[0];
            foreach (int i in pair.B.Cells)
            {
                if (distance[i] >= Far && distance[previous] >= Far)
                {
                    int delta = Math.Abs(i-previous);
                    far += (delta == 1 || delta == m.W ? 1 : Math.Sqrt(2)) * Map.Step;
                }
                previous = i;
            }
            pair.FarPercent = (int)(far * 100 / pair.B.Metres);
            if (pair.FarPercent < RequiredFar) return false;

            var rows = new List<int>[m.H];
            Crossings(m, pair.A, rows); Crossings(m, pair.B, rows);
            int area = 0, radius = 0, center = -1;
            for (int y = 0; y < m.H; ++y)
            {
                var xs = rows[y];
                if (xs == null) continue;
                xs.Sort();
                if ((xs.Count & 1) != 0) return false;
                for (int j = 0; j < xs.Count; j += 2)
                {
                    int left = xs[j] / 2 + 1, right = (xs[j+1] + 1) / 2;
                    area += Math.Max(0, right - left);
                    for (int x = left; x < right; ++x)
                    {
                        int i = y * m.W + x;
                        if (toFloor[i] > radius) { radius = toFloor[i]; center = i; }
                    }
                }
            }
            pair.IslandCell = center; pair.IslandRadius = radius;
            pair.EnclosedCells = area; pair.BufferCells = Buffer;
            return radius >= Island && area >= m.Count / 45;
        }

        public static Pair Verify(Map m, Navigator nav, int goal, byte[] toFloor)
        {
            Path shortest = nav.Find(m.Start, goal);
            if (shortest == null) return null;
            // A shortest path can cut diagonally between two otherwise independent
            // galleries. Try left- and right-biased candidates in that case.
            foreach (int side in new[] { 0, -1, 1, -3, 3 })
            {
                Path first = side == 0 ? shortest : nav.Find(m.Start, goal, null, side);
                byte[] distance;
                byte[] barrier = Close(m, first, out distance);
                Path second = nav.Find(m.Start, goal, barrier);
                if (second == null) continue;
                var pair = new Pair { Shortest = shortest, A = first, B = second };
                if (Witness(m, pair, toFloor, distance)) return pair;
                pair.B = nav.Find(m.Start, goal, barrier, -side, distance);
                if (pair.B != null && Witness(m, pair, toFloor, distance)) return pair;
            }
            return null;
        }
    }
}
