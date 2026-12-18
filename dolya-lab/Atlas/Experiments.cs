using System;
using System.Drawing;

namespace Dolya.Lab
{
    internal partial class Window
    {
        void Options(Graphics g, string key, float y, string[] labels, int active, Action<int> set)
        {
            float width = (Inner+6)/labels.Length;
            for (int i = 0; i < labels.Length; ++i)
            {
                int j = i;
                Button(g,key+j,Ink.R(X+width*i,y,width-6,36),labels[i],delegate { set(j); },
                    false,j == active,"",13.5f);
            }
        }

        void Slider(Graphics g, string key, string label, float y, int value, Action<int> set)
        {
            float left = X+137, right = R-47, p = left+(right-left)*value/100;
            var hit = Ink.R(left-9,y-14,right-left+18,28);
            Ink.Type(g,label,X,y,134,14.4f,Ink.Text);
            Ink.Rule(g,Ink.Line,left,y,right,y,3);
            Ink.Rule(g,Ink.Gold,left,y,p,y,3);
            Ink.Disk(g,p,y,Hover(hit) ? 7 : 5.3f,Ink.Gold,Ink.Panel,1.3f);
            Ink.Type(g,value.ToString(),R-40,y,40,15,Ink.Faint,3,2);
            Register(key,hit,null).Slide = delegate(float px)
            {
                set((int)Math.Round(Ink.Clamp((px-left)/(right-left),0,1)*100)); Invalidate();
            };
        }

        void Parameters(Graphics g, float y)
        {
            float gap = Ink.Clamp((H-y-677)/12,0,9);
            y += 30+gap;
            Section(g,"РАЗМЕР ЯРУСА, КМ",y);
            Options(g,"size",y+19,new[]{"2,4 × 1,6","3,6 × 2,4","4,8 × 3,2"},Draft.Size,delegate(int n) { Draft.Size = n; });
            y += 82+gap;
            Section(g,"СТОРОНА ВХОДА",y);
            Options(g,"entrance",y+18,new[]{"Север","Восток","Юг","Запад"},Draft.Entrance,delegate(int n) { Draft.Entrance = n; });
            y += 83+gap;
            Section(g,"ГЕОГРАФИЯ",y);
            Ink.Type(g,"0 — 100",R-112,y,112,13,Ink.Dim,0,2);
            float dy = 36+gap;
            y += 34;
            Slider(g,"chambers","Число пещер",y,Draft.Chambers,v => Draft.Chambers = v);
            Slider(g,"space","Размер залов",y+=dy,Draft.Space,v => Draft.Space = v);
            Slider(g,"width","Ширина ходов",y+=dy,Draft.Width,v => Draft.Width = v);
            Slider(g,"bend","Извилистость",y+=dy,Draft.Bend,v => Draft.Bend = v);
            Slider(g,"loops","Перемычки",y+=dy,Draft.Loops,v => Draft.Loops = v);
            Slider(g,"spurs","Тупики",y+=dy,Draft.Spurs,v => Draft.Spurs = v);
            y += 12;
            Slider(g,"water","Водоёмы",y+=dy,Draft.Water,v => Draft.Water = v);
            Slider(g,"drops","Обрывы",y+=dy,Draft.Drops,v => Draft.Drops = v);
            Slider(g,"rifts","Расщелины",y+=dy,Draft.Rifts,v => Draft.Rifts = v);
            Ink.Type(g,"Значения задают силу влияния на рельеф.",X,H-113,Inner,13.3f,Ink.Faint);
            Ink.Type(g,"Применение вернёт ярус к месяцу 0.",X,H-91,Inner,13.3f,Ink.Faint);
            Button(g,"defaults",Ink.R(X,H-66,112,42),"Сбросить",delegate { Draft = new Settings { Seed = Draft.Seed }; });
            Button(g,"apply",Ink.R(X+124,H-66,Inner-124,42),"Применить",Apply,true);
        }

        void DriftPanel(Graphics g, float y)
        {
            float gap = Ink.Clamp((H-y-680)/8,0,15);
            y += 37+gap;
            Ink.Type(g,"Дрейф",X,y,Inner-107,27,Ink.Text,2);
            Ink.Type(g,"Месяц "+Current.Epoch,R-107,y,107,16,Ink.Gold,1,2);
            y += 38;
            Ink.Type(g,"Первый ярус постоянен. Здесь меняется",X,y,Inner,14,Ink.Faint);
            Ink.Type(g,"его копия по вашему запросу.",X,y+22,Inner,14,Ink.Faint);
            y += 56+gap;
            Section(g,"МАСШТАБ СДВИГА",y);
            Options(g,"mode",y+20,new[]{"Местный","Области","Весь ярус"},(int)Choice-1,delegate(int n) { Choice = (DriftMode)(n+1); });
            y += 73+gap;
            Button(g,"shift",Ink.R(X,y,Inner-104,41),Choice == Current.Mode ? "Следующий месяц" : "Сдвиг на месяц",Shift,true);
            Button(g,"revert",Ink.R(R-94,y,94,41),"К началу",delegate { InstallChange(Basis,null,null); });
            y += 69+gap;
            Ink.Rule(g,Ink.Line,X,y,R,y);
            y += 27;
            Section(g,"СРАВНЕНИЕ С МЕСЯЦЕМ 0",y);
            Options(g,"compare",y+19,new[]{"Было","Сейчас","Изменения"},Comparison,delegate(int n)
            {
                if (Current == Basis && n != 1) Note("Сначала выполните сдвиг на месяц");
                else Comparison = n;
            });

            y += 85 + gap;
            Metric(g,"Открылось",Current.Opened,y,Ink.C(0x63ffe1));
            Metric(g,"Закрылось",Current.Closed,y+31,Ink.C(0xff725e));
            Metric(g,"Смена препятствия",Current.Changes-Current.Closed-Current.Opened,y+62,Ink.Gold);
            y += 100+gap;
            Ink.Type(g,"Изменилось на карте",X,y,Inner-86,15,Ink.Text);
            Ink.Type(g,Percent(Current.Changes,Current.Count),R-89,y,89,16,Ink.Honey,1,2);
            Ink.Type(g,"Сохранилось суши",X,y+31,Inner-86,15,Ink.Text);
            Ink.Type(g,Percent(Basis.Areas[1]-Current.Closed,Basis.Areas[1]),R-89,y+31,89,16,Ink.Teal,1,2);
            y += 63+gap;
            Ink.Rule(g,Ink.Line,X,y,R,y);
            Ink.Disk(g,X+10,y+30,8,Ink.Alpha(Ink.Teal,45),Ink.Teal,1.5f);
            Ink.Type(g,"Закреплено 6 мест",X+31,y+30,Inner-32,16,Ink.Teal,1);
            Ink.Type(g,"Вход, три спуска, стоянка и тайник.",X,y+61,Inner,14,Ink.Faint);
            Ink.Type(g,"Внутри кругов сохраняется весь рельеф.",X,y+83,Inner,14,Ink.Faint);
        }

        void Metric(Graphics g, string label, int cells, float y, Color color)
        {
            Ink.Box(g,Ink.R(X,y-6,12,12),color,Color.Transparent,2);
            Ink.Type(g,label,X+23,y,Inner-139,14.5f,Ink.Faint);
            Ink.Type(g,(cells*Map.Step*Map.Step/1e6).ToString("0.000")+" км²",R-114,y,114,15,Ink.Text,1,2);
        }
    }
}
