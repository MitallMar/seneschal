using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;

namespace Dolya.Lab.Trace
{
    internal static partial class Checks
    {
        static void ValidateTrial(Trial result)
        {
            var a=result.Base;
            var b=result.Snapshot(true);
            var uncorrected=result.Snapshot(false);
            Check(b.Stamp()==result.After.Stamp && uncorrected.Stamp()==result.Before.Stamp,"replay");
            Check(result.Accepted,"reject");
            if(result.Before.Pass) Check(result.Changes==0 && b.Stamp()==uncorrected.Stamp(),"no change");
            for(int i=0;i<a.Count;i++)
            {
                if(a.Fixed[i]==0 && a.Zones[i]==0 && a.Beds[i].Ground==Ground.Floor) continue;
                if(!a.Beds[i].Equals(b.Beds[i])) throw new Exception("Protected bed "+i);
                int k=a.Knot(i);
                if(a.Fixed[i]!=0 || a.Zones[i]!=0 || a.Beds[i].Ground>=Ground.Water)
                    foreach(int off in new[]{0,1,a.W+1,a.W+2})
                        if(!a.Knots[k+off].Equals(b.Knots[k+off])) throw new Exception("Protected knot "+i);
            }
            foreach(var who in new[]{Profile.Light,Profile.Cargo})
            {
                var g=new Graph(b,who);
                var scan=new Survey3D(g);
                foreach(var t in result.After.Trips)
                {
                    if(t.Who!=who.Name) continue;
                    int from=b.Marks[t.Start],to=b.Marks[t.End];
                    Validate(g,t.Ways,from,to);
                    Check(t.Pass,"requirement");
                    scan.Flood(from,null);
                    Check(scan.Reached(to),"independent flood");
                }
            }
        }
        static void Repair()
        {
            var r=Room(25,11,2.5);
            Fill(r,5,4,15,3,Ground.Rock);
            r.Marks["s"]=r.Id(1,5);r.Marks["t"]=r.Id(23,5);
            int i=r.Id(11,0),j=r.Id(13,7);
            var river=new Site{Cut=new Section{First=i,Axis=0,Count=4},Gate=i+r.W,Hazard=Hazard.Stream};
            var pit=new Site{Cut=new Section{First=j,Axis=0,Count=4},Gate=j+r.W,Hazard=Hazard.Chasm};
            var rules=new Contract("s",25,5,2,new Request("s","t",2));
            string stamp=r.Stamp();
            var first=new Trial(r,rules,1,new List<Site>{river});
            ValidateTrial(first);
            Check(first.Before.Trips[0].Reason=="diversity" && first.Edits[0]==Treatment.Ford,"river loses a route");
            var both=new Trial(r,rules,2,new List<Site>{river,pit});
            ValidateTrial(both);
            Check(both.Before.Trips[0].Reason=="closed" && both.Edits[1]==Treatment.Deck,"bridge and river");
            var easy=new Contract("s",25,5,2,new Request("s","t",1));
            var enough=new Trial(r,easy,3,new List<Site>{river,pit});
            ValidateTrial(enough);
            Check(enough.Changes==1,"prune");
            var noNeed=new Trial(r,easy,4,new List<Site>{river});
            ValidateTrial(noNeed);
            Check(noNeed.Before.Pass,"keep");
            var impossible=new Contract("s",25,5,2,new Request("s","t",3));
            var failure=new Trial(r,impossible,5,new List<Site>{river,pit});
            Check(!failure.Accepted && failure.Changes==0 && failure.Before.Stamp==failure.After.Stamp,"atomic rejection");
            Check(stamp==r.Stamp(),"mutated original");
            foreach(Hazard h in Enum.GetValues(typeof(Hazard)))
            {
                var s=new Site{Cut=pit.Cut,Gate=pit.Gate,Hazard=h,
                    Level=h==Hazard.Bluff?10:h==Hazard.Ledge?2.2f:h==Hazard.Steps?1.5f:0};
                var trial=new Trial(r,rules,12,new List<Site>{s});
                ValidateTrial(trial);
                Check(trial.Edits[0]!=Treatment.Omit,h+" fix");
                if(h==Hazard.Narrows) Check(trial.Changes==0,"one metre works");
                if(h==Hazard.Ledge) Check(trial.Before.Trips[0].Pass && !trial.Before.Trips[1].Pass,"loaded return");
            }
        }

        static void Show(Trial t,Stopwatch watch)
        {
            Console.WriteLine("Seed {0}, {1} sites, failed {2}/{3}, changed {4}, rechecks {5}, time {6} ms {7}",
                t.Seed,t.Sites.Count,t.Before.Trips.Count(x=>!x.Pass),t.Before.Trips.Count,t.Changes,
                t.Rechecks,watch.ElapsedMilliseconds,t.After.Stamp);
            Console.WriteLine(String.Join(" ",t.Sites.Select((s,i)=>s.Hazard+":"+t.Edits[i])));
            ValidateTrial(t);
        }
        static void Generator(string surface,int seed,bool large)
        {
            var watch=Stopwatch.StartNew();
            var builder=new PassBuilder(Surfaces.Cavern(surface),Contract.Cavern());
            var trial=builder.Generate(seed);
            Show(trial,watch);
            Check(trial.Sites.Count==12 && trial.Sites.Select(s=>s.Hazard).Distinct().Count()==7,"coverage");
            var again=builder.Generate(seed);
            Check(again.After.Stamp==trial.After.Stamp && again.Edits.SequenceEqual(trial.Edits),"determinism");
            if(large)
            {
                watch.Restart();
                var layer=PassBuilder.GenerateLayer(new Settings{Size=0,Seed=seed});
                var generated=layer.Generate(seed);
                Show(generated,watch);
                Check(generated.Sites.Count>=3,"whole layer sites");
            }
        }
    }
}
