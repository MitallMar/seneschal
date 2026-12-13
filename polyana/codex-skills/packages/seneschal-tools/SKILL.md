---
name: seneschal-tools
description: Инструменты «Сенешаля» для MCP Unreal 5.9, времени кадра и GPU Великого леса, проверки внешних файлов Blender Бендзина, булевых операций Manifold и повторяемости партий через fast-check и Optuna. Применяй к диагностике и прогонам этого проекта.
---

# Сенешаль · локальные инструменты

На машине автора в PowerShell задай `$t='C:/Polyana/Tools/Seneschal'`, `$py="$t/.venv/Scripts/python.exe"`. Проверяй наличие нужного файла. Если установки нет, см. [исходники и установку](https://github.com/MitallMar/seneschal/tree/unreal-blender/polyana/tools/seneschal). Папка отделена от редакторов и исходников игры.

## Unreal

Основная версия — UE 5.9. Выбери ожидаемый **файл проекта** из задачи. Для Forest59 это `$u='C:/Polyana/Unreal/Forest59_1212/Polyana.uproject'`. Не подставляй вместо него проект, случайно ответивший на порту 8000. При несовпадении останови обращения к этому процессу. Не перезапускай редактор ради проверки. Пульт 5.8 оставлен для архива. Поддержку 5.8 специально не разрабатываем.

```powershell
& $py -I -B -X utf8 "$t/ue59_schemas.py" $u check
& $py -I -B -X utf8 "$t/ue59_schemas.py" $u find PCG
& $py -I -B -X utf8 "$t/ue59_schemas.py" $u set PerfToolset.StatsToolset
& $py -I -B -X utf8 "$t/ue59_schemas.py" $u schema PerfToolset.StatsToolset.getFrameTimings
```

Эти режимы читают описания. Редактор 5.9 использует `describe_toolsets` и `describe_tools` с массивами имён. Для скриптов в Forest59 уже есть `polyana/unreal-scripts/forest59_mcp.py` с проверкой проекта. Запрашивай схему `editor_toolset.toolsets.python_scripting.PythonScriptingTools.execute_python` и учитывай вложенное поле script.content. Сохранить проверки карты и процесса перед записью.

Для замера замени `check` на `stats` (время кадра и память процесса) либо `gpu` (профилирование одного кадра, порог 0,3 мс). Это реальные вызовы. Фоновый редактор может ограничивать частоту. Для сравнения нужны одинаковый маршрут, режим Play, прогрев, контроль до и после. Сверяй картинку и VSM отдельно. При таймауте не дублируй действие вслепую.

`& $py -I -B -X utf8 "$t/insights.py"` опрашивает отдельный UnrealInsightsMCP.exe по stdio и завершает свой процесс. У него есть `describe_toolset` в единственном числе. Трасса не загружается. Для изменений сцен используй действующие правила проекта и unreal-editor-automation. PCGEx 0.79.9 собран и проверен в $t/lab/SeneschalLab.uproject, 40 модулей. Для проверки сохранения и повторной загрузки нового графа на полигоне есть `& $py -I -B -X utf8 "$t/test_pcgex.py"`. Граф с Create Points → Write Index → Reverse Point Order сохранён и открыт повторно. Генерация на реальных точках не проверена. В Forest59 плагин не включён.

## Blender

Для внешних зависимостей задай проверяемый `$blend` и вызови `& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background --factory-startup --disable-autoexec $blend --python-exit-code 1 --python "$t/blend_paths.py"`. Строка SENESCHAL_PATHS содержит missing и manual. Пути из Python и полнота последовательностей требуют отдельной проверки. Локальные пути не публикуй.

Для пробы замкнутой геометрии `& $py -I -B -X utf8 "$t/opening.py" $newObj --wall 4 1 3 --opening 1 2` создаёт новый OBJ в метрах без UV и материалов. Скрипт отказывается перезаписывать файл. Не применяй к готовой сетке персонажа.

## Игра

По умолчанию `$g='C:/Polyana/Harness/_repo/seneschal'`. Сверь ветку и коммит. Можно указать другую доверенную копию с src/sim/marka. Прогоны исполняют её код.

* `node "$t/game.mjs" $g check 12` — fast-check, 12 пар партий, от одного до четырёх месяцев. При сбое сохрани ревизию, seed и path. Повтор с тем же числом пар и строкой path последним аргументом.
* `& $py -I -B -X utf8 "$t/search.py" $g --trials 6` — Optuna подбирает семена с разбросом по дворам и серебру между манерами за три месяца. Для повтора lab-4314 вызови `node "$t/game.mjs" $g sample 4314`. Это поиск примеров, настройки баланса остаются прежними.
