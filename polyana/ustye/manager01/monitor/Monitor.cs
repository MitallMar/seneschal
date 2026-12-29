using System;
using System.IO;
using System.Drawing;
using System.Collections.Generic;
using System.Diagnostics;
using System.Text;
using System.Windows.Forms;
using System.Web.Script.Serialization;
using System.Threading.Tasks;
using System.Runtime.InteropServices;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

internal sealed class ReviewWindow : Form {
    static readonly Color Canvas=Color.FromArgb(16,20,25);
    static readonly Color Surface=Color.FromArgb(25,31,38);
    sealed class TrayColors : ProfessionalColorTable {
        public override Color ToolStripDropDownBackground {get{return Surface;}}
        public override Color MenuBorder {get{return Color.FromArgb(65,79,93);}}
        public override Color MenuItemSelected {get{return Color.FromArgb(35,75,67);}}
        public override Color MenuItemBorder {get{return Color.FromArgb(55,102,92);}}
    }
    static readonly string home=AppDomain.CurrentDomain.BaseDirectory;
    static readonly string current=Path.Combine(home,"Сейчас");
    static readonly string page=new Uri(Path.Combine(home,"index.html")).AbsoluteUri;
    static readonly string bounds=Path.Combine(home,"window.txt");
    static readonly JavaScriptSerializer json=new JavaScriptSerializer {MaxJsonLength=4000000};
    const string title="Управляющий · Устье";
    const int Wake=0x8007;
    WebView2 web;
    DateTime hiddenSince=DateTime.MinValue;
    readonly NotifyIcon tray=new NotifyIcon();
    readonly Timer timer=new Timer { Interval=30000 };
    readonly string qa;
    readonly HashSet<string> ids=new HashSet<string>();
    bool quitting,ready,loading,restoring;
    DateTime lastAttempt=DateTime.MinValue;
    DateTime lastSuccessfulDay=DateTime.MinValue;
    bool haveSnapshot;

    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr hwnd,int command);
    [DllImport("user32.dll")] static extern uint GetDpiForSystem();
    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr hwnd,int attr,ref int value,int size);
    protected override void OnHandleCreated(EventArgs e){
        base.OnHandleCreated(e);
        if(SystemInformation.HighContrast)return;
        int dark=1;
        if(DwmSetWindowAttribute(Handle,20,ref dark,sizeof(int))!=0)
            DwmSetWindowAttribute(Handle,19,ref dark,sizeof(int));
    }
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern IntPtr FindWindow(string cls,string name);
    [DllImport("user32.dll")] static extern bool PostMessage(IntPtr handle,int msg,IntPtr wp,IntPtr lp);
    protected override void WndProc(ref Message m){
        if(m.Msg==Wake){RestoreOffice();return;}
        if(m.Msg==0x112 && (m.WParam.ToInt64()&0xfff0)==0xf020 && !quitting){
            ToTray();m.Result=IntPtr.Zero;return;
        }
        base.WndProc(ref m);
    }
    void ToTray(){
        if(!Visible || quitting)return;
        Save();
        Hide();
        hiddenSince=DateTime.UtcNow;
    }
    void ReleaseView(){
        // The data refresh is independent of the browser and the window.
        if(Visible || !ready || web==null || qa!=null)return;
        ready=false;
        haveSnapshot=false;
        Controls.Remove(web);
        web.Dispose();
        web=null;
        ids.Clear();
    }
    void RestoreOffice(){
        if(restoring || quitting)return;
        restoring=true;
        if(WindowState==FormWindowState.Minimized)WindowState=FormWindowState.Normal;
        Show();
        // A launcher can set SW_HIDE for the first native ShowWindow call.
        if(!IsWindowVisible(Handle))ShowWindow(Handle,1);
        Activate();
        restoring=false;
        if(web==null)Initialize(this,EventArgs.Empty);
        else if(ready && qa==null)RefreshFeed();
    }
    void Save(){
        if(qa!=null || !Visible)return;
        var r=WindowState==FormWindowState.Normal?Bounds:RestoreBounds;
        if(r.Width<100 || r.Height<100)return;
        try{File.WriteAllText(bounds,String.Join(",",r.X,r.Y,r.Width,r.Height));}
        catch(IOException){}catch(UnauthorizedAccessException){}
    }
    ReviewWindow(string verify){
        qa=verify;
        Text=qa==null?title:title+" · Проверка";
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        StartPosition=FormStartPosition.CenterScreen;
        AutoScaleMode=AutoScaleMode.None;
        var area=Screen.PrimaryScreen.WorkingArea;
        float factor=GetDpiForSystem()/96f;
        int w=Math.Min((int)(1290*factor),area.Width-32),h=Math.Min((int)(888*factor),area.Height-32);
        MinimumSize=new Size(Math.Min(720,w),Math.Min(555,h));Size=new Size(w,h);
        if(qa!=null){Opacity=0; ShowInTaskbar=false;}
        else if(File.Exists(bounds)){
            int a,b,c,d;
            var parts=File.ReadAllText(bounds).Split(',');
            if(parts.Length==4 && int.TryParse(parts[0],out a)&&int.TryParse(parts[1],out b)
               &&int.TryParse(parts[2],out c)&&int.TryParse(parts[3],out d)&&c>=720&&d>=555&&c<16000&&d<16000){
                foreach(var s in Screen.AllScreens) if(s.WorkingArea.Contains(new Point(a+70,b+15))){
                    StartPosition=FormStartPosition.Manual;
                    Bounds=new Rectangle(a,b,Math.Min(c,s.WorkingArea.Width),Math.Min(d,s.WorkingArea.Height));break;
                }
            }
        }
        BackColor=Canvas;
        tray.Icon=Icon;tray.Text=title;
        tray.ContextMenuStrip=new ContextMenuStrip();
        if(!SystemInformation.HighContrast){
            tray.ContextMenuStrip.ShowImageMargin=false;
            tray.ContextMenuStrip.BackColor=Surface;
            tray.ContextMenuStrip.ForeColor=Color.FromArgb(238,242,245);
            tray.ContextMenuStrip.Renderer=new ToolStripProfessionalRenderer(new TrayColors());
        }
        tray.ContextMenuStrip.Items.Add("Открыть монитор",null,(s,e)=>RestoreOffice());
        tray.ContextMenuStrip.Items.Add("Обновить",null,(s,e)=>RefreshFeed());
        tray.ContextMenuStrip.Items.Add("Папка данных",null,(s,e)=>OpenFolder());
        tray.ContextMenuStrip.Items.Add("Выход",null,(s,e)=>{quitting=true;Close();});
        tray.MouseClick+=(s,e)=>{if(e.Button==MouseButtons.Left)RestoreOffice();};
        tray.Visible=qa==null;
        FormClosing+=(s,e)=>{
            if(qa==null && !quitting && e.CloseReason==CloseReason.UserClosing){e.Cancel=true;ToTray();}
            else{quitting=true;Save();}
        };
        FormClosed+=(s,e)=>{timer.Dispose();tray.Dispose();};
        Resize+=(s,e)=>{
            if(!restoring&&WindowState==FormWindowState.Minimized&&IsHandleCreated)
                BeginInvoke((Action)(()=>{if(!IsDisposed&&WindowState==FormWindowState.Minimized)ToTray();}));
        };
        timer.Tick+=(s,e)=>{
            var now=DateTime.UtcNow;
            if(!Visible && (now-hiddenSince).TotalSeconds>=30)ReleaseView();
            bool nextDay=now.AddHours(3).Date!=lastSuccessfulDay;
            if((nextDay||Visible)&&(now-lastAttempt).TotalSeconds>=(nextDay?60:600))RefreshFeed();
        };
        Shown+=Initialize;
    }
    void StartInTray(){
        // A hidden top-level window receives the existing single-instance wake message.
        var handle=Handle;
        FormClosed+=(s,e)=>Application.ExitThread();
        timer.Start();
        RefreshFeed();
        Application.Run();
    }
    async void Initialize(object sender,EventArgs args){
        if(web!=null || quitting)return;
        try{
            web=new WebView2();
            web.DefaultBackgroundColor=BackColor;
            web.Dock=DockStyle.Fill;
            Controls.Add(web);
            var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(home,"WebView"));
            if(quitting)return;
            await web.EnsureCoreWebView2Async(env);
            var view=web.CoreWebView2;
            view.Settings.AreHostObjectsAllowed=false;
            view.Settings.AreDefaultContextMenusEnabled=false;
            view.Settings.IsStatusBarEnabled=false;
            view.Settings.AreDevToolsEnabled=false;
            view.Settings.AreBrowserAcceleratorKeysEnabled=false;
            view.NewWindowRequested+=(s,e)=>e.Handled=true;
            view.NavigationStarting+=(s,e)=>{if(e.Uri!=page)e.Cancel=true;};
            view.WebMessageReceived+=Message;
            view.NavigationCompleted+=(s,e)=>{if(!e.IsSuccess)Fail("Не удалось открыть интерфейс. "+e.WebErrorStatus);};
            web.Source=new Uri(page);
        }catch(Exception e){Fail(e.Message);}
    }
    void Send(object message){
        if(!quitting && !IsDisposed && ready)web.CoreWebView2.PostWebMessageAsJson(json.Serialize(message));
    }
    void OpenFolder(){
        if(qa!=null)return;
        try{if(Directory.Exists(current))Process.Start(new ProcessStartInfo(current){UseShellExecute=true});}
        catch(Exception){Send(new {type="notice",message="Не удалось открыть папку данных."});}
    }
    async void Message(object sender,CoreWebView2WebMessageReceivedEventArgs e){
        if(e.Source!=page || quitting)return;
        try{
            var msg=e.TryGetWebMessageAsString();
            if(msg=="ready"){
                ready=true;
                if(qa==null)timer.Start();
                RefreshFeed();return;
            }
            if(msg=="refresh"){RefreshFeed();return;}
            if(qa!=null)return;
            if(msg=="folder"){OpenFolder();return;}
            if(msg=="copy"){
                string value=json.Deserialize<string>(await web.CoreWebView2.ExecuteScriptAsync("document.getElementById('preview').textContent"));
                try{Clipboard.SetText(value);Send(new {type="copied",message="Скопировано"});}
                catch(Exception){Send(new {type="copied",message="Выделите текст и нажмите Ctrl+C"});}
                return;
            }
            if(msg.StartsWith("open:",StringComparison.Ordinal) && ids.Contains(msg.Substring(5))){
                Guid id;
                if(Guid.TryParseExact(msg.Substring(5),"D",out id))
                    Process.Start(new ProcessStartInfo("codex://threads/"+id.ToString("D")){UseShellExecute=true});
            }
        }catch(Exception){Send(new {type="notice",message="Действие не выполнено. Проверьте доступность приложения Codex."});}
    }
    static void Collect(){
        var cfg=new JavaScriptSerializer().Deserialize<Dictionary<string,string>>(File.ReadAllText(Path.Combine(home,"install.json")));
        string python=cfg["python"];
        if(!Path.IsPathRooted(python)||!File.Exists(python))throw new FileNotFoundException();
        var info=new ProcessStartInfo(python,"-I -B -X utf8 monitor.py"){
            WorkingDirectory=home,UseShellExecute=false,CreateNoWindow=true};
        using(var proc=Process.Start(info)){
            if(!proc.WaitForExit(35000)){proc.Kill();throw new TimeoutException();}
            if(proc.ExitCode!=0)throw new IOException();
        }
    }
    void Publish(string warning){
        string path=Path.Combine(current,"Обзор.json");
        if(new FileInfo(path).Length>3000000)throw new InvalidDataException();
        var raw=File.ReadAllText(path,Encoding.UTF8);
        var data=json.DeserializeObject(raw) as Dictionary<string,object>;
        if(data==null||Convert.ToInt32(data["schema"])!=1 || !(data["cards"] is object[])
             || !(data["brief"] is string))throw new InvalidDataException();
        var keys=new HashSet<string>();
        foreach(Dictionary<string,object> card in (object[])data["cards"]){
            string id=(string)card["id"];Guid parsed;
            if(!Guid.TryParseExact(id,"D",out parsed)||!keys.Add(id))throw new InvalidDataException();
        }
        ids.Clear();ids.UnionWith(keys);
        haveSnapshot=true;
        Send(new {type="snapshot",data=data,message=warning});
    }
    async void RefreshFeed(){
        if(loading||quitting)return;
        loading=true;lastAttempt=DateTime.UtcNow;
        Send(new {type="busy"});
        try{
            await Task.Run((Action)Collect);
            if(quitting)return;
            lastSuccessfulDay=lastAttempt.AddHours(3).Date;
            if(!ready)return;
            Publish("");
            if(qa!=null)await Verify();
        }catch(Exception e){
            if(quitting || !ready)return;
            if(qa!=null){Fail(e.ToString());return;}
            try{
                if(!haveSnapshot)Publish("Нет связи с источниками. Показан предыдущий снимок.");
                else Send(new {type="failure",message="Обновление не удалось. На экране остались последние доступные данные."});
            }catch(Exception){Send(new {type="failure",message="Данные недоступны. Проверьте подключение к Codex и локальной памяти."});}
        }finally{loading=false;}
    }
    async Task Shot(string name){
        await Task.Delay(350);
        using(var f=new FileStream(Path.Combine(qa,name+".png"),FileMode.CreateNew,FileAccess.Write))
            await web.CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,f);
    }
    async Task AssertPage(string script){
        if((await web.CoreWebView2.ExecuteScriptAsync(script))!="true")throw new InvalidDataException(script);
    }
    async Task Verify(){
        var v=web.CoreWebView2;
        await Task.Delay(380);
        await AssertPage("!!snapshot && snapshot.cards.length>0 && document.querySelectorAll('.row').length===Math.min(snapshot.cards.length,7)");
        await AssertPage("getComputedStyle(document.documentElement).colorScheme==='dark' && ['header','#metrics','#detail','#dialog','#sources','#search','#compactFilter'].every(s=>getComputedStyle($(s)).backgroundColor==='rgb(25, 31, 38)')");
        await AssertPage("document.documentElement.scrollWidth<=innerWidth && !$('#metrics').hidden && $('#disk').textContent && !!$('#marked').textContent");
        await Shot("desktop");
        await AssertPage("(()=>{$('#fees').click();return $('#sources').open && $('#evidence').textContent.length>20})()");
        await Shot("fees");
        await v.ExecuteScriptAsync("$('#sources').close()");
        await AssertPage("(()=>{const a=$('#list').lastElementChild;a.click();return selected===a.dataset.id && $('#detail h2').textContent===snapshot.cards.find(x=>x.id===selected).title})()");
        await AssertPage("(()=>{const f=$('#filters').children[1];f.click();return [...$('#list').children].every(e=>snapshot.cards.find(x=>x.id===e.dataset.id).state===filter)})()");
        await AssertPage("(()=>{$('#search').value='___IMPOSSIBLE__';$('#search').oninput();const ok=!$('#list .row');$('#search').value='';$('#search').oninput();$('#filters').firstChild.click();return ok})()");
        await AssertPage("(()=>{$('#brief').click();return $('#dialog').open && $('#preview').textContent===snapshot.brief})()");
        await Shot("brief");
        await v.ExecuteScriptAsync("$('#dialog').close()");
        await Task.Delay(100);
        await AssertPage("(()=>{const first=$('#list').firstChild;first.click(); apply(snapshot); return selected===first.dataset.id && $('#detail .primary')!==null})()");
        if((await v.ExecuteScriptAsync("!!$('#detail .secondary')"))=="true"){
            await AssertPage("(()=>{$('#detail .secondary').click();return $('#sources').open && $('#evidence').textContent.length>30})()");
            await v.ExecuteScriptAsync("$('#sources').close()");
        }
        await AssertPage("(()=>{const initial=snapshot;apply({...initial,cards:[]});const ok=!$('#list .row')&&!$('#detail .primary');apply(initial);return ok})()");
        ClientSize=new Size(930,660);
        await Shot("compact");
        await AssertPage("document.documentElement.scrollWidth<=innerWidth && (getComputedStyle($('#compactFilter')).display==='none'||$('#compactFilter').options.length>1)");
        ToTray();if(Visible)throw new Exception("hide");
        RestoreOffice();if(!Visible)throw new Exception("restore");
        await AssertPage("(()=>{receive({data:{type:'failure',message:'test'}});return !$('#warning').hidden && !!$('#list .row')})()");
        File.WriteAllText(Path.Combine(qa,"result.txt"),"OK: live, selection, filter, search, summary, resources, fees, update, empty, resize, hide, restore, stale");
        quitting=true;Close();
    }
    void Fail(string message){
        if(qa!=null)File.WriteAllText(Path.Combine(qa,"result.txt"),"FAIL "+message);
        else MessageBox.Show(message,title,MessageBoxButtons.OK,MessageBoxIcon.Error);
        Environment.ExitCode=1;quitting=true;Close();
    }
    [STAThread] static void Main(string[] args){
        Directory.SetCurrentDirectory(home);
        SetProcessDPIAware();
        Application.EnableVisualStyles();
        string qa=null;
        if(args.Length==2&&args[0]=="--verify"){
            qa=Path.GetFullPath(args[1]);
            if(Directory.Exists(qa)){Environment.ExitCode=2;return;}
            Directory.CreateDirectory(qa);
        }
        bool trayStart=args.Length==1 && args[0]=="--tray";
        bool first;
        using(var mutex=new System.Threading.Mutex(true,"Local\\UstyeReview05",out first)){
            if(!first){
                if(qa!=null)Environment.ExitCode=3;
                else if(!trayStart)PostMessage(FindWindow(null,title),Wake,IntPtr.Zero,IntPtr.Zero);
                return;
            }
            using(var form=new ReviewWindow(qa)){
                if(trayStart)form.StartInTray();
                else Application.Run(form);
            }
        }
    }
}
