using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Diagnostics;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using Dolya.Lab;
using Dolya.Lab.Trace;

namespace Dolya.TraceTools
{
    internal static class Program
    {
        static readonly JavaScriptSerializer Json=new JavaScriptSerializer {MaxJsonLength=32000000};
        static readonly Encoding Utf8=new UTF8Encoding(false);
        static object Describe(Route w,bool details)
        {
            return new {length=Math.Round(w.Metres,2), seconds=Math.Round(w.Seconds,2),
                ascent=Math.Round(w.Ascent,2), crossings=w.Moves,
                witnesses=w.Witness, cells=details?w.Cells:null};
        }
        static object Describe(Assessment a,bool details)
        {
            return new {
                pass=a.Pass,stamp=a.Stamp,missing=a.Missing, unreachable=a.Lost,noReturn=a.Stranded,
                trips=a.Trips.Select(t=>new {
                    from=t.Start,to=t.End,profile=t.Who,need=t.Need,needGalleries=t.NeededChannels,
                    galleries=t.NeededChannels>0?t.Channels:-1,reason=t.Reason,
                    paths=t.Ways.Select(p=>Describe(p,details)).ToArray()
                }).ToArray()
            };
        }
        static object Sites(Trial t)
        {
            return t.Sites.Select((s,i)=>new {
                type=s.Hazard.ToString(),gate=s.Gate,first=s.Cut.First,axis=s.Cut.Axis,n=s.Cut.Count,
                prepared=s.Equipped,edit=t.Edits[i].ToString()
            }).ToArray();
        }
        static object Info(Trial t,int pressure,long ms,bool details)
        {
            return new {
                schema="dolya.trace/1",seed=t.Seed,pressure=pressure,w=t.Base.W,h=t.Base.H,step=t.Base.Pitch,
                ms=ms,accepted=t.Accepted,changes=t.Changes,rechecks=t.Rechecks,
                actions=Enum.GetNames(typeof(Move)),marks=t.Base.Marks,source=t.Base.Stamp(),sites=Sites(t),
                before=Describe(t.Before,details),after=Describe(t.After,details)
            };
        }
        static object Short(Trial t,int pressure,long ms)
        {
            var a=t.Before;
            var b=t.After;
            return new {seed=t.Seed,pressure=pressure,accepted=t.Accepted,ms=ms,
                before=a.Stamp,after=b.Stamp,changes=t.Changes,rechecks=t.Rechecks,
                missing=a.Missing.Count,closed=a.Trips.Count(x=>x.Reason=="closed"),
                alternatives=a.Trips.Count(x=>x.Reason=="diversity"||x.Reason=="gallery"),
                failures=b.Missing.Count+b.Trips.Count(x=>!x.Pass),
                minPaths=b.Trips.Min(x=>x.Ways.Count),
                sites=t.Sites.Select((s,i)=>new[]{(int)s.Hazard,(int)t.Edits[i]}).ToArray(),
                lengths=b.Trips.Select(x=>x.Ways.Count==0?-1:Math.Round(x.Ways[0].Metres,1)).ToArray()};
        }

        static int[] Slice(Section s){ return new[]{s.First,s.Axis,s.Count}; }

        static object Changes(Trial t,bool repaired,bool compare)
        {
            var r=t.Snapshot(repaired);
            var a=repaired?t.After:t.Before;
            if(r.Stamp()!=a.Stamp) throw new InvalidOperationException("Stale result");
            var knots=new List<object>(); var beds=new List<object>();
            for(int i=0;i<r.Knots.Length;i++)
            {
                var v=r.Knots[i];var old=t.Base.Knots[i];
                if(v.X!=old.X || v.Y!=old.Y || v.Z!=old.Z) knots.Add(new object[]{i,v.X,v.Y,v.Z});
            }
            for(int i=0;i<r.Count;i++)
            {
                Bed v=r.Beds[i],orig=t.Base.Beds[i];
                if(v.Ground==orig.Ground && v.Lift==orig.Lift && v.Deck==orig.Deck &&
                   v.HasRoof==orig.HasRoof && v.East==orig.East && v.South==orig.South &&
                   v.Water==orig.Water && v.Roof==orig.Roof) continue;
                beds.Add(new object[]{i,(int)v.Ground,v.Lift,v.HasRoof?v.Roof:(float?)null,
                    v.Water,v.Deck,(int)v.East,(int)v.South});
            }
            var extra=compare?Assessment.OtherDirections(r,t.Rules):null;
            var extraCuts=new List<int[][]>();
            var critical=new List<int[][]>(); var pockets=new int[0][];
            if (r.Count<=100000)
            {
                foreach(var who in new[]{Profile.Light,Profile.Cargo})
                {
                    var g=new Graph(r,who);
                    var survey=new Survey3D(g);
                    if(who==Profile.Light) pockets=survey.Pockets(r.Marks[t.Rules.Start],6,18,240,240).Select(Slice).ToArray();
                    foreach(var set in new[]{a,extra})
                    {
                        if(set==null) continue;
                        var output=set==a?critical:extraCuts;
                        foreach(var trip in set.Trips)
                        {
                            if(trip.Who!=who.Name) continue;
                            output.Add(trip.Ways.Count==0?new int[0][]:
                                survey.Critical(trip.Ways[0],6,5,45).Select(Slice).ToArray());
                        }
                    }
                }
            }
            return new {knots=knots,beds=beds,cuts=critical,pockets=pockets,
                extra=extra==null?null:Describe(extra,true),extraCuts=extraCuts};
        }

