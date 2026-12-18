using System;
using System.Diagnostics;
using System.Globalization;
using System.Text;

namespace Dolya.Lab
{
    internal static partial class Checks
    {
        [STAThread]
        public static void Main(string[] args)
        {
            Console.OutputEncoding = Encoding.UTF8;
            System.Threading.Thread.CurrentThread.CurrentCulture = CultureInfo.InvariantCulture;
            if (args.Length != 0 && args[0] == "months")
            {
                var basis = Engine.Generate(new Settings());
                string original = basis.Fingerprint();
                foreach (var mode in new[]{ DriftMode.Local, DriftMode.Regional, DriftMode.Rebuild })
                {
                    string previous = original;
                    for (int month = 1; month <= 12; ++month)
                    {
                        Map m = Drift.At(basis,mode,month);
                        Proof.Fixed(basis,m); Proof.Check(m);
                        string stamp = m.Fingerprint();
                        if (stamp == previous || m.Epoch != month) throw new Exception("Stalled drift");
                        Console.WriteLine("{0} month={1} id={2} changed={3}",mode,month,stamp,m.Changes);
                        previous = stamp;
                    }
                    if (Drift.At(basis,mode,0) != basis || basis.Fingerprint() != original)
                        throw new Exception("Epoch zero changed");
                }
                Console.WriteLine("Verified pairs={0} cells={1}",Proof.Pairs,Proof.Cells);
                return;
            }
            if (args.Length != 0 && args[0] == "replay")
            {
                for (int k = 1; k < args.Length; ++k)
                {
                    var values = AtlasWriter.Replay(args[k]);
                    Console.WriteLine("{0} mode={1} epoch={2} id={3}",args[k],values.Item2.Mode,
                        values.Item2.Epoch,values.Item2.Fingerprint());
                }
                return;
            }
            if (args.Length != 0 && args[0] == "proof")
            {
                Proof.Fixtures();
                var s = new Settings();
                var m = Engine.Generate(s);
                Proof.Check(m);
                string hash = m.Fingerprint();
                if (Engine.Generate(s).Fingerprint() != hash || Drift.At(m, DriftMode.Stable, 99) != m)
                    throw new Exception("Unstable seed");
                Console.WriteLine("Replayed {0}, fingerprint {1}",s.Seed,hash);
                foreach (var mode in new[]{ DriftMode.Local, DriftMode.Regional, DriftMode.Rebuild })
                {
                    var changed = Drift.At(m,mode,1);
                    Proof.Check(changed); Proof.Fixed(m,changed);
                    if (changed.Fingerprint() != Drift.At(m,mode,1).Fingerprint() || m.Fingerprint() != hash)
                        throw new Exception("Cannot replay drift");
                    Console.WriteLine("{0} changed={1} opened={2} closed={3} fingerprint={4}",mode,
                        changed.Changes, changed.Opened, changed.Closed, changed.Fingerprint());
                }
                Console.WriteLine("Proof pairs={0} cells={1}",Proof.Pairs,Proof.Cells);
                return;
            }
            if (args.Length != 0 && args[0] == "ui")
            {
                Program.Init();
                UiChecks.Run(args[1]);
                return;
            }
            if (args.Length != 0 && args[0] == "probe")
            {
                for (int j = 1; j < args.Length; ++j)
                {
                    var s = Case(int.Parse(args[j]));
                    Console.Write("case {0} ", args[j]);
                    foreach (var field in typeof(Settings).GetFields())
                        Console.Write("{0}={1} ", field.Name, field.GetValue(s));
                    Console.WriteLine();
                    for (int a = 0; a < 16; ++a)
                    {
                        var m = new Map(s,a);
                        new Carving(m).Generate();
                        Console.Write((Engine.Measure(m,null) ? "ok" : m.Rejection) + " ");
                    }
                    Console.WriteLine();
                }
                return;
            }
            if (args.Length != 0 && args[0] == "drift")
            {
                for (int j = 0; j < int.Parse(args[1]); ++j)
                {
                    var m = Engine.Generate(new Settings { Seed = 1847 + j });
                    foreach (var mode in new[] {DriftMode.Local, DriftMode.Regional, DriftMode.Rebuild})
                    {
                        var sw = Stopwatch.StartNew();
                        try
                        {
                            var other = Drift.At(m, mode, 1);
                            Proof.Check(other); Proof.Fixed(m,other);
                            Console.WriteLine("{0} {1} {2}ms variant={3} change={4:F2}% opened={5} closed={6}",
                                m.Config.Seed, mode, sw.ElapsedMilliseconds, other.Variant,
                                100.0*other.Changes/other.Count, other.Opened, other.Closed);
                        }
                        catch (Exception ex) { Console.WriteLine("FAIL {0} {1} {2}", j, mode, ex.Message); Environment.ExitCode = 1; }
                    }
                }
                return;
            }
            if (args.Length != 0 && args[0] == "sweep")
            {
                Sweep(int.Parse(args[1]));
                return;
            }
            int n = args.Length > 0 ? int.Parse(args[0]) : 3;
            int seed = args.Length > 1 ? int.Parse(args[1]) : 1847;
            for (int i = 0; i < n; ++i)
            {
                var s = new Settings { Seed = seed+i };
                var watch = Stopwatch.StartNew();
                var m = Engine.Generate(s);
                Console.Write("seed={0} attempt={1} ms={2} free={3:F1}% blind={4} hall={5:F0}m {6} ",
                    s.Seed, m.Variant, watch.ElapsedMilliseconds, 100.0*m.Areas[1]/m.Count, m.BlindEnds.Count,
                    (2*m.LargestRadius-1)*Map.Step, m.Fingerprint());
                foreach (var p in m.Routes) Console.Write("{0:F0}/{1:F0}({2}%){3} ", p.A.Metres,p.B.Metres,
                    p.FarPercent, p.A == p.Shortest ? "" : "*");
                Console.WriteLine();
                if (args.Length > 2)
                    using (var picture = Relief.Paint(m))
                        picture.Save(System.IO.Path.Combine(args[2], "seed" + s.Seed + ".png"));
            }
        }

