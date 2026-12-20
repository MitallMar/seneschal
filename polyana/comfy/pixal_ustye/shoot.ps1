param(
    [Parameter(Mandatory)][string]$Godot,
    [Parameter(Mandatory)][string]$Run,
    [Parameter(Mandatory)][string]$Art,
    [string[]]$Keys=@('human_m','coat','orc_m','jacket','pack'),
    [string[]]$Providers=@('pixal','tripo')
)
$ErrorActionPreference='Stop'
$stage=Join-Path $Run 'stage'
$shots=Join-Path $Run 'shots'
New-Item -ItemType Directory -Force $stage,$shots | Out-Null
Copy-Item "$PSScriptRoot/stage/*" -Destination $stage
foreach($key in $Keys){
    foreach($provider in $Providers){
        if($provider -eq 'pixal'){
            $job="$Run/graphs/$key/result.json"
            if(!(Test-Path -LiteralPath $job)){ Write-Output "Pending $key"; continue }
            $file="$Run/result/Ustye01/$key/$((Get-Content $job -Raw | ConvertFrom-Json).'372')"
            $yaw=0
        }else{
            $file=switch ($key) {
                'human_m' {"$Art/Tripo03/GLB/human_m_p2.glb"}
                'orc_m' {"$Art/Tripo03/GLB/orc_m_p2.glb"}
                'coat' {"$Art/Tripo02/Godot/coat_hd_tex.glb"}
                'jacket' {"$Art/Tripo02/Godot/jacket_hd_tex.glb"}
                'pack' {"$Art/Tripo02/Godot/pack_hd.glb"}
            }
            $yaw=-90
        }
        $prefix="$shots/${key}_$provider"
        & $Godot --audio-driver Dummy --path $stage --position 4200,2200 --script res://look.gd -- $file $prefix $key $yaw *> "$prefix.log"
        $log=Get-Content "$prefix.log" -Raw
        if($LASTEXITCODE -ne 0 -or $log -notmatch "DONE $key" -or $log -match 'ERROR:|SCRIPT ERROR'){
            throw "$key $provider $log"
        }
        Write-Output "$key $provider OK"
    }
}
