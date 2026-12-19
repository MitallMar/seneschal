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
        public int Active,Restored,FailedTrips;
        public int[][] Local;
        public double[] LocalSeconds;
        public int Changed,Opened,Closed;
        public byte[] Masks;
        public int[] Blocked,Band;
        public double[] Reused;
    }

    public sealed class Formation
    {
        public readonly Plan Plan;
        public readonly Frame Basis;
        Seasons seasons;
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
            bool seasonal=Plan.Calendar && epoch>0 && !Plan.NewEachTrip;
            if(seasonal && seasons==null) seasons=new Seasons(Plan,Basis.Terrain);
            int active=0,failed=0;
            for(int attempt=0;attempt<24;++attempt)
            {
                var m=Plan.Blank(epoch,attempt);
                if(seasonal)
                {
                    active=seasons.Compose(m);
                }
                else
                {
                    new Carving(m,Plan.Side).Generate();
                    Engine.FixZones(m);
                    if(epoch!=0)
                    {
                        if(!Plan.NewEachTrip) Blend(m);
                        else PreserveLandings(m);
                    }
                }
                int restored=0;
                if(seasonal && attempt>0)
                {
                    int stage=attempt;
                    if(Plan.Depth>=6)
                    {
                        if(attempt==1)
                        {
                            restored=TryBypass(m,failed);
                            if(restored==0) continue;
                        }
                        --stage;
                    }
                    if(stage>5) break;
                    if(stage>0) restored=RestoreChoice(m,failed,stage);
                }
                int[] queue,parent;
                if(!Engine.RetainConnected(m,epoch==0?null:Basis.Terrain,out queue,out parent,true))
                {
                    reason=m.Rejection; continue;
                }
                if(!seasonal) Plan.PlaceDoors(m);
                var frame=new Frame {Terrain=m, Attempt=attempt,Active=active,Restored=restored,FailedTrips=failed};
                if(epoch>0 && !MeasureChange(frame) && !seasonal)
                {
                    reason="extent"; continue;
                }
                var surface=Surfaces.Layer(m);
                var check=Assessment.Check(surface,Plan.Rules);
                if(!check.Pass)
                {
                    if(seasonal)
                        for(int j=0;j<check.Trips.Count;j++) if(!check.Trips[j].Pass) failed|=1<<j;
                    reason=string.Join(",",check.Trips.Where(t=>!t.Pass).Select(x=>x.Start+"-"+x.End+" "+x.Reason));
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

        // On the transitional and deep floors first try to open a different
        // road through the current rock. One proposal per destination suffices
        // even if the contract failed in both directions. Recheck both afterwards.
        int TryBypass(Map m,int failed)
        {
            var nav=new Navigator(m);
            var tiles=(byte[])m.Tiles.Clone();
            int legs=Plan.Rules.Trips.Length;
            for(int j=0;j<legs;j++)
            {
                if((failed&((1<<j)|(1<<(j+legs))))==0) continue;
                Engine.Bypass(m,nav,m.Marks[j+1].Cell);
            }
            int changed=0;
            for(int i=0;i<tiles.Length;i++) if(tiles[i]!=m.Tiles[i]) ++changed;
            return changed;
        }

        // A missing fork should not rewind a whole season. First retain a thin
        // strip of the old secondary passage only, then both branches. If the
        // island itself has vanished, protect a larger piece of its geology.
        int RestoreChoice(Map m,int failed,int stage)
        {
            var old=Basis.Terrain;
            var near=new byte[m.Count];
            for(int i=0;i<near.Length;i++) near[i]=254;
            for(int j=0;j<Basis.Check.Trips.Count;j++)
            {
                if((failed&(1<<j))==0) continue;
                var ways=Basis.Check.Trips[j].Ways;
                for(int k=stage==1 && ways.Count>1?1:0;k<Math.Min(2,ways.Count);k++)
                    foreach(int u in ways[k].Cells) near[u]=0;
            }
            Survey.Transform(near,m.W);
            int radius=new[]{0,3,4,12,32,55}[stage];
            int restored=0;
            for(int i=0;i<m.Count;i++)
            {
                if(m.Fixed[i]!=0 || near[i]>radius || m.Tiles[i]==old.Tiles[i]) continue;
                if(stage<=2 && !old.Free(i)) continue;
                m.Tiles[i]=old.Tiles[i];
                ++restored;
            }
            if(stage>=3) Drift.Stitch(m,old);
            return restored;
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
            f.Local=new int[check.Trips.Count][];
            f.LocalSeconds=new double[check.Trips.Count];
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
                    f.Band[j]=Basis==null?20:survey.Band(graph,old,now,Plan.Calendar,out f.Local[j]);
                    if(f.Local[j]!=null)
                    {
                        var cells=f.Local[j];
                        for(int i=1;i<cells.Length;i++)
                        {
                            int d=graph.Direction(cells[i-1],cells[i]);
                            f.LocalSeconds[j]+=graph.Seconds[4*cells[i-1]+d];
                        }
                        if(f.LocalSeconds[j]+1e-5<trip.Ways[0].Seconds)
                            throw new InvalidOperationException("Constrained route beats fastest");
                    }
                }
            }
            return true;
        }
    }
}
