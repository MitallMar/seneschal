using System;
using System.Collections.Generic;
using System.Linq;
using Dolya.Lab.Trace;

namespace Dolya.Lab.Strata
{
    public sealed class Frame
    {
        public Map Terrain;
        public Assessment Check;
        public Relief Ground;
        public Trial Trial;
        public int Attempt;
        public int Changed,Opened,Closed;
        public byte[] Masks;
        public int[] Blocked,Band;
        public double[] Reused;
    }

    public sealed class Formation
    {
        public readonly Plan Plan;
        public readonly Frame Basis;
        public Formation(Plan plan)
        {
            Plan=plan;
            Basis=Build(0);
        }

        public Frame At(int day,int expedition)
        {
            int epoch=Plan.Epoch(day,expedition);
            return epoch==0?Basis:Build(epoch);
        }

        // Each attempt is private. A failure cannot partially replace the live layer.
        Frame Build(int epoch)
        {
            string reason="";
            for(int attempt=0;attempt<24;++attempt)
            {
                var m=Plan.Blank(epoch,attempt);
                new Carving(m,Plan.Side).Generate();
                Engine.FixZones(m);
                if(epoch!=0)
                {
                    if(!Plan.NewEachTrip) Blend(m);
                    else PreserveLandings(m);
                }
                int[] queue,parent;
                if(!Engine.RetainConnected(m,epoch==0?null:Basis.Terrain,out queue,out parent,true))
                {
                    reason=m.Rejection; continue;
                }
                Plan.PlaceDoors(m);
                var frame=new Frame {Terrain=m, Attempt=attempt};
                if(epoch>0 && !MeasureChange(frame))
                {
                    reason="extent"; continue;
                }
                var surface=Surfaces.Layer(m);
                var check=Assessment.Check(surface,Plan.Rules);
                if(!check.Pass)
                {
                    reason=string.Join(",",check.Trips.Where(t=>!t.Pass).Select(x=>x.End+" "+x.Reason));
                    continue;
                }
                if(Plan.Stable)
                {
                    // Experiments on the settled levels also exercise the placement
                    // and local remedies from 05. Do not scatter fresh unrelated
                    // barriers on every visit to a drifting region.
                    var sites=Obstacles.Scatter(surface,new Graph(surface,Profile.Light),check.Seeds(),
                        Plan.Config.Seed,Plan.Rules.Sites,75);
                    var trial=new Trial(surface,Plan.Rules,Plan.Config.Seed,sites);
                    if(!trial.Accepted) {reason="trial";continue;}
                    frame.Trial=trial;
                    surface=trial.Snapshot(true); check=trial.After;
                }
                frame.Check=check;
                frame.Ground=surface;
                if(Plan.Depth==1)
                {
                    double a=check.Trips[0].Ways[0].Seconds;
                    double far=Math.Max(check.Trips[1].Ways[0].Seconds,check.Trips[2].Ways[0].Seconds);
                    if(a>.64*far || a>900) {reason="long approach";continue;}
                }
                if(!Review(frame)) {reason="return";continue;}
                return frame;
            }
            throw new InvalidOperationException(String.Format("seed {0} floor {1} epoch {2}: {3}",
                Plan.Seed,Plan.Depth,epoch,reason));
        }

        void PreserveLandings(Map m)
        {
            for(int i=0;i<m.Count;i++)
                if(m.Fixed[i]!=0) m.Tiles[i]=Basis.Terrain.Tiles[i];
        }

