# Rattle в WSL 2

Состояние на 19 декабря 2026 года. Установлен WSL 3.0.5 с ядром 6.18.58.1-1, включена Virtual Machine Platform. Windows ожидает перезагрузки. Первая проба импорта завершилась HCS_E_SERVICE_NOT_AVAILABLE, служба vmcompute ещё не зарегистрирована. Сборка и реальные тесты впереди.

## Локальные материалы

Рабочая папка Windows — `%LOCALAPPDATA%\RattleLab`. В ней находятся эта ветка в каталоге `lab`, образ [Ubuntu 24.04.5](https://releases.ubuntu.com/24.04.5/), [Bazelisk 1.31.0](https://github.com/bazelbuild/bazelisk/releases/tag/v1.31.0), [rustup-init](https://static.rust-lang.org/rustup/dist/x86_64-unknown-linux-gnu/rustup-init) и `source.git`. Последний получен командой `git clone --bare --depth=1 --single-branch --no-tags https://github.com/anthropics/rattle.git source.git`. Закреплена [ревизия 3237c1496](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56). Файлы установщиков и образ сверены по SHA-256, репозиторий прошёл git fsck. Исходники распаковываются только в Linux из-за несовместимых с Windows имён.

## Запуск

В PowerShell из каталога lab после перезагрузки Windows выполнить `.\monitor.ps1 -Start`. Для проверки достаточно `.\monitor.ps1`. При наличии журнала автоматический повтор исключён. Журналы run.log и run.err остаются рядом с lab. Перед повтором после сбоя проверить процесс и этап, сохранить оба журнала и результаты незавершённой сборки. Штатный bootstrap очищает промежуточные стадии при повторном пуске.

Сценарий импортирует отдельную Ubuntu RattleLab, отключает в ней автоматическое подключение дисков Windows и запуск Windows-программ. Рабочий пользователь Linux — builder. Каталог компилятора — `/home/builder/src/rattle`. Используются два задания первой стадии, до шести логических процессоров и три задания Bazel. Ограничения не гарантируют достаточного объёма ОЗУ. Для тестов нужен запас около 100 ГБ. Сетевой доступ нужен для зависимостей.

## Приёмка

Сравнить стадии 4 и 5 штатным bootstrap.sh, затем SHA-256 build/rattle с [независимыми сборками](https://github.com/anthropics/rattle/issues/13#issuecomment-7861910747). Ожидается `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`. При несовпадении остановиться для разбора. Далее проверить пример cat и обе группы из [Testing](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#testing). Сверить отчёты Bazel, пропущенные цели, коды возврата и итоговый маркер RATTLE_LAB_SUCCESS. Отдельная перепроверка бэкенда через AnTT вне штатных двух групп.

До перезагрузки проверены run.py --check, синтаксис Bash, ожидание vmcompute и три имитации результатов групп тестов (оба успеха, ошибка первой либо второй). В каждой имитации запускались обе группы. Код завершения ненулевой при любом сбое.