        static Settings Case(int i)
        {
            var s = new Settings { Seed = unchecked(171635 * i - 7123441), Size = i%3, Entrance = (i/3)%4 };
            if (i%7 == 0) return s;
            var rng = new Random(i+1122);
            Func<int> value = () => i%7 == 1 ? 0 : i%7 == 2 ? 100 :
                i%7 == 3 ? (rng.Next(2) * 100) : rng.Next(101);
            s.Width = value(); s.Chambers = value(); s.Space = value(); s.Bend = value();
            s.Spurs = value(); s.Loops = value(); s.Water = value(); s.Drops = value(); s.Rifts = value();
            return s;
        }

        static void Sweep(int count)
        {
            Console.WriteLine("case,seed,size,entry,attempt,ms,floor,blind,diameter,water,drop,rift");
            for (int i = 0; i < count; ++i)
            {
                var s = Case(i);
                var timer = Stopwatch.StartNew();
                try
                {
                    var m = Engine.Generate(s);
                    long elapsed = timer.ElapsedMilliseconds;
                    Proof.Check(m);
                    Console.WriteLine("{0},{1},{2},{3},{4},{5},{6:F3},{7},{8},{9},{10},{11}",
                        i, s.Seed, s.Size, s.Entrance, m.Variant, elapsed,
                        (double)m.Areas[1]/m.Count, m.BlindEnds.Count, (m.LargestRadius*2-1)*Map.Step,
                        m.Areas[2], m.Areas[3], m.Areas[4]);
                }
                catch (Exception ex) { Console.WriteLine("FAIL {0} {1}", i, ex.Message); Environment.ExitCode = 1; }
            }
            Console.Error.WriteLine("Verified pairs={0} cells={1}",Proof.Pairs,Proof.Cells);
        }
    }
}
