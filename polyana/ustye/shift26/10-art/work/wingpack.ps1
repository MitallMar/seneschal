param([string]$id,[string]$version)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
Add-Type -Path "$PSScriptRoot/wingpack.cs" -ReferencedAssemblies 'System.Drawing.Common','System.Drawing.Primitives','System.Private.Windows.Core','System.Windows.Extensions','System.Collections','System.Private.Windows.GdiPlus','System.Console','System.Runtime.InteropServices'
$c=Get-Content "$PSScriptRoot/$id/$version.json" -Raw | ConvertFrom-Json
[Pack]::Render("$PSScriptRoot/$id","$PSScriptRoot/$id/$version",$c.reg,$c.ortho,$c.mid)
