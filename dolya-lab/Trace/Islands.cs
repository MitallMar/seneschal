using System;
using System.Collections.Generic;

namespace Dolya.Lab.Trace
{
    // Complement of the embedded route graph. Merge adjacent elementary faces across
    // missing sides. A one-way link still occupies a side. Ignore the unbounded face.
    // The tiny quadrangles of an open hall are contractible and carry no label.
    public sealed class Island
    {
        public int Face, Size, SpanX, SpanZ;
        public ulong Tag;
    }

    public sealed class Islands
    {
        public readonly List<Island> List=new List<Island>();
        public readonly ulong[] Cuts;
        readonly int w;

        public Islands(Graph g,double minArea,double minSpan)
        {
            Relief r=g.Scene;
            if (!(minArea>=0 && minSpan>=0)) throw new ArgumentOutOfRangeException();
            w=r.W;
            int last=w*(r.H-1);
            Cuts=new ulong[last];
            var visited=new bool[last];
            var q=new int[last];
            for (int root=0;root<last;root++)
            {
                if (visited[root] || root%w==w-1) continue;
                int tail=1,loX=w,loZ=r.H,hiX=0,hiZ=0;
                bool exterior=false, inHall=true;
                q[0]=root; visited[root]=true;
                for (int head=0;head<tail;head++)
                {
                    int i=q[head],x=i%w,z=i/w;
                    if (r.Zones[i]==0 && r.Zones[i+1]==0 && r.Zones[i+w]==0 && r.Zones[i+w+1]==0) inHall=false;
                    loX=Math.Min(loX,x); hiX=Math.Max(hiX,x);
                    loZ=Math.Min(loZ,z); hiZ=Math.Max(hiZ,z);
                    for (int d=0;d<4;d++)
                    {
                        int k=(d==0?i+1:d==1?i+w:i);
                        if (g.Border(k,(d&1)^1)) continue;
                        if ((d==0 && x==w-2) || (d==1 && z==r.H-2) ||
                            (d==2 && x==0) || (d==3 && z==0)) { exterior=true; continue; }
                        int other=i+r.Delta[d];
                        if (!visited[other]) { visited[other]=true; q[tail++]=other; }
                    }
                }
                int sx=hiX-loX+1,sz=hiZ-loZ+1;
                if (exterior || inHall || tail<2 || tail*r.Pitch*r.Pitch<minArea ||
                    Math.Min(sx,sz)*r.Pitch<minSpan) continue;
                // Exact bit sets for up to 64 components. Beyond this the value
                // is only a prefilter. Publication requires an explicit witness.
                int rank=List.Count;
                ulong tag=rank<64?1ul<<rank:(((ulong)Dice.Mix((uint)rank)<<32)|Dice.Mix(~(uint)rank));
                List.Add(new Island {Face=root,Size=tail,SpanX=sx,SpanZ=sz,Tag=tag});
                Cuts[root+1]^=tag;
            }
            for (int i=0;i<last;i++) if (i%w!=0) Cuts[i]^=Cuts[i-1];
        }

        public ulong Cross(int i,int j)
        {
            return Math.Abs(i-j)==1?0:Cuts[Math.Min(i,j)];
        }
        // Exact even-odd test along a ray from the interior of a dual face.
        public bool Odd(int[] cells,Island island)
        {
            int row=island.Face/w;
            bool odd=false;
            for (int k=1;k<cells.Length;k++)
            {
                int a=cells[k-1],b=cells[k];
                if (Math.Abs(a-b)!=w) continue;
                int top=Math.Min(a,b);
                if (top/w==row && top>island.Face) odd=!odd;
            }
            return odd;
        }
        public List<int> Between(int[] a,int[] b)
        {
            var result=new List<int>();
            foreach (var island in List)
                if (Odd(a,island)!=Odd(b,island)) result.Add(island.Face);
            return result;
        }
    }
}
