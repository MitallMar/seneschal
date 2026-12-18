using System;
using System.Drawing;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;

[assembly: System.Reflection.AssemblyTitle("Устье · Лаборатория лабиринта")]
[assembly: System.Reflection.AssemblyProduct("Доля искателя")]
[assembly: System.Reflection.AssemblyVersion("0.1.0.0")]

namespace Dolya.Lab
{
    internal static class Program
    {
        [DllImport("user32.dll")] static extern bool SetProcessDPIAware();

        internal static void Init()
        {
            SetProcessDPIAware();
            Thread.CurrentThread.CurrentCulture = CultureInfo.GetCultureInfo("ru-RU");
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
        }

        [STAThread]
        static int Main(string[] args)
        {
            Init();
            var config = new Settings();
            if (args.Length != 0 && args[0] == "--atlas")
            {
                if (args.Length < 3 || !int.TryParse(args[2], out config.Seed)) return 2;
                if (args.Length >= 4 && !int.TryParse(args[3],out config.Size)) return 2;
                try
                {
                    if (System.IO.Directory.Exists(args[1])) return 3;
                    var m = Engine.Generate(config);
                    System.IO.Directory.CreateDirectory(args[1]);
                    AtlasWriter.Save(m, System.IO.Path.Combine(args[1],"layer.json"));
                    using (var app = new Window())
                    {
                        app.ClientSize = new Size(1500,912);
                        app.LoadInitial(m);
                        using (var view = app.CaptureFrame())
                            view.Save(System.IO.Path.Combine(args[1],"window.png"), System.Drawing.Imaging.ImageFormat.Png);
                    }
                    return 0;
                }
                catch (Exception) { return 1; }
            }
            if (args.Length > 0) int.TryParse(args[0], out config.Seed);
            using (var app = new Window())
            {
                app.Shown += delegate { app.Build(config); };
                Application.Run(app);
            }
            return 0;
        }
    }
}
