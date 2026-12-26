# Доля искателя · Гончая M2-1

[Итог, измерения и ограничения](RESULT.md) · [Происхождение](RIGHTS.md) · [План опыта](../shift26/ANIMATION-RESEARCH.md) · [Передача GLB](00-contract/READY.md) · [Память](../README.md)

Приняты для технической пробы форма и материал v05, привязка v08. Модель M с картами 2K, 26 792 треугольника, 32 кости, 25 клипов. В Godot обязательно сохранить частоту импорта 60 Гц и отключить оптимизатор AnimationPlayer. Продольное перемещение применяет сцена. Профиль и таблица опор подходят для выбранного упакованного GLB. Решение о включении в игру автор ещё не принимал.

**Открыть на рабочем компьютере.** Папка `C:/Polyana/Dolya/art/Hound01`. Локальная страница index.html содержит три фильма, сравнение сеток, нагрузку и тест распознавания. Ярлык «Гончая» открывает 40-stage/Stand. В архиве M2-1-Godot48.zip находится независимый пример с одной Гончей. Лёгкие файлы здесь повторяют структуру рабочей папки. Изображения, GLB, карты, клипы, Blender, переносной редактор, ролики, промежуточные стадии, сгенерированные данные страницы, полные измерения и служебные журналы остаются на ПК. Страницу в Git без этих материалов открыть полностью не получится.

## Повторить сборку модели

Из этого каталога в Windows PowerShell 7. Использовались Blender 5.2.1, Python 3.12 с Pillow, компилятор Microsoft Visual C++ с OpenMP. [Построение формы](10-master/source/README.md) → [профиль и движение](20-motion/source/README.md) → [карты и сетки](30-surface/source/README.md). Для выдачи новой версии используйте пустое новое назначение. Скрипт отказывается писать в существующий каталог.

~~~powershell
$h='C:/Polyana/Dolya/art/Hound01'
pwsh -NoProfile -File ./replay.ps1 -Destination "$h/70-rebuild/Next" -Donor "$h/20-motion/donor"
~~~

Без -Donor будут получены только общедоступные исходники Mesh2Motion на закреплённых ревизиях. Локальная повторная сборка с прежним донором от параметрической формы до упакованного M совпала с выбранной по 16 хешам. Команда не воспроизводит исходные иллюстрации и не вызывает генераторы. Для управляющего рига сначала нужны студийные копии из блока Proof. Полный порядок в карточках исполнителей. Текущая проверенная рабочая версия — 20-motion/v08/Hound-Controls.blend.

## Повторить Godot

Каждый вызов редактора и движка выполняется с `--audio-driver Dummy`. Для новой копии положить папку 40-stage из этого каталога в отдельную локальную папку без пробелов. Рядом с 40-stage/run.ps1 нужен каталог godot с Windows-версией Godot 4.8, консольным exe и файлом _sc_. Пример запуска из родителя скопированной 40-stage. Из прежнего стенда берутся только файлы [списка](40-stage/source/control.txt), включая фигуру бойца, старую Гончую, геологию и материалы. Проверялись уже выбранные локальные входы Гончей и Матёрой.

~~~powershell
$h='C:/Polyana/Dolya/art/Hound01'
$a='C:/Polyana/Dolya/art/ShiftI26/00-stage/Stand01'
pwsh -NoProfile -File ./40-stage/source/restore.ps1 -Project Fresh -Assets $h -Archive $a
& ./40-stage/run.ps1 -Project Fresh -Mode ui -Test ui -Label View
& ./40-stage/run.ps1 -Project Fresh -Mode check -Test poses -Orders M -Label Poses
python -I -B -X utf8 ./40-stage/source/ground.py ./50-trials/Poses ./40-stage/Fresh/Hound/motion.json
& ./40-stage/run.ps1 -Project Fresh -Mode check -Test terrain -Orders M -Label Incline
& ./40-stage/run.ps1 -Project Fresh -Mode capture -Test impact -Orders M,2k -Label Strike
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background --factory-startup --disable-autoexec -t 2 --python-exit-code 1 --python ./40-stage/source/contact.py -- ./50-trials/Poses ./50-trials/Strike
~~~

Для ground.py, compare.py и timing.py нужен NumPy, для compare.py также Pillow. Результаты и логи сохраняются по новым меткам. Для сравнения сеток вызвать [matrix.gd](40-stage/Stand/QA/matrix.gd) через run.ps1 с режимом capture и Orders M2,H2,L2,H4,L1,M1,M4,H1,L4,M2r. Для съёмки — cinema с Orders movie,portrait,decisions,family,loop и далее [film.ps1](40-stage/source/film.ps1) с той же меткой. Для нагрузки запускать [bench.ps1](40-stage/source/bench.ps1) с -Project Fresh -Label test отдельно от съёмки и Blender, затем `python -I -B -X utf8 ./40-stage/source/timing.py ./50-trials test`. Материалы и время кадра сравниваются раздельно. В репозитории нет сырых замеров.

## Контрольная ошибка на 30 Гц

Команды из корня репозитория «Сенешаль» для мастерской версии [c5cf719f](https://github.com/MitallMar/seneschal/tree/c5cf719f/polyana/ustye/workshop). В файле параметров нового GLB на стандартном импорте стояло 30 Гц. Первая команда проверки ожидаемо сообщает FAIL из-за пропуска каждого второго ключа в 60-герцевой анимации. Вторая применяет адаптер к копии перед повторным импортом. Ожидается PARTIAL с кодом 0. Одинаковый профиль измеряет 4 из 25 клипов. Не переносите исправление поверх исходного проекта или чужой текущей работы.

~~~powershell
$h='C:/Polyana/Dolya/art/Hound01'
$ws='polyana/ustye/workshop'
$gd="$h/40-stage/godot/Godot_v4.8-stable_win64_console.exe"
$opt=@('--godot',$gd,'--root',"$h/00-contract",'--profile',"$h/00-contract/workshop.json")
python -I -B -X utf8 "$ws/run.py" @opt --out "$h/50-trials/Gate30next"
python -I -B -X utf8 polyana/ustye/hound01/40-stage/source/gate60.py $ws @opt --out "$h/50-trials/Gate60next"
~~~

При изменении общего инструмента сначала сверить настройки импорта. Если он предлагает частоту 60 Гц сам, адаптер не нужен. Самостоятельная проверка приведена в [карточке передачи](00-contract/READY.md).
