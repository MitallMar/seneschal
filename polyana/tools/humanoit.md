# Humanoit для персонажей «Сенешаля» · 19 декабря 2026

**[Практическая проверка Humanoit 01](humanoit01/README.md)** завершена на Blender 5.2 и Unreal 5.9. Проверены локальный редактор, Companion, каре на Анне W, драпировка юбки и группы до 48 копий персонажа. В отчёте есть результаты замеров и пути к локальной 3D-примерочной.

Ниже сохранён предварительный обзор [редактора](https://humanoit.dev/), документации, исходников и тестов [версии 29ef3b4](https://github.com/azakhary/humanoit/tree/29ef3b4d429ff6211194d36fe369158e784d0e1c).

## Первая проба

Предлагается сделать короткую прядь вручную, вывести [Unreal groom · ABC](https://github.com/azakhary/humanoit/blob/29ef3b4d429ff6211194d36fe369158e784d0e1c/src/hair-studio/panel.js) и привязать к копии головы [Анны W](../anna/c1/ribs01/README.md) в отдельной сцене. [Экспортёр](https://github.com/azakhary/humanoit/blob/29ef3b4d429ff6211194d36fe369158e784d0e1c/src/hair-studio/alembicExport.ts) пишет кривые в сантиметрах, направляющие, группы, толщину и UV корней. Проверить ориентацию, масштаб и положение корней в фас и профиль, затем привязку при повороте головы и наклоне. Успех — прядь следует за головой без отрыва и проваливания, исходный персонаж остался без изменений. Для массовых персонажей отдельно оценить стоимость упрощённой причёски из полигональных лент GLB.

## Где ещё пригодится

- [Референсы](https://github.com/azakhary/humanoit/blob/29ef3b4d429ff6211194d36fe369158e784d0e1c/docs/reference-fit.md) и [подгонка по OBJ или GLB](https://github.com/azakhary/humanoit/blob/29ef3b4d429ff6211194d36fe369158e784d0e1c/scripts/qa/custom-mesh.mjs) дают способ сравнивать пропорции. Подгонка деформирует шаблон Epic. Сохранение нашей исходной сетки, DNA и мимики при таком переносе не предполагается.
- Для новой одежды [MCP](https://github.com/azakhary/humanoit/blob/29ef3b4d429ff6211194d36fe369158e784d0e1c/docs/browser-and-mcp.md) позволяет проверять швы, запускать расчёт драпировки и получать [растяжение и близость к телу по деталям выкройки](https://github.com/azakhary/humanoit/blob/29ef3b4d429ff6211194d36fe369158e784d0e1c/src/automation/garment-fit-protocol.js). Близость не выявляет пересечения. [Импорт готового GLB](https://github.com/azakhary/humanoit/blob/29ef3b4d429ff6211194d36fe369158e784d0e1c/src/wardrobe/import.js) подгоняет поверхность и очищает морфы. Такой импорт сам по себе не восстанавливает выкройки. Физика ткани в GLB не переносится. Посадку проверять на шаге и беге отдельно.
- Для NPC есть [игровой скелет](https://github.com/azakhary/humanoit/blob/29ef3b4d429ff6211194d36fe369158e784d0e1c/src/rig/game.js) с именами Mixamo. [Тест](https://github.com/azakhary/humanoit/blob/29ef3b4d429ff6211194d36fe369158e784d0e1c/tests/rig/game.test.mjs) ожидает 52 кости. Ещё нужны проверка переноса анимаций, замер геометрии и материалов на дистанции камеры.

## Перед запуском

[Установка](https://github.com/azakhary/humanoit/blob/29ef3b4d429ff6211194d36fe369158e784d0e1c/README.md) требует Chrome или Edge и локального Companion даже для веб-версии. Для запуска из исходников нужен Node.js 22.12+. [Windows x64](https://github.com/azakhary/humanoit/blob/29ef3b4d429ff6211194d36fe369158e784d0e1c/docs/companion.md) поддерживает пробу Warp CUDA для выкроек. Первый запуск провести в отдельной папке без платных ключей. Они хранятся локально в открытом JSON. Для Voice отдельно требуется отсутствующий в поставке face.bin.

[Условия Humanoit](https://github.com/azakhary/humanoit/blob/29ef3b4d429ff6211194d36fe369158e784d0e1c/LICENSES.md) разделяют оригинальный код MIT и контент. Для игровых материалов исключить генерацию причёсок по портрету через SAFE-Hair, доступную только для внутренних некоммерческих исследований. Перед публикацией проверить происхождение каждого ассета, [условия Epic](https://www.metahuman.com/license) и [состав экспорта](https://github.com/azakhary/humanoit/blob/29ef3b4d429ff6211194d36fe369158e784d0e1c/src/epic/export-terms.js). Файлы пакетов и экспортированные модели в публичный репозиторий не добавлялись.
