# Run in the project root. Compare the installed single-image template and verify public LFS fingerprints.
$ErrorActionPreference='Stop'
$base="$env:LOCALAPPDATA/Comfy-Desktop"
$file='3d_pixal3d_trellis2_image_to_model.json'
$installed="$base/ComfyUI-Installs/ComfyUI/ComfyUI/.venv/Lib/site-packages/comfyui_workflow_templates_json/templates/$file"
$lab='outputs/gear07pixal'
if(!(Test-Path "$lab/upstream.json")){Invoke-WebRequest "https://raw.githubusercontent.com/Comfy-Org/workflow_templates/main/templates/$file" -OutFile "$lab/upstream.json"}
if((Get-FileHash $installed).Hash -ne (Get-FileHash "$lab/upstream.json").Hash){throw 'Template mismatch'}
$manifest=@{}
$deps=(Get-Content $installed -Raw|ConvertFrom-Json -AsHashtable).nodes.properties.models
foreach($dep in $deps){
    if(!$dep.url -or $dep.name -like 'trellis_2_int8*'){continue}
    if($dep.url -notmatch '^https://huggingface.co/Comfy-Org/(Pixal3D|MoGe|BiRefNet)/resolve/main/([\w./-]+)$'){throw 'Unknown source'}
    $repo=$Matches[1];$rel=$Matches[2]
    $hub=Invoke-RestMethod "https://huggingface.co/api/models/Comfy-Org/$($repo)?blobs=true"
    $record=$hub.siblings|Where-Object rfilename -eq $rel
    if($record.lfs.sha256 -notmatch '^[a-f0-9]{64}$'){throw 'Missing SHA'}
    $shared="$base/ComfyUI-Shared/models/$rel"
    $path=if($rel -match '^(geometry_estimation|diffusion_models)/'){"$env:LOCALAPPDATA/Seneschal/Views/server/models/$rel"}else{$shared}
    if(!(Test-Path $path)){
        if($path -eq $shared){throw "Missing shared $rel"}
        New-Item -ItemType Directory -Force (Split-Path $path)|Out-Null
        & curl.exe -fsSL --retry 3 -C - "https://huggingface.co/Comfy-Org/$repo/resolve/$($hub.sha)/$rel" -o "$path.part"
        if($LASTEXITCODE -or (Get-FileHash "$path.part").Hash -ne $record.lfs.sha256){throw 'Download failed'}
        Move-Item -LiteralPath "$path.part" -Destination $path
    }
    if((Get-FileHash $path).Hash -ne $record.lfs.sha256){throw "Wrong SHA for $rel"}
    $manifest[$rel]=@{sha256=$record.lfs.sha256;bytes=$record.size;repo=$repo;revision=$hub.sha}
    "OK $rel"
}
if($manifest.Count -ne 6){throw 'Expected six weights'}
$manifest|ConvertTo-Json|Set-Content "$lab/weights.json"
