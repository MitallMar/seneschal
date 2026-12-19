using System;
using System.Collections.Generic;
using System.Linq;
namespace Dolya.Lab.Trace
{
    internal static partial class Checks
    {
        static double[] BellmanFord(Graph g,int start)
        {
            var r=g.Scene;
            double[] cost=Enumerable.Repeat(double.PositiveInfinity,r.Count).ToArray();
            if(g.Open[start]) cost[start]=0;
            for(int k=1;k<r.Count;k++)
            {
                bool changed=false;
                for(int u=0;u<r.Count;u++)
                    for(int d=0;d<4;d++)
                    {
                        float arc=g.Seconds[u*4+d];
                        if(arc<=0) continue;
                        int v=r.Next(u,d);
                        if(cost[v]<=cost[u]+arc) continue;
                        cost[v]=cost[u]+arc;
                        changed=true;
                    }
                if(!changed) break;
            }
            return cost;
        }

        // Independent winding around a quarter-offset point. Uses actual warped
        // geometry and atan2 rather than the path search's grid cut signatures.
        static int Turns(Relief r,Route path,Route other,int face)
        {
            var origin=r.Knots[r.Knot(face)+r.W+2];
            double angle=0;
            foreach(Route way in new[]{path,other})
            {
                int sign=way==path?1:-1;
                for(int k=1;k<way.Cells.Length;k++)
                {
                    int i=way.Cells[k-1],j=way.Cells[k];
                    int d=j-i==1?0:j-i==-1?2:j>i?1:3;
                    var a=r.Center(i); var m=r.Side(i,d); var b=r.Center(j);
                    angle+=sign*(Angle(a,m,origin)+Angle(m,b,origin));
                }
            }
            return (int)Math.Round(angle/(2*Math.PI));
        }
        static double Angle(Vertex a,Vertex b,Vertex o)
        {
            double x=a.X-o.X,z=a.Z-o.Z,X=b.X-o.X,Z=b.Z-o.Z;
            return Math.Atan2(x*Z-z*X,x*X+z*Z);
        }
        static void Validate(Graph g,List<Route> paths,int a,int b)
        {
            var signatures=new HashSet<string>();
            foreach(Route p in paths)
            {
                var visited=new HashSet<int>();
                Check(p.Cells[0]==a && p.Cells.Last()==b,"ends");
                double sum=0;
                foreach(int i in p.Cells) if(!visited.Add(i)) throw new Exception("Cycle");
                for(int k=1;k<p.Cells.Length;k++)
                {
                    int x=p.Cells[k-1],y=p.Cells[k];
                    Check(Math.Abs(x%g.Scene.W-y%g.Scene.W)+Math.Abs(x/g.Scene.W-y/g.Scene.W)==1,"touch");
                    int d=x+1==y?0:x-1==y?2:y>x?1:3;
                    float t=g.Seconds[x*4+d];
                    if(!(t>0)) throw new Exception("Unsupported");
                    sum+=t;
                }
                Check(Math.Abs(p.Seconds-sum)<.00001,"timing");
                Check(signatures.Add(String.Join(";",p.Witness)),"unique");
                if(p==paths[0]) continue;
                Check(p.Witness.Length>0 && p.Witness.All(f=>(Turns(g.Scene,p,paths[0],f)&1)!=0),"winding");
            }
        }
        static void Oracle()
        {
            var dice=new Dice(14503,7);
            int pairs=0,alternates=0;
            for(int id=0;id<100;id++)
            {
                var r=Room(9,8,2.5);
                for(int j=0;j<=r.H;j++)
                    for(int i=0;i<=r.W;i++)
                        r.Knots[j*(r.W+1)+i]=new Vertex(2.5*i+dice.Range(-.3,.3),dice.Range(-.45,.45),2.5*j+dice.Range(-.3,.3));
                for(int k=0;k<r.Count;k++)
                {
                    double t=dice.Unit();
                    if(t<.19) r.Beds[k].Ground=Ground.Rock;
                    else if(t<.28) {r.Beds[k].Ground=Ground.Water; r.Beds[k].Water=.2f;}
                    else if(t<.39) {r.Beds[k].Lift=2;r.Beds[k].South=Link.Rope;r.Beds[k].East=Link.Holds;}
                }
                var g=new Graph(r,id%2==0?Profile.Light:Profile.Cargo);
                var c=new Choices(g,12,2.5);
                for(int z=0;z<5;z++)
                {
                    int a=dice.Index(r.Count),b=dice.Index(r.Count);
                    var expect=BellmanFord(g,a);
                    var actual=c.Find(a,b,5);
                    Check((actual.Count==0)==double.IsPositiveInfinity(expect[b]),"reachability");
                    Check(expect[b]==c.Backward.Cost[a] || Math.Abs(expect[b]-c.Backward.Cost[a])<.00001,"reverse search");
                    if(actual.Count!=0)
                    {
                        Check(Math.Abs(actual[0].Seconds-expect[b])<.00001,"shortest");
                        Validate(g,actual,a,b);
                        alternates+=actual.Count-1;
                    }
                    pairs++;
                }
            }
            Check(alternates>20,"exercise alternative witnesses");
            Console.WriteLine("Oracle {0} directed pairs, {1} alternative witnesses",pairs,alternates);
        }
    }
}
