using System;
using System.Drawing;
using System.Drawing.Drawing2D;

namespace Dolya.Lab
{
    internal partial class Window
    {
        static string Km(double m) { return (m/1000).ToString("0.00") + " км"; }
        static string Metres(double m) { return m.ToString("N0") + " м"; }
        static string Minutes(double m)
        {
            return m < 90 ? "≈ " + Math.Round(m/1.5) + " с" : "≈ " + Math.Round(m/90) + " мин";
        }
        static string Percent(int n, int total) { return (100.0*n/total).ToString("0.0") + " %"; }

        void Button(Graphics g, string key, RectangleF r, string label, Action click, bool filled = false,
                    bool selected = false, string hint = "", float size = 14)
        {
            bool over = Hover(r);
            Color bg = filled ? (over ? Ink.Honey : Ink.Gold) :
                       selected ? Ink.C(0x33403a) : over ? Ink.Hot : Ink.Soft;
            Ink.Box(g,r,bg,filled ? Color.Transparent : selected ? Ink.Gold : Ink.Line);
            Ink.Type(g,label,r.X+4,r.Y+r.Height/2,r.Width-8,size,filled ? Ink.Night :
                (selected ? Ink.Honey : Ink.Text),1,1);
            Register(key,r,click,hint);
        }

        void HeaderPanel(Graphics g)
        {
            Ink.Fill(g,Ink.R(0,0,W,TopBar), Ink.Header);
            Ink.Rule(g,Ink.Line,0,TopBar-1,W,TopBar-1);
            Ink.Emblem(g,43,39,23,Ink.Gold);
            Ink.Type(g,"У С Т Ь Е     /     Д О Л Я   И С К А Т Е Л Я",85,22,400,11,Ink.Gold,1);
            Ink.Type(g,"Лаборатория лабиринта",84,50,383,27,Ink.Text,2);
            float title = g.MeasureString("Лаборатория лабиринта", Ink.Face(27,2),
                int.MaxValue,StringFormat.GenericTypographic).Width;
            Ink.Type(g,"0.1",84+title+14,51,62,15,Ink.Dim,3);

            float a = W-611;
            Ink.Type(g,"Зерно",a-68,39,57,15,Ink.Faint,1,2);
            var input = Ink.R(a,19,168,41);
            Ink.Box(g,input,Ink.C(0x0b161a),Editing ? Ink.Gold : Hover(input) ? Ink.Dim : Ink.Line);
            if (Editing && replaceSeed) Ink.Fill(g,Ink.R(a+10,27,118,25),Ink.Hot);
            Ink.Type(g,EntryText,a+13,40,120,17,Ink.Text,3);
            if (Editing && !replaceSeed)
            {
                float caret = a+13+EntryText.Length*9.34f;
                Ink.Rule(g,Ink.Honey,caret,29,caret,50,1.3f);
            }
            Register("seed",input,StartEditing,"Введите зерно и нажмите Enter");
            var refresh = Ink.R(a+128,20,39,39);
            Color rc = Hover(refresh) || Editing ? Ink.Honey : Ink.Faint;
            using (var pen = new Pen(rc,1.65f)) g.DrawArc(pen,a+140,32,14,14,12,285);
            Ink.Polygon(g,new[]{Ink.P(a+154,30),Ink.P(a+154,36),Ink.P(a+148,35)},rc,Color.Transparent);
            Register("repeat",refresh,Apply,"Собрать по указанному зерну");

            var next = Ink.R(a+181,19,162,41);
            Ink.Box(g,next,Hover(next) ? Ink.Honey : Ink.Gold,Color.Transparent);
            Ink.Box(g,Ink.R(next.X+17,30,18,18),Color.Transparent,Ink.Night,3);
            for (int k = 0; k < 5; ++k)
            {
                float dx = k == 4 ? 0 : k%2 == 0 ? -4.5f : 4.5f;
                float dy = k == 4 ? 0 : k/2 == 0 ? -4.5f : 4.5f;
                Ink.Disk(g,next.X+26+dx,39+dy,1.34f,Ink.Night,Color.Transparent);
            }
            Ink.Type(g,"Новая карта",next.X+47,39,110,16,Ink.Night,1);
            Register("new",next,NewSeed,"Новое случайное зерно");
            Ink.Rule(g,Ink.Line,a+363,22,a+363,56);
            var save = Ink.R(a+383,19,146,41);
            Ink.Box(g,save,Hover(save) ? Ink.Hot : Ink.Soft,Ink.Line);
            Ink.Type(g,"Файл",save.X+54,39,73,15,Ink.Text,1);
            float sx = save.X+24;
            Ink.Rule(g,Ink.Faint,sx,30,sx,42,1.6f);
            Ink.Rule(g,Ink.Faint,sx-5,37,sx,42,1.6f); Ink.Rule(g,Ink.Faint,sx+5,37,sx,42,1.6f);
            Ink.Rule(g,Ink.Faint,sx-8,46,sx+8,46,1.6f);
            Ink.Rule(g,Ink.Faint,sx+98,37,sx+102,41,1.4f);
            Ink.Rule(g,Ink.Faint,sx+106,37,sx+102,41,1.4f);
            Register("export",save,delegate { ExportMenu = !ExportMenu; });
            Button(g,"help",Ink.R(W-66,19,42,41),"?",delegate { Help = true; },false,false,"Управление · F1",18);
        }