        // Binary wire format for the separate Godot viewer. Geometry shared by both
        // states stays binary, only local edits, routes and diagnostics use JSON.
        static void Save(string file,Trial t,int pressure,long ms,bool compare)
        {
            var payload=new {summary=Info(t,pressure,ms,true),original=Changes(t,false,compare),final=Changes(t,true,compare)};
            byte[] data=Utf8.GetBytes(Json.Serialize(payload));
            using(var output=new BinaryWriter(new FileStream(file,FileMode.CreateNew,FileAccess.Write,FileShare.None)))
            {
                output.Write(0x31563344u); output.Write(data.Length); output.Write(data);
                foreach(var k in t.Base.Knots){output.Write(k.X);output.Write(k.Y);output.Write(k.Z);}
                foreach(var b in t.Base.Beds) output.Write((byte)b.Ground);
                output.Write(t.Base.Zones);
            }
        }

        static int Parse(string arg,int min,int max)
        {
            int v;
            if(!int.TryParse(arg,out v)||v<min||v>max) throw new ArgumentException("Numeric argument out of range");
            return v;
        }
        static int Main(string[] args)
        {
            Console.OutputEncoding=Utf8;
            try
            {
                int seed=1847,pressure=75,count=1,size=0;
                bool brief=false,layer=false,compare=false;
                string surface=null,view=null;
                for(int k=0;k<args.Length;k++)
                {
                    switch(args[k])
                    {
                        case "--surface": surface=args[++k]; break;
                        case "--layer": layer=true; break;
                        case "--size": size=Parse(args[++k],0,2); break;
                        case "--seed": seed=Parse(args[++k],int.MinValue,int.MaxValue); break;
                        case "--pressure": pressure=Parse(args[++k],0,100); break;
                        case "--count": count=Parse(args[++k],1,10000); break;
                        case "--view": view=args[++k]; break;
                        case "--compare": compare=true; break;
                        case "--brief": brief=true; break;
                        default: throw new ArgumentException("Unknown option "+args[k]);
                    }
                }
                if((compare && view==null) || layer==(surface!=null) || (view!=null && count!=1) || (long)seed+count-1>int.MaxValue)
                    throw new ArgumentException("Use --surface 14.d3 OR --layer [--size 0..2]. --view requires one seed.");
                var clock=Stopwatch.StartNew();
                PassBuilder fixedBase=layer?null:new PassBuilder(Surfaces.Cavern(surface),Contract.Cavern());
                bool pass=true;
                for(int i=0;i<count;i++)
                {
                    int s=seed+i;
                    var builder=fixedBase??PassBuilder.GenerateLayer(new Settings{Size=size,Seed=s});
                    var trial=builder.Generate(s,pressure);
                    long ms=clock.ElapsedMilliseconds;
                    if(view!=null && trial.Accepted) Save(view,trial,pressure,ms,compare);
                    Console.WriteLine(Json.Serialize(brief?Short(trial,pressure,ms):Info(trial,pressure,ms,false)));
                    pass&=trial.Accepted;
                    clock.Restart();
                }
                return pass?0:3;
            }
            catch(Exception e)
            {
                Console.Error.WriteLine(e.GetType().Name+": "+e.Message);
                return 2;
            }
        }
    }
}
