param([string]$Project="Lab",[string]$Label='profile',[int]$Steps=360,[int]$Warm=120)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$idx=0
foreach($span in 16,32){
    foreach($flags in 's','r'){
        $idx++
        $plan=@("$Steps","$Warm","3","0-M2-$span-$flags")
        $groups=@('H4','M2','M1','L1')
        if($idx%2 -eq 0){[array]::Reverse($groups)}
        foreach($g in $groups){
            $counts=@(1,6,12,24)
            if($idx%2 -eq 0){[array]::Reverse($counts)}
            foreach($n in $counts){$plan+="$n-$g-$span-$flags"}
        }
        if($flags -eq 's'){
            # Vary resolution, geometry, global key shadows, animation and tint independently.
            foreach($k in 'H2','L2','M4'){$plan+="24-$k-$span-s"}
            foreach($k in 'sn','sf','sb','sc','sm'){$plan+="24-M2-$span-$k"}
            $plan+="6-M2-$span-sm"
        }
        $plan+="0-M2-$span-$flags"
        & "$root/run.ps1" -Mode bench -Project $Project -Label "$Label$span$flags" -Test bench -Seconds 900 -Orders $plan
    }
}
