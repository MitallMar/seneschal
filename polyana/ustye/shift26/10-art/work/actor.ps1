param([string]$id,[string]$version)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
Add-Type -Path "$PSScriptRoot/actor.cs" -ReferencedAssemblies 'System.Drawing.Common','System.Drawing.Primitives','System.Private.Windows.Core','System.Windows.Extensions','System.Collections','System.Private.Windows.GdiPlus','System.Console','System.Runtime.InteropServices'
$dir="$PSScriptRoot/$id"
$views=Get-Content "$dir/$version.txt"
[Actor]::Render($dir,"$dir/$version",$views)
