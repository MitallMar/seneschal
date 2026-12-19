using System;
using System.IO;
using System.Text;
using System.Linq;
using System.Diagnostics;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using Dolya.Lab.Trace;

namespace Dolya.Lab.Strata
{
    // One file per depth. Complete snapshots, no mutable time or player knowledge.
    static class Program
    {
        static readonly JavaScriptSerializer Json=new JavaScriptSerializer {MaxJsonLength=32000000};

        static object Snapshot(Plan plan,Frame f)
        {
            var m=f.Terrain;
            return new {
                epoch=m.Epoch,day=m.Epoch*plan.Period,attempt=f.Attempt,
                stamp=f.Check.Stamp,changed=f.Changed,opened=f.Opened,closed=f.Closed,
                land=m.Tiles.Count(x=>x==1),fixedCells=m.Fixed.Count(x=>x!=0),
                marks=m.Marks.Select((a,i)=>new {
                    id=a.Id,name=a.Name,cell=a.Cell,radius=a.Radius,zone=a.Radius>0?i+1:0,
                    passage=Plan.Passage(plan.Depth,a.Id)
                }).ToArray(),
                trips=f.Check.Trips.Select((t,i)=>new {
                    from=t.Start,to=t.End,profile=t.Who,need=t.Need,blocked=f.Blocked[i],
                    reuse=Math.Round(f.Reused[i],5),band=f.Band[i],
                    paths=t.Ways.Select(p=>new {
                        metres=Math.Round(p.Metres,2),seconds=Math.Round(p.Seconds,2),
                        ascent=Math.Round(p.Ascent,2),cells=p.Cells,witnesses=p.Witness
                    }).ToArray()
                }).ToArray(),
                sites=f.Trial==null?null:f.Trial.Sites.Select((s,i)=>new {
                    cell=s.Gate,type=s.Hazard.ToString(),edit=f.Trial.Edits[i].ToString()
                }).ToArray()
            };
        }

        static void Save(string file,Plan plan,List<Frame> frames)
        {
            var snapshots=frames.Select(f=>Snapshot(plan,f)).ToArray();
            object header=new {
                schema="dolya.layers/1",seed=plan.Seed,depth=plan.Depth,period=plan.Period,
                byTrip=plan.NewEachTrip,stable=plan.Stable,radius=plan.Radius,
                w=plan.Width,h=plan.Height,step=Map.Step,wideSide=plan.Side,
                frames=snapshots
            };
            if(plan.Calendar)
            {
                header=new {
                    schema="dolya.layers/2",seed=plan.Seed,depth=plan.Depth,period=plan.Period,
                    byTrip=plan.NewEachTrip,stable=plan.Stable,radius=plan.Radius,
                    w=plan.Width,h=plan.Height,step=Map.Step,wideSide=plan.Side,
                    frames=snapshots,
                    history=frames.Select(f=>new {
                        active=f.Active,restored=f.Restored,failed=f.FailedTrips,
                        local=f.Check.Trips.Select((t,i)=>new {
                            cells=f.Local[i],seconds=Math.Round(f.LocalSeconds[i],2)
                        }).ToArray()
                    }).ToArray()
                };
            }
            var bytes=Encoding.UTF8.GetBytes(Json.Serialize(header));
            using(var output=new BinaryWriter(new FileStream(file,FileMode.CreateNew,FileAccess.Write,FileShare.None)))
            {
                output.Write(plan.Calendar?0x3252594c:0x3152594c); // LYR2 or LYR1
                output.Write(bytes.Length);
                output.Write(bytes);
                output.Write(frames[0].Terrain.Fixed);
                foreach(var f in frames)
                {
                    int n=f.Terrain.Count;
                    var tile=new byte[n];
                    var elevation=new byte[n];
                    for(int i=0;i<n;++i)
                    {
                        var b=f.Ground.Beds[i];
                        tile[i]=b.Deck?(byte)5:(byte)b.Ground;
                        elevation[i]=(byte)Math.Max(0,Math.Min(255,Math.Round(96+f.Ground.Center(i).Y*10)));
                    }
                    output.Write(tile);
                    output.Write(elevation);
                    output.Write(f.Masks);
                }
            }
        }

        static void Check(bool test,string what)
        {
            if(!test) throw new InvalidDataException(what);
        }

