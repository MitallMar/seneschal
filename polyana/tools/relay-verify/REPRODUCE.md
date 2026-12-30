# Как повторить проверку

[Итог](README.md) · [Протокол](MODEL.md) · [Аудит](METHOD.md)

## На ПК студии

В PowerShell 7 откройте папку эксперимента рядом с этим файлом. Для повтора нужен свободный путь к новой папке. Уже на месте Python 3.12.10, архивы, локальные инструменты и исходники verify. В переменной `$manager` укажите абсолютный путь к `polyana/ustye/manager01` на ревизии `4dcdd8e2`. В подготовленной отдельной копии на ПК подойдёт такой вызов из корня опыта.

~~~powershell
. ./env.ps1
$manager = (Resolve-Path './publish/polyana/ustye/manager01').Path
$out = Join-Path $PWD ('evidence/repeat-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
python -I -B -X utf8 ./repeat.py --manager $manager --run $out
~~~

Параметр `--bench` добавит проверку кэша и повтор замеров на Windows. Результат записывается только в новую папку. Подкаталоги `python` и `blood` содержат вывод стендов, `audit` — проверку на SQLite, `bench` — исполняемый файл и замеры при выборе этого варианта. Скрипт завершается с `PASS` только после сравнения обоих графов и эталона. Повтор тредов и обращения к моделям здесь не запускаются.

## Из ветки опыта на другой машине

На Windows x86‑64 подготовьте Python 3.12 с SQLite, [Blood 0.0.28](https://github.com/anomalyco/blood/releases/tag/v0.0.28), Clang и lld-link на PATH, MSVC C++ и Windows SDK по [инструкции Blood](https://github.com/anomalyco/blood/blob/v0.0.28/docs/windows-bootstrap.md). У нас использовался [LLVM 21.1.8](https://github.com/llvm/llvm-project/releases/tag/llvmorg-21.1.8). Выполняйте из `polyana/tools/relay-verify` в отдельной ветке. Здесь используется PATH машины, студийный `env.ps1` подключать не нужно.

~~~powershell
blood --version
$rev = 'c3b7430d145ebedb7248e0b92a86780d14c8c211'
$tmp = Join-Path ([IO.Path]::GetTempPath()) ('relay-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $tmp | Out-Null
$archive = Join-Path $tmp 'source.tar.gz'
Invoke-WebRequest "https://codeload.github.com/anomalyco/blood/tar.gz/$rev" -OutFile $archive
python -I -B -X utf8 ./repeat.py --archive $archive --run "$tmp/run"
~~~

Вместо архива можно указать `--verify` с путём к чистому `pkg/verify` этой ревизии. Для исходников используйте окончания строк LF. [Манифест](results/verify-files.json) проверяется до компиляции по SHA‑256 каждого из 41 файла. Корень сборки и кэш разнесены. [repeat.py](repeat.py) запускает именно именной Python-тест, оба стенда, прямую сверку Python с SQLite, тесты Blood с `BLOOD_NO_VERDICT_CACHE=1`, lint и независимый контроль. Проверка исходника в [audit.py](audit.py) прекращает опыт, если текст `relay.py` при переводе строк в LF не соответствует исходной версии.

## Отдельные проверки

Самостоятельный Python-стенд не требует проекта и Blood.

~~~powershell
python -I -B -X utf8 ./python/verify.py
~~~

Для отдельного запуска Blood возьмите рабочую папку `blood` успешного повтора. Убедитесь, что путь для кэша абсолютный и находится рядом с корнем сборки.

~~~powershell
$env:BLOOD_CACHE_DIR = Join-Path (Split-Path -Parent $PWD.Path) 'compiler-cache'
$env:BLOOD_NO_VERDICT_CACHE = '1'
blood run app.main
blood test app
blood lint app
~~~

Студийный [prepare.ps1](blood/prepare.ps1) сохранён для воспроизведения обходного решения треда. Он использует исходный локальный набор инструментов. Для обычного повтора через `repeat.py` вложенная копия build не нужна.

Проверить выгрузки отдельно можно из папки опыта. Два пути к выводу должны вести к результатам одного повтора.

~~~powershell
python -I -B -X utf8 ./audit.py $manager "$out/python/output.txt" "$out/blood/output.txt"
~~~

Для обоих выводов ожидается `matched 80 edges`. Отдельный более широкий контроль позднего W2 даёт 10 дополнительных рёбер только в старом режиме. Проверка охватывает все порядки заданной модели, включая разные истории, пришедшие в одно состояние.

**Токены.** [meter.py](meter.py) читает локальные счётчики только явно указанного треда. При наличии локального журнала с одним полностью завершённым ходом выполните `python -I -B -X utf8 ./meter.py $id`. Передавайте идентификатор только локально. При продолжении треда этот режим откажется считать его свежей одиночной попыткой. Для совместимого треда сверяются все накопительные суммы. Средства повторного запуска стендов не воспроизводят затраты разработки.
