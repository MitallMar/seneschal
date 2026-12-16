# Повтор опыта

Файлы для повтора на проверенной машине. Нужен отдельный процесс Forest59_1212, пустая очередь MRQ и чистые пакеты. Не запускать одновременно с другим редактором того же проекта. Каждый прогон занимает до нескольких минут и создаёт около 1–2 ГБ PNG. Ассеты не сохраняются.

1. В пустой каталог скопировать файлы этой папки, `../profiles59/checks/control.py`, `../profiles59/checks/qa.py` и `../../unreal-scripts/forest59_mcp.py`. В control.py проверяются PID, путь проекта и версия через MCP. В qa.py нужен доступный архив исходной копии и guard.py из unreal-editor-automation. Перед запуском сверить ожидаемые пути. Для повторного опыта выбрать новые метки вместо A–D, если в C:/Polyana/_work/Skin59_1612 уже есть старые снимки. Для сравнения с A в metrics.py и piecheck.py и подписей в review.html соответственно заменить метки либо использовать отдельный каталог снимков.
2. Запустить установленный UnrealEditor.exe с аргументами `C:/Polyana/Unreal/Forest59_1212/Polyana.uproject /Game/Polyana/Maps/L_TerrainTest -dx12 -NoSplash -NoSound -NoThrottle -RenderOffscreen -unattended`. В файл pid записать только номер созданного процесса в ASCII. Проверить штатный MCP 5.9, схему execute_python и read_me по seneschal-tools. Дождаться загрузки карты. Для сводки памяти параллельно запустить `nvidia-smi --query-gpu=timestamp,memory.used,utilization.gpu --format=csv -lms 350 -f gpu.csv`. Остановить сбор после последнего замера.
3. Если настройка уже внедрена и state показывает 0 исходников, перед пробой A выполнить python -I -B -X utf8 run.py on для временного возврата исходников. После эксперимента снова выполнить off, чтобы оставить установленную настройку. Для обычной работы повторять опыт не нужно.
4. Из каталога теста выполнить команды ниже по одной. Проверять результат каждого шага. run.py объединяет фрагменты в общую область видимости UE Python. Не запускать отдельные фрагменты внутри пользовательского редактора. Метки каталогов должны быть новыми. Для переключения слоя используется именно изменение локальной настройки пользователя. В случае остановки после off вернуть исходную для этого сеанса настройку после восстановления связи и проверки состояния. В случае таймаута сначала проверить журнал, готовность файлов и состояние мира.

```powershell
python -I -B -X utf8 run.py state
python -I -B -X utf8 run.py audit
python -I -B -X utf8 run.py A film pie pose
python -I -B -X utf8 run.py off
python -I -B -X utf8 run.py B film pie pose viewport hazel
# Сохранить копию журнала AB.log. Штатно закрыть свой UE и запустить заново с теми же аргументами. Обновить pid.
python -I -B -X utf8 run.py state
python -I -B -X utf8 run.py C film pie pose viewport hazel
python -I -B -X utf8 run.py on
python -I -B -X utf8 run.py audit
python -I -B -X utf8 run.py D film pie viewport hazel
python -I -B -X utf8 run.py defrag
python -I -B -X utf8 run.py fade
python -I -B -X utf8 run.py restore
# Для основного Forest59_1212 вернуть внедрённый режим
python -I -B -X utf8 run.py off
python -I -B -X utf8 run.py state
# Проверить выход из PIE, пустую очередь, отсутствие изменённых пакетов и возврат настройки. Закрыть свой UE, сохранить CD.log.
```

В опыте A была ещё холостая запись CSV после PIE без принудительного обновления viewport. Она исключена. В B–D для viewport используется editor_invalidate_viewports. В off и on флаг is_from_user_change включён, загрузка происходит со следующего тика. Операция defrag однократная. Команда fade читает ключи затемнения. Команда restore сбрасывает Defrag.Force в 0 и возвращает точку редактора этого опыта (420, 1080, 240), углы −18 и −125 градусов. При ином начальном ракурсе заранее подставить его в restore.py. В hazel меняется только провайдер группы GF_WindTrees в PIE на 155 тиков. После этого возвращаются прежние провайдеры, затем мир PIE уничтожается.

Для анализа нужны Python с OpenCV и NumPy, для теста локальной страницы Node. Видеоадаптер в опыте один, часы Windows в часовом поясе измерений. Файл GPU содержит память всей платы. Результаты проверять вместе с журналами. Сценарий frames.py выдаёт колонки попарно в порядке BA, CA, CB, DA, DB, DC. Первая величина в паре — средняя абсолютная разница каналов исходных PNG, вторая — доля каналов с разницей более 32 после уменьшения до 120 × 68. Последние четыре колонки — максимумы яркости каналов каждого прогона.

```powershell
python logcheck.py AB.log CD.log
python metrics.py A B C D
python piecheck.py A B C D
python wind.py B C D
python frames.py A B C D
node test-review.cjs
```

Открыть review.html рядом с каталогами A–D. Для Play и ветра используются локальные оригиналы из C:/Polyana/_work/Skin59_1612. Страница ничего не отправляет в сеть.
