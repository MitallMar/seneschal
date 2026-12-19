using System;
using Dolya.Lab.Trace;

namespace Dolya.Lab.Strata
{
    // A shifted stair is still the same destination. Can ANY walk on today's
    // directed graph reach it without leaving a strip around the first route?
    // This test says nothing about the order of the old waypoints or what the player knows.
    internal sealed class Familiar
    {
        readonly int w,h;
        readonly int[] queue;
        readonly byte[] area;
        Tree bounded;

        public Familiar(Map m)
        {
            w=m.W; h=m.H;
            queue=new int[m.Count];
            area=new byte[m.Count];
        }

        // Cheaper than constructing islands and weighted trees just for reachability.
        public bool Connected(Graph g,Map m,bool reverse)
        {
            Array.Clear(area,0,area.Length);
            int n=1;
            queue[0]=m.Start;
            area[m.Start]=1;
            for(int i=0;i<n;++i)
            {
                int u=queue[i];
                for(int d=0;d<4;++d)
                {
                    int v=u+g.Scene.Delta[d];
                    if((uint)v>=area.Length || area[v]!=0) continue;
                    if(g.Seconds[reverse?4*v+(d^2):4*u+d]<=0) continue;
                    queue[n++]=v; area[v]=1;
                }
            }
            foreach(var mark in m.Marks) if(area[mark.Cell]==0) return false;
            return true;
        }

        // Paint just the leading crescent for consecutive centres one cell apart.
        void Paint(int[] line,int r)
        {
            Array.Clear(area,0,area.Length);
            int prev=-1;
            foreach(int u in line)
            {
                int x=u%w,y=u/w;
                for(int a=-r;a<=r;++a)
                {
                    int b=(int)Math.Sqrt(r*r-a*a);
                    if(prev<0)
                    {
                        if(y+a<0 || y+a>=h) continue;
                        for(int k=Math.Max(-b,-x);k<=Math.Min(b,w-1-x);k++) area[u+w*a+k]=1;
                    }
                    else
                    {
                        int dx=(u-prev==1?b:u-prev==-1?-b:a);
                        int dy=(u-prev==w?b:u-prev==-w?-b:a);
                        if((uint)(x+dx)<w && (uint)(y+dy)<h) area[u+dx+w*dy]=1;
                    }
                }
                prev=u;
            }
        }

        bool Within(Graph g,int[] old,int[] current,int metres,bool keep,out int[] route)
        {
            route=null;
            Paint(old,(int)(metres/Map.Step));
            int start=current[0],end=current[current.Length-1];
            if(area[start]==0 || area[end]==0) return false;
            bool inside=true;
            foreach(int p in current) if(area[p]==0) {inside=false;break;}
            if(inside)
            {
                if(keep) route=current;
                return true;
            }
            if(keep)
            {
                if(bounded==null) bounded=new Tree(g.Scene.Count);
                bounded.Inside(g,start,end,area);
                if(bounded.Parent[end]<0) return false;
                route=bounded.Branch(end);
                Array.Reverse(route);
                return true;
            }
            int n=1;
            queue[0]=start; area[start]=0;
            for(int i=0;i<n;++i)
            {
                int u=queue[i];
                if(u==end) return true;
                for(int d=0;d<4;d++)
                {
                    if(g.Seconds[u*4+d]<=0) continue;
                    int v=u+g.Scene.Delta[d];
                    if(area[v]==0) continue;
                    queue[n++]=v; area[v]=0;
                }
            }
            return false;
        }

        public int Band(Graph g,int[] old,int[] current,bool keep,out int[] route)
        {
            return Within(g,old,current,20,keep,out route)?20:Within(g,old,current,60,keep,out route)?60:0;
        }
    }
}
