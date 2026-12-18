using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Windows.Forms;

namespace Dolya.Lab
{
    internal partial class Window
    {
        void HelpPanel(Graphics g)
        {
            Ink.Fill(g,Ink.R(0,0,W,H),Ink.Alpha(Ink.Night,191));
            float x = W/2-332, y = H/2-286;
            Ink.Box(g,Ink.R(x,y,664,572),Ink.Panel,Ink.Line,9);
            Ink.Emblem(g,x+44,y+47,20,Ink.Gold);
            Ink.Type(g,"Работа с картой",x+85,y+47,420,26,Ink.Text,2);
            Button(g,"close",Ink.R(x+598,y+25,40,40),"×",delegate { Help = false; },false,false,"",23);
            y += 89; x += 32;
            string[,] tips = {
                {"ЛКМ на суше", "Проложить путь от Устья или выбранного начала"},
                {"ПКМ на суше", "Перенести начало измерения"},
                {"Колесо  /  +  −", "Изменить масштаб под курсором или по центру"},
                {"Перетаскивание", "Двигать карту мышью или стрелками"},
                {"1   2   3", "Сравнить два подхода к выбранному спуску"},
                {"T   /   G", "Показать тупики или сетку"},
                {"N   /   Ctrl + O", "Новая карта или восстановление из своего JSON"},
                {"Home   /   Esc", "Весь ярус или отмена текущего действия"},
                {"F11   /   F1", "Полный экран или помощь"}
            };
            for (int i = 0; i < tips.GetLength(0); ++i)
            {
                Ink.Rule(g,Ink.Line,x,y,x+600,y);
                Ink.Type(g,tips[i,0],x,y+18,172,15,Ink.Honey,1);
                Ink.Type(g,tips[i,1],x+183,y+18,423,15,Ink.Text);
                y += 36;
            }
            Ink.Rule(g,Ink.Line,x,y,x+600,y);
            Ink.Type(g,"Как проверяется обход",x,y+31,594,17,Ink.Teal,1);
            Ink.Type(g,"Путь А закрывается с запасом 45 м в каждую сторону. У начала и конца",x,y+61,606,14.6f,Ink.Faint);
            Ink.Type(g,"запас сужается. Путь Б должен остаться проходимым. Рамка показывает",x,y+84,606,14.6f,Ink.Faint);
            Ink.Type(g,"непроходимую часть между путями. Две линии в одном зале не засчитываются.",x,y+107,606,14.6f,Ink.Faint);
        }

        void SaveMenu(Graphics g)
        {
            float x = W-368, y = TopBar-5;
            Ink.Box(g,Ink.R(x,y,285,203),Ink.Header,Ink.Line);
            string[] labels = { "Снимок окна · PNG", "Весь ярус · JSON", "Участок 500 × 500 м · JSON", "Открыть JSON   ·   Ctrl + O" };
            for (int i = 0; i < labels.Length; ++i)
            {
                int n = i;
                Button(g,"save"+i,Ink.R(x+9,y+10+i*47,267,41),labels[i],delegate { if (n == 3) OpenRecipe(); else Export(n); });
            }
        }

        void OpenRecipe()
        {
            ExportMenu = false;
            using (var dialog = new OpenFileDialog())
            {
                dialog.Title = "Восстановить ярус по параметрам из JSON";
                dialog.Filter = "Карты лаборатории (*.json)|*.json";
                if (dialog.ShowDialog(this) == DialogResult.OK) FromFile(dialog.FileName);
            }
        }

        void Export(int kind)
        {
            ExportMenu = false;
            Map m = Comparison == 0 ? Basis : Current;
            using (var dialog = new SaveFileDialog())
            {
                dialog.Title = kind == 2 ? "Участок вокруг центра вида" : "Экспорт карты";
                string ext = kind == 0 ? "png" : "json";
                dialog.Filter = kind == 0 ? "PNG (*.png)|*.png" : "JSON (*.json)|*.json";
                dialog.FileName = "Ustye-"+m.Config.Seed+"-m"+m.Epoch+(kind == 2 ? "-500m" : "")+"."+ext;
                if (dialog.ShowDialog(this) != DialogResult.OK) return;
                try
                {
                    if (kind == 0)
                    {
                        Status = "";
                        using (var b = CaptureFrame()) b.Save(dialog.FileName,ImageFormat.Png);
                    }
                    else AtlasWriter.Save(m,dialog.FileName,kind == 2 ? m.Id((int)CentreX,(int)CentreY) : -1);
                    Note("Сохранено · "+System.IO.Path.GetFileName(dialog.FileName));
                }
                catch (Exception ex) { Note(ex.Message); }
            }
        }
    }
}
