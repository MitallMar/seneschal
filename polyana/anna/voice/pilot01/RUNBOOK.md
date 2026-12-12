# Пилот 01 · локальное хранение

В корне `C:/Polyana/00/03_Codex` находятся две независимые среды, `Anna_Voice` (V) и `Anna_Applio` (A). R обозначает `V/experiments/Pilot01`. Все записи, исходные задания с текстом, оригинальные отчёты, каталоги и плееры остаются там. Для работы на другой машине потребуются локальные данные. В Git лежит снимок наших сценариев, без сторонних пакетов и весов.

## Проверка без обучения

Из каталога этой инструкции выполнить в PowerShell

```powershell
$root = 'C:/Polyana/00/03_Codex'
& "$root/Anna_Voice/env/Scripts/python.exe" check_local.py $root
```

Нужны Node.js и существующая лаборатория. Проверяются SHA-256 исходных M4A, журналов и рабочих копий, пяти зависимостей Applio, компактных весов, индекса, обучающих отрезков и выбранных версий. Проверка охватывает 1449 WAV, локальные ссылки и JavaScript плееров, раздельность контроля и обучения, стереопары. Визуальный тест интерфейсов отдельно не выполнялся. Страница `R/Listen.html` и шесть `A/Anna01/<серия>/Listen.html` открываются с диска. Обучение и синтез для этого запускать не надо.

## Размещение и воспроизведение

Только на независимой копии с прежней структурой. Сценарии используют относительные пути, часть перезаписывает результат, а часть повторно использует существующие файлы. Не направлять их на оригиналы. Новую серию отделять вместе с её кэшем, журналами, моделью и индексом. Полный цикл с нуля на другой машине не проверялся.

1. Восстановить [голосовую лабораторию](../README.md). Папка `stream` соответствует R. Входы и журналы в `V/Pilot01_inputs/Twitch_00N`, опись `V/Pilot01_source.json`. В локальных M4A время отсчитывается от нуля. Сдвиг контейнера Twitch около 62 с уже устранён без перекодирования. Для нового видео проверять старт и длительность заново.
2. Из R через Python V по порядку выполнить `separate.py`, `stats.py`, `screen.py`, `inspect_scores.py`, `cuts.py`, `asr.py`, `pack.py`, `player.py`, `verify_pilot.py`. `events.py` и `findalerts.py` — диагностика. Границы и ручные решения в скриптах относятся только к этим трём записям. HDemucs в R/weights, SHA-256 `a004b2790d73ffeaa535db458a1a79b539dfdbafbccc31f275d07e632ebd7816`. Детали в R/README.md.
3. [Applio](https://github.com/IAHispano/Applio/tree/8463492a80132634fb624a880988a5846b18461d) 3.7.2, Python 3.12.10, PyTorch 2.11.0+cu128, отдельная env. `applio` соответствует корню A. [Список зависимостей](applio/requirements.lock) снимали после установки. Сначала установлены CUDA-сборки torch и torchaudio из индекса PyTorch cu128, затем зависимости Applio. При восстановлении использовать точные файлы по [описи](applio/anna_weights.json). `anna_weights.py` — исходный загрузчик по текущей ревизии провайдера, может заменить опись. Не использовать его для проверки.
4. `make_trainer.py <путь к A>` воспроизводит `rvc/train/anna_train.py` из штатного train.py. Единственная правка отключает подбор cuDNN на Windows. Первый запуск остановлен до сохранения, успешный журнал `A/Anna01/train_local.log`. В `A/settings/config.json` заданы `precision=bf16` и `discord_presence=false`. Локальный запуск `Start_Anna_Applio.cmd` использует проверенные зависимости и системные FFmpeg и FFprobe. Адрес 127.0.0.1:8198, ComfyUI на 8197. Штатный app.py может скачать дополнительные модели.
5. Из A через Python A — `prepare.py`, `pilot.py`, `validate.py`, `check_weights.py`. 429 отрезков и две записи тишины, 40 кГц, HiFi-GAN, RMVPE, ContentVec, batch 8, BF16, 58 шагов за эпоху. FAISS содержит 97 158 векторов. `A/logs/Anna01` содержит веса 5e/290 и 10e/580, Anna01.index и последние G/D для продолжения. Контрольные суммы в [checksums.json](results/checksums.json).
6. Для короткой фразы подготовлены `A/Anna01/vox` и `seed44`. В каждом job.json, reference.wav из контроля 3_2_095640 и source.wav из V/samples. Для story есть отдельное задание и вырезки. Образцы и задания брать локально. Для генерации каждого задания Python V запускает V/tools/worker.py с абсолютным путём папки. Из A через Python A — `convert.py` и `story_convert.py`. Для сравнения — `compare.ps1`, затем через Python V — `timbre.py`, `story_measure.py`, `story_player.py`, `verify_story.py`.
7. Из A через Python A запустить `contour.py` или `register.py`, затем одноимённые `_finish.py`, `_eval.py`, `_player.py` через Python V. Для register есть также `register_refs.py`. В `soft_build.py` используется `soft_stats.py`, затем `soft_player.py`. Проба 06 — `phrasing_edges.py`, `phrasing_vox.py`, `phrasing_long.py`, `phrasing_speed.py`, `phrasing_audit.py`, `phrasing_player.py` и последним `phrasing_add.py`. Для этих двух серий использовать Python V. Подробные README сохранены внутри соответствующих локальных серий.

Результаты зависят от версий, аппаратуры и случайности. За эталон брать сохранённые WAV. Ни один скрипт не устанавливает голос в игровой проект.
