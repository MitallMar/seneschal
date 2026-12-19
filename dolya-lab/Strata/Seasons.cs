using System;
using System.Collections.Generic;

namespace Dolya.Lab.Strata
{
    // One world clock, independent local faults. A visit samples the last event
    // of each fault, not a new random layer for each requested date. The time
    // taken to reconstruct a map therefore does not grow with the age of the world.
    internal sealed class Seasons
    {
        internal struct Climate
        {
            public readonly int Count, Fast, Slow, Dormant;
            public readonly double Size;
            public Climate(int count,double size,int fast,int slow)
            {
                Count=count; Size=size; Fast=fast; Slow=slow; Dormant=count/4;
            }
        }

        // Active districts, radius in fractions of map height, days between slips.
        internal static Climate Rule(int depth)
        {
            switch(depth)
            {
                case 3: return new Climate(6,.035,125,390);
                case 4: return new Climate(10,.043,62,294);
                case 5: return new Climate(17,.060,45,230);
                case 6: return new Climate(22,.065,42,208);
                case 7: return new Climate(32,.084,29,153);
                case 8: return new Climate(39,.098,23,138);
                case 9: return new Climate(56,.137,13,91);
                default: throw new ArgumentOutOfRangeException("depth");
            }
        }

        struct Region
        {
            public int Center,Period,First;
            public int[] Interior;
        }
        struct Slip
        {
            public int Day,Id;
        }
        readonly Map basis;
        readonly Plan plan;
        readonly List<Region> regions=new List<Region>();
        readonly byte[][] strata=new byte[3][];
        readonly int w,h;

        public Seasons(Plan plan,Map basis) : this(plan,basis,Rule(plan.Depth)) {}
        internal Seasons(Plan plan,Map basis,Climate climate)
        {
            this.basis=basis; this.plan=plan;
            w=basis.W; h=basis.H;
            var collar=new byte[basis.Count];
            for(int i=0;i<collar.Length;i++) collar[i]=(byte)(basis.Fixed[i]==0?254:0);
            Survey.Transform(collar,w);
            // Placement uses the rock and the floors, never the chosen destinations
            // of a party or the shortest road to them. Irregular edges with a lip.
            for(int j=0;j<climate.Count+climate.Dormant;j++)
            {
                var dice=new Dice(plan.Config.Seed,15097+j);
                int c;
                do {c=dice.Index(basis.Count);} while(!basis.Free(c) || collar[c]<8);
                // The broad half on six behaves more like the upper floors.
                // Drift is stronger toward the galleries, with a soft transition.
                double shore=plan.Depth==6?plan.Side*Math.Tanh((c%w/(double)w-.5)*5):0;
                double radius=h*climate.Size*dice.Range(.77,1.22)*(1-.19*shore);
                int span=(int)Math.Ceiling(1.6*radius);
                uint noise=Dice.Mix(unchecked((uint)plan.Config.Seed+1051u*(uint)j));
                var cells=new List<int>();
                int cx=c%w,cy=c/w;
                for(int y=Math.Max(4,cy-span);y<=Math.Min(h-5,cy+span);y++)
                for(int x=Math.Max(4,cx-span);x<=Math.Min(w-5,cx+span);x++)
                {
                    int k=y*w+x;
                    if(collar[k]<4) continue;
                    double d=Math.Sqrt((x-cx)*(x-cx)+(y-cy)*(y-cy));
                    if(d>radius*1.52) continue;
                    double edge=radius-d+.33*radius*Stone.Noise(noise,x/29.0,y/29.0)
                        +.14*radius*Stone.Noise(noise+91,x/10.0,y/10.0);
                    if(edge<=0 || (basis.Free(k) && (edge<3.0 || collar[k]<7))) continue;
                    cells.Add(k);
                }
                // Some faults can sleep through a whole season or year. Their
                // phase is also independent, so there is no annual global reset.
                int period=j<climate.Count?dice.Index(climate.Slow-climate.Fast+1)+climate.Fast:
                    dice.Index(391)+210;
                period=(int)Math.Round(period*(1+.43*shore));
                regions.Add(new Region {Center=c,Period=period,First=dice.Index(period)+1,Interior=cells.ToArray()});
            }
        }

        // The donors use the same generator, width, geology and gradients of
        // spaciousness as this depth. Take a new translated sample at each event.
        byte[] Donor(int index)
        {
            if(strata[index]==null)
            {
                var m=plan.Blank(7123+index,0);
                new Carving(m,plan.Side).Generate();
                strata[index]=m.Tiles;
            }
            return strata[index];
        }

