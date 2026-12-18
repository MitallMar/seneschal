using System;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.Linq;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;
using IO = System.IO;

namespace Dolya.Lab
{
    // Hidden test form. All messages are delivered to its own handle only.
    internal static class UiChecks
    {
        [DllImport("user32.dll")] static extern IntPtr SendMessage(IntPtr window, int message, IntPtr w, IntPtr l);
        const int Move = 0x200, Down = 0x201, Up = 0x202, RightDown = 0x204, RightUp = 0x205;
        static int checks;
        static string output;
        static TestWindow win;

        sealed class TestWindow : Window
        {
            public void WheelEvent(PointF at, int d)
            {
                OnMouseWheel(new MouseEventArgs(MouseButtons.None,0,(int)(at.X*Pixel),(int)(at.Y*Pixel),d));
            }
            public void Key(Keys key)
            {
                var msg = Message.Create(Handle,0x100,(IntPtr)key,IntPtr.Zero);
                Expect(ProcessCmdKey(ref msg,key),"key "+key);
            }
        }

        static void Expect(bool ok, string description)
        {
            ++checks;
            if (!ok) throw new InvalidOperationException("UI: " + description);
        }

        static void Shot(string label = null)
        {
            using (var frame = win.CaptureFrame())
                if (label != null) frame.Save(IO.Path.Combine(output,label+".png"),ImageFormat.Png);
        }

        static void Mouse(int code, PointF p)
        {
            int x = (int)Math.Round(p.X*win.Pixel), y = (int)Math.Round(p.Y*win.Pixel);
            SendMessage(win.Handle,code,IntPtr.Zero,(IntPtr)((y<<16) | (x&65535)));
        }

        static void Click(PointF p, bool right = false)
        {
            Mouse(Move,p);
            Mouse(right ? RightDown : Down,p); Mouse(right ? RightUp : Up,p);
            Application.DoEvents();
        }

        static PointF Centre(string key)
        {
            var hit = win.Targets.FirstOrDefault(b => b.Key == key);
            Expect(hit != null,key+" exists");
            var p = Ink.P(hit.Box.X+hit.Box.Width/2,hit.Box.Y+hit.Box.Height/2);
            Expect(win.At(p).Key == key,key+" not occluded");
            Expect(p.X >= 0 && p.Y >= 0 && p.X < win.W && p.Y < win.H,key+" in client");
            return p;
        }

        static void Click(string key)
        {
            Shot();
            Click(Centre(key));
        }

        static void Ready()
        {
            var t = Stopwatch.StartNew();
            long nextFrame = 0;
            while (win.Busy && t.Elapsed.TotalSeconds < 45)
            {
                if (t.ElapsedMilliseconds >= nextFrame)
                {
                    Shot(); nextFrame = t.ElapsedMilliseconds + 175;
                }
                Application.DoEvents(); Thread.Sleep(10);
            }
            Expect(!win.Busy,"generation completed");
            Expect(win.Status == "" || win.Status.StartsWith("Карта восстановлена"),"no errors: "+win.Status);
            Mouse(Move,Ink.P(10,8));
            Shot();
        }

