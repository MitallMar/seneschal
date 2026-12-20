# Локальная установка и проверка

Рабочий профиль Windows от 20.12.2026. Команды для воспроизведения выполняются в PowerShell 7 из корня проекта на машине с Comfy Desktop 0.49.1 и уже установленным [Pixal3D](../pixal_orc/README.md). На настроенном ПК достаточно [инструкции запуска](README.md). Для повторной установки выделить пустой профиль. Скрипты установки не должны заменять авторские графы.

## Разделение окружений

Узел SeneschalMV запускает дочерний Python на каждый поворот и завершает его перед сборкой листа. К нему подключены библиотеки базовой установки в конце пути поиска, включая PyTorch 2.12.1+cu130 и torchvision 0.27.1+cu130. Локальные версии diffusers и transformers имеют приоритет в дочернем окружении. Для камеры используется только модуль ортографической проекции из исходников MV-Adapter. Модули обучения и текстурирования, включая nvdiffrast, не требуются. Код принимает только локальные веса safetensors.

~~~powershell
$root="$env:LOCALAPPDATA/Seneschal/Views"
$comfy="$env:LOCALAPPDATA/Comfy-Desktop/ComfyUI-Installs/ComfyUI/ComfyUI"
$shared="$env:LOCALAPPDATA/Comfy-Desktop/ComfyUI-Shared"
$src="$PWD/polyana/comfy/klein_mv"
$graphs="$PWD/outputs/klein-mv-01/workflows"
$cp="$comfy/.venv/Scripts/python.exe"
$vp="$root/venv/Scripts/python.exe"
$tpl="$comfy/.venv/Lib/site-packages/comfyui_workflow_templates_json/templates/3d_pixal3d_multi_views.json"
New-Item -ItemType Directory -Force "$root/server/custom_nodes/SeneschalMV","$root/server/user" | Out-Null
git clone https://github.com/huanngzh/MV-Adapter.git "$root/MV-Adapter"
git -C "$root/MV-Adapter" checkout --detach 4277e0018232bac82bb2c103caf0893cedb711be
uv venv --python $cp "$root/venv"
uv pip install --python $vp --no-deps diffusers==0.31.0 transformers==4.46.3 tokenizers==0.20.3 peft==0.13.2 huggingface_hub==0.36.0 accelerate==1.1.1 trimesh==4.6.13 numpy==2.2.6
Set-Content "$root/venv/Lib/site-packages/comfy-base.pth" "$comfy/.venv/Lib/site-packages" -Encoding utf8
& $vp -I -B -X utf8 "$src/mv_worker.py" --check
~~~

## Файлы моделей

~~~powershell
hf download black-forest-labs/FLUX.2-klein-4b-fp8 flux-2-klein-4b-fp8.safetensors --local-dir "$shared/models/diffusion_models"
hf download huanngzh/mv-adapter mvadapter_i2mv_sdxl.safetensors --revision 6de4033df6b53366f3c009d22f5ec434bb55e59f --local-dir "$root/adapter"
hf download madebyollin/sdxl-vae-fp16-fix config.json diffusion_pytorch_model.safetensors --revision 207b116dae70ace3637169f1ddd2434b91b3a8cd --local-dir "$root/vae"
hf download stabilityai/stable-diffusion-xl-base-1.0 model_index.json scheduler/scheduler_config.json tokenizer/merges.txt tokenizer/special_tokens_map.json tokenizer/tokenizer_config.json tokenizer/vocab.json tokenizer_2/merges.txt tokenizer_2/special_tokens_map.json tokenizer_2/tokenizer_config.json tokenizer_2/vocab.json text_encoder/config.json text_encoder/model.fp16.safetensors text_encoder_2/config.json text_encoder_2/model.fp16.safetensors unet/config.json unet/diffusion_pytorch_model.fp16.safetensors --revision 462165984030d82259a11f4367a4eed129e94a7b --local-dir "$root/sdxl"
~~~

В общих весах нужны также `qwen_3_4b.safetensors`, `flux2-vae.safetensors`, `birefnet.safetensors` и комплект Pixal3D. Условия и ссылки на модели в [обзоре](../REFERENCE_TO_VIEWS.md).

## Krita и профиль ComfyUI

Для графов в Comfy Desktop установка Krita необязательна. Для режима рисования распакованы [Krita 6.0.5](https://download.kde.org/stable/krita/6.0.5/) в `$root/Krita/krita-x64-6.0.5` и [AI Diffusion 2.0.1](https://github.com/Acly/krita-ai-diffusion/releases/tag/v2.0.1) в `%APPDATA%/krita/pykrita`. Включить AI Image Diffusion в диспетчере плагинов Python. Параметры плагина — `server_mode=external`, `server_url=127.0.0.1:8193`, `civitai_collection=false`. Последний параметр задать до первого запуска, чтобы отключить запросы к Civitai по хешам LoRA.

В `$root/server/custom_nodes` для Krita установлены четыре пакета по списку required_custom_nodes из `ai_diffusion/backend/resources.py` версии 2.0.1. Для автономной установки использовать соответствующие ревизии.

| Репозиторий GitHub | Ревизия |
|---|---|
| Fannovel16/comfyui_controlnet_aux | e8b689a513c3e6b63edc44066560ca5919c0576e |
| cubiq/ComfyUI_IPAdapter_plus | b188a6cb39b512a9c6da7235b880af42c78ccd0d |
| Acly/comfyui-tooling-nodes | 4d5ee9add6f7775085d868f079a9cdfdcf1382c2 |
| Acly/comfyui-inpaint-nodes | 5b7681746fe19e563113d27366ba85236bc1ba5b |

Три общих файла для Krita в `$root/server/models` взяты из `ai_diffusion/presets/models.json` по идентификаторам upscaler-fast_2x-all, upscaler-fast_4x-all, inpaint-default-all. Использовать поля path, url и sha256. Расширение холста через отдельную LoRA и дополнительные препроцессоры поз в проверку не входят.

~~~powershell
$cfg=Get-ChildItem "$env:APPDATA/Comfy Desktop/instance-model-paths" -Filter '*.yaml' | Where-Object {(Get-Content $_ -Raw).Contains("ComfyUI-Shared")} | Select-Object -First 1
Copy-Item $cfg.FullName "$root/server/shared.yaml"
Copy-Item "$src/__init__.py","$src/mv_worker.py" "$root/server/custom_nodes/SeneschalMV"
& "$src/launch.ps1" Server
& $cp -I -B -X utf8 "$src/build.py" $tpl $graphs --reference Seneschal/MV/atlas_shim/turn.png --sheet Seneschal/MV/atlas_shim/mesh.png --example "$src/example"
& $cp -I -B -X utf8 "$src/check.py" $graphs
& "$src/publish_local.ps1" -Graphs $graphs
~~~

Для воспроизведения через API добавить к check.py параметр `--run` с именем графа без расширения. Сначала выполнить 01_Klein_Text или 01_Ustye_Style, сохранить результат как `Seneschal/MV/atlas_shim/turn.png` внутри общего input на новой установке. Затем выполнить 02_MV_Adapter, проверить профили и сохранить лист как `Seneschal/MV/atlas_shim/mesh.png` до запуска 03_MV_Pixal3D. Не заменять существующие материалы опыта. В редакторе выбрать другой файл в узле загрузки. Граф 03 принимает только целый лист 2048 × 2048, без масштабирования, рамок и подписей.