        List<Slip> Events(int day)
        {
            var events=new List<Slip>();
            for(int j=0;j<regions.Count;j++)
            {
                var r=regions[j];
                if(day<r.First) continue;
                events.Add(new Slip {Day=day-(day-r.First)%r.Period,Id=j});
            }
            events.Sort(delegate(Slip a,Slip b) {
                int cmp=a.Day.CompareTo(b.Day);
                return cmp!=0?cmp:a.Id.CompareTo(b.Id);
            });
            return events;
        }

        void Apply(Map m,Slip change)
        {
            var region=regions[change.Id];
            var dice=new Dice(plan.Config.Seed,unchecked(25101+change.Day*109+change.Id));
            var source=Donor(dice.Index(strata.Length));
            int cx=region.Center%w,cy=region.Center/w;
            // Keep the map's broad and narrow sides. A reflected sample avoids
            // sampling outside the source without opening an exterior border.
            int dx=dice.Index(2*h/3)-h/3,dy=dice.Index(h)-h/2;
            if(cx+dx<0 || cx+dx>=w) dx=-dx;
            if(cy+dy<0 || cy+dy>=h) dy=-dy;
            foreach(int k in region.Interior)
            {
                int x=k%w+dx,y=k/w+dy;
                if(x<0) x=-x; else if(x>=w) x=2*w-x-2;
                if(y<0) y=-y; else if(y>=h) y=2*h-y-2;
                m.Tiles[k]=source[y*w+x];
            }
        }

        // An entrance stays on its own protected apron. Changes of different
        // entrances are not simultaneous, and offsets never accumulate.
        void Stairs(Map m,int day)
        {
            int interval=new[]{0,0,0,210,150,90,60,40,25,15}[plan.Depth];
            for(int j=0;j<m.Marks.Count;j++)
            {
                var old=basis.Marks[j];
                if(Plan.Passage(plan.Depth,old.Id)==null) continue;
                int first=1+new Dice(plan.Config.Seed,8411+j).Index(interval);
                if(day<first) continue;
                int last=day-(day-first)%interval;
                var dice=new Dice(plan.Config.Seed,unchecked(31321+last*17+j));
                int x,y,r=plan.Radius;
                do
                {
                    x=dice.Index(2*r+1)-r;
                    y=dice.Index(2*r+1)-r;
                } while(x*x+y*y>r*r || x*x+y*y==0);
                int cell=old.Cell+x+y*w;
                if(!m.Free(cell) || m.Fixed[cell]!=j+1) throw new InvalidOperationException("Bad landing");
                m.Marks[j]=new Landmark(old.Id,old.Name,cell,old.Radius);
            }
        }

        // In the deep labyrinth, blindly reconnecting isolated landings along
        // their original supply routes artificially revives old roads. First
        // seek a seam in the disturbed rock. Leave water, drops and fixed areas
        // to the normal validation, which can still reclaim old buried floors.
        void Link(Map m,List<Slip> active)
        {
            var allowed=new byte[m.Count];
            foreach(var slip in active)
                foreach(int u in regions[slip.Id].Interior) allowed[u]=1;
            var nav=new Navigator(m);
            var cost=new byte[m.Count];
            foreach(var mark in m.Marks)
            {
                if(mark.Cell==m.Start || nav.Find(m.Start,mark.Cell)!=null) continue;
                for(int u=0;u<m.Count;u++)
                {
                    if(m.Free(u)) cost[u]=1;
                    else if(m.Tiles[u]==0 && allowed[u]!=0 && m.Fixed[u]==0)
                        cost[u]=(byte)(9+4*Stone.Noise((uint)plan.Config.Seed,u%w/20.0,u/w/20.0));
                    else cost[u]=0;
                }
                Engine.OpenCorridor(m,nav.Find(m.Start,mark.Cell,null,0,null,cost),allowed);
            }
        }

        // Older material persists outside the footprints, newest event wins
        // in an overlap. Repair branching separately on the resulting map.
        public int Compose(Map m)
        {
            Array.Copy(basis.Tiles,m.Tiles,m.Count);
            Array.Copy(basis.Fixed,m.Fixed,m.Count);
            var active=Events(m.Epoch);
            foreach(var slip in active) Apply(m,slip);
            if(active.Count>0 && plan.Depth>=8) Link(m,active);
            if(active.Count>0) Drift.Stitch(m,basis);
            Stairs(m,m.Epoch);
            return active.Count;
        }
    }
}
