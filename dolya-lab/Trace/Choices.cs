using System;
using System.Collections.Generic;

namespace Dolya.Lab.Trace
{
    public sealed class Route
    {
        public readonly int[] Cells;
        public readonly int[] Witness;
        public readonly double Seconds, Metres, Ascent;
        public readonly int[] Moves=new int[8];
        public readonly ulong Signature;
        internal Route(Graph g,Islands labels,int[] cells,int[] witness)
        {
            Cells=cells; Witness=witness;
            for(int k=1;k<cells.Length;k++)
            {
                int a=cells[k-1], b=cells[k],d=g.Direction(a,b);
                double t=g.Seconds[a*4+d];
                if (!(t>0)) throw new InvalidOperationException("Closed arc");
                Seconds+=t; ++Moves[(int)g.Action[a*4+d]];
                Signature^=labels.Cross(a,b);
                Vertex c=g.Scene.Center(a),p=g.Scene.Side(a,d),q=g.Scene.Side(b,d^2),e=g.Scene.Center(b);
                double r=Vertex.Span(c,p),s=Vertex.Span(e,q);
                Metres+=Math.Sqrt(r*r+(p.Y-c.Y)*(p.Y-c.Y))+Math.Abs(q.Y-p.Y)
                        +Math.Sqrt(s*s+(e.Y-q.Y)*(e.Y-q.Y));
                Ascent+=Math.Max(0,p.Y-c.Y)+Math.Max(0,q.Y-p.Y)+Math.Max(0,e.Y-q.Y);
            }
        }
    }

    public sealed class Choices
    {
        public readonly Graph Graph;
        public readonly Islands Labels;
        public readonly Tree Forward,Backward;
        readonly int[] joinA,joinB;
        readonly Excursions filter;
        int lastStart=-1,lastGoal=-1;
        public Choices(Graph graph,double minArea=50,double minSpan=5)
        {
            Graph=graph;
            Labels=new Islands(graph,minArea,minSpan);
            filter=new Excursions(graph);
            int n=graph.Open.Length;
            Forward=new Tree(n); Backward=new Tree(n);
            joinA=new int[n]; joinB=new int[n];
        }

        // Reuse a search for several descents and for several returns.
        public void Prepare(int start,int goal)
        {
            if (start!=lastStart)
            {
                Forward.Search(Graph,Labels,start,false);
                lastStart=start;
            }
            if (goal!=lastGoal)
            {
                Backward.Search(Graph,Labels,goal,true);
                lastGoal=goal;
            }
        }

        // Index of the first vertex where this tree branch reaches the reference path.
        static void Joins(int[] join,int[] parent,int[] reference)
        {
            for(int i=0;i<join.Length;i++) join[i]=-1;
            for(int k=0;k<reference.Length;k++) join[reference[k]]=k;
            for(int i=0;i<join.Length;i++)
            {
                if(parent[i]<0 || join[i]>=0) continue;
                int a=i;
                while(join[a]<0) a=parent[a];
                for(int v=i;join[v]<0;v=parent[v]) join[v]=join[a];
            }
        }

        struct Edge : IComparable<Edge>
        {
            public int U,V;
            public double Cost;
            public ulong Signature;
            public int CompareTo(Edge b)
            {
                int c=Cost.CompareTo(b.Cost);
                if(c!=0) return c;
                if(U!=b.U) return U.CompareTo(b.U);
                return V.CompareTo(b.V);
            }
        }

        // Each candidate is a shortest prefix, one directed arc and a shortest suffix.
        // Permit any common prefix/suffix. Do not count walks that enter a side loop,
        // come back through the same cell, then follow the only passage.
        public List<Route> Find(int start,int goal,int limit)
        {
            if ((uint)start>=Graph.Open.Length || (uint)goal>=Graph.Open.Length || limit<1)
                throw new ArgumentOutOfRangeException();
            Prepare(start,goal);
            var results=new List<Route>();
            if (Forward.Parent[goal]<0) return results;
            int[] reference=Forward.Branch(goal);
            Array.Reverse(reference);
            var first=new Route(Graph,Labels,reference,new int[0]);
            results.Add(first);
            if(limit==1 || start==goal || Labels.List.Count==0) return results;
            Joins(joinA,Forward.Parent,reference);
            Joins(joinB,Backward.Parent,reference);
            var pool=new List<Edge>();
            for(int i=0;i<joinA.Length;i++)
            {
                if(joinA[i]<0) continue;
                for(int d=0;d<4;d++)
                {
                    float edge=Graph.Seconds[4*i+d];
                    if (edge<=0) continue;
                    int j=i+Graph.Scene.Delta[d];
                    if (joinA[i]>=joinB[j]) continue;
                    ulong sig=Forward.Signature[i]^Labels.Cross(i,j)^Backward.Signature[j];
                    if (sig==first.Signature) continue;
                    pool.Add(new Edge{U=i,V=j,Cost=Forward.Cost[i]+edge+Backward.Cost[j],Signature=sig});
                }
            }
            pool.Sort();
            var seen=new HashSet<ulong>{first.Signature};
            // The join arrays are scratch once the edge pool has been built.
            // Mark the prefix with a negative ticket (Joins only writes -1 or
            // non-negative indices). A shared vertex rejects exactly the same
            // candidates as a set intersection, without allocating two branches.
            int ticket=-1;
            var mark=joinA;
            foreach(Edge e in pool)
            {
                if(seen.Contains(e.Signature)) continue;
                if(Forward.Parent[e.U]==e.V || Backward.Parent[e.V]==e.U) continue;
                --ticket;
                int left=0,right=0;
                for(int p=e.U;;p=Forward.Parent[p])
                {
                    mark[p]=ticket;
                    ++left;
                    if(p==start) break;
                }
                bool collision=false;
                for(int p=e.V;;p=Backward.Parent[p])
                {
                    if(mark[p]==ticket) {collision=true;break;}
                    ++right;
                    if(p==goal) break;
                }
                if(collision) continue;
                var path=new int[left+right];
                int pos=left;
                for(int p=e.U;pos>0;p=Forward.Parent[p]) path[--pos]=p;
                pos=left;
                for(int p=e.V;pos<path.Length;p=Backward.Parent[p]) path[pos++]=p;
                if (filter.Reject(path)) continue;
                var witness=Labels.Between(reference,path);
                if(witness.Count==0) continue;
                var choice=new Route(Graph,Labels,path,witness.ToArray());
                if(choice.Signature!=e.Signature) throw new InvalidOperationException("Bad crossing signature");
                seen.Add(choice.Signature);
                results.Add(choice);
                if (results.Count==limit) break;
            }
            return results;
        }
    }
}