        public static void Run(string directory)
        {
            output = directory;
            Control.CheckForIllegalCrossThreadCalls = true;
            IO.Directory.CreateDirectory(output);
            using (win = new TestWindow())
            {
                var handle = win.Handle;
                win.ClientSize = new Size(1500,912);
                win.Build(new Settings()); Ready();
                var m = win.Current;
                string hash = m.Fingerprint();
                Shot("overview");
                AtlasWriter.Save(m,IO.Path.Combine(output,"layer.json"));
                AtlasWriter.Save(m,IO.Path.Combine(output,"patch.json"),m.Start);
                Expect(m.Config.Seed == 1847,"default");
                foreach (Size dims in new[] {new Size(1024,640),new Size(1280,720),new Size(1600,900),new Size(1920,1080)})
                {
                    win.ClientSize = dims;
                    Click("descent1");
                    Expect(win.Destination == 1,"click second");
                    Click("block"); Expect(win.ShowBlock,"close route A");
                    if (dims.Width == 1280) Shot("closure");
                    Click("block"); Expect(!win.ShowBlock,"reopen");
                    Click("route1"); Expect(!win.ShowB,"isolate A");
                    Click("paths"); Expect(!win.ShowA && !win.ShowB,"hide both");
                    Click("paths"); Expect(win.ShowA && win.ShowB,"show both");
                    Click("tips"); Click("grid"); Expect(win.Tips && win.Grid,"tips and grid");
                    if (dims.Width == 1024) Shot("compact");
                    Click("grid"); Click("tips");
                    Click("mark3"); Expect(win.Destination == 2,"select portal on atlas");
                    Click("plus"); Expect(win.Zoom > 1,"zoom button");
                    Click("fit"); Expect(win.Zoom == 1,"fit");
                    Click("tab1"); Expect(win.TabIndexNow == 1,"geometry");
                    Shot(); Centre("apply"); Centre("rifts");
                    if (dims.Width == 1280) Shot("geography");
                    Click("tab2"); Expect(win.TabIndexNow == 2,"drift");
                    Shot(); Centre("mode1"); Centre("shift");
                    Click("tab0"); win.Key(Keys.D1);
                    Expect(win.Destination == 0 && win.TabIndexNow == 0,"select first");
                    Console.WriteLine("size={0} checks={1}",dims,checks);
                }

                win.ClientSize = new Size(1500,912);
                Shot();
                int a = m.Routes[0].A.Cells[m.Routes[0].A.Cells.Length/3];
                int b = m.Routes[2].B.Cells[m.Routes[2].B.Cells.Length/2];
                Click(win.ScreenAt(a));
                Expect(win.Custom != null && win.OwnStart == m.Start && m.Chebyshev(a,win.OwnEnd) <= 1,"measure");
                Click(win.ScreenAt(b),true);
                Expect(m.Chebyshev(b,win.OwnStart) <= 1 && win.Custom.Metres > 100,"change start");
                Shot("measure");
                int before = win.OwnEnd;
                Click(win.ScreenAt(2*m.W+2));
                Expect(before == win.OwnEnd && win.Status != "","reject solid");
                Click("clear"); Expect(win.Custom == null,"clear measurement");
                var focus = win.ScreenAt(m.LargestCell);
                win.WheelEvent(focus,360);
                Expect(m.Chebyshev(m.LargestCell,win.CellAt(focus)) <= 1,"zoom under cursor");
                win.Key(Keys.Home);
                float savedX = win.CentreX, savedY = win.CentreY;
                var mid = Ink.P(win.View.Width/2,win.View.Top+win.View.Height/2);
                win.WheelEvent(mid,600); Shot();
                Mouse(Down,mid); Mouse(Move,Ink.P(mid.X+70,mid.Y-50)); Mouse(Up,Ink.P(mid.X+70,mid.Y-50));
                Expect(win.CentreX < savedX && win.CentreY > savedY && win.Custom == null,"drag, no measurement");
                Click(Ink.P(win.Mini.X+12,win.Mini.Y+15));
                Expect(win.CentreX < m.W*.35,"mini");
                win.Key(Keys.Home);
                Click("repeat"); Ready();
                Expect(win.Current.Fingerprint() == hash,"repeat identical seed");
                win.WheelEvent(mid,600); Shot("zoom"); win.Key(Keys.Home);
                Click("help"); Expect(win.Help,"open help"); Shot("help");
                Click("close"); Expect(!win.Help,"close help");
                Click("export"); Shot(); Centre("save2"); win.Key(Keys.Escape); Expect(!win.ExportMenu,"close menu");

                Click("tab2");
                Click("shift"); Ready();
                Expect(win.Current.Epoch == 1 && win.Current.Changes > 0,"time");
                Expect(win.Basis.Fingerprint() == hash,"unchanged baseline");
                Shot("delta");
                Click("compare0"); Expect(win.Comparison == 0,"old");
                Click("compare1"); Expect(win.Comparison == 1,"current");
                Click("mode1"); Click("shift"); Ready();
                Expect(win.Current.Mode == DriftMode.Regional && win.Current.Epoch == 1,"regional epoch");
                Shot("regional");
                AtlasWriter.Save(win.Current,IO.Path.Combine(output,"drift.json"));
                Click("revert"); Expect(win.Basis == win.Current && win.Current.Epoch == 0,"restore");

                Click("tab1"); Click("size0"); Click("entrance3");
                Shot();
                var slider = win.Targets.Single(t => t.Key == "width").Box;
                var centre = Centre("width"); Mouse(Down,centre);
                Mouse(Move,Ink.P(slider.Right-13,centre.Y)); Mouse(Up,Ink.P(slider.Right-13,centre.Y));
                Expect(win.Draft.Width > 85 && win.Current.Config.Width == 44,"pending settings");
                Click("apply"); Ready();
                Expect(win.Current.W == 960 && win.Current.Config.Entrance == 3 && win.Current.Config.Width > 85,"apply");
                Shot("west");
                Click("defaults"); Click("apply"); Ready();
                Expect(win.Current.Fingerprint() == hash,"reset defaults");
                Click("tab0"); Click("seed"); Expect(win.Editing,"seed editing");
                foreach (Keys key in new[] {Keys.D1,Keys.D8,Keys.D4,Keys.D8,Keys.Enter}) win.Key(key);
                Ready(); Expect(win.Current.Config.Seed == 1848,"typed value");
                Shot("other");
                Click("new"); Ready(); Expect(win.Current.Config.Seed != 1848,"random");
                win.FromFile(IO.Path.Combine(output,"patch.json")); Ready();
                Expect(win.Current.Fingerprint() == hash,"reopen from crop");
                win.FromFile(IO.Path.Combine(output,"drift.json")); Ready();
                Expect(win.Current.Mode == DriftMode.Regional && win.Current.Epoch == 1,
                    "replay drift " + win.Current.Mode + " " + win.Current.Epoch + " " + win.Status);
                Console.WriteLine("UI checks={0} failures=0",checks);
            }
        }
    }
}