        void TickBox(Graphics g, string id, float x, float y, float width, string label, bool active, Action click)
        {
            var hit = Ink.R(x,y-15,width,30);
            Ink.Box(g,Ink.R(x,y-8,16,16),active ? Ink.Gold : Ink.Header,active ? Ink.Gold : Ink.Dim,3);
            if (active)
            {
                Ink.Rule(g,Ink.Night,x+3,y,x+7,y+4,2);
                Ink.Rule(g,Ink.Night,x+6,y+4,x+13,y-4,2);
            }
            Ink.Type(g,label,x+24,y,width-24,14,Hover(hit) ? Ink.Text : Ink.Faint,0);
            Register(id,hit,click);
        }

        void Footer(Graphics g)
        {
            float y = H-Foot/2;
            Ink.Fill(g,Ink.R(0,H-Foot,PanelX,Foot),Ink.Header);
            Ink.Rule(g,Ink.Line,0,H-Foot,PanelX,H-Foot);
            float x = 20;
            int[] colors = { 0x30474d, Relief.Floor, 0x3c9ead, 0xc98d52, Relief.Rift };
            foreach (int i in new[]{1,0,2,3,4})
            {
                Ink.Box(g,Ink.R(x,y-6,13,13),Ink.C(colors[i]),Color.Transparent,2);
                Ink.Type(g,Surface[i],x+20,y,109,14,Ink.Faint);
                x += new[]{93,79,76,88,123}[i];
            }
            if (PanelX > 975)
            {
                int id = CellAt(pointer);
                var a = At(pointer);
                string info = a != null && a.Hint != "" ? a.Hint : id < 0 ?
                    "Колесо · масштаб     Тяните карту мышью" :
                    Surface[(Comparison == 0 ? Basis : Current).Tiles[id]] + "    " +
                    Metres((id%Current.W+.5)*Map.Step) + "  ×  " + Metres((id/Current.W+.5)*Map.Step);
                Ink.Type(g,info,x+1,y,PanelX-x-231,13,Ink.Dim,0,1);
            }
            Button(g,"minus",Ink.R(PanelX-221,y-16,33,32),"−",delegate { Magnify(.8f,MidX,MidY); },false,false,"Отдалить",20);
            Ink.Type(g,(Zoom*100).ToString("0")+" %",PanelX-186,y,68,14,Ink.Text,1,1);
            Button(g,"plus",Ink.R(PanelX-116,y-16,33,32),"+",delegate { Magnify(1.25f,MidX,MidY); },false,false,"Приблизить",20);
            var fit = Ink.R(PanelX-73,y-16,52,32);
            Ink.Box(g,fit,Hover(fit) ? Ink.Hot : Ink.Soft,Ink.Line);
            Corners(g,Ink.R(fit.X+17,y-7,18,14),Ink.Faint,5);
            Register("fit",fit,Fit,"Весь ярус · Home");
        }

        void Corners(Graphics g, RectangleF b, Color c, float r)
        {
            for (int i = 0; i < 4; ++i)
            {
                float x = i%2 == 0 ? b.Left : b.Right, y = i/2 == 0 ? b.Top : b.Bottom;
                Ink.Rule(g,c,x,y,x+(i%2 == 0 ? r : -r),y,1.6f);
                Ink.Rule(g,c,x,y,x,y+(i/2 == 0 ? r : -r),1.6f);
            }
        }

