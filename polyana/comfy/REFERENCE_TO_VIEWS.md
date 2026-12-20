# От референса художника до четырёх видов для Pixal3D

После исследования связка установлена и испытана. [Запуск](klein_mv/README.md) · [Что получилось на орке и крышке ложечницы](klein_mv/TRIAL.md). Оценки ниже относятся к состоянию до установки.

Исследование от 20 декабря 2026 года. Для пробной серии предлагается **FLUX.2 [klein] 4B → отбор художником → MV-Adapter I2MV SDXL → проверка четырёх PNG → Pixal3D**. Если рисунок уже утверждён, сразу проверить MV-Adapter. Для персонажа сравнить с Qwen-Image-Edit-2511. Успехом считать пригодную для правки сетку с узнаваемым силуэтом и деталями на своих местах.

## Как попробовать без установки

Использовать только рисунок, который разрешено загружать во внешний сервис. Демо ниже при проверке показывали Running on Zero. [Hugging Face](https://huggingface.co/docs/hub/spaces-zerogpu) даёт на сутки 5 минут GPU на бесплатном аккаунте, 2 минуты без входа. У демо общая квота, возможны очереди. Исполнение запросов не проверено.

1. В [FLUX.2 klein 4B](https://huggingface.co/spaces/black-forest-labs/FLUX.2-klein-4B) подать эскиз и указать, какие формы сохранить, что поменять, где будут асимметричные детали. Выбрать один рисунок. Дорисовать важные элементы спины хотя бы отдельным эскизом, если они задуманы заранее. С одной картинки их расположение модель угадывает.
2. В [MV-Adapter I2MV SDXL](https://huggingface.co/spaces/VAST-AI/MV-Adapter-I2MV-SDXL) подать утверждённый рисунок на простом фоне. Из шести изображений сохранить **1, 3, 4, 5** по порядку генерации. Это 0°, 90°, 180°, 270° в [коде демо](https://huggingface.co/spaces/VAST-AI/MV-Adapter-I2MV-SDXL/blob/main/inference_i2mv_sdxl.py). Боковые виды разложить по фактическому направлению. Два косых вида полезны для проверки объёма.
3. Для гуманоида сравнить с [Character 12-View Sheet](https://huggingface.co/spaces/r3lax/Qwen-Image-Edit-2511-Lora-Sheet). Оставить Standing, выключить Sitting и Walking. В [коде](https://huggingface.co/spaces/r3lax/Qwen-Image-Edit-2511-Lora-Sheet/blob/main/app.py) сначала заново рисуется анфас в A-позе, остальные виды строятся по нему отдельно. Сверить лицо с оригиналом. Порядок в коде отличается от таблицы в README. Для отдельного ракурса есть [управление камерой Qwen](https://huggingface.co/spaces/multimodalart/qwen-image-multiple-angles-3d-camera).

Для серии эскизов через API у [Cloudflare Workers AI](https://developers.cloudflare.com/workers-ai/platform/pricing/) есть 10 000 Neurons в сутки на бесплатном тарифе. [FLUX.2 klein 4B](https://developers.cloudflare.com/changelog/post/2026-01-15-flux-2-klein-4b-workers-ai/) принимает до четырёх референсов, каждый меньше 512×512. Для одного входа 480×480 и выхода 1024×1024 расчёт даёт 5,37 + 4 × 26,05 = 109,57 Neurons, до 91 запроса в сутки при полностью свободной квоте. Это оценка числа отдельных картинок. Для 3D нужны отбор, повороты и правки. У [Gemini](https://support.google.com/gemini/answer/16275805?hl=en) бесплатные лимиты зависят от нагрузки запроса и могут меняться.

## Локальная работа

На рабочем ПК RTX 5070 Ti 16 ГБ, 32 ГБ ОЗУ, ComfyUI 0.49.1. Сверены JSON шаблонов, имена и размеры файлов в стандартных каталогах, версии библиотек и открытые метаданные весов. Размеры ниже даны в десятичных ГБ на диске. Генераторы видов здесь ещё не запускались. В [прошлой пробе Pixal3D](pixal_orc/README.md) с четырьмя готовыми рисунками свободная ОЗУ падала почти до нуля. Сохранять PNG и освобождать память между этапами.

### Рисунок с правками по тексту

В шаблоне `image_flux2_klein_image_edit_4b_distilled.json` уже есть подходящие `qwen_3_4b.safetensors` и `flux2-vae.safetensors`. Их SHA-256 совпали с метаданными LFS. Остался [один файл FP8](https://huggingface.co/black-forest-labs/FLUX.2-klein-4b-fp8/tree/main) на 4,07 ГБ в `models/diffusion_models`. [Версия 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) поддерживает несколько референсов и редактирование, Apache 2.0. Разработчик указывает около 13 ГБ VRAM для модели. Художник может [работать в Krita с AI Diffusion](https://github.com/Acly/krita-ai-diffusion/discussions/2279), передавая текущий рисунок и отдельные слои как референсы.

Пример задания для проверки сторон на собственном эскизе.

> Keep the silhouette, proportions and materials of the reference. Show the entire creature standing in a relaxed A-pose, facing straight forward, camera at chest height, minimal perspective. A single brass ring hangs from its anatomical left ear, on the viewer's right in this front view. Both hands are empty. Plain white background, soft diffuse light, no cast shadow, no labels.

В стандартных каталогах есть и три файла из `image_flux2_klein_image_edit_9b_base.json`. Для главного файла 9B совпал размер, эталонный хеш скрыт. [Условия 9B](https://huggingface.co/black-forest-labs/FLUX.2-klein-base-9b-fp8/blob/main/LICENSE.md) допускают коммерческое использование результатов с оговорками, но ограничивают применение самой модели. Для регулярного производства выбрана 4B.

### Одна картинка в несколько согласованных ракурсов

[MV-Adapter](https://github.com/huanngzh/MV-Adapter) совместно строит виды одного объекта. В [локальном скрипте I2MV SDXL](https://github.com/huanngzh/MV-Adapter/blob/main/scripts/inference_i2mv_sdxl.py) заданы ортографические камеры без наклона, 768×768 на вид. Сначала использовать штатные шесть, затем сравнить с `--azimuth_deg 0 90 180 270`. Камеры задают условие генерации. Геометрическую точность каждого рисунка всё равно проверять.

* [Веса I2MV](https://huggingface.co/huanngzh/mv-adapter/tree/main) занимают 3,60 ГБ сверх базы и VAE. Адаптер под Apache 2.0, у [SDXL Base 1.0](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/blob/main/LICENSE.md) действует OpenRAIL++ с ограничениями применения. Для пробы использовать штатную базу и свою маску.
* [Автор узлов ComfyUI](https://github.com/huanngzh/ComfyUI-MVAdapter) ориентирует на 13–14 ГБ видеопамяти с VAE slicing. Для этой карты запас небольшой. Выделить отдельное окружение с поддержкой RTX 50. В [зависимостях расширения](https://github.com/huanngzh/ComfyUI-MVAdapter/blob/main/requirements.txt) закреплены diffusers 0.31.0 и transformers 4.46.3, в рабочей установке стоят 0.40.0 и 5.14.1. Совместимость с ней не доказана. Оставить Pixal3D в текущей установке.

### Единая модель для эскиза и поворотов

[Qwen-Image-Edit-2511](https://huggingface.co/Qwen/Qwen-Image-Edit-2511) может сначала редактировать концепт, затем с [Multiple Angles LoRA](https://huggingface.co/fal/Qwen-Image-Edit-2511-Multiple-Angles-LoRA) строить по одному виду. У обеих Apache 2.0. В [штатном шаблоне ComfyUI](https://docs.comfy.org/tutorials/image/qwen/qwen-image-edit-2511) выбрать уровень глаз и одну дистанцию. Для утверждённого анфаса каждый следующий вид получать прямо из него. Поворот уже перерисованного профиля повышает риск накопления ошибок.

Локальный `template_qwen_multiangle.app.json` использует имеющийся VAE и четыре недостающих файла. INT8 модели занимает 20,50 ГБ, кодировщик 9,38 ГБ, адаптер ракурсов 0,30 ГБ, [Lightning](https://huggingface.co/lightx2v/Qwen-Image-Edit-2511-Lightning) 0,85 ГБ. Всего докачать 31,03 ГБ. На 16 ГБ VRAM потребуется выгрузка части весов. Время и запас ОЗУ неизвестны.

[Готовый граф PixelArtistry](https://github.com/pixelartistry/PixelArtistry-Pixal3D-Multiview) соединяет Qwen-Image 2.1, лист из четырёх видов 4096×1024 и Pixal3D. Полезен для изучения разрезки. [Qwen Research](https://huggingface.co/Qwen/Qwen-Image-2.1/blob/main/LICENSE) требует отдельной лицензии для коммерческого применения модели 2.1. Версии 2.1 и 2511 различаются по условиям.

## Приёмка на контрольном примере

Взять из разрешённой серии один анфас головы орка. Два профиля и затылок пока скрыть. Для каждого метода сравнить проверяемые признаки с отложенными рисунками и время ручной доводки. Отдельно проверить асимметрию на эскизе с одним кольцом. Для длинного предмета сохранить общий масштаб по самой широкой проекции.

* Проверить одинаковую высоту глаз, подбородка и линии опоры, размеры клыков, число ушей и сторону кольца. Спина должна соответствовать креплениям спереди. Не зеркалить асимметричный профиль.
* Привести к общему квадратному холсту без растягивания. Для [нашего графа](pixal_orc/workflow.py) порядок сверху вниз — анфас, нос влево, затылок, нос вправо. Для предмета отметить направление передней части. Вход 1024×1024, запас по краям около 5% с каждой стороны самого широкого вида. Увеличение холста не добавляет детализации.
* Прогнать [Pixal3D](IMAGE_TO_3D.md) с теми же настройками, что и у контрольной головы. Сравнить сверху и в три четверти с сеткой по исходным четырём рисункам. При дублировании глаз или ушей проверить соответствие профилей и перспективу до текстурирования. Ранее выбранные 3° относятся к этой голове.
