param([string]$id,[string]$version)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
Add-Type -Path "$PSScriptRoot/M2Plate.cs" -ReferencedAssemblies 'System.Drawing.Common','System.Drawing.Primitives','System.Private.Windows.Core','System.Windows.Extensions','System.Collections','System.Private.Windows.GdiPlus','System.Console','System.Runtime.InteropServices'
[Sheet]::Render((Split-Path -Parent $PSScriptRoot))