        void SidePanel(Graphics g)
        {
            Ink.Fill(g,Ink.R(PanelX,TopBar,Side,H-TopBar),Ink.Panel);
            Ink.Rule(g,Ink.Line,PanelX,TopBar,PanelX,H);
            string[] names = { "Маршруты", "Рельеф", "Дрейф" };
            Ink.Rule(g,Ink.Line,PanelX,TopBar+Tabs,W,TopBar+Tabs);
            for (int i = 0; i < 3; ++i)
            {
                int n = i;
                var r = Ink.R(PanelX+10+i*(Side-20)/3,TopBar,(Side-20)/3,Tabs);
                bool on = TabIndexNow == i;
                Ink.Type(g,names[i],r.X,r.Y+Tabs/2,r.Width,15,on ? Ink.Gold : Hover(r) ? Ink.Text : Ink.Faint,1,1);
                if (on) Ink.Rule(g,Ink.Gold,r.Left+8,r.Bottom-1,r.Right-8,r.Bottom-1,2.4f);
                Register("tab"+i,r,delegate { ActiveTab(n); });
            }
            float y = TopBar+Tabs;
            if (TabIndexNow == 0) RoutesPanel(g,y);
            else if (TabIndexNow == 1) Parameters(g,y);
            else DriftPanel(g,y);
        }

        void Section(Graphics g, string label, float y)
        {
            Ink.Type(g,label,X,y,Inner,12,Ink.Gold,1);
        }

        void RoutesPanel(Graphics g, float y)
        {
            var m = Current;
            float space = Ink.Clamp((H-y-666)/6,0,16);
            y += 37+space;
            Ink.Type(g,"Ярус I",X,y,147,29,Ink.Text,2);
            string range = (m.W*Map.Step/1000).ToString("0.0")+" × "+(m.H*Map.Step/1000).ToString("0.0")+" км";
            Ink.Type(g,range,X+135,y+1,Inner-135,16,Ink.Faint,0,2);
            y += 38;
            Ink.Type(g,"Доступно "+m.WalkableKm2.ToString("0.00")+" км²",X,y,Inner-85,15,Ink.Text,1);
            Ink.Type(g,Percent(m.Areas[1],m.Count),R-85,y,85,15,Ink.Faint,1,2);
            y += 19;
            float dx = X;
            int[] color = { 0x30464b, Relief.Floor, 0x3c9ead, 0xc98d52, Relief.Rift };
            foreach (int k in new[]{1,2,3,4,0})
            {
                float span = Inner*m.Areas[k]/m.Count;
                if (span > .1f) Ink.Fill(g,Ink.R(dx,y,span,5),Ink.C(color[k]));
                dx += span;
            }
            y += 34+space;
            Section(g,"СПУСКИ",y);
            Ink.Type(g,"Кратчайший путь",X+80,y,Inner-80,13,Ink.Dim,0,2);
            y += 19;
            for (int j = 0; j < 3; ++j)
            {
                int target = j;
                bool selected = j == Destination && Custom == null;
                var b = Ink.R(X-7,y,Inner+14,45);
                if (Hover(b) || selected)
                    Ink.Box(g,b,selected ? Ink.C(0x2d3633) : Ink.Soft,selected ? Ink.C(0x726247) : Ink.Line,4);
                Ink.Diamond(g,X+14,y+22,12,Ink.Panel,selected ? Ink.Gold : Ink.Dim,1.3f);
                Ink.Type(g,Roman[j],X+2,y+22,24,11,selected ? Ink.Gold : Ink.Faint,2,1);
                Ink.Type(g,m.Marks[j+1].Name,X+40,y+22,Inner-119,15.4f,selected ? Ink.Honey : Ink.Text,1);
                Ink.Type(g,Km(m.Routes[j].Shortest.Metres),R-84,y+22,84,15,selected ? Ink.Gold : Ink.Faint,1,2);
                Register("descent"+j,b,delegate { Pick(target); },"Выбрать спуск " + Roman[j]);
                y += 48;
            }
            y += 18 + space;
            if (Custom == null) RouteDetails(g,y); else CustomDetails(g,y);

            float bottom = H-111;
            Ink.Rule(g,Ink.Line,X,bottom,R,bottom);
            TickBox(g,"tips",X,bottom+26,Inner*.58f,"Тупики  ·  "+m.BlindEnds.Count,Tips,delegate { Tips = !Tips; });
            TickBox(g,"grid",X+Inner*.6f,bottom+26,Inner*.4f,"Сетка",Grid,delegate { Grid = !Grid; });
            Ink.Type(g,"ЛКМ   —   измерить путь до точки",X,bottom+61,Inner,14,Ink.Faint);
            Ink.Type(g,"ПКМ   —   перенести начало пути",X,bottom+85,Inner,14,Ink.Faint);
        }

