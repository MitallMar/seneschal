using System;
using System.IO;
namespace Dolya.Lab.Trace
{
    public static class Surfaces
    {
        public static Relief Read(string file)
        {
            using (var stream=File.OpenRead(file))
            using (var input=new BinaryReader(stream))
            {
                if (input.ReadUInt32()!=0x31533344) throw new InvalidDataException("Expected D3S1");
                int w=input.ReadInt32(),h=input.ReadInt32();
                double pitch=input.ReadSingle();
                if (stream.Length!=16+(long)w*h+12L*(w+1)*(h+1)) throw new InvalidDataException("Length");
                var r=new Relief(w,h,pitch);
                for (int i=0;i<r.Count;i++)
                {
                    byte t=input.ReadByte();
                    if(t>4) throw new InvalidDataException("Material");
                    r.Beds[i].Ground=(Ground)t;
                    if (t==2) {r.Beds[i].Lift=-4; r.Beds[i].Water=-.28f;}
                }
                for(int i=0;i<r.Knots.Length;i++)
                {
                    var p=new Vertex(input.ReadSingle(),input.ReadSingle(),input.ReadSingle());
                    if (!(Math.Abs(p.X-(i%(w+1))*pitch)<=.45*pitch &&
                         Math.Abs(p.Z-(i/(w+1))*pitch)<=.45*pitch && Math.Abs(p.Y)<2000))
                        throw new InvalidDataException("Knot");
                    r.Knots[i]=p;
                }
                return r;
            }
        }

        // Landmarks are query endpoints only. No axes, protected routes, mouth lists
        // or assumptions about the passages between them enter the geometry.
        public static Relief Cavern(string file)
        {
            var r=Read(file);
            if(r.W!=200 || r.H!=200 || r.Pitch!=2.5) throw new InvalidDataException("Cavern14");
            byte[] rooms=File.ReadAllBytes(System.IO.Path.ChangeExtension(file,"rooms"));
            if(rooms.Length!=r.Count) throw new InvalidDataException("Room footprints");
            Array.Copy(rooms,r.Zones,r.Count);
            int[] x={23,65,95,148,168,28,151,83}, z={165,134,84,74,26,55,160,22};
            for(int j=0;j<x.Length;j++)
            {
                int best=-1,score=Int32.MaxValue;
                for(int v=z[j]-14;v<=z[j]+14;v++)
                    for(int u=x[j]-14;u<=x[j]+14;u++)
                    {
                        int i=r.Id(u,v);
                        if (r.Beds[i].Ground!=Ground.Floor) continue;
                        int d=(u-x[j])*(u-x[j])+(v-z[j])*(v-z[j]);
                        for (int s=0;s<4;s++)
                            if(r.Beds[i+r.Delta[s]].Ground!=Ground.Floor) d+=64;
                        if(d<score){score=d;best=i;}
                    }
                if(best<0) throw new InvalidDataException("No terminal in room");
                r.Marks.Add(((char)('A'+j)).ToString(),best);
                for(int v=-4;v<=4;v++) for(int u=-4;u<=4;u++) r.Fixed[best+v*r.W+u]=(byte)(j+1);
            }
            return r;
        }

        // Lift the real output of the first-level generator. Fixed disks, hazards
        // and terminals come across; its 2D reference routes deliberately do not.
        public static Relief Layer(Map m)
        {
            var r=new Relief(m.W,m.H,Map.Step);
            Array.Copy(m.Fixed,r.Fixed,m.Count); Array.Copy(m.Fixed,r.Zones,m.Count);
            for(int i=0;i<m.Count;i++)
            {
                r.Beds[i].Ground=(Ground)m.Tiles[i];
                if(m.Tiles[i]==2) {r.Beds[i].Lift=-8; r.Beds[i].Water=.1f;}
            }
            for(int j=0;j<=r.H;j++)
                for(int i=0;i<=r.W;i++)
                {
                    int k=j*(r.W+1)+i;
                    double height=3.2*Stone.Noise((uint)m.Config.Seed,i/44.0,j/44.0)
                                  +.7*Stone.Noise((uint)m.Config.Seed+41,i/13.0,j/13.0);
                    r.Knots[k]=r.Knots[k].Raise((float)height);
                }
            foreach (var mark in m.Marks) r.Marks.Add(mark.Id,mark.Cell);
            return r;
        }
    }
}
