# Как повторить В2

Применять в новой рабочей папке. Обозначения ниже даны относительно корня опыта Trident14. Скрипты запускаются из папки исходников. Предыдущие модели и выдачи сохраняются. Нужны зависимости [полёта](../trident10/README.md) и [примерки](../trident12/README.md), Python с igl, OpenCV, SciPy и NumPy, Node с esbuild, Three 0.160, playwright-core, Chrome с WebGL 2, Blender 5.2.1 и FFmpeg. В PowerShell задать NODE_PATH, THREEDIR, ESB и CHROME_BIN. Python запускать с -I -B -X utf8. Для Blender нужны --background --factory-startup --disable-autoexec и --python-exit-code 1, аргументы скрипта передаются после --.

- Источники — Trident11.glb e585368a65d9, Trident11.blend d094d5649104, папка flight2 с model.json и тремя отчётами *4.json этой версии, готовая страница Trident13/index.html с В2. Для повторной сборки примерки использовать режим mineral. В разных реализациях WebGL шум материала может давать немного разные значения.
- Создать base. Передать reference.cjs страницу примерки и base. Для atlas.py передать исходный GLB, base и charts. Для bake.cjs передать страницу примерки, charts и bake. Для shell.py нужны исходный GLB, путь к flight2/model.json, base, charts, bake и model3.
- Открыть в фоновом Blender Trident11.blend и запустить studio.py с build, model3 и reopen. Повторно открыть model3/Trident14.blend в режиме read с теми же папками. Передать check.py исходную flight2, model3 и reopen. Файл копии привязан к вычисленной контрольной сумме GLB.
- Создать final и каталог выдачи. Для pack.cjs передать model3 и final.html. Перенести GLB, сцену, Readme.txt и страницу под именем index.html в выдачу. Для render.py открыть копию Blender и передать final/independent. Перенести Blender.png.
- Два запуска compare.cjs получают страницу примерки, новый GLB, каталог final/native или final/player и режим native или player соответственно. Оба каталога передать difference.py. Для plate.cjs нужны final/native и путь Comparison.png. Для bench.cjs указать исходный и новый полётные index.html, затем final/bench.
- Для show.cjs из Trident10 передать новую страницу, final/controls и check. Второй вызов с final/tactic и tactic. Для reel.cjs передать страницу, final/sheet и sheet. После проверки границ кадра перенести Preview.png и Strike.png. Затем запустить с final/film и film.
- Каждую последовательность %04d.jpg кодировать при 60 Гц через libx264, preset fast, CRF 15, yuv420p и faststart. Имена в выдаче Trident14.mp4 и Tactics.mp4. Для delivery.py передать media, final и выдачу. После проверки заменить media на seal. Архив в режиме seal создаётся один раз.

## Отдельная проба выдвижения

1. Создать sting. Передать sting.py папку model3, sting/b, каталог с cross.dll и флаг needle. Первые три пути также передать sweep.py. Режим без needle оставляет прежние веса для диагностики.
2. Передать pack.cjs папку model3, путь нового Sting/index.html и sting/b. Скопировать Sting.glb в Sting. Проверить страницу через show.cjs в режиме check с каталогом sting/controls.
3. Открыть исходный Trident11.blend с аргументами studio.py build, model3, sting/read и sting/b. Повторно открыть новый Sting.blend с read. Проверить через check.py sting, model3, sting/b и sting/read. Перенести сцену в Sting.
4. Для pair.cjs передать страницу Trident14, страницу пробы, новую папку и режим sheet. После просмотра повторить с папкой sting/film в режиме film. Кодировать как выше в Sting/Sting.mp4. Скопировать macro56.png в Extension.png и contact56.png в Contact.png.
5. Для direction.py передать выдачу Trident14 и sting/direction.json. Для direction.cjs — страницу Trident14, этот JSON и sting/Direction.png. Перенести схему и Sting.txt в Sting. Передать confirm.py папку sting и выдачу Trident14. После проверки добавить третий аргумент seal.

Контрольные данные на ПК находятся в C:/Polyana/_work/Ustye/M4/Trident14. Для продолжения использовать model3, reopen/verified.json, final/verified.json, final/media.json, final/native, final/player, final/bench, sting/b, sting/read/verified.json и sting/verified.json. Промежуточные кадры для следующего монтажа снимать заново.
