using System;

namespace Dolya.Lab
{
    // An epoch is an explicit input. Opening a map cannot advance it. The baseline
    // remains immutable and is the reference for every comparison, including month 2+.
    public static class Drift
    {
        public static Map At(Map baseline, DriftMode mode, int month)
        {
            if (baseline.Epoch != 0 || month < 0 || month > 12000 || (int)mode < 0 || (int)mode > 3)
                throw new ArgumentOutOfRangeException("month");
            if (month == 0 || mode == DriftMode.Stable) return baseline;
            for (int attempt = 0; attempt < 12; ++attempt)
            {
                int variant = 100000 + (int)mode * 200000 + month * 16 + attempt;
                var m = new Map(baseline.Config, variant) { Epoch = month, Mode = mode };
                new Carving(m).Generate();
                Buffer.BlockCopy(baseline.Fixed, 0, m.Fixed, 0, m.Count);
                Blend(m, baseline);
                Stitch(m, baseline);
                if (!Engine.Measure(m, baseline)) continue;
                for (int i = 0; i < m.Count; ++i)
                {
                    if (m.Tiles[i] == baseline.Tiles[i]) continue;
                    ++m.Changes;
                    if (m.Tiles[i] == 1) ++m.Opened;
                    if (baseline.Tiles[i] == 1) ++m.Closed;
                }
                // Cutting a single door must not turn a minor slip into a regional shift.
                if (m.Changes == 0 || (mode == DriftMode.Local && m.Changes > m.Count / 12)) continue;
                return m;
            }
            throw new InvalidOperationException("Сдвиг нарушил условия яруса. Исходная карта сохранена.");
        }

        static void Blend(Map m, Map basis)
        {
            var rng = new Dice(m.Config.Seed, m.Variant);
            int w = m.W, h = m.H;
            var region = new float[m.Count];
            bool local = m.Mode == DriftMode.Local;
            if (m.Mode != DriftMode.Rebuild)
            {
                int count = local ? 5 : 10;
                for (int j = 0; j < count; ++j)
                {
                    int id;
                    if (j < 2)
                    {
                        var p = basis.Routes[rng.Index(3)].Shortest.Cells;
                        id = p[(int)(p.Length * rng.Range(.18,.82))];
                    }
                    else
                    {
                        do { id = rng.Index(m.Count); } while (!basis.Free(id));
                    }
                    int cx = id % w, cy = id / w;
                    double radius = h * (local ? rng.Range(.041,.078) : rng.Range(.084,.174));
                    int r = (int)(radius * 1.48);
                    for (int y = Math.Max(1,cy-r); y <= Math.Min(h-2,cy+r); ++y)
                        for (int x = Math.Max(1,cx-r); x <= Math.Min(w-2,cx+r); ++x)
                        {
                            double d = Math.Sqrt((x-cx)*(x-cx)+(y-cy)*(y-cy));
                            if (d > radius*1.45) continue;
                            double f = radius - d + Stone.Noise((uint)m.Variant,x/41.0,y/41.0) * radius * .3
                                + Stone.Noise((uint)m.Variant+19,x/10.0,y/10.0) * 5;
                            int i = y*w+x;
                            region[i] = Math.Max(region[i], (float)f);
                        }
                }
            }

            // Preserve a collar at every fixed location so a cut does not expose a
            // circular edge. Crossing the collar joins galleries from both epochs.
            var collar = new byte[m.Count];
            for (int i = 0; i < m.Count; ++i) collar[i] = (byte)(m.Fixed[i] == 0 ? 254 : 0);
            Survey.Transform(collar, w);
            for (int i = 0; i < m.Count; ++i)
            {
                bool old = collar[i] <= 7 || (m.Mode != DriftMode.Rebuild && region[i] == 0);
                bool seam = collar[i] <= 16 || (m.Mode != DriftMode.Rebuild && region[i] < 9);
                if (old || (seam && basis.Tiles[i] == 1)) m.Tiles[i] = basis.Tiles[i];
            }

            // A tip is only a candidate, the neck is measured again in the new map.
            m.Tips.AddRange(basis.Tips);
        }

        // If a fixed pocket was severed by a moving boundary, restore a narrow part
        // of its former access. Never drill across a protected wall or a fixed lake.
        internal static void Stitch(Map m, Map basis)
        {
            var reached = new bool[m.Count];
            var queue = new int[m.Count];
            var step = new[] { -1, 1, -m.W, m.W };
            int n = 1;
            reached[m.Start] = true; queue[0] = m.Start;
            Flood(m, queue, reached, step, n);

            int[] parent = null;
            for (int cell = 0; cell < m.Count; ++cell)
            {
                if (m.Fixed[cell] == 0 || reached[cell] || !m.Free(cell)) continue;
                if (parent == null)
                {
                    parent = new int[m.Count];
                    queue[0] = m.Start; parent[m.Start] = m.Start; n = 1;
                    for (int h = 0; h < n; ++h)
                    {
                        int p = queue[h];
                        foreach (int d in step)
                        {
                            int i = p + d;
                            if (parent[i] == 0 && basis.Free(i)) { parent[i] = p; queue[n++] = i; }
                        }
                    }
                }
                for (int p = cell; !reached[p]; p = parent[p])
                {
                    int cx = p % m.W, cy = p / m.W;
                    for (int y = Math.Max(1,cy-4); y <= Math.Min(m.H-2,cy+4); ++y)
                        for (int x = Math.Max(1,cx-4); x <= Math.Min(m.W-2,cx+4); ++x)
                        {
                            int i = y*m.W+x;
                            if (m.Fixed[i] == 0 && basis.Free(i)) m.Tiles[i] = 1;
                        }
                }
                queue[0] = cell; reached[cell] = true;
                Flood(m, queue, reached, step, 1);
            }
        }

        static void Flood(Map m, int[] queue, bool[] reached, int[] step, int n)
        {
            for (int h = 0; h < n; ++h)
                foreach (int d in step)
                {
                    int i = queue[h] + d;
                    if (!reached[i] && m.Free(i)) { reached[i] = true; queue[n++] = i; }
                }
        }
    }
}
