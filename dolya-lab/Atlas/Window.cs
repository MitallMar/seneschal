using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace Dolya.Lab
{
    internal partial class Window : Form
    {
        internal sealed class Hit
        {
            public string Key, Hint;
            public RectangleF Box;
            public Action Run;
            public Action<float> Slide;
        }

        // All of this state belongs to the viewer. Changing the view never edits a Map.
        internal readonly List<Hit> Targets = new List<Hit>();
        internal Map Basis, Current;
        internal Settings Draft = new Settings();
        internal float Pixel = 1, W, H, PanelX, Side, X, R, Inner;
        const float TopBar = 78, Foot = 53, Tabs = 55;
        internal RectangleF View { get; private set; }
        internal RectangleF Mini { get; private set; }
        internal float Zoom = 1, CentreX, CentreY;
        internal int TabIndexNow, Destination, OwnStart = -1, OwnEnd = -1;
        internal Path Custom;
        internal bool ShowA = true, ShowB = true, ShowBlock, Grid, Tips;
        internal bool Busy, Editing, ExportMenu, Help;
        internal string EntryText = "", Status = "";
        internal DriftMode Choice = DriftMode.Local;
        internal int Comparison = 1;
        Bitmap baseArt, nowArt, diffArt, closure;
        Navigator navigator;
        PointF pointer = new PointF(-100,-100), pressed, startCentre;
        Hit drag;
        bool panning, moved, draggingMini, replaceSeed;
        Timer messageTimer = new Timer { Interval = 3600 };
        readonly Random random = new Random();
        FormWindowState previousState;
        Rectangle previousBounds;
        static readonly string[] Surface = { "Порода", "Суша", "Вода", "Обрыв", "Расщелина" };
        static readonly string[] Roman = { "I", "II", "III" };

        public Window()
        {
            Text = "Устье · Лаборатория лабиринта 0.1";
            BackColor = Ink.Canvas;
            AutoScaleMode = AutoScaleMode.None;
            StartPosition = FormStartPosition.CenterScreen;
            DoubleBuffered = true;
            SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
            MinimumSize = new Size(950,620);
            var desktop = Screen.PrimaryScreen.WorkingArea;
            float dpi;
            using (var g = Graphics.FromHwnd(IntPtr.Zero)) dpi = g.DpiX / 96f;
            ClientSize = new Size(Math.Min((int)(1500*dpi),desktop.Width-90),
                                  Math.Min((int)(912*dpi),desktop.Height-108));
            messageTimer.Tick += delegate { messageTimer.Stop(); Status = ""; Invalidate(); };
            Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
            AllowDrop = true;
            DragEnter += delegate(object sender, DragEventArgs e)
            {
                if (!Busy && e.Data.GetDataPresent(DataFormats.FileDrop)) e.Effect = DragDropEffects.Copy;
            };
            DragDrop += delegate(object sender, DragEventArgs e)
            {
                var files = e.Data.GetData(DataFormats.FileDrop) as string[];
                if (!Busy && files != null && files.Length == 1) FromFile(files[0]);
            };
        }

        protected override void Dispose(bool disposing)
        {
            if (disposing)
            {
                messageTimer.Dispose();
                if (baseArt != null) baseArt.Dispose();
                ReleaseChange();
                DropClosure();
            }
            base.Dispose(disposing);
        }

        void ReleaseChange()
        {
            if (nowArt != null) nowArt.Dispose();
            if (diffArt != null) diffArt.Dispose();
            nowArt = diffArt = null;
        }

        void DropClosure()
        {
            if (closure != null) closure.Dispose();
            closure = null; ShowBlock = false;
        }

        void Note(string message)
        {
            Status = message;
            messageTimer.Stop(); messageTimer.Start();
            Invalidate();
        }

        internal void LoadInitial(Map m, Bitmap art = null)
        {
            var next = art ?? Relief.Paint(m);
            if (baseArt != null) baseArt.Dispose();
            ReleaseChange();
            Basis = Current = m;
            baseArt = next;
            Draft = m.Config.Copy(); EntryText = Draft.Seed.ToString();
            Destination = 0; Comparison = 1;
            ResetMeasure(); Fit();
        }

        void InstallChange(Map m, Bitmap art, Bitmap delta)
        {
            ReleaseChange();
            Current = m;
            nowArt = art; diffArt = delta;
            Comparison = m == Basis ? 1 : 2;
            ResetMeasure();
        }

        internal void Build(Settings s)
        {
            if (Busy) return;
            var config = s.Copy();
            RunWorker(() =>
            {
                var m = Engine.Generate(config);
                Bitmap next = Relief.Paint(m);
                return delegate { LoadInitial(m,next); };
            });
        }

        internal void FromFile(string filename)
        {
            if (Busy) return;
            RunWorker(() =>
            {
                var result = AtlasWriter.Replay(filename);
                Map initial = result.Item1, later = result.Item2;
                var start = Relief.Paint(initial);
                var next = later == initial ? null : Relief.Paint(later);
                var changes = later == initial ? null : Relief.Paint(later,initial);
                return delegate
                {
                    LoadInitial(initial,start);
                    if (later != initial)
                    {
                        InstallChange(later,next,changes);
                        Choice = later.Mode; ActiveTab(2);
                    }
                    else ActiveTab(0);
                    Note("Карта восстановлена · " + later.Fingerprint());
                };
            });
        }

        void Shift()
        {
            if (Busy || Basis == null) return;
            int next = Choice == Current.Mode ? Current.Epoch+1 : 1;
            var saved = Basis;
            var mode = Choice;
            RunWorker(() =>
            {
                Map m = Drift.At(saved, mode, next);
                var art = Relief.Paint(m); var delta = Relief.Paint(m,saved);
                return delegate { InstallChange(m,art,delta); };
            });
        }

        // Build every bitmap on a worker, then commit the whole set on this form's
        // own message queue. Painting never observes a partially replaced atlas.
        void RunWorker(Func<Action> build)
        {
            Busy = true; Editing = ExportMenu = Help = false;
            panning = draggingMini = false; drag = null; Capture = false;
            messageTimer.Stop(); Status = "";
            Invalidate();
            Task.Run(build).ContinueWith(job =>
            {
                if (IsDisposed || !IsHandleCreated) return;
                try
                {
                    BeginInvoke((Action)delegate
                    {
                        try
                        {
                            if (job.IsFaulted) Note(job.Exception.InnerException.Message);
                            else job.Result();
                        }
                        finally { Busy = false; Invalidate(); }
                    });
                }
                catch (InvalidOperationException) { if (!IsDisposed && IsHandleCreated) throw; }
            });
        }

        void NewSeed()
        {
            if (Busy) return;
            int n;
            do n = random.Next(100000,1000000000); while (n == Draft.Seed);
            var s = Draft.Copy(); s.Seed = n; Build(s);
        }

        void Apply()
        {
            int seed;
            if (!int.TryParse(EntryText,out seed))
            { Note("Введите целое число от −2147483648 до 2147483647"); return; }
            Draft.Seed = seed; Build(Draft);
        }

        void StartEditing()
        {
            Editing = replaceSeed = true; ExportMenu = false;
        }

        internal void Fit()
        {
            Zoom = 1;
            if (Current != null) { CentreX = Current.W / 2f; CentreY = Current.H / 2f; }
            Invalidate();
        }

        void ResetMeasure()
        {
            OwnStart = OwnEnd = -1; Custom = null; navigator = null;
            ShowA = ShowB = true; DropClosure();
        }

        void Pick(int index)
        {
            ResetMeasure(); Destination = index; TabIndexNow = 0; Comparison = 1;
            if (Zoom > 1) GoTo(Current.Marks[index+1].Cell);
            Invalidate();
        }

        void ActiveTab(int index)
        {
            TabIndexNow = index; Editing = false; ExportMenu = false;
            if (index != 2) Comparison = 1;
            else if (Current != null && Current != Basis) Comparison = 2;
            Invalidate();
        }

        void Measure(int id, bool origin)
        {
            if (!Current.Free(id))
            {
                if (id >= 0) Note(Surface[Current.Tiles[id]] + " · выберите точку на суше");
                return;
            }
            if (TabIndexNow == 2 && Comparison == 0 && Current != Basis)
            {
                Note("Выберите «Сейчас», чтобы измерить путь на новой карте"); return;
            }
            DropClosure();
            if (origin)
            {
                OwnStart = id;
                if (OwnEnd == -1) OwnEnd = Current.Marks[1+Destination].Cell;
            }
            else
            {
                OwnEnd = id;
                if (OwnStart == -1) OwnStart = Current.Start;
            }
            if (navigator == null) navigator = new Navigator(Current);
            Custom = navigator.Find(OwnStart,OwnEnd);
            ActiveTab(0);
        }

        void FitWindow()
        {
            if (FormBorderStyle == FormBorderStyle.None)
            {
                WindowState = FormWindowState.Normal;
                FormBorderStyle = FormBorderStyle.Sizable;
                Bounds = previousBounds; WindowState = previousState;
            }
            else
            {
                previousState = WindowState;
                previousBounds = WindowState == FormWindowState.Normal ? Bounds : RestoreBounds;
                WindowState = FormWindowState.Normal;
                FormBorderStyle = FormBorderStyle.None;
                Bounds = Screen.FromControl(this).Bounds;
            }
        }

        void LayoutUnits()
        {
            Pixel = Ink.Clamp(Math.Min(ClientSize.Width/1310f, ClientSize.Height/812f), .69f, 2.2f);
            W = ClientSize.Width / Pixel; H = ClientSize.Height / Pixel;
            Side = Ink.Clamp(W*.25f,352,395); PanelX = W-Side;
            X = PanelX+24; R = W-24; Inner = R-X;
            View = Ink.R(0,TopBar,PanelX,H-TopBar-Foot);
        }

        internal Hit At(PointF p)
        {
            for (int i = Targets.Count-1; i >= 0; --i)
                if (Targets[i].Box.Contains(p)) return Targets[i];
            return null;
        }

        Hit Register(string key, RectangleF r, Action run, string hint = "")
        {
            var target = new Hit { Key=key, Box=r, Run=run, Hint=hint };
            Targets.Add(target); return target;
        }

        bool Hover(RectangleF r) { return r.Contains(pointer) && !panning && drag == null; }

        protected override void OnPaintBackground(PaintEventArgs e) { }
        protected override void OnPaint(PaintEventArgs e) { PaintAtlas(e.Graphics); }

        public Bitmap CaptureFrame()
        {
            var result = new Bitmap(ClientSize.Width, ClientSize.Height);
            using (var g = Graphics.FromImage(result)) PaintAtlas(g);
            return result;
        }

        void PaintAtlas(Graphics g)
        {
            LayoutUnits();
            Targets.Clear();
            g.Clear(Ink.Canvas);
            g.ScaleTransform(Pixel,Pixel);
            g.SmoothingMode = SmoothingMode.AntiAlias;
            g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit;
            if (Current != null)
            {
                MapPanel(g); SidePanel(g); Footer(g);
            }
            HeaderPanel(g);
            if (ExportMenu || Help)
            {
                Targets.Clear();
                if (Help) HelpPanel(g); else SaveMenu(g);
            }
            if (Busy || Status != "")
            {
                string message = Busy ? (TabIndexNow == 2 ? "Проверяю новый рельеф…" : "Строю ярус и проверяю проходы…") : Status;
                float width = Math.Min(PanelX-32, g.MeasureString(message,Ink.Face(15,1)).Width + 46);
                var b = Ink.R((PanelX-width)/2, View.Bottom - 65, width, 43);
                Ink.Box(g,b,Ink.Header,Ink.Gold);
                Ink.Type(g,message,b.X+10,b.Y+21,width-20,15,Ink.Text,1,1);
            }
        }
    }
}
