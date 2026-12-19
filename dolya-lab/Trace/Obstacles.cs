using System;
using System.Collections.Generic;

namespace Dolya.Lab.Trace
{
    public enum Hazard { Stream, Chasm, Bluff, Ledge, Roof, Narrows, Steps }
    public enum Treatment { Original, Ford, Deck, Anchor, Clear, Widen, Stairway, Omit }

    // A site is a transverse strip between two banks. The cut is chosen in the
    // unmodified generator output. A remedy edits the physical strip, not Graph.
    public sealed class Site
    {
        public Section Cut;
        public Hazard Hazard;
        public int Gate;
        public bool Equipped;
        public float Level;
        public Treatment Remedy
        {
            get
            {
                switch(Hazard)
                {
                    case Hazard.Stream: return Treatment.Ford;
                    case Hazard.Chasm: return Treatment.Deck;
                    case Hazard.Roof: return Treatment.Clear;
                    case Hazard.Narrows: return Treatment.Widen;
                    case Hazard.Steps: return Treatment.Stairway;
                    default: return Treatment.Anchor;
                }
            }
        }

        static float Extremum(Relief r,int i,bool top)
        {
            int k=r.Knot(i),span=r.W+1;
            float a=r.Knots[k].Y,b=r.Knots[k+1].Y,c=r.Knots[k+span].Y,d=r.Knots[k+span+1].Y;
            return top ? Math.Max(Math.Max(a,b),Math.Max(c,d)) : Math.Min(Math.Min(a,b),Math.Min(c,d));
        }
        // Taper both lips and their adjoining triangles. This changes actual vertex
        // positions. No width flag is read by the tracer.
        void Squeeze(Relief r,double width)
        {
            int k=r.Knot(Gate);
            int longitudinal=Cut.Axis==0?1:r.W+1;
            int transverse=Cut.Axis==0?r.W+1:1;
            for(int side=0;side<2;side++)
            {
                int lo=k+side*longitudinal,hi=lo+transverse;
                var a=r.Knots[lo];var b=r.Knots[hi];
                double x=(Gate%r.W+(Cut.Axis==0?side:.5))*r.Pitch;
                double z=(Gate/r.W+(Cut.Axis==0?.5:side))*r.Pitch;
                double dx=Cut.Axis==0?0:width*.5,dz=Cut.Axis==0?width*.5:0;
                r.Knots[lo]=new Vertex(x-dx,a.Y,z-dz);
                r.Knots[hi]=new Vertex(x+dx,b.Y,z+dz);
            }
        }
        public void Apply(Relief r,Treatment edit)
        {
            if(edit==Treatment.Omit) return;
            if(edit!=Treatment.Original && edit!=Remedy) throw new ArgumentException("Wrong remedy");
            bool ready=edit==Remedy||Equipped;
            float max=Extremum(r,Gate,true),min=Extremum(r,Gate,false);
            if(Hazard==Hazard.Narrows) Squeeze(r,ready?1.15:1.0);
            for (int j=0;j<Cut.Count;j++)
            {
                int i=Cut.Index(r,j);
                if (r.Fixed[i]!=0 || r.Zones[i]!=0 || r.Beds[i].Ground!=Ground.Floor)
                    throw new InvalidOperationException("Site overlaps protected ground");
                bool pass=ready && i==Gate;
                switch(Hazard)
                {
                    case Hazard.Stream:
                        r.Beds[i].Ground=Ground.Water;
                        r.Beds[i].Lift=pass?-.16f:Math.Min(-2.3f,min-Extremum(r,i,true)-2.0f);
                        r.Beds[i].Water=min+.10f;
                        break;
                    case Hazard.Chasm:
                        r.Beds[i].Ground=Ground.Rift;
                        r.Beds[i].Deck=pass;
                        break;
                    case Hazard.Narrows:
                        if(i!=Gate) r.Beds[i].Ground=Ground.Rock;
                        break;
                    case Hazard.Roof:
                        r.Beds[i].HasRoof=true;
                        r.Beds[i].Roof=pass?max+2.35f:Extremum(r,i,true)+1.4f;
                        break;
                    default:
                        r.Beds[i].Lift=Level;
                        Link link=Link.Free;
                        if(pass) link=Hazard==Hazard.Steps?Link.Steps:Link.Rope;
                        else if(i==Gate && Hazard==Hazard.Ledge) link=Link.Holds;
                        if(link!=Link.Free)
                        {
                            r.SetAccess(i,Cut.Axis,link);
                            r.SetAccess(i,Cut.Axis^2,link);
                        }
                        break;
                }
            }
        }
    }

