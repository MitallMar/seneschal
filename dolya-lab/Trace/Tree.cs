using System;

namespace Dolya.Lab.Trace
{
    // Dijkstra on directed, positive durations. Parent leads either towards the start
    // or towards the destination. Search keys are independent of enumeration order.
    public sealed class Tree
    {
        public readonly double[] Cost;
        public readonly int[] Parent;
        public readonly ulong[] Signature;
        public int Reachable;
        readonly int[] heap,slot;
        int n;
        public Tree(int count)
        {
            Cost=new double[count]; Parent=new int[count]; Signature=new ulong[count];
            heap=new int[count+1]; slot=new int[count];
        }
        bool Less(int a,int b)
        {
            return Cost[a]<Cost[b] || (Cost[a]==Cost[b] && a<b);
        }
        void Push(int node)
        {
            int i=slot[node];
            if (i==0) i=++n;
            while(i>1 && Less(node,heap[i/2]))
            {
                heap[i]=heap[i/2]; slot[heap[i]]=i; i/=2;
            }
            heap[i]=node; slot[node]=i;
        }
        int Pop()
        {
            int result=heap[1],replace=heap[n--],i=1;
            while(i*2<=n)
            {
                int k=i*2;
                if (k<n && Less(heap[k+1],heap[k])) k++;
                if (!Less(heap[k],replace)) break;
                heap[i]=heap[k]; slot[heap[i]]=i; i=k;
            }
            heap[i]=replace; slot[replace]=i;
            slot[result]=-1;
            return result;
        }
        public void Search(Graph g,Islands labels,int root,bool reverse)
        {
            Run(g,labels,root,reverse,null,-1);
        }

        // A constrained trip is a separate search. It must not change the
        // navigation graph, the unconstrained optimum, or the choice of roads.
        internal void Inside(Graph g,int root,int end,byte[] strip)
        {
            if(strip.Length!=g.Open.Length || strip[root]==0 || strip[end]==0)
                throw new ArgumentException("Endpoints outside search strip");
            Run(g,null,root,false,strip,end);
        }

        void Run(Graph g,Islands labels,int root,bool reverse,byte[] strip,int end)
        {
            if ((uint)root>=g.Open.Length) throw new ArgumentOutOfRangeException("root");
            n=0; Reachable=0;
            for(int i=0;i<Cost.Length;i++)
            {
                Cost[i]=double.PositiveInfinity; Parent[i]=-1; slot[i]=0; Signature[i]=0;
            }
            if (!g.Open[root]) return;
            Cost[root]=0; Parent[root]=root;
            Push(root);
            int[] delta=g.Scene.Delta;
            while(n>0)
            {
                int u=Pop(); ++Reachable;
                if(u==end) break;
                for(int d=0;d<4;d++)
                {
                    int v=u+delta[d];
                    if (reverse && (uint)v>=Cost.Length) continue;
                    float edge=g.Seconds[reverse?4*v+(d^2):4*u+d];
                    if (edge<=0 || slot[v]<0 || (strip!=null && strip[v]==0)) continue;
                    double dist=Cost[u]+edge;
                    if (dist>=Cost[v]) continue;
                    Cost[v]=dist;
                    Parent[v]=u;
                    if(labels!=null) Signature[v]=Signature[u]^labels.Cross(u,v);
                    Push(v);
                }
            }
        }
        public int[] Branch(int end)
        {
            if (Parent[end]<0) return new int[0];
            int len=1;
            for (int i=end;Parent[i]!=i;i=Parent[i]) len++;
            int[] a=new int[len];
            for(int k=0;k<len;k++) { a[k]=end; end=Parent[end]; }
            return a;
        }
    }
}
