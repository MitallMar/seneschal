using System;
using System.Collections.Generic;

namespace Dolya.Lab.Trace
{
    // One cross-section closes a transverse row of physical cells, not a single path.
    // Axis 0 is an east/west journey, 1 is north/south.
    public sealed class Section
    {
        public int First,Axis,Count;
        public int Index(Relief r,int k) { return First+k*r.Delta[Axis^1]; }
        public int Middle(Relief r) { return Index(r,Count/2); }
        public bool Contains(Relief r,int i)
        {
            int s=r.Delta[Axis^1];
            return i>=First && (i-First)%s==0 && (i-First)/s<Count;
        }
    }

    public sealed class Survey3D
    {
        public readonly Graph Graph;
        public readonly int[] Channel;
        readonly Relief r;
        readonly int[] queue,mark;
        int epoch;
        public Survey3D(Graph g)
        {
            Graph=g; r=g.Scene;
            queue=new int[r.Count]; mark=new int[r.Count];
            Channel=new int[r.Count];
            for(int i=0;i<r.Count;i++)
            {
                if(!g.Open[i] || Channel[i]!=0 || r.Zones[i]!=0) continue;
                int tail=1;
                queue[0]=i; Channel[i]=i+1;
                for(int k=0;k<tail;k++)
                {
                    int u=queue[k];
                    for(int d=0;d<4;d++)
                    {
                        if(!g.Border(u,d)) continue;
                        int v=u+r.Delta[d];
                        if(r.Zones[v]!=0 || Channel[v]!=0) continue;
                        queue[tail++]=v; Channel[v]=i+1;
                    }
                }
            }
        }

        // Useful on a pair of rooms. Several paths through a forked tunnel may
        // all belong to one connected component after the rooms are removed.
        public int Channels(List<Route> routes)
        {
            var set=new HashSet<int>();
            foreach(Route path in routes)
            {
                int longest=0,best=0,run=0,previous=0;
                foreach(int i in path.Cells)
                {
                    int id=Channel[i];
                    run=id==previous?run+1:1;
                    if(id!=0 && run>longest) {longest=run;best=id;}
                    previous=id;
                }
                if(best!=0) set.Add(best);
            }
            return set.Count;
        }
        public Section Measure(int i,int axis,int maxCells)
        {
            if(!Graph.Open[i] || r.Zones[i]!=0 || r.Fixed[i]!=0) return null;
            int first=i,count=1;
            for(int t=0;t<2;t++)
            {
                int d=(axis^1)+t*2,u=i;
                while(Graph.Border(u,d))
                {
                    u+=r.Delta[d];
                    if(++count>maxCells || r.Zones[u]!=0 || r.Fixed[u]!=0) return null;
                    if(t==1) first=u;
                }
                // Refuse to treat a failure to fit, a step, or a low roof as a bank
                // for a newly placed obstacle. It could be open to a different party.
                int next=r.Next(u,d);
                if(next>=0 && r.Beds[next].Support) return null;
            }
            return new Section{First=first,Count=count,Axis=axis};
        }
        // A bounded selection with no promises about how many other cuts exist.
        public IEnumerable<Section> Crossings(Route path,int maxCells,int stride)
        {
            int last=-stride;
            for(int k=1;k+1<path.Cells.Length;k++)
            {
                if(k-last<stride) continue;
                int u=path.Cells[k];
                int d=Graph.Direction(u,path.Cells[k+1])&1;
                var cut=Measure(u,d,maxCells);
                if(cut==null) continue;
                last=k;
                yield return cut;
            }
        }

        // A separate flood over the directed graph is the proof for an actual closure.
        public int Flood(int start,Section closed)
        {
            ++epoch;
            if(!Graph.Open[start] || (closed!=null && closed.Contains(r,start))) return 0;
            queue[0]=start; mark[start]=epoch;
            int tail=1;
            for(int k=0;k<tail;k++)
            {
                int u=queue[k];
                for(int d=0;d<4;d++)
                {
                    if(Graph.Seconds[4*u+d]==0) continue;
                    int v=u+r.Delta[d];
                    if(mark[v]==epoch || (closed!=null && closed.Contains(r,v))) continue;
                    mark[v]=epoch; queue[tail++]=v;
                }
            }
            return tail;
        }
        public bool Reached(int i) { return epoch!=0 && mark[i]==epoch; }
        public List<Section> Critical(Route path,int width,int stride,int budget)
        {
            var list=new List<Section>();
            foreach(var cut in Crossings(path,width,stride))
            {
                if(budget--<=0) break;
                Flood(path.Cells[0],cut);
                if(!Reached(path.Cells[path.Cells.Length-1])) list.Add(cut);
            }
            return list;
        }

        // Detect side pockets by closing a narrow mouth and verifying the loss
        // of a small region, leaving all originally reachable landmarks connected.
        public List<Section> Pockets(int start,int maxCells,int minArea,int maxArea,int budget)
        {
            var answer=new List<Section>();
            int initial=Flood(start,null);
            var baseline=new bool[r.Count];
            for(int i=0;i<r.Count;i++) baseline[i]=Reached(i);
            var tips=new HashSet<int>();
            // Bound the
            // cost by testing a deterministic spread of sections across the sheet.
            for(int i=0;i<r.Count && budget>0;i++)
            {
                int u=(int)(((long)i*7919)%r.Count);
                if(!baseline[u] || tips.Contains(u)) continue;
                for(int d=0;d<2 && budget>0;d++)
                {
                    Section cut=Measure(u,d,maxCells);
                    if(cut==null || cut.Middle(r)!=u || cut.Contains(r,start)) continue;
                    --budget;
                    int area=initial-Flood(start,cut)-cut.Count;
                    if(area<minArea || area>maxArea) continue;
                    bool ok=true;
                    foreach(int v in r.Marks.Values) if (baseline[v]&&!Reached(v)) ok=false;
                    if(!ok) continue;
                    for(int v=0;v<r.Count;v++)
                        if(baseline[v] && !Reached(v) && tips.Contains(v)) {ok=false; break;}
                    if(!ok) continue;
                    for(int v=0;v<r.Count;v++) if(baseline[v]&&!Reached(v)) tips.Add(v);
                    answer.Add(cut);
                }
            }
            return answer;
        }
    }
}
