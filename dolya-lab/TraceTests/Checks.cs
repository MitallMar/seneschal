using System;
using System.Collections.Generic;
namespace Dolya.Lab.Trace
{
    internal static partial class Checks
    {
        static int tests;
        static void Check(bool success,string what)
        {
            tests++;
            if (!success) throw new Exception(what);
        }
        static Relief Room(int w,int h,double pitch=1)
        {
            var r=new Relief(w,h,pitch);
            for (int i=0;i<r.Count;i++) r.Beds[i].Ground=Ground.Floor;
            return r;
        }
        static void Fill(Relief r,int x,int z,int w,int h,Ground t)
        {
            for(int j=z;j<z+h;j++)
                for(int i=x;i<x+w;i++) r.Beds[r.Id(i,j)].Ground=t;
        }
        static List<Route> Paths(Relief r,int a,int b,Profile p)
        {
            var g=new Graph(r,p);
            var choices=new Choices(g,3,1);
            return choices.Find(a,b,8);
        }
        static int Ways(Relief r,int a,int b) { return Paths(r,a,b,Profile.Light).Count; }

        static void Topology()
        {
            var r=Room(31,17);
            int a=r.Id(1,8),b=r.Id(29,8);
            Check(Ways(r,a,b)==1,"one open hall");
            Check(Ways(r,a,a)==1,"zero length route");
            Fill(r,11,6,9,5,Ground.Rock);
            Check(Ways(r,a,b)==2,"two sides of stone");
            Fill(r,15,0,1,6,Ground.Rift);
            Check(Ways(r,a,b)==1,"island touches bank");
            Fill(r,15,11,1,6,Ground.Drop);
            Check(Ways(r,a,b)==0,"no crossing");
            Fill(r,15,3,1,1,Ground.Floor);
            Fill(r,15,12,1,1,Ground.Floor);
            Check(Ways(r,a,b)==2,"two single file gates");
            Fill(r,15,8,1,1,Ground.Floor);
            Check(Ways(r,a,b)==2,"inaccessible small pocket");
            Fill(r,11,8,9,1,Ground.Floor);
            Check(Ways(r,a,b)==3,"three passages");
            Fill(r,6,0,1,17,Ground.Rock);
            Fill(r,6,8,1,1,Ground.Floor);
            Fill(r,24,0,1,17,Ground.Rock);
            Fill(r,24,8,1,1,Ground.Floor);
            Check(Ways(r,a,b)==3,"branch and rejoin");
            var loop=Room(31,17);
            Fill(loop,0,11,31,1,Ground.Rock);
            Fill(loop,15,11,1,1,Ground.Floor);
            Fill(loop,10,3,10,5,Ground.Rock);
            Check(Ways(loop,loop.Id(0,14),loop.Id(30,14))==1,"side loop is not a through route");
        }

        static void Geometry()
        {
            var r=Room(15,3);
            int a=r.Id(1,1),b=r.Id(13,1),c=r.Id(7,1);
            Fill(r,7,0,1,3,Ground.Rock);
            r.Beds[c].Ground=Ground.Floor;
            Check(Ways(r,a,b)==1,"one metre");
            Check(Paths(r,a,b,new Profile("wide",width:1.04f)).Count==0,"too wide");
            r.Beds[c].HasRoof=true; r.Beds[c].Roof=1.9f;
            Check(Ways(r,a,b)==1 && Paths(r,a,b,Profile.Cargo).Count==0,"ceiling");
            r.Beds[c].HasRoof=false;
            r.Beds[c].Ground=Ground.Water; r.Beds[c].Water=.45f;
            Check(Ways(r,a,b)==1 && Paths(r,a,b,Profile.Cargo).Count==0,"ford");
            r.Beds[c].Water=3;
            Check(Ways(r,a,b)==0,"deep water");
            r.Beds[c].Deck=true;
            Check(Ways(r,a,b)==1,"deck above deep water");
            r.Beds[c].Ground=Ground.Floor; r.Beds[c].Deck=false;
            for(int z=0;z<3;z++) for(int x=8;x<15;x++) r.Beds[r.Id(x,z)].Lift=10;
            Check(Ways(r,a,b)==0,"unassisted cliff");
            r.Beds[c].East=Link.Rope;
            foreach(var p in new[]{Profile.Light,Profile.Cargo})
            {
                var up=Paths(r,a,b,p);
                Check(up.Count==1 && up[0].Moves[(int)Move.Rope]==1,"rope");
                Check(Math.Abs(up[0].Seconds-12/p.Speed-p.RopeSeconds10)<.0001,"load duration");
                Check(Paths(r,b,a,p)[0].Seconds<up[0].Seconds,"direction");
            }
            Check(Paths(r,b,a,Profile.Plain).Count==0,"rope skill");
            r.Beds[c].East=Link.Holds;
            Check(Ways(r,a,b)==0,"height beyond climb");
            for(int z=0;z<3;z++) for(int x=8;x<15;x++) r.Beds[r.Id(x,z)].Lift=2;
            Check(Ways(r,a,b)==1 && Paths(r,a,b,Profile.Cargo).Count==0,"holds");
            r=Room(5,2);
            for(int z=0;z<=r.H;z++)
                for(int x=0;x<=r.W;x++) r.Knots[x+z*(r.W+1)]=new Vertex(x,.68*x,z);
            Check(Ways(r,0,4)==0 && Ways(r,4,0)==1,"asymmetric slope");
            r=Room(2,2);
            r.Beds[1].Ground=Ground.Rock; r.Beds[2].Ground=Ground.Rift;
            Check(Ways(r,0,3)==0,"corner cutting");
        }

        public static int Main(string[] args)
        {
            try
            {
                Topology();
                Geometry();
                Oracle();
                Repair();
                if(args.Length>0) Cavern(args[0]);
                if(args.Length>1) Atlas(int.Parse(args[1]));
                if(args.Length>2) Generator(args[0],int.Parse(args[2]),args.Length>3);
                Console.WriteLine("PASS {0} checks",tests);
                return 0;
            }
            catch(Exception e) { Console.Error.WriteLine(e); return 1; }
        }
    }
}
