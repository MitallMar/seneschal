using System;
using System.Collections.Generic;

namespace Dolya.Lab.Trace
{
    // These are scenario requirements. They are not passed into geometry extraction.
    public sealed class Request
    {
        public readonly string Start,End;
        public readonly int Need,IndependentGalleries;
        public Request(string start,string end,int need,int galleries=0)
        {
            Start=start; End=end; Need=need; IndependentGalleries=galleries;
        }
    }

    public sealed class Contract
    {
        public readonly string Start;
        public readonly double Area,Span;
        public readonly Request[] Trips;
        public readonly int Sites;
        public Contract(string start,double area,double span,int sites,params Request[] trips)
        {
            Start=start; Area=area; Span=span; Trips=trips; Sites=sites;
        }
        public static Contract Cavern()
        {
            return new Contract("A",1800,35,12,
                new Request("A","B",2,2),new Request("B","C",2,2),
                new Request("C","D",1),new Request("D","E",2),
                new Request("A","E",2),new Request("B","F",1),
                new Request("D","G",1),new Request("C","H",1));
        }
        public static Contract Layer()
        {
            return new Contract("mouth",20000,75,9,
                new Request("mouth","first",2),new Request("mouth","second",2),
                new Request("mouth","third",2));
        }
    }
    public sealed class Trip
    {
        public string Start,End,Who;
        public int Need,NeededChannels,Channels;
        public List<Route> Ways;
        public bool Pass {get{return Ways.Count>=Need && Channels>=NeededChannels;}}
        public string Reason
        {
            get {
                if(Pass) return "ok";
                if(Ways.Count==0) return "closed";
                if(Channels<NeededChannels) return "gallery";
                return "diversity";
            }
        }
    }

    public sealed class Assessment
    {
        public readonly List<Trip> Trips=new List<Trip>();
        public readonly List<string> Missing=new List<string>();
        public int Lost,Stranded;
        public string Stamp;
        public bool Pass
        {
            get
            {
                if(Missing.Count!=0 || Trips.Count==0) return false;
                foreach(var test in Trips) if(!test.Pass) return false;
                return true;
            }
        }
        public List<Route> Seeds()
        {
            var output=new List<Route>();
            foreach(var trip in Trips)
            {
                if(trip.Who!=Profile.Light.Name) continue;
                foreach(var path in trip.Ways) output.Add(path);
            }
            return output;
        }

        static void Test(Relief r,Contract spec,Assessment a,Profile who,bool returning,bool detailed)
        {
            var g=new Graph(r,who);
            var choices=new Choices(g,spec.Area,spec.Span);
            var survey=new Survey3D(g);
            int start=r.Marks[spec.Start];
            // First-leg flood includes every landmark, including the two non-descent
            // targets on a full layer. A reverse tree proves a directed way home.
            var tree=returning?choices.Backward:choices.Forward;
            int first=r.Marks[spec.Trips[0].End];
            choices.Prepare(returning?first:start,returning?start:first);
            foreach(var m in r.Marks) if(tree.Parent[m.Value]<0) a.Missing.Add(who.Name+"/"+m.Key);
            if(returning) a.Stranded=g.OpenCount-tree.Reachable;
            else a.Lost=g.OpenCount-tree.Reachable;
            foreach(var leg in spec.Trips)
            {
                string from=returning?leg.End:leg.Start, to=returning?leg.Start:leg.End;
                int limit=detailed?Math.Max(leg.Need,4):leg.IndependentGalleries>0?4:leg.Need;
                var paths=choices.Find(r.Marks[from],r.Marks[to],limit);
                var result=new Trip {Start=from,End=to,Who=who.Name,Need=leg.Need,Ways=paths,
                    NeededChannels=leg.IndependentGalleries,Channels=survey.Channels(paths)};
                a.Trips.Add(result);
            }
        }

        // Optional viewer diagnostics. Never used to accept or alter a map.
        public static Assessment OtherDirections(Relief scene,Contract spec)
        {
            var a=new Assessment();
            Test(scene,spec,a,Profile.Light,true,true);
            Test(scene,spec,a,Profile.Cargo,false,true);
            return a;
        }

        public static Assessment Check(Relief scene,Contract spec,bool detailed=true)
        {
            var a=new Assessment();
            if(detailed) a.Stamp=scene.Stamp();
            Test(scene,spec,a,Profile.Light,false,detailed);
            Test(scene,spec,a,Profile.Cargo,true,detailed);
            return a;
        }
    }
}