    public static class Obstacles
    {
        static int Gate(Relief r,Graph g,Section section)
        {
            int best=-1,score=Int32.MaxValue;
            for(int k=0;k<section.Count;k++)
            {
                int i=section.Index(r,k),d=section.Axis;
                int a=r.Next(i,d),b=r.Next(i,d^2);
                if (a<0 || b<0 || !g.Open[a] || !g.Open[b] || !g.Open[i] ||
                    g.Seconds[4*i+d]<=0 || g.Seconds[4*i+(d^2)]<=0 ||
                    g.Seconds[4*a+(d^2)]<=0 || g.Seconds[4*b+d]<=0) continue;
                int s=Math.Abs(2*k-section.Count+1);
                if(s<score){best=i;score=s;}
            }
            return best;
        }
        static bool Safe(Relief r,Section cut)
        {
            // A taper can move shared knots of the immediate neighbouring apron.
            for(int k=0;k<cut.Count;k++)
            {
                int i=cut.Index(r,k),x=i%r.W,z=i/r.W;
                if(x<2 || z<2 || x>=r.W-2 || z>=r.H-2) return false;
                for(int v=-1;v<=1;v++) for(int u=-1;u<=1;u++)
                {
                    int j=i+u+v*r.W;
                    if(r.Fixed[j]!=0 || r.Zones[j]!=0 || r.Beds[j].Ground>=Ground.Water) return false;
                }
            }
            return true;
        }

        static bool Separate(Relief r,Section cut,List<Site> list)
        {
            foreach(var s in list)
            {
                int a=cut.Middle(r),b=s.Cut.Middle(r);
                int distance=Math.Max(Math.Abs(a%r.W-b%r.W),Math.Abs(a/r.W-b/r.W));
                if(distance<7+(cut.Count+s.Cut.Count)/2) return false;
            }
            return true;
        }
        // Select staggered sites along different witness paths rather than
        // consuming the obstacle budget on the first or widest corridor.
        public static List<Site> Scatter(Relief r,Graph g,IList<Route> routes,int seed,int budget,int pressure)
        {
            if(budget<0 || budget>32 || pressure<0 || pressure>100) throw new ArgumentOutOfRangeException();
            var dice=new Dice(seed,152);
            var scan=new Survey3D(g);
            var bags=new List<List<Section>>();
            foreach(var route in routes)
            {
                var bag=new List<Section>();
                foreach(var cut in scan.Crossings(route,r.Count>100000?32:7,1))
                    if(Safe(r,cut)) bag.Add(cut);
                bags.Add(bag);
            }
            var sites=new List<Site>();
            int[] kinds={0,1,2,3,4,5,6};
            int cursor=0;
            while(sites.Count<budget)
            {
                int mark=sites.Count;
                foreach(var bag in bags)
                {
                    if(sites.Count==budget) break;
                    while(bag.Count>0)
                    {
                        int n=dice.Index(bag.Count);
                        var cut=bag[n];bag[n]=bag[bag.Count-1];bag.RemoveAt(bag.Count-1);
                        if(!Separate(r,cut,sites)) continue;
                        int gate=Gate(r,g,cut);
                        if(gate<0) continue;
                        int dst=cursor+dice.Index(kinds.Length-cursor);
                        int idx=kinds[dst];kinds[dst]=kinds[cursor];kinds[cursor]=idx;
                        cursor=(cursor+1)%kinds.Length;
                        Hazard h=(Hazard)idx;
                        var s=new Site{Cut=cut,Gate=gate,Hazard=h,
                            Equipped=h!=Hazard.Narrows && h!=Hazard.Ledge && dice.Index(100)>=pressure,
                            Level=h==Hazard.Bluff?10:h==Hazard.Ledge?2.2f:h==Hazard.Steps?1.5f:0};
                        sites.Add(s);break;
                    }
                }
                if(sites.Count==mark) break;
            }
            return sites;
        }
    }
}