        void RouteDetails(Graphics g, float y)
        {
            var p = Current.Routes[Destination];
            Section(g,"ДВА ПОДХОДА",y);
            var hide = Ink.R(R-139,y-14,140,28);
            Ink.Type(g,ShowA || ShowB || ShowBlock ? "Скрыть пути" : "Показать пути",hide.X,y,hide.Width,14,
                Hover(hide) ? Ink.Honey : Ink.Faint,0,2);
            Register("paths",hide,delegate { bool show = !ShowA && !ShowB && !ShowBlock; DropClosure(); ShowA = ShowB = show; });
            y += 20;
            for (int k = 0; k < 2; ++k)
            {
                int id = k;
                bool on = k == 0 ? ShowA && !ShowBlock : ShowB || ShowBlock;
                var box = Ink.R(X-6,y,Inner+12,39);
                Color color = !on ? Ink.Dim : k == 0 ? Ink.RouteA : Ink.RouteB;
                if (Hover(box)) Ink.Box(g,box,Ink.Soft,Color.Transparent);
                double len = k == 0 ? p.A.Metres : p.B.Metres;
                Ink.RoutePen(g,new[]{ Ink.P(X+2,y+19), Ink.P(X+38,y+19) },color,k == 1,3.2f);
                Ink.Type(g,k == 0 ? "А" : "Б",X+51,y+19,30,16,color,1);
                Ink.Type(g,Metres(len),X+88,y+19,108,17,on ? Ink.Text : Ink.Dim,1);
                Ink.Type(g,Minutes(len),R-105,y+19,105,15,Ink.Faint,0,2);
                Register("route"+k,box,delegate { DropClosure(); if (id == 0) ShowA = !ShowA; else ShowB = !ShowB; },"Время при 1,5 м/с");
                y += 40;
            }
            y += 17;
            Ink.Disk(g,X+8,y,7.4f,Color.Transparent,Ink.Teal,1.4f);
            Ink.Rule(g,Ink.Teal,X+4.5f,y,X+7,y+3,1.6f);
            Ink.Rule(g,Ink.Teal,X+7,y+3,X+12,y-3,1.6f);
            Ink.Type(g,"Обход подтверждён",X+25,y,Inner-25,15,Ink.Teal,1);
            Ink.Type(g,p.FarPercent+" % пути Б проходит в 120 м и дальше от А.",X,y+26,Inner,13.4f,Ink.Faint);
            Ink.Type(g,ShowBlock ? "Путь Б открыт при закрытии полосы А." : "Расчётное время при ходьбе 1,5 м/с.",X,y+47,Inner,13.4f,Ink.Faint);
            Button(g,"block",Ink.R(X,y+69,Inner,39),ShowBlock ? "Снять перекрытие" : "Перекрыть путь А",
                delegate { ShowBlock = !ShowBlock; },false,ShowBlock,"Закрыть путь и полосу в 45 м по сторонам");
        }

        void CustomDetails(Graphics g, float y)
        {
            Section(g,"СВОЙ МАРШРУТ",y);
            double distance = (Current.Pos(OwnEnd)-Current.Pos(OwnStart)).Len * Map.Step;
            Ink.Type(g,Metres(Custom.Metres),X,y+45,Inner-105,28,Ink.Honey,2);
            Ink.Type(g,Minutes(Custom.Metres),R-105,y+44,105,16,Ink.Faint,1,2);
            Ink.Type(g,"По прямой",X,y+89,138,15,Ink.Faint);
            Ink.Type(g,Metres(distance),X+129,y+89,Inner-129,16,Ink.Text,1,2);
            Ink.Type(g,"На обходы",X,y+119,138,15,Ink.Faint);
            Ink.Type(g,"+ "+Metres(Math.Max(0,Custom.Metres-distance)),X+129,y+119,Inner-129,16,Ink.Text,1,2);
            Ink.Type(g,"Расчётное время при ходьбе 1,5 м/с.",X,y+165,Inner,14,Ink.Faint);
            Button(g,"clear",Ink.R(X,y+191,Inner,39),"К спускам",delegate { ResetMeasure(); });
        }
    }
}