        // Establish persistent areas of movement along actual roads. The rest of
        // the geography is inherited, not filled by a fresh map on each query.
        void Blend(Map m)
        {
            var old=Basis.Terrain;
            int w=m.W,h=m.H;
            var field=new float[m.Count];
            var rng=new Dice(Plan.Config.Seed,9137);
            int[] targets={3,0,2,1,4};
            for(int j=0;j<Plan.Patches;j++)
            {
                int i;
                if(j<Math.Min(Plan.Depth-2,targets.Length))
                {
                    int[] path=Basis.Check.Trips[targets[j]].Ways[0].Cells;
                    i=path[(int)(path.Length*rng.Range(.32,.75))];
                }
                else
                {
                    do {i=rng.Index(m.Count);} while(!old.Free(i) || old.Fixed[i]!=0);
                }
                double radius=h*Plan.Reach*rng.Range(.85,1.22);
                int cx=i%w,cz=i/w,r=(int)(1.55*radius);
                uint noise=unchecked((uint)Plan.Config.Seed+(uint)j);
                for(int z=Math.Max(0,cz-r);z<=Math.Min(h-1,cz+r);z++)
                for(int x=Math.Max(0,cx-r);x<=Math.Min(w-1,cx+r);x++)
                {
                    double d=Math.Sqrt((x-cx)*(x-cx)+(z-cz)*(z-cz));
                    if(d>radius*1.52) continue;
                    double edge=radius-d+.32*radius*Stone.Noise(noise,x/43.0,z/43.0)
                        +5*Stone.Noise(noise+91,x/10.0,z/10.0);
                    int k=z*w+x;
                    field[k]=Math.Max(field[k],(float)edge);
                }
            }
            var buffer=new byte[m.Count];
            for(int i=0;i<m.Count;i++) buffer[i]=(byte)(m.Fixed[i]==0?254:0);
            Survey.Transform(buffer,w);
            // A small slide near the entrance can erase the approaches to every
            // destination at once. Keep the floor on heavily shared stretches
            // of the old trunk, including a shoulder. Branches may still drift.
            if(Plan.Depth<=4) KeepTrunk(field);
            for(int i=0;i<m.Count;i++)
            {
                if(buffer[i]<4 || field[i]<=0 || ((buffer[i]<10 || field[i]<6) && old.Free(i)))
                    m.Tiles[i]=old.Tiles[i];
            }
            Drift.Stitch(m,old);
        }

        void KeepTrunk(float[] field)
        {
            var old=Basis.Terrain;
            int w=old.W;
            var count=new byte[old.Count];
            // One vote per destination. A return trip isn't a sixth destination.
            for(int j=0;j<Plan.Rules.Trips.Length;j++)
                foreach(int u in Basis.Check.Trips[j].Ways[0].Cells) ++count[u];
            for(int u=0;u<count.Length;u++)
            {
                if(count[u]<Plan.Depth-1) continue;
                int x=u%w,y=u/w;
                for(int z=Math.Max(y-3,0);z<=Math.Min(y+3,old.H-1);z++)
                for(int i=Math.Max(x-3,0);i<=Math.Min(x+3,w-1);i++)
                {
                    int p=z*w+i;
                    if(old.Free(p)) field[p]=0;
                }
            }
        }

        bool MeasureChange(Frame f)
        {
            Map old=Basis.Terrain,m=f.Terrain;
            for(int i=0;i<m.Count;i++)
            {
                if(old.Tiles[i]==m.Tiles[i]) continue;
                ++f.Changed;
                if(old.Free(i)) ++f.Closed;
                if(m.Free(i)) ++f.Opened;
            }
            double part=(double)f.Changed/m.Count;
            double low=new[]{0,0,0,.003,.016,.045,.080,.12,.17,.22,.28}[Plan.Depth];
            double high=new[]{0,0,0,.055,.130,.215,.30,.40,.48,.56,.86}[Plan.Depth];
            return part>=low && part<=high && f.Opened>0 && f.Closed>0;
        }

        // Require two-way access to every terminal for both profiles. Checking
        // the two reachability trees per profile suffices by concatenation.
        bool Review(Frame f)
        {
            var check=f.Check;
            f.Masks=new byte[f.Ground.Count];
            f.Blocked=new int[check.Trips.Count];
            f.Band=new int[check.Trips.Count];
            var survey=new Familiar(f.Terrain);
            f.Reused=new double[check.Trips.Count];
            foreach(var who in new[]{Profile.Light,Profile.Cargo})
            {
                var graph=new Graph(f.Ground,who);
                int shift=who==Profile.Light?0:4;
                for(int i=0;i<f.Masks.Length;i++)
                {
                    if(!graph.Open[i]) continue;
                    for(int d=0;d<4;d++) if(graph.Seconds[i*4+d]>0) f.Masks[i]|=(byte)(1<<(d+shift));
                }
                if(!survey.Connected(graph,f.Terrain,false) || !survey.Connected(graph,f.Terrain,true)) return false;
                for(int j=0;j<check.Trips.Count;++j)
                {
                    var trip=check.Trips[j];
                    if(trip.Who!=who.Name) continue;
                    int[] now=trip.Ways[0].Cells;
                    int[] old=Basis==null?now:Basis.Check.Trips[j].Ways[0].Cells;
                    var present=new HashSet<int>(now);
                    int same=0;
                    for(int i=0;i<old.Length;i++)
                    {
                        if(present.Contains(old[i])) same++;
                        if(i==0) continue;
                        int d=graph.Direction(old[i-1],old[i]);
                        if(graph.Seconds[old[i-1]*4+d]<=0) ++f.Blocked[j];
                    }
                    f.Reused[j]=(double)same/(old.Length+now.Length-same);
                    f.Band[j]=Basis==null?20:survey.Band(graph,old,now);
                }
            }
            return true;
        }
    }
}
