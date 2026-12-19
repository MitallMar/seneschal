using System;
using System.Collections.Generic;

namespace Dolya.Lab.Trace
{
    // One sheet of the generator, including the actual horizontal jitter of the knots.
    // In each quad the two support triangles share the NW-SE diagonal, as in terrain.gd.
    public struct Vertex
    {
        public readonly float X, Y, Z;
        public Vertex(double x, double y, double z) { X = (float)x; Y = (float)y; Z = (float)z; }
        public Vertex Raise(float h) { return new Vertex(X, Y + h, Z); }
        public static Vertex Mid(Vertex a, Vertex b)
        {
            return new Vertex((a.X+b.X)*.5, (a.Y+b.Y)*.5, (a.Z+b.Z)*.5);
        }
        public static double Span(Vertex a, Vertex b)
        {
            double x = a.X-b.X, z = a.Z-b.Z;
            return Math.Sqrt(x*x+z*z);
        }
    }

    public enum Link : byte { Free, Rope, Holds, Steps }
    public enum Move : byte { Closed, Walk, Wade, Stairs, Climb, Rope, Bridge, Step }

    public sealed class Profile
    {
        public readonly string Name;
        public readonly float Width, Height, Wade, Up, Down, Step, Rope, Climb, Speed, RopeSeconds10;
        public Profile(string name, float width=.65f, float height=1.85f, float wade=.55f,
                       float up=.6f, float down=.75f, float step=.25f, float rope=12, float climb=3,
                       float speed=1.45f, float ropeSeconds10=20)
        {
            foreach (float f in new[] {width,height,wade,up,down,step,rope,climb,speed,ropeSeconds10})
                if (f < 0 || f > 10000 || float.IsNaN(f)) throw new ArgumentOutOfRangeException("profile");
            if (width==0 || height==0 || speed==0 || ropeSeconds10==0)
                throw new ArgumentOutOfRangeException("profile");
            Name=name; Width=width; Height=height; Wade=wade; Up=up; Down=down; Step=step;
            Rope=rope; Climb=climb; Speed=speed; RopeSeconds10=ropeSeconds10;
        }
        // Provisional expedition envelopes, not stats of individual characters.
        public static readonly Profile Light = new Profile("light");
        public static readonly Profile Cargo = new Profile("cargo",.88f,1.95f,.35f,.48f,.58f,.22f,12,0,1.05f,50);
        public static readonly Profile Plain = new Profile("plain",rope:0,climb:0);
    }

    public struct Bed
    {
        public Ground Ground;
        public float Lift;      // height added to all four corners, discontinuities form walls
        public float Roof;      // absolute underside. Only used when HasRoof is true.
        public float Water;     // absolute water level
        public bool HasRoof, Deck;
        public Link East, South;
        public bool Support { get { return Ground==Ground.Floor || Ground==Ground.Water || Deck; } }
    }

    public sealed class Relief
    {
        public readonly int W,H;
        public readonly double Pitch;
        public readonly Vertex[] Knots;
        public readonly Bed[] Beds;
        public readonly byte[] Fixed,Zones;
        public readonly Dictionary<string,int> Marks = new Dictionary<string,int>();
        public readonly int[] Delta;
        public int Count { get { return Beds.Length; } }
        public Relief(int w,int h,double pitch)
        {
            if (w<2 || h<2 || (long)w*h>4000000 || !(pitch>0 && pitch<=100))
                throw new ArgumentOutOfRangeException("grid");
            W=w; H=h; Pitch=pitch;
            Knots=new Vertex[(w+1)*(h+1)]; Beds=new Bed[w*h]; Fixed=new byte[w*h]; Zones=new byte[w*h];
            Delta = new[]{1,w,-1,-w};
            for (int j=0;j<=H;j++)
                for (int i=0;i<=W;i++) Knots[j*(W+1)+i]=new Vertex(i*pitch,0,j*pitch);
        }
        public int Id(int x,int z)
        {
            if ((uint)x>=W || (uint)z>=H) throw new ArgumentOutOfRangeException("cell");
            return x+z*W;
        }
        public int Knot(int i) { return i+i/W; }
        public Vertex Center(int i)
        {
            int k=Knot(i);
            return Vertex.Mid(Knots[k],Knots[k+W+2]).Raise(Beds[i].Lift);
        }
        public Vertex Side(int i,int d)
        {
            int k=Knot(i);
            int a=k+(d==0?1:d==1?W+1:0);
            return Vertex.Mid(Knots[a],Knots[a+((d&1)==0?W+1:1)]).Raise(Beds[i].Lift);
        }
        public int Next(int i,int d)
        {
            if ((d==0 && i%W==W-1) || (d==2 && i%W==0)) return -1;
            int n=i+Delta[d];
            return (uint)n<Count?n:-1;
        }
        public Link Access(int i,int d)
        {
            return (d&1)==0?Beds[d==0?i:i-1].East:Beds[d==1?i:i-W].South;
        }
        public void SetAccess(int i,int d,Link link)
        {
            if (Next(i,d)<0) throw new ArgumentException("Link outside the sheet");
            if ((d&1)==0) Beds[d==0?i:i-1].East=link;
            else Beds[d==1?i:i-W].South=link;
        }

        // Stable fingerprint of metric geometry, terminals and edit protection.
        public string Stamp()
        {
            ulong v=14695981039346656037ul;
            foreach (Vertex p in Knots)
            {
                v=Mix(v,p.X.GetHashCode()); v=Mix(v,p.Y.GetHashCode()); v=Mix(v,p.Z.GetHashCode());
            }
            for (int i=0;i<Count;i++)
            {
                Bed b=Beds[i];
                v=Mix(v, (int)b.Ground+((int)b.East<<4)+((int)b.South<<8)+(b.Deck?4096:0)
                      +(b.HasRoof?8192:0)+(Fixed[i]<<16)+(Zones[i]<<24));
                v=Mix(v,b.Lift.GetHashCode()); v=Mix(v,b.Roof.GetHashCode()); v=Mix(v,b.Water.GetHashCode());
            }
            foreach (var k in new SortedSet<string>(Marks.Keys,StringComparer.Ordinal))
            {
                foreach(char c in k) v=Mix(v,c);
                v=Mix(v,Marks[k]);
            }
            return Mix(v,W).ToString("x16");
        }
        static ulong Mix(ulong v,int n) { unchecked { return (v ^ (uint)n)*1099511628211ul; } }
    }
}
