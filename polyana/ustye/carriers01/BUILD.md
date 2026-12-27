# Кинематика Косоходов · повтор на новой копии

На исходном ПК использовать PowerShell 7 из корня «Сенешаля». Blender 5.2.1, отдельные Godot 4.8 stable из Workshop01 и Python 3.12 с NumPy, OpenCV, SciPy из MoCap02. Нужен ffmpeg. Внешних вызовов для моделей нет. Все пути t в командах ниже относятся к новой временной папке. Открытые сеансы редакторов не нужны.

~~~powershell
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$s='polyana/ustye/carriers01'
$t='C:/Polyana/_work/Ustye/Carriers01Replay'
$d='C:/Polyana/Dolya/art/Carriers01Replay'
$py='C:/Polyana/Dolya/qa/MoCap02/.venv/Scripts/python.exe'
$b='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
if((Test-Path $t) -or (Test-Path $d)){throw 'Выберите новые папки'}
function Invoke-ShellBlender([string]$Task,[string[]]$Params){
    & $b -b --factory-startup --disable-autoexec --threads 5 --python-exit-code 1 --python "$s/$Task.py" -- $t @Params
}
function Invoke-ShellTest([string]$Task,[string[]]$Params){
    & $py -I -B -X utf8 -u "$s/$Task.py" $t @Params
}
pwsh -NoProfile -File "$s/prepare.ps1" -Work $t
$m=(Get-ChildItem "$t/source/F01" -Filter '*.blend' -Recurse).FullName
& $b -b --factory-startup --disable-autoexec $m --python-exit-code 1 --python "$s/donor.py" -- $t
$k='K03'
$v='first'
Invoke-ShellBlender trial @($k)
Invoke-ShellBlender draft @($k,$v)
Invoke-ShellBlender contact @($k,$v,'draft')
Invoke-ShellTest stone @($k,$v,'2048')
Invoke-ShellBlender bundle @($k,$v)
Invoke-ShellBlender look @($k,$v,'Idle:0:26:37:3.85,Bury:25:22:23:3.9,Bury:51:6:45:3.9','896')
Invoke-ShellBlender reopen @($k,$v,'trial')
Invoke-ShellTest evaluate @($k,$v)
Invoke-ShellBlender contact @($k,$v,'actual')
Invoke-ShellTest accept @($k,$v)
foreach($mode in 'parse','test','ui','field'){Invoke-ShellTest stage @($k,$v,$mode)}
Invoke-ShellTest contactsheet @($k,$v)
Invoke-ShellTest reel @($k,$v)
Invoke-ShellTest handover @($k,$v,$d)
Invoke-ShellBlender reopen @($k,$v,"$d/$k/v01")
& $b -b --factory-startup --disable-autoexec "$d/$k/v01/$k.blend" --python-exit-code 1 --python C:/Polyana/Tools/Seneschal/blend_paths.py
pwsh -NoProfile -File "$s/prepare.ps1" -Work $t -Verify
~~~

Проверить нулевые missing и manual. В сборке используются инструменты рига, лофта, UV и формула кинематики из [F01](../shift26/20-motion/ready/F01/движение/v02/src). Интервал соответствует времени от кадра 1 Blender. Проверка [evaluate.py](evaluate.py) берёт исходный [сценарий чтения MoCap04](../workshop/mocap04/probe.gd) и подставляет путь конкретного вида на каждом отсчёте. Матрицы поз, веса и вершины считываются из импортированной сцены. Сверить логи и коды в engine, отчёты proof.json, actual-contacts.json и reopen-final.json. Если рука проходит сквозь ногу, исправлять кинематику до материалов. В готовом варианте стойка должна работать без растяжения, защемления и срыва между ключами. Папка film содержит промежуточные кадры для кодирования. При повторном расчёте выбирать новую версию. Реестр при воспроизведении не записывать. Повторный запуск сам по себе не создаёт новую библиотечную версию.

## Вторая форма и автономная выдача

Продолжить в том же сеансе PowerShell. Команда prepare.ps1 для K04 проверит прежнюю выборку и добавит независимую копию рисунка Створника. Если в библиотеке уже выбрана motion01, использовать именно drawing01 для взятия рисунка. Профиль 4,2 м в gates.py относится к этому стенду. Измерения расстояния в viewer.gd берутся из реальных отсчётов, после замены сетки заново выполнить evaluate, gates и accept.

~~~powershell
$k='K04'
pwsh -NoProfile -File "$s/prepare.ps1" -Work $t -Key K04
Invoke-ShellBlender trial @($k)
Invoke-ShellBlender draft @($k,$v)
Invoke-ShellBlender contact @($k,$v,'draft')
Invoke-ShellTest stone @($k,$v,'2048')
Invoke-ShellBlender bundle @($k,$v)
Invoke-ShellBlender look @($k,$v,'Idle:0:22:30:4.7,Close:32:24:28:4.5,TurnL:48:0:57:4.5','896')
Invoke-ShellBlender reopen @($k,$v,'trial')
Invoke-ShellTest evaluate @($k,$v)
Invoke-ShellBlender contact @($k,$v,'actual')
Invoke-ShellTest accept @($k,$v)
Invoke-ShellTest gates @($k,$v)
foreach($mode in 'parse','test','ui','field'){Invoke-ShellTest stage @($k,$v,$mode)}
Invoke-ShellTest contactsheet @($k,$v)
Invoke-ShellTest reel @($k,$v)
Invoke-ShellTest handover @($k,$v,$d)
Invoke-ShellBlender reopen @($k,$v,"$d/$k/v01")
& $b -b --factory-startup --disable-autoexec "$d/$k/v01/$k.blend" --python-exit-code 1 --python C:/Polyana/Tools/Seneschal/blend_paths.py
pwsh -NoProfile -File "$s/prepare.ps1" -Work $t -Key K04 -Verify
Invoke-ShellTest showcase @($d,$v,$v,'--stage','--web')
pwsh -NoProfile -File "$s/shortcut.ps1" -Root $d
Copy-Item "$s/HANDOFF.md" "$d/Художнику.md"
$env:PW_CORE=(Get-ChildItem "$env:LOCALAPPDATA/npm-cache/_npx" -Recurse -Filter 'playwright-core' -Directory|Select-Object -First 1).FullName
$env:CHR_BIN='C:/Program Files/Google/Chrome/Application/chrome.exe'
node "$s/test.cjs" $d |Tee-Object "$d/Show/qa/web.log"
Invoke-ShellTest validate @($d,$v,$v,'--frames')
Invoke-ShellTest validate @($d,$v,$v)
~~~

Задать пути к установленным Chrome и playwright-core по месту. Сначала валидировать на всех кадрах, затем проверить автономное чтение с готовыми MP4. Для ранее выданной сборки повторять только вторую команду validate с метками probe05 и gate04. К промежуточным кадрам после пометки не обращаться. Нужны данные измерений и установленный ffmpeg. Основной GLB и редактируемый Blender не требуют внешних карт. Для работы стенда сохранить всю папку Carriers01. Ярлык привязан к пути на данном компьютере. На другом ПК указать путь заново или запустить переносной Godot с --audio-driver Dummy --path и полным путём к Show/stage. Сценарий проверки связки проводит в каждом направлении стыковку действий на общей исходной трансформации, после перемещения и после поворота. Кнопка выбора отдельного клипа возвращает собственное начало этого клипа.
