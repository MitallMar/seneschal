using System;
using System.Collections.Generic;

namespace Dolya.Lab.Trace
{
    // Reject side trips returning to the same accessible hall, and a second lane
    // of the very same gallery traversed backwards. Only a diversity filter:
    // none of these tests is allowed to suppress the primary reachable path.
    internal sealed class Excursions
    {
        readonly int[] room,order;
        readonly Graph graph;
        readonly Dictionary<int,int> last=new Dictionary<int,int>();
        readonly int[] stamp,queue,depth;
        int epoch;
        public Excursions(Graph g)
        {
            graph=g;
            var r=g.Scene;
            room=new int[r.Count];
            order=new int[r.Count]; stamp=new int[r.Count];
            queue=new int[Math.Max(100,r.Count)]; depth=new int[32];
            for(int i=0;i<r.Count;i++)
            {
                if(!g.Open[i] || r.Zones[i]==0 || room[i]!=0) continue;
                int tail=1;
                queue[0]=i; room[i]=i+1;
                for(int k=0;k<tail;k++)
                {
                    int u=queue[k];
                    for(int d=0;d<4;d++)
                    {
                        if(g.Seconds[4*u+d]==0) continue;
                        int v=u+r.Delta[d];
                        if(r.Zones[v]!=r.Zones[i] || room[v]!=0 || g.Seconds[4*v+(d^2)]==0) continue;
                        room[v]=i+1; queue[tail++]=v;
                    }
                }
            }
        }
        public bool Reject(int[] path)
        {
            var r=graph.Scene;
            last.Clear();
            for(int k=0;k<path.Length;k++)
            {
                int zone=room[path[k]],previous;
                if(zone==0) continue;
                if(last.TryGetValue(zone,out previous) && k-previous>8) return true;
                last[zone]=k;
            }
            // Detect a U-turn down an unlabelled cul-de-sac whose two arms
            // approach within three walkable cells. Never jump across a wall.
            for(int k=0;k<path.Length;k++) order[path[k]]=k+1;
            bool reject=false;
            for(int k=0;k+9<path.Length && !reject;k++)
            {
                ++epoch;
                int tail=1;
                queue[0]=path[k]; depth[0]=0; stamp[path[k]]=epoch;
                for(int j=0;j<tail && !reject;j++)
                {
                    int u=queue[j];
                    for(int d=0;d<4;d++)
                    {
                        if(graph.Seconds[4*u+d]==0) continue;
                        int v=u+r.Delta[d];
                        if(stamp[v]==epoch) continue;
                        stamp[v]=epoch;
                        int length=depth[j]+1;
                        if(order[v]-1-k>5+length*3) {reject=true; break;}
                        if(length<3) {depth[tail]=length;queue[tail++]=v;}
                    }
                }
            }
            foreach(int u in path) order[u]=0;
            return reject;
        }
    }
}
