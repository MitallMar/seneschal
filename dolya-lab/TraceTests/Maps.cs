using System;
using System.Diagnostics;
using System.Linq;
namespace Dolya.Lab.Trace
{
    internal static partial class Checks
    {
        static void Cavern(string file)
        {
            var r=Surfaces.Cavern(file);
            foreach(var who in new[]{Profile.Light,Profile.Cargo})
            {
                var watch=Stopwatch.StartNew();
                var g=new Graph(r,who);
                var c=new Choices(g,1800,35);
                Console.WriteLine("Cavern14 {0}: support {1}/{2}, islands {3}, build {4} ms",
                    who.Name,g.OpenCount,r.Beds.Count(b=>b.Ground==Ground.Floor),c.Labels.List.Count,watch.ElapsedMilliseconds);
                var survey=new Survey3D(g);
                string[] pairs={"AB","BC","CD","DE","DG","BF","CH","AE"};
                int[] channels={2,3,1,1,1,1,2};
                int[] variants={2,4,1,3,3,2,3};
                for(int k=0;k<pairs.Length;k++)
                {
                    string pair=pairs[k];
                    int a=r.Marks[pair.Substring(0,1)],b=r.Marks[pair.Substring(1)];
                    var routes=c.Find(a,b,8);
                    Validate(g,routes,a,b);
                    int n=survey.Channels(routes);
                    var cuts=survey.Critical(routes[0],6,4,50);
                    Console.Write("{0} {1}/{2}/{3} ",pair,n,routes.Count,cuts.Count);
                    if(k<7)
                    {
                        Check(n==channels[k],pair+" galleries");
                        Check(routes.Count>=variants[k],pair+" alternatives");
                        Check((cuts.Count>0)==(channels[k]==1),pair+" critical");
                        Check(survey.Channels(c.Find(b,a,8))==channels[k],pair+" reverse galleries");
                    }
                    else Check(routes.Count>=4 && cuts.Count>0,"A-E branches and bottlenecks");
                }
                var pockets=survey.Pockets(r.Marks["A"],6,18,240,240);
                Console.Write("pockets {0}",pockets.Count);
                Check(pockets.Count>0,"side pockets");
                Console.WriteLine("\nTime {0} ms, reachable {1}",watch.ElapsedMilliseconds,c.Forward.Reachable);
            }
        }
        static void Atlas(int seed)
        {
            var watch=Stopwatch.StartNew();
            var m=Engine.Generate(new Settings{Size=0,Seed=seed});
            Console.WriteLine("Engine {0} {1} ms",m.Fingerprint(),watch.ElapsedMilliseconds);
            var r=Surfaces.Layer(m);
            long t=watch.ElapsedMilliseconds;
            var g=new Graph(r,Profile.Cargo);
            var c=new Choices(g,20000,75);
            Console.WriteLine("Layer {0}/{1}, {2} islands, build {3} ms",
                    g.OpenCount,m.Count,c.Labels.List.Count,watch.ElapsedMilliseconds-t);
            t=watch.ElapsedMilliseconds;
            for(int k=1;k<=3;k++)
            {
                var ways=c.Find(m.Start,m.Marks[k].Cell,4);
                Console.WriteLine("  {0} x{1} [{2}]",m.Marks[k].Id,ways.Count,
                    String.Join(",",ways.Select(p=>Math.Round(p.Metres))));
                Validate(g,ways,m.Start,m.Marks[k].Cell);
                Check(ways.Count>=2,m.Marks[k].Id);
            }
            Console.WriteLine("Paths {0} ms",watch.ElapsedMilliseconds-t);
        }
    }
}
