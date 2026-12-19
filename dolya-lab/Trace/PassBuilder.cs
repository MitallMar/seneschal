using System;
using System.Collections.Generic;

namespace Dolya.Lab.Trace
{
    public sealed class Trial
    {
        public readonly int Seed;
        public readonly Relief Base;
        public readonly Contract Rules;
        public readonly List<Site> Sites;
        public readonly Treatment[] Edits;
        public readonly Assessment Before,After;
        public readonly int Rechecks;
        public bool Accepted { get {return After.Pass;} }
        public int Changes
        {
            get {int count=0;foreach(var e in Edits) if(e!=Treatment.Original) count++;return count;}
        }
        public Relief Snapshot(bool repaired)
        {
            return Materialize(Base,Sites,repaired?Edits:new Treatment[Sites.Count]);
        }
        static Relief Materialize(Relief source,List<Site> sites,Treatment[] edits)
        {
            var r=new Relief(source.W,source.H,source.Pitch);
            Array.Copy(source.Knots,r.Knots,r.Knots.Length);
            Array.Copy(source.Beds,r.Beds,r.Count);
            Array.Copy(source.Zones,r.Zones,r.Count);
            Array.Copy(source.Fixed,r.Fixed,r.Count);
            foreach(var m in source.Marks) r.Marks.Add(m.Key,m.Value);
            for(int i=0;i<sites.Count;i++) sites[i].Apply(r,edits[i]);
            return r;
        }

        static int Bits(int mask)
        {
            int sum=0;
            for(uint x=(uint)mask;x!=0;x&=x-1) sum++;
            return sum;
        }

        Assessment Run(bool detail)
        {
            return Assessment.Check(Snapshot(true),Rules,detail);
        }

        // Try physical improvements first. Use the complete geometry again
        // after every change, including rollbacks. Never publish an invalid result.
        public Trial(Relief source,Contract spec,int seed,List<Site> sites)
        {
            if(sites.Count>32) throw new ArgumentOutOfRangeException("sites");
            Seed=seed; Base=source; Rules=spec; Sites=sites;
            Edits=new Treatment[sites.Count];
            Before=Run(true);
            if(Before.Pass) {After=Before;return;}
            for(int i=0;i<Sites.Count;i++)
                if(!Sites[i].Equipped || Sites[i].Hazard==Hazard.Narrows) Edits[i]=Sites[i].Remedy;
            var full=Run(true);++Rechecks;
            if(!full.Pass)
            {
                // A skewed aperture or a steep lip can defeat even an improved site.
                // Withdraw only this generation's additions, never the original rock,
                // river, fixed ground or an author-defined obstacle.
                for(int k=0;k<Sites.Count;k++)
                {
                    if(Sites[k].Hazard!=Hazard.Narrows) continue;
                    Edits[k]=Treatment.Omit;
                }
                full=Run(true); ++Rechecks;
                for(int k=0;k<Sites.Count && !full.Pass;k++)
                {
                    if(Edits[k]==Treatment.Omit) continue;
                    Edits[k]=Treatment.Omit;
                    full=Run(true); ++Rechecks;
                }
                if(!full.Pass)
                {
                    Array.Clear(Edits,0,Edits.Length);
                    After=Before;
                    return;
                }
            }

            // First try to pay only for crossings actually needed by failed trips.
            // Each path from the repaired slate is a proposal, never a proof for
            // the subset. Start with the cheapest feasible proposal per failed leg.
            var previous=(Treatment[])Edits.Clone();
            var proposals=new List<int>();
            for(int j=0;j<full.Trips.Count;j++)
            {
                if(Before.Trips[j].Pass) continue;
                var trip=full.Trips[j];
                var candidates=new List<int>();
                foreach(var way in trip.Ways)
                {
                    var used=new HashSet<int>(way.Cells);
                    int mask=0;
                    for(int i=0;i<Sites.Count;i++)
                    {
                        if(Edits[i]==Treatment.Original) continue;
                        var cut=Sites[i].Cut;
                        for(int k=0;k<cut.Count;k++)
                            if(used.Contains(cut.Index(Base,k))) {mask|=1<<i;break;}
                    }
                    candidates.Add(mask);
                }
                candidates.Sort(delegate(int a,int b)
                {
                    int d=Bits(a)-Bits(b);
                    return d==0?a.CompareTo(b):d;
                });
                for(int k=0;k<Math.Min(trip.Need,candidates.Count);k++) proposals.Add(candidates[k]);
            }
            int wanted=0;
            foreach(int mask in proposals) wanted|=mask;
            if(wanted!=0 && Bits(wanted)<Changes)
            {
                for(int i=0;i<Sites.Count;i++) if((wanted&(1<<i))==0) Edits[i]=Treatment.Original;
                ++Rechecks;
                if(!Run(false).Pass) Array.Copy(previous,Edits,Edits.Length);
            }

            // Single-edit deletion, then a milder replacement for each remaining
            // omitted obstacle. The order is deterministic, not a global optimum.
            for(int i=Sites.Count-1;i>=0;i--)
            {
                if(Edits[i]==Treatment.Original) continue;
                var saved=Edits[i];
                if(Changes==1 && saved!=Treatment.Omit) continue;
                Edits[i]=Treatment.Original;
                ++Rechecks;
                if(Run(false).Pass) continue;
                if(saved==Treatment.Omit && !Sites[i].Equipped)
                {
                    Edits[i]=Sites[i].Remedy;
                    ++Rechecks;
                    if(Run(false).Pass) continue;
                }
                Edits[i]=saved;
            }
            After=Run(true);++Rechecks;
            if(!After.Pass) throw new InvalidOperationException("Failed final validation");
        }
    }

    // One prepared landscape can serve many independent perturbations.
    public sealed class PassBuilder
    {
        public readonly Relief Source;
        public readonly Contract Rules;
        public readonly Assessment Baseline;
        readonly Graph graph;
        public PassBuilder(Relief r,Contract rules)
        {
            Source=r;Rules=rules;
            Baseline=Assessment.Check(Source,Rules);
            graph=new Graph(Source,Profile.Light);
        }
        public Trial Generate(int seed,int pressure=75)
        {
            if(!Baseline.Pass) throw new InvalidOperationException("The base terrain does not meet the contract");
            var list=Obstacles.Scatter(Source,graph,Baseline.Seeds(),seed,Rules.Sites,pressure);
            return new Trial(Source,Rules,seed,list);
        }

        public static PassBuilder GenerateLayer(Settings settings)
        {
            return new PassBuilder(Surfaces.Layer(Engine.Generate(settings)),Contract.Layer());
        }
    }
}