        static void Generate(int seed,int depth,int count,string folder,bool repeat,int single,int[] dates)
        {
            var timer=Stopwatch.StartNew();
            bool season=dates!=null;
            var plan=new Plan(seed,depth,season);
            if(season) count=dates.Length+1;
            var form=new Formation(plan);
            var frames=new List<Frame> {form.Basis};
            Check(form.At(0,0)==form.Basis,"day zero");
            if(plan.Stable) Check(form.At(10000,300)==form.Basis,"stable");
            else
            {
                Check(form.At(plan.NewEachTrip?10000:plan.Period-1,plan.NewEachTrip?0:321)==form.Basis,"before change");
                for(int k=1;k<count;k++)
                {
                    int epoch=season?dates[k-1]:(single>0?single:k);
                    var f=form.At(plan.Period*epoch,epoch);
                    Check(f.Terrain.Epoch==epoch,"calendar");
                    if(!season || plan.NewEachTrip) Check(f.Check.Stamp!=frames.Last().Check.Stamp,"fresh");
                    var a=form.Basis;
                    Check(a.Terrain.Fixed.SequenceEqual(f.Terrain.Fixed),"fixed zones");
                    for(int i=0;i<f.Terrain.Count;i++) if(a.Terrain.Fixed[i]!=0)
                    {
                        Check(a.Terrain.Tiles[i]==f.Terrain.Tiles[i],"geology");
                        Check(a.Ground.Center(i).Y==f.Ground.Center(i).Y,"elevation");
                    }
                    for(int j=0;j<a.Terrain.Marks.Count;j++)
                    {
                        var start=a.Terrain.Marks[j]; var end=f.Terrain.Marks[j];
                        Check(start.Id==end.Id,"identity");
                        if(Plan.Passage(depth,start.Id)!=null)
                        {
                            Check((f.Terrain.Pos(start.Cell)-f.Terrain.Pos(end.Cell)).Len<=plan.Radius,"door");
                            Check(f.Terrain.Fixed[end.Cell]==j+1,"apron");
                        }
                        else if(!plan.NewEachTrip) Check(start.Cell==end.Cell,"room");
                    }
                    frames.Add(f);
                }
            }
            if(repeat)
            {
                var other=new Formation(new Plan(seed,depth,season));
                Check(other.Basis.Check.Stamp==form.Basis.Check.Stamp,"repeat base");
                if(!plan.Stable)
                {
                    // Reconstruct in reverse. No dependence on previous visits or queried dates.
                    for(int i=season?frames.Count-1:1;i>=1;--i)
                    {
                        int epoch=frames[i].Terrain.Epoch;
                        var f=other.At(plan.NewEachTrip?400:plan.Period*(epoch+1)-1,plan.NewEachTrip?epoch:788);
                        Check(f.Check.Stamp==frames[i].Check.Stamp && frames[i].Band.SequenceEqual(f.Band)
                            && frames[i].Blocked.SequenceEqual(f.Blocked) && frames[i].Masks.SequenceEqual(f.Masks),"repeat epoch");
                    }
                }
            }
            if(folder!=null) Save(System.IO.Path.Combine(folder,seed+"-"+depth+".lyr"),plan,frames);
            Console.WriteLine(Json.Serialize(new {
                seed=seed,depth=depth,ms=timer.ElapsedMilliseconds,
                frames=frames.Select(f=>new {
                    variant=f.Attempt,epoch=f.Terrain.Epoch,active=f.Active,restored=f.Restored,failed=f.FailedTrips,stamp=f.Check.Stamp,
                    retained=Enumerable.Range(0,plan.NewEachTrip?3:5).Count(j=>f.Band[j]==20 && f.Band[j+5]==20),
                    changed=Math.Round(100.0*f.Changed/f.Terrain.Count,3),
                    lost=f.Blocked.Count(x=>x>0),fixes=f.Trial==null?0:f.Trial.Changes,
                    routes=f.Check.Trips.Select(t=>t.Ways.Count).ToArray(),
                    times=f.Check.Trips.Select(t=>(int)Math.Round(t.Ways[0].Seconds)).ToArray()
                }).ToArray()
            }));
        }

        static int Main(string[] args)
        {
            try
            {
                int seed=1901,depth=0,frames=3,single=0;
                bool repeat=false,year=false;
                int[] dates=null;
                string dir=null;
                for(int i=0;i<args.Length;i++)
                {
                    switch(args[i])
                    {
                        case "--seed": seed=int.Parse(args[++i]);break;
                        case "--depth": depth=int.Parse(args[++i]);break;
                        case "--frames": frames=int.Parse(args[++i]);break;
                        case "--epoch": single=int.Parse(args[++i]);break;
                        case "--out": dir=args[++i];break;
                        case "--year": year=true; break;
                        case "--ages": dates=args[++i].Split(',').Select(x=>int.Parse(x)).ToArray(); break;
                        case "--repeat": repeat=true;break;
                        default: throw new ArgumentException("Unknown option "+args[i]);
                    }
                }
                if(depth<0 || depth>10 || frames<2 || frames>6) throw new ArgumentException("Depth 0..10, frames 2..6");
                if(single<0 || single>10000 || (single>0 && depth<3))
                    throw new ArgumentException("For a single change use depth 3..10 and epoch 1..10000");
                if(year && dates!=null || (dates!=null || year) &&
                    (Array.IndexOf(args,"--epoch")>=0 || Array.IndexOf(args,"--frames")>=0))
                    throw new ArgumentException("Choose --year, --ages or the legacy --epoch/--frames mode");
                if(dates!=null && (dates.Length<1 || dates.Length>18 ||
                    dates.Any(v=>v<1 || v>10000) || !dates.SequenceEqual(dates.Distinct().OrderBy(x=>x))))
                    throw new ArgumentException("Supply 1..18 increasing ages in 1..10000 without --epoch");
                if(dir!=null) Directory.CreateDirectory(dir);
                for(int d=1;d<=10;d++)
                    if(depth==0 || depth==d)
                    {
                        int[] ages=year?(d==10?new[]{1,6,12}:new[]{30,180,360}):dates;
                        Generate(seed,d,single>0?2:frames,dir,repeat,single,ages);
                    }
                return 0;
            }
            catch(Exception e)
            {
                Console.Error.WriteLine(e);
                return 2;
            }
        }
    }
}
