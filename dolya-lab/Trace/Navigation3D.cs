using System;

namespace Dolya.Lab.Trace
{
    // Geometry is consumed only here. No knowledge of the desired links, rooms or reserved
    // routes. A move goes from the middle of the diagonal to the shared lip and onwards.
    public sealed class Graph
    {
        public readonly Relief Scene;
        public readonly Profile Who;
        public readonly bool[] Open;
        public readonly float[] Seconds;
        public readonly Move[] Action;
        public readonly int OpenCount;
        const double E=0.00001;

        public Graph(Relief scene,Profile profile)
        {
            Scene=scene; Who=profile;
            int n=scene.Count;
            Open=new bool[n]; Seconds=new float[4*n]; Action=new Move[4*n];
            var gates=new byte[n];
            var corners=new Vertex[4];
            var margin=new double[4];
            for(int i=0;i<n;++i)
            {
                if (!scene.Beds[i].Support) continue;
                int k=scene.Knot(i);
                corners[0]=scene.Knots[k+1];
                corners[1]=scene.Knots[k+scene.W+2];
                corners[2]=scene.Knots[k+scene.W+1];
                corners[3]=scene.Knots[k];
                if (!Fit(scene.Beds[i],corners,profile,margin,out gates[i])) continue;
                Open[i]=true; ++OpenCount;
            }
            for (int i=0;i<n;++i)
            {
                if (!Open[i]) continue;
                for (int d=0;d<2;d++)
                {
                    if ((gates[i]&(1<<d))==0) continue;
                    int j=scene.Next(i,d);
                    if (j<0 || !Open[j] || (gates[j]&(4<<d))==0) continue;
                    Vertex a=scene.Center(i), b=scene.Center(j);
                    Vertex p=scene.Side(i,d), q=scene.Side(j,d^2);
                    var link=scene.Access(i,d);
                    Arc(i,d,j,a,p,q,b,link);
                    Arc(j,d^2,i,b,q,p,a,link);
                }
            }
        }

        // Convex support certificate. Both ends of the half-segment must be at least
        // r from the other three lines. Distance to a half-plane is affine between
        // the ends. For a full disc crossing a portal also test the opposite cell.
        static bool Fit(Bed bed,Vertex[] v,Profile who,double[] margin,out byte gates)
        {
            gates=0;
            double radius=who.Width*.5;
            for (int i=0;i<4;i++)
            {
                double h=v[i].Y+bed.Lift;
                if (bed.HasRoof && bed.Roof-h+E<who.Height) return false;
                if (bed.Ground==Ground.Water && !bed.Deck && bed.Water-h>who.Wade+E) return false;
            }
            // Do not walk sideways across a near-vertical triangle just because
            // the two diagonal midpoints happen to have similar heights.
            double maximum=Math.Max(who.Up,who.Down);
            if(!Grade(v[3],v[1],v[0],maximum) || !Grade(v[3],v[1],v[2],maximum)) return false;
            for(int j=0;j<4;j++) margin[j]=double.PositiveInfinity;
            int mask=15;
            for (int side=0;side<4;++side)
            {
                var a=v[side]; var b=v[(side+1)&3];
                double x=b.X-a.X,z=b.Z-a.Z;
                double length=Math.Sqrt(x*x+z*z);
                if (length<1e-5) return false;
                var c=v[(side+2)&3]; var e=v[(side+3)&3];
                double hc=(x*(c.Z-a.Z)-z*(c.X-a.X))/length;
                double he=(x*(e.Z-a.Z)-z*(e.X-a.X))/length;
                if (hc<=0 || he<=0 || (side%2==0?he:hc)*.5+E<radius) return false;
                int next=(side+1)&3,prev=(side+3)&3;
                margin[next]=Math.Min(margin[next],hc*.5);
                margin[prev]=Math.Min(margin[prev],he*.5);
                // If both sides of this seam are open, the entire swept disc near
                // the shared side must fit between its two endpoints.
                if (length*.5+E<radius) mask &= ~(1<<side);
            }
            for(int j=0;j<4;j++) if(margin[j]+E<radius) mask &= ~(1<<j);
            gates=(byte)mask;
            return true;
        }

        static bool Grade(Vertex a,Vertex b,Vertex c,double max)
        {
            double x=b.X-a.X,z=b.Z-a.Z,h=b.Y-a.Y;
            double X=c.X-a.X,Z=c.Z-a.Z,H=c.Y-a.Y;
            double det=x*Z-z*X;
            if(Math.Abs(det)<E) return false;
            double dx=h*Z-H*z,dz=x*H-X*h;
            return dx*dx+dz*dz<=(max+E)*(max+E)*det*det;
        }

        void Arc(int i,int d,int j,Vertex a,Vertex p,Vertex q,Vertex b,Link access)
        {
            Profile who=Who;
            double left=Vertex.Span(a,p),right=Vertex.Span(q,b);
            double u=p.Y-a.Y,v=b.Y-q.Y;
            if (left<E || right<E || u>left*who.Up+E || -u>left*who.Down+E ||
                v>right*who.Up+E || -v>right*who.Down+E) return;
            Bed s=Scene.Beds[i], t=Scene.Beds[j];
            bool w1=s.Ground==Ground.Water&&!s.Deck,w2=t.Ground==Ground.Water&&!t.Deck;
            Move kind=s.Deck||t.Deck?Move.Bridge:w1||w2?Move.Wade:Move.Walk;
            double rise=q.Y-p.Y,h=Math.Abs(rise),extra=0;
            if (h>who.Step+E)
            {
                // Both lips need clearance at the higher end of the move.
                if ((s.HasRoof && s.Roof+E<Math.Max(p.Y,q.Y)+who.Height) ||
                    (t.HasRoof && t.Roof+E<Math.Max(p.Y,q.Y)+who.Height)) return;
                switch(access)
                {
                    case Link.Rope:
                        if (h>who.Rope+E) return;
                        kind=Move.Rope; extra=h*who.RopeSeconds10*.1*(rise<0?.8:1);
                        break;
                    case Link.Holds:
                        if (h>who.Climb+E) return;
                        kind=Move.Climb; extra=h*(rise>0?3.5:2.5);
                        break;
                    case Link.Steps:
                        if (h>(left+right)*.95+E) return;
                        kind=Move.Stairs; extra=h*(rise>0?1.8:1.1);
                        break;
                    default: return;
                }
            }
            else if (h>E)
            {
                if (kind==Move.Walk) kind=Move.Step;
                extra=h*(rise>0?1:.4);
            }
            double seconds=(Math.Sqrt(left*left+u*u)*(w1?1.7:1)
                         +Math.Sqrt(right*right+v*v)*(w2?1.7:1))/who.Speed
                         +.65*(Math.Max(0,u)+Math.Max(0,v))+extra;
            int k=4*i+d;
            Seconds[k]=(float)seconds; Action[k]=kind;
        }

        public bool Border(int i,int d)
        {
            int j=Scene.Next(i,d);
            return j>=0 && (Seconds[4*i+d]>0 || Seconds[4*j+(d^2)]>0);
        }

        public int Direction(int a,int b)
        {
            for(int d=0;d<4;++d) if (Scene.Next(a,d)==b) return d;
            throw new ArgumentException("Non-neighbour edge");
        }
    }
}
