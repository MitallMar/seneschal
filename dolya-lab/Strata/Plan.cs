using System;
using System.Collections.Generic;
using Dolya.Lab.Trace;

namespace Dolya.Lab.Strata
{
    // Provisional rates. An expedition holds one snapshot. Re-entering a chamber,
    // rendering another frame or querying a route never advances the calendar.
    public sealed class Plan
    {
        public readonly int Seed, Depth, Period, Radius, Width, Height, Side;
        public readonly Settings Config;
        public readonly bool Calendar;
        public readonly Contract Rules;
        public readonly int Patches;
        public readonly double Reach;
        public bool NewEachTrip { get {return Depth==10;} }
        public bool Stable { get {return Depth<=2;} }
        public Plan(int seed,int depth,bool calendar=false)
        {
            if(depth<1 || depth>10) throw new ArgumentOutOfRangeException("depth");
            Seed=seed; Depth=depth; Calendar=calendar;
            Period=calendar && depth>=3 && depth<=9?1:new[]{0,0,0,90,30,12,8,6,4,2,0}[depth];
            Radius=new[]{0,0,0,2,3,4,4,5,5,6,6}[depth];
            Patches=new[]{0,0,0,3,5,8,10,12,14,16,0}[depth];
            Reach=new[]{0,0,0,.058,.085,.111,.130,.148,.165,.20,0}[depth];
            Height=640-24*(depth-1); Width=3*Height/2;
            var dice=new Dice(seed,7100+depth);
            Side=dice.Index(2)==0?-1:1;
            Config=new Settings {Seed=unchecked((int)Dice.Mix((uint)seed+7919u*(uint)depth)),
                Size=0, Space=62-3*depth, Width=49-2*depth, Bend=65, Loops=65,
                Chambers=55-3*depth, Spurs=62, Water=65, Drops=55, Rifts=57};
            // Choice is required across the floor, not at every narrow junction.
            // Fixed camps and secondary entrances must also be reachable.
            int need=depth<=2?2:1;
            Rules=new Contract("mouth",depth<=2?20000:10500,depth<=2?75:52.5,depth<=2?7:0,
                new Request("mouth","first",2),new Request("mouth","second",need),
                new Request("mouth","third",2),new Request("mouth","camp",1),new Request("mouth","cache",1));
        }

        public int Epoch(int day,int expedition)
        {
            if(day<0 || expedition<0 || day>1000000 || expedition>1000000)
                throw new ArgumentOutOfRangeException("calendar");
            return Stable?0:NewEachTrip?expedition:day/Period;
        }

        public static string Passage(int depth,string id)
        {
            switch(id)
            {
                case "mouth": return depth==1?"surface":(depth-1)+"/1";
                case "up2": return (depth-1)+"/2";
                case "up3": return (depth-1)+"/3";
                case "first": return depth+"/1";
                case "second": return depth+"/2";
                case "third": return depth+"/3";
                default: return null;
            }
        }

        public Map Blank(int epoch,int attempt)
        {
            int variant=checked(epoch*64+attempt);
            var map=new Map(Config,variant,Width,Height) {Epoch=epoch};
            var dice=new Dice(Config.Seed,8241);
            // Passages and the rooms of a layer are identities, not sorted by distance.
            // Only the two incidental destinations on floor ten have no fixed footprint.
            int landing=Depth<3?26:Depth<6?18:Depth<10?12:8;
            int room=Depth<3?44:Depth<6?35:Depth<9?27:Depth==9?19:0;
            Add(map,"mouth",Depth==1?"Устье":"Подъём I",dice.Range(.43,.54),dice.Range(.09,.14),landing);
            Add(map,"first","Спуск I",dice.Range(.26,.36),dice.Range(.24,.35),landing);
            Add(map,"second","Спуск II",dice.Range(.22,.40),dice.Range(.76,.89),landing);
            Add(map,"third","Спуск III",dice.Range(.74,.88),dice.Range(.71,.86),landing);
            var places=NewEachTrip?new Dice(Config.Seed,unchecked(8311+variant)):dice;
            Add(map,"camp",Depth==2?"Форпост":NewEachTrip?"Зал A":"Стоянка",
                places.Range(.43,.57),NewEachTrip?places.Range(.35,.68):places.Range(.44,.55),room);
            Add(map,"cache",NewEachTrip?"Зал Б":"Убежище",places.Range(.68,.81),places.Range(.35,.52),room);
            if(Depth>1)
            {
                Add(map,"up2","Подъём II",dice.Range(.10,.18),dice.Range(.48,.60),landing);
                Add(map,"up3","Подъём III",dice.Range(.79,.87),dice.Range(.11,.21),landing);
            }
            return map;
        }

        void Add(Map m,string id,string name,double x,double z,int radius)
        {
            // The broad half contains the lake districts, the other has narrower galleries.
            if(Side<0) x=1-x;
            m.Marks.Add(new Landmark(id,name,m.Id((int)(x*Width),(int)(z*Height)),radius));
        }

        public void PlaceDoors(Map m)
        {
            if(m.Epoch==0) return;
            var dice=new Dice(Config.Seed,unchecked(40111+m.Epoch));
            for(int j=0;j<m.Marks.Count;j++)
            {
                var old=m.Marks[j];
                if(Passage(Depth,old.Id)==null) continue;
                // Always relative to the original landing. Over many years the door
                // cannot wander out of the apron, even if epochs are visited out of order.
                int x,z;
                do
                {
                    x=dice.Index(2*Radius+1)-Radius;
                    z=dice.Index(2*Radius+1)-Radius;
                } while(x*x+z*z>Radius*Radius || x*x+z*z==0);
                int cell=old.Cell+x+z*m.W;
                if(!m.Free(cell) || m.Fixed[cell]!=j+1) throw new InvalidOperationException("Bad landing");
                m.Marks[j]=new Landmark(old.Id,old.Name,cell,old.Radius);
            }
        }
    }
}
