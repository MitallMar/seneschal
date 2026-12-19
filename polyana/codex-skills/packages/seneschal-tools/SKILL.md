---
name: seneschal-tools
description: Инструменты «Сенешаля» для UE 5.9. Проверяй редактор через Epic MCP, трассы Unreal Insights, Blueprint и AnimBP через Kismet, Play и игровой ввод через PinWright. Для Blender доступны проверка зависимостей и Manifold, для партий игры fast-check и Optuna.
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

`& $py -I -B -X utf8 "$t/insights.py"` опрашивает отдельный UnrealInsightsMCP.exe по stdio и завершает свой процесс. У него есть `describe_toolset` в единственном числе. Трасса не загружается. Для изменений сцен используй действующие правила проекта и unreal-editor-automation. PCGEx 0.79.9 собран и проверен в $t/lab/SeneschalLab.uproject, 40 модулей. Для проверки сохранения и повторной загрузки нового графа на полигоне есть `& $py -I -B -X utf8 "$t/test_pcgex.py"`. Граф с Create Points → Write Index → Reverse Point Order сохранён и открыт повторно. На пяти точках в SeneschalLab подтверждены индексы 0…4 и 4…0. Для проверки сначала запроси Data View у обоих узлов, затем запусти генерацию и дождись готовности. pending не означает пустой результат. В Forest59 плагин не включён.

### Универсальный пульт UE 5.9

Используй `$ctl="$t/ue59.py"`. [Памятка](https://github.com/MitallMar/seneschal/blob/unreal-blender/polyana/tools/seneschal/UE59.md) установлена также в `$t/UE59.md`. Команды независимы от карты и персонажа. Основной путь — штатный MCP Epic и Python. Сторонний плагин подключай только для нужной операции в согласованной копии. PCGEx не внедрять.

* **Insights MCP.** Для закрытого файла `& $py -I -B -X utf8 $ctl trace $traceFile`. Для GPU добавить `--gpu`, для именованных интервалов `--windows $intervals` и при наличии сводки медиан `--csv $summaryCsv`. Редактор не нужен. Сверить каналы, прогрев, границы Play, число кадров и расхождения с CSV. Локальные ответы не публиковать.
* **Epic.** Сверь ожидаемые $u, $editorPid и карту с задачей и запуском. Выполни `& $py -I -B -X utf8 $ctl status $u --pid $editorPid`. При согласованной проверке Play в выделенном редакторе замени status на cycle и добавь `--level $level` с полным путём объекта карты. Проверяй состояние после выхода. При таймауте сначала выясни состояние, не повторяй запись или запуск вслепую.
* **PinWright.** Для проверки игры используй pin-status вместо status. В cycle добавь `--backend pin`. Для отдельной пробы ввода на стенде доступен `--move 1 0 0`. Убедись, что мир готов и действие дало ожидаемый эффект. Kismet не требуется.
* **Kismet AI.** Для чтения `& $py -I -B -X utf8 $ctl read $u $asset --pid $editorPid --graph $graph`. Для обзора опусти --graph. Перед изменением входа через set-pin прочти памятку, проверь независимую копию, согласованный пакет, право edit, ревизию, резерв и путь отката. Пульт не выдаёт прав. После правки проверь компиляцию, изменение графа, сохранение, повторное открытие и поведение. Убедись в отзыве временных прав. PinWright не требуется.

### Стенд Bench59

[Сценарии и границы выводов](https://github.com/MitallMar/seneschal/tree/unreal-blender/polyana/tools/bench59). На ПК автора из C:/Polyana/Tools/Bench59 выполни `python -B score.py forest-ed3451de pcg-f8383416 Base-cd6c5867 PinWright-4f063284` для проверки исходных замеров без редактора. Для Nanite в 5.9 проверяй enabled и shape_preservation. Время командлета не характеризует кадр игры. Новые проверки пульта без редактора — `& $py -I -B -X utf8 "$t/test_ue59.py"`. Сверяй BuildId и владельца порта. Не переноси плагины в рабочие проекты автоматически.

## Blender

Для внешних зависимостей задай проверяемый `$blend` и вызови `& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background --factory-startup --disable-autoexec $blend --python-exit-code 1 --python "$t/blend_paths.py"`. Строка SENESCHAL_PATHS содержит missing и manual. Пути из Python и полнота последовательностей требуют отдельной проверки. Локальные пути не публикуй.

Для пробы замкнутой геометрии `& $py -I -B -X utf8 "$t/opening.py" $newObj --wall 4 1 3 --opening 1 2` создаёт новый OBJ в метрах без UV и материалов. Скрипт отказывается перезаписывать файл. Не применяй к готовой сетке персонажа.

## Игра

Только для «Устья» и его лабораторий выбирай проверки по [ustye-checks](../ustye-checks/SKILL.md). Приведённые ниже команды для `src/sim/marka` к партиям «Права на город» и «Доли искателя» не применяются.

По умолчанию `$g='C:/Polyana/Harness/_repo/seneschal'`. Сверь ветку и коммит. Можно указать другую доверенную копию с src/sim/marka. Прогоны исполняют её код.

* `node "$t/game.mjs" $g check 12` — fast-check, 12 пар партий, от одного до четырёх месяцев. При сбое сохрани ревизию, seed и path. Повтор с тем же числом пар и строкой path последним аргументом.
* `& $py -I -B -X utf8 "$t/search.py" $g --trials 6` — Optuna подбирает семена с разбросом по дворам и серебру между манерами за три месяца. Для повтора lab-4314 вызови `node "$t/game.mjs" $g sample 4314`. Это поиск примеров, настройки баланса остаются прежними.
