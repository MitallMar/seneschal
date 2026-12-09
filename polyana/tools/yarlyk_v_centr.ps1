# Создаёт ярлык "ЖМИ СЮДА" с красной кнопкой и ставит его в центр основного экрана.
$ErrorActionPreference = 'Stop'
$desk   = [Environment]::GetFolderPath('Desktop')
$tools  = 'C:\Polyana\Tools'
$bat    = Join-Path $tools 'Zapusk_Unreal_Blender_Claude.bat'
$ico    = Join-Path $tools 'knopka.ico'
$name   = 'ЖМИ СЮДА'
$lnk    = Join-Path $desk ($name + '.lnk')

# старый батник с рабочего стола (теперь он лежит в C:\Polyana\Tools)
$old = Join-Path $desk 'Запуск Unreal Blender Claude.bat'
if (Test-Path $old) { Remove-Item $old; "removed old bat" }

$sh = New-Object -ComObject WScript.Shell
$s = $sh.CreateShortcut($lnk)
$s.TargetPath = $bat
$s.WorkingDirectory = $tools
$s.IconLocation = "$ico,0"
$s.Description = 'Запустить Unreal, Blender и Claude по очереди'
$s.Save()
"shortcut: $lnk"

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class DeskPos {
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X; public int Y; }

  [ComImport, Guid("85CB6900-4D95-11CF-960C-0080C7F4EE85"), InterfaceType(ComInterfaceType.InterfaceIsDual)]
  interface IShellWindows {
    int Count { get; }
    [return: MarshalAs(UnmanagedType.IDispatch)] object Item(object index);
    [return: MarshalAs(UnmanagedType.IUnknown)] object _NewEnum();
    int Register([MarshalAs(UnmanagedType.IDispatch)] object pid, int hwnd, int swClass);
    int RegisterPending(int tid, ref object loc, ref object root, int swClass);
    void Revoke(int cookie);
    void OnNavigate(int cookie, ref object loc);
    void OnActivated(int cookie, [MarshalAs(UnmanagedType.VariantBool)] bool active);
    [return: MarshalAs(UnmanagedType.IDispatch)] object FindWindowSW(ref object loc, ref object root, int swClass, out int hwnd, int options);
    void OnCreated(int cookie, [MarshalAs(UnmanagedType.IUnknown)] object punk);
    void ProcessAttachDetach([MarshalAs(UnmanagedType.VariantBool)] bool attach);
  }
  [ComImport, Guid("6D5140C1-7436-11CE-8034-00AA006009FA"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IServiceProvider { void QueryService(ref Guid sid, ref Guid iid, [MarshalAs(UnmanagedType.IUnknown)] out object o); }
  [ComImport, Guid("000214E2-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IShellBrowser {
    void GetWindow(out IntPtr h); void ContextSensitiveHelp(int f);
    void InsertMenusSB(IntPtr a, IntPtr b); void SetMenuSB(IntPtr a, IntPtr b, IntPtr c); void RemoveMenusSB(IntPtr a);
    void SetStatusTextSB(IntPtr a); void EnableModelessSB(int f); void TranslateAcceleratorSB(IntPtr a, ushort w);
    void BrowseObject(IntPtr pidl, uint f); void GetViewStateStream(uint m, out IntPtr s); void GetControlWindow(uint id, out IntPtr h);
    void SendControlMsg(uint id, uint msg, IntPtr w, IntPtr l, out IntPtr r);
    void QueryActiveShellView([MarshalAs(UnmanagedType.IUnknown)] out object sv);
  }
  [ComImport, Guid("cde725b0-ccc9-4519-917e-325d72fab4ce"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  interface IFolderView {
    [PreserveSig] int GetCurrentViewMode(out uint m);
    [PreserveSig] int SetCurrentViewMode(uint m);
    [PreserveSig] int GetFolder(ref Guid riid, out IntPtr ppv);
    [PreserveSig] int Item(int i, out IntPtr pidl);
    [PreserveSig] int ItemCount(uint flags, out int c);
    [PreserveSig] int Items(uint flags, ref Guid riid, out IntPtr ppv);
    [PreserveSig] int GetSelectionMarkedItem(out int i);
    [PreserveSig] int GetFocusedItem(out int i);
    [PreserveSig] int GetItemPosition(IntPtr pidl, out POINT pt);
    [PreserveSig] int GetSpacing(ref POINT pt);
    [PreserveSig] int GetDefaultSpacing(out POINT pt);
    [PreserveSig] int GetAutoArrange();
    [PreserveSig] int SelectItem(int i, uint flags);
    [PreserveSig] int SelectAndPositionItems(uint cidl, [MarshalAs(UnmanagedType.LPArray)] IntPtr[] apidl, [MarshalAs(UnmanagedType.LPArray)] POINT[] apt, uint flags);
  }
  [DllImport("shell32.dll", CharSet = CharSet.Unicode)]
  static extern int SHGetNameFromIDList(IntPtr pidl, uint sigdn, out IntPtr name);
  [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] static extern int GetSystemMetrics(int i);

  static IFolderView GetDesktopView() {
    Type t = Type.GetTypeFromCLSID(new Guid("9BA05972-F6A8-11CF-A442-00A0C90A8F39"));
    IShellWindows sw = (IShellWindows)Activator.CreateInstance(t);
    object loc = 0; object root = null; int hwnd;
    object disp = sw.FindWindowSW(ref loc, ref root, 8 /*SWC_DESKTOP*/, out hwnd, 1 /*SWFO_NEEDDISPATCH*/);
    Guid sid = new Guid("4C96BE40-915C-11CF-99D3-00AA004AE837");
    Guid iid = typeof(IShellBrowser).GUID;
    object o; ((IServiceProvider)disp).QueryService(ref sid, ref iid, out o);
    object sv; ((IShellBrowser)o).QueryActiveShellView(out sv);
    return (IFolderView)sv;
  }

  public static string Run(string prefix, bool move) {
    SetProcessDPIAware();
    IFolderView fv = GetDesktopView();
    string res = "autoArrange=" + (fv.GetAutoArrange() == 0 ? "ON" : "off");
    POINT sp = new POINT(); fv.GetSpacing(ref sp);
    res += " spacing=" + sp.X + "x" + sp.Y;
    int n; fv.ItemCount(2 /*SVGIO_ALLVIEW*/, out n);
    IntPtr found = IntPtr.Zero;
    for (int i = 0; i < n; i++) {
      IntPtr p; if (fv.Item(i, out p) != 0) continue;
      IntPtr nm; string s = "";
      if (SHGetNameFromIDList(p, 0, out nm) == 0) { s = Marshal.PtrToStringUni(nm); Marshal.FreeCoTaskMem(nm); }
      if (found == IntPtr.Zero && s.StartsWith(prefix, StringComparison.OrdinalIgnoreCase)) { found = p; }
      else Marshal.FreeCoTaskMem(p);
    }
    if (found == IntPtr.Zero) return res + " | item not found";
    POINT cur; fv.GetItemPosition(found, out cur);
    res += " | was at " + cur.X + "," + cur.Y;
    int vx = GetSystemMetrics(76), vy = GetSystemMetrics(77);
    int w = GetSystemMetrics(0), h = GetSystemMetrics(1);
    POINT pt = new POINT(); pt.X = w / 2 - vx - sp.X / 2; pt.Y = h / 2 - vy - sp.Y / 2;
    res += " | screen " + w + "x" + h + " virt " + vx + "," + vy;
    if (move) {
      int hr = fv.SelectAndPositionItems(1, new IntPtr[] { found }, new POINT[] { pt }, 0x80 /*SVSI_POSITIONITEM*/);
      POINT now; fv.GetItemPosition(found, out now);
      res += " | move hr=" + hr + " now at " + now.X + "," + now.Y;
    }
    Marshal.FreeCoTaskMem(found);
    return res;
  }
}
'@

$move = $args -contains 'move'
for ($k = 0; $k -lt 10; $k++) {
  $r = [DeskPos]::Run($name, $move)
  if ($r -notmatch 'not found') { break }
  Start-Sleep -Milliseconds 700
}
$r
