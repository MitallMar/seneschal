# Сенешаль · отдельные инструменты для агентов

13.12.2026. Сначала прочитай [навык seneschal-tools](https://github.com/MitallMar/seneschal/blob/codex/anna-c1/polyana/codex-skills/packages/seneschal-tools/SKILL.md). На машине автора он установлен в Codex и Harness. Старые процессы, конфигурация MCP, скрипты редакторов и зависимости игры сохраняются. Новые функции вызываются по запросу из отдельной папки. Для новых задач используется UE 5.9.

[Пульт UE 5.9 · Epic, Insights, PinWright и Kismet](UE59.md) — команды, проверка и ограничения. Для обновления уже установленного комплекта достаточно сверить и добавить ue59.py, test_ue59.py и UE59.md. Текущие ue59_schemas.py и insights.py сохраняются.

## Повторная установка

Из корня ветки unreal-blender на Windows в **новый** каталог с Python 3.12, uv, Node 26 и npm. Для штатного расположения на машине автора переменная t указывает на C:/Polyana/Tools/Seneschal. Выбери другое имя для пробы рядом с установленной версией. Не копируй поверх рабочей папки.

```powershell
$t='C:/Polyana/Tools/Seneschal'
if (Test-Path $t) {throw 'Выбери новую папку'}
Copy-Item polyana/tools/seneschal $t -Recurse
Copy-Item research/ue59_schemas.py $t
Push-Location $t
try {
    uv venv --python 3.12 .venv
    uv pip install --only-binary :all: --python .venv/Scripts/python.exe -r requirements.txt
    uv pip check --python .venv/Scripts/python.exe
    npm.cmd ci --ignore-scripts --no-fund --no-audit
} finally { Pop-Location }
```

Две независимые среды npm и Python содержат только средства разработки. Сохраняй лицензии и уведомления из пакетов. [fast-check](https://github.com/dubzzz/fast-check) 4.11.0, [tsx](https://github.com/privatenumber/tsx) 4.23.15 и [Optuna](https://github.com/optuna/optuna) 5.1.0 под MIT. [Manifold](https://github.com/elalish/manifold) 4.0.0 под Apache-2.0. У зависимостей свои условия, в частности у tqdm MPL-2.0 и MIT. При распространении отдельно проверь состав поставки и NOTICE. В игровой HTML и публичный репозиторий библиотеки не кладутся. Для Blender используется встроенный API, внешние аддоны не требуются.

## Проверки и ограничения

* Forest59 UE 5.9.0 проверен через [ue59_schemas.py](../../../research/ue59_schemas.py). Получены 12 схем, список PCG, описание набора и команды, память и время кадра, ответ GPU. С другим ожидаемым .uproject проверка остановилась до обнаружения инструментов. Редактор работал в фоне, замеры не характеризуют производительность игры. Старый вызов без режима остался проверкой описаний. У отдельного Insights по stdio запрошены инструменты и наборы без загрузки трассы.
* Blender 5.2.1, seneshal_assets.blend, 71 внешний путь, 0 отсутствующих. Не проверены вся сцена замка, пути из скриптов и другие библиотеки. Внешний Manifold построил пробный OBJ объёмом 10 м³, 28 треугольников. Невозможный проём отклонён.
* На main c8ba6d5 проверено 12 пар партий. Optuna сравнила три манеры за три месяца на шести семенах. Для lab-4314 разница 6 дворов и 35 серебра, для lab-2428 — 3 и 52. Это примеры, статистический вывод о балансе из них делать нельзя. Локальные журналы и sample.obj остаются в папке установки.
* Для отката достаточно прекратить вызов соответствующего скрипта. Редакторы и игра не зависят от этой папки. Перед удалением установки сохранить нужные локальные результаты. Убрать указатели в AGENTS.md и копии навыка при полном отключении.

## Отдельный полигон PCGEx

[PCGEx 0.79.9 под UE 5.9](https://github.com/PCGEx/PCGExtendedToolkit/tree/37cf9322be14b37e1137aaf9bc35f01438e1c749), MIT, см. также THIRD_PARTY_NOTICE.md в исходниках. Код подготовлен в lab, в рабочие Plugins не помещался. 13.12.2026 после штатного закрытия Forest59 сборка Win64 Development завершена. Все 40 DLL подтверждены по манифесту и загрузке в двух процессах UE 5.9.0. Флаг -DisableAdaptiveUnity исключил дробление сборки на одиночные файлы. Журнал в lab/compile-20261213-231405.log. Было предупреждение о зависимости Fab от ToolsetRegistry. Сборка не стартует автоматически. Для воспроизведения в новой установке из папки инструментов:

```powershell
git clone --branch 5.9 https://github.com/PCGEx/PCGExtendedToolkit.git lab/Plugins/PCGExtendedToolkit
git -C lab/Plugins/PCGExtendedToolkit checkout --detach 37cf9322be14b37e1137aaf9bc35f01438e1c749
Copy-Item SeneschalLab.uproject lab/
```

При свободной машине и согласованном окне для тяжёлой задачи запусти `./build-pcgex.ps1`. При открытом Unreal сборка пропускается. Для проверки из папки установки запусти `python -I -B -X utf8 test_pcgex.py`. Два фоновых процесса UnrealEditor-Cmd в режиме NullRHI создают и повторно открывают один новый граф в SeneschalLab. Для каждого запуска выделяется новое имя. Ключевое ограничение UE 5.9 — общий вход графа потребовал преобразования данных. Готовый источник точек Create Points соединён с PCGEx Write Index → PCGEx Reverse Point Order → Output.

Проверено в lab/Content/SeneschalLab/PCG_Test_5dad9d80a0a0.uasset. После открытия сохранились три узла, три связи и имя атрибута LabIndex. Журналы lab/5dad9d80a0a0-create.log и lab/5dad9d80a0a0-reopen.log, в обоих 0 ошибок и предупреждений. Это проверка сборки, загрузки и сериализации графа. Генерацию на данных сцены и стоимость в Play нужно измерять отдельно. К Forest59 плагин не подключали. Бинарные файлы, .uasset и журналы остаются на рабочей машине.
