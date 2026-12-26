param([string]$src,[string]$out)
Add-Type -AssemblyName System.Drawing
Add-Type -Path $src -ReferencedAssemblies 'System.Drawing.Common','System.Drawing.Primitives','System.Private.Windows.Core','System.Windows.Extensions','System.Collections','System.Private.Windows.GdiPlus'
$null=New-Item -ItemType Directory -Path $out -Force
[Layout]::Render($out)
