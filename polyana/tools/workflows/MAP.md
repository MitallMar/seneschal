# Карта работ «Сенешаля»

[Как пользоваться и что можно объединить](README.md) · [Ветки проекта](../../../NAVIGATION.md)

Переходы по задаче, без обязательной очереди. В каждой карточке первым указан профильный источник. Ключевые слова помогают найти карточку по названию опыта.

- Существо → [Замысел](#anatomy) → [Семейство](#family) → [Движение](#transfer) → [Опоры](#action) → [Godot](#glb)
- Снаряжение → [Тело](#body) → [Посадка](#fit) → [Что повторить](#recheck) → [Действие](#action) → [Кадр](#camera)
- Лабиринт → [Замысел](#design) → [Карта](#layers) → [Рельеф](#stone) → [Маршрут](#party) → [Сценарий](#game)
- Персонаж UE → [Сборка](#anna) → [Перенос](#fbx) → [Редактор](#ue) → [Лес](#forest) → [Кадр](#camera)

## Производство

<a id="asset"></a>
### Найти основу и версию в DI

- Взять — Назначение, форма, нужный файл или ID.
- Передать — Полный DI с ревизией и ролью файла, происхождение, хеш, статус автора.
- Проверить — Перед переносом сверь состав в карточке. Выбор основной версии и предварительное одобрение ведутся раздельно.
- Открыть — [library](../../ustye/library/README.md) · [library/INDEX](../../ustye/library/INDEX.md) · [DI-0005.json](../../ustye/library/catalog/DI-0005.json) · [ART-LIST](../../ustye/ART-LIST.md) · [dolya-art](../../codex-skills/packages/dolya-art/SKILL.md)
- Дальше — [Найти готовую деталь DT](#parts) · [Описать новое существо до рисунка](#anatomy) · [Выбрать стандартное тело и риг](#body) · [Принять GLB в Godot и показать сборку](#glb)
- Поиск — библиотека ассетов DI-0005 Перевозчик current preliminary ревизия

<a id="views"></a>
### Получить виды по рисунку

- Взять — Облик и разрешённые ракурсы с одной и той же формой.
- Передать — Согласованный комплект для реконструкции и отметки о расхождениях.
- Проверить — Стороны, пропорции, выступы и скрытые детали. При несовпадении сначала исправить виды.
- Открыть — [comfy/REFERENCE_TO_VIEWS](../../comfy/REFERENCE_TO_VIEWS.md) · [comfy/klein_mv](../../comfy/klein_mv/README.md) · [TRIAL](../../comfy/klein_mv/TRIAL.md) · [gear02](../../comfy/klein_mv/gear02/README.md) · [dolya-art](../../codex-skills/packages/dolya-art/SKILL.md)
- Дальше — [Восстановить 3D по изображениям](#mesh)
- Поиск — ракурсы референс художника Klein проекции виды

<a id="mesh"></a>
### Восстановить 3D по изображениям

- Взять — Проверенные исходные рисунки, граф и задача на конкретный объект.
- Передать — Пробная сетка с источниками, масштабом и перечнем ручных исправлений.
- Проверить — До запуска сверить локальный граф. Сравнить силуэт и толщину со всех видов. Результат одной реконструкции не переносится на другой объект.
- Открыть — [comfy/IMAGE_TO_3D](../../comfy/IMAGE_TO_3D.md) · [pixal02](../../comfy/klein_mv/pixal02/README.md) · [comfy/pixal_kryazh](../../comfy/pixal_kryazh/README.md) · [comfy/pixal_orc](../../comfy/pixal_orc/README.md) · [dolya-art](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/dolya-art/README.md) · [dolya-art](../../codex-skills/packages/dolya-art/SKILL.md)
- Дальше — [Собрать форму процедурно](#surface) · [Выбрать стандартное тело и риг](#body) · [Принять GLB в Godot и показать сборку](#glb)
- Поиск — Pixal3D Multi-View Tripo ComfyUI генератор 3D сетка

<a id="surface"></a>
### Собрать форму процедурно

- Взять — Заданные мерки, опорные точки, назначение поверхности.
- Передать — Исходник формы, версия сетки, масштаб и виды для сравнения.
- Проверить — Статическая форма ещё не проверена на деформациях. Сохранить исходник до перепостроения сетки.
- Открыть — [sdf-kit](../../sdf-kit/README.md) · [tools/vesper1390](../../tools/vesper1390/README.md) · [toad](../../toad/README.md) · [orc/m03](../../orc/m03/README.md) · [orc/m04/RESULT](../../orc/m04/RESULT.md) · [orc/m05](../../orc/m05/README.md) · [character-experiment](../../codex-skills/packages/character-experiment/SKILL.md)
- Дальше — [Выбрать стандартное тело и риг](#body) · [Построить двор или сооружение](#props) · [Принять GLB в Godot и показать сборку](#glb)
- Поиск — SDF скульптура орк Vesper 1390 Sculta голова жаба

<a id="body"></a>
### Выбрать стандартное тело и риг

- Взять — Вид и пол, DI тела, поза, скелет, сетка и веса.
- Передать — Фиксированная версия тела и рига для серии примерок.
- Проверить — В Rig01 шесть профилей. Для нового профиля, включая будущих иссаров, сначала подтвердить геометрию и оси. Не создавать редактор физиологии.
- Открыть — [rig01](../../ustye/rig01/README.md) · [rig01/REVIEW](../../ustye/rig01/REVIEW.md) · [outfit01](../../ustye/outfit01/README.md) · [shift26](../../ustye/shift26/README.md) · [dolya-art](../../codex-skills/packages/dolya-art/SKILL.md) · [equipment-workshop](../../codex-skills/packages/equipment-workshop/SKILL.md)
- Дальше — [Одеть персонажа и проверить посадку](#fit) · [Проверить действие с нагрузкой и опорами](#action)
- Поиск — профили тел орк сайвы люди иссары мужчина женщина Rig01 скелет гуманоид

<a id="parts"></a>
### Найти готовую деталь DT

- Взять — Задача вещи и ориентир по форме.
- Передать — DT, происхождение детали, размер и место крепления в рецепте.
- Проверить — Проверить масштаб и совместимость стыка. DT указывает на деталь, DI адресует ассет и версию.
- Открыть — [equipment01/STOCK](../../ustye/equipment01/STOCK.md) · [arms-atlas](../../ustye/arms-atlas/README.md) · [gearparts01](../../ustye/gearparts01/README.md) · [workshop04](../../ustye/workshop04/README.md) · [equipment-workshop](../../codex-skills/packages/equipment-workshop/SKILL.md)
- Дальше — [Изготовить оружие или щит](#craft)
- Поиск — общая библиотека деталей рукоять DT-0001 щит крепёж накладка атлас

<a id="craft"></a>
### Изготовить оружие или щит

- Взять — Рецепт, выбранные детали и размеры кисти или крепления.
- Передать — Новая сборка, ведомость узлов, рецепт и рабочая ревизия.
- Проверить — Сверить хват, ориентацию, габарит и восстановление по рецепту. Исторические конструкторы сохранять вместе с исходным опытом.
- Открыть — [equipment01](../../ustye/equipment01/README.md) · [axe01](../../ustye/axe01/README.md) · [hammer01](../../ustye/hammer01/README.md) · [sword01](../../ustye/sword01/README.md) · [shield01](../../ustye/shield01/README.md) · [workshop02](../../ustye/workshop02/README.md) · [workshop03](../../ustye/workshop03/README.md) · [workshop04](../../ustye/workshop04/README.md) · [slayer28](../../ustye/slayer28/README.md) · [equipment-workshop](../../codex-skills/packages/equipment-workshop/SKILL.md)
- Дальше — [Одеть персонажа и проверить посадку](#fit) · [Найти основу и версию в DI](#asset)
- Поиск — Sculta молот E31 топор E05 Скопа E28 щит Плетень конструктор меч

<a id="fit"></a>
### Одеть персонажа и проверить посадку

- Взять — Закреплённая версия тела, предмет, слои, поза, соседние вещи.
- Передать — Карточки предмета и комплекта, места контактов и версии снаряжения.
- Проверить — Отдельно оценить видимость и геометрию. Проверить обе стороны и соседние фазы. После изменения выбрать повторные проверки.
- Открыть — [equipment01/RECORDS](../../ustye/equipment01/RECORDS.md) · [gear26/AUTOFIT](../../ustye/gear26/AUTOFIT.md) · [gear26](../../ustye/gear26/README.md) · [outfit01](../../ustye/outfit01/README.md) · [bracer01](../../ustye/bracer01/README.md) · [bracer02](../../ustye/bracer02/README.md) · [bracer03](../../ustye/bracer03/README.md) · [greaves01](../../ustye/greaves01/README.md) · [rig01/AB01](../../ustye/rig01/AB01.md) · [gear26/AB01](../../ustye/gear26/AB01.md) · [equipment-workshop](../../codex-skills/packages/equipment-workshop/SKILL.md) · [character-visual-qa](../../codex-skills/packages/character-visual-qa/SKILL.md)
- Дальше — [Выбрать проверки после правки комплекта](#recheck) · [Проверить действие с нагрузкой и опорами](#action) · [Восстановить ракурс и локализовать дефект](#camera)
- Поиск — примерка одежды наруч наруча орк орка броня доспех E18 поножи EQ14 куртка Outfit01 пересечения посадка снаряжения

<a id="recheck"></a>
### Выбрать проверки после правки комплекта

- Взять — Два состава комплекта, изменённый фактор и подтверждения предыдущих измерений.
- Передать — Раздельные списки повторов, зачтённых проверок и недостающих протоколов.
- Проверить — Старый сигнал определяет место осмотра. Засчитывать результат можно только при совпадении зависимостей и доказательства.
- Открыть — [motion01/field/PLANNER](../../ustye/motion01/field/PLANNER.md) · [motion01/field](../../ustye/motion01/field/README.md) · [equipment01/RECORDS](../../ustye/equipment01/RECORDS.md) · [equipment-workshop](../../codex-skills/packages/equipment-workshop/SKILL.md) · [motion-validation](../../codex-skills/packages/motion-validation/SKILL.md)
- Дальше — [Проверить действие с нагрузкой и опорами](#action) · [Спланировать сравнение и оценить исправление](#trial)
- Поиск — повторная проверка изменили крой отделка зависимости планировщик recheck

## Существа и движение

<a id="anatomy"></a>
### Описать новое существо до рисунка

- Взять — Задача встречи, среда, способ передвижения и главное действие.
- Передать — Карточка тела и действия для художника, после выбора силуэта проверка жеста на грубом объёме.
- Проверить — Сначала найти открытое решение. Кузнец остаётся предложением. Серию анимаций начинать после проверки механики тела.
- Открыть — [creature-design](../../ustye/creature-design/README.md) · [creature-design/K05](../../ustye/creature-design/K05.md) · [FAUNA-I-III](../../ustye/FAUNA-I-III.md) · [creatures02](../../ustye/creatures02/README.md) · [kryazh04](../../ustye/kryazh04/README.md) · [creature-workshop](../../codex-skills/packages/creature-workshop/SKILL.md) · [dolya-art](../../codex-skills/packages/dolya-art/SKILL.md)
- Дальше — [Получить виды по рисунку](#views) · [Собрать родственника и проверить риг](#family)
- Поиск — монстр Кузнец K05 биология кинематика концепт анатомия силуэт жест

<a id="family"></a>
### Собрать родственника и проверить риг

- Взять — Карточка формы, выбранный объём, роли конечностей и рабочие точки.
- Передать — Сопоставление костей и опор, мерки, оси, ограничения и пробное действие на новом теле.
- Проверить — При другой анатомии описать топологию заново. Совпадение названий костей не гарантирует совпадения движений.
- Открыть — [motion01/family](../../ustye/motion01/family/README.md) · [FAMILY](../../ustye/workshop/kinematics/FAMILY.md) · [workshop/kinematics](../../ustye/workshop/kinematics/README.md) · [creatures01](../../ustye/creatures01/README.md) · [creatures02](../../ustye/creatures02/README.md) · [kryazh04](../../ustye/kryazh04/README.md) · [hound01](../../ustye/hound01/README.md) · [matron01](../../ustye/matron01/README.md) · [flanker01](../../ustye/flanker01/README.md) · [kosohod01](../../ustye/kosohod01/README.md) · [borzye01](../../ustye/borzye01/README.md) · [creature-workshop](../../codex-skills/packages/creature-workshop/SKILL.md) · [dolya-art](../../codex-skills/packages/dolya-art/SKILL.md)
- Дальше — [Получить движение из видео](#mocap) · [Перенести или поправить движение](#transfer) · [Сравнить окраску и поверхность зверя](#look) · [Проверить сохранность модели Blender](#integrity)
- Поиск — семейство Борзые Косоходы Лобачи Кряж Гончая скелет риг оси веса

<a id="look"></a>
### Сравнить окраску и поверхность зверя

- Взять — Выбранная модель, две версии материала, контрольная поза и свет.
- Передать — Пара кадров и движений с одинаковыми условиями, решение автора отдельно.
- Проверить — Проверить сохранность формы и читаемость в движении. Повторный монтаж одного материала не расширяет выборку.
- Открыть — [houndlook01](../../ustye/houndlook01/README.md) · [houndmix01](../../ustye/houndmix01/README.md) · [borzye01](../../ustye/borzye01/README.md) · [hound01/30-surface/source](../../ustye/hound01/30-surface/source/README.md) · [creature-workshop](../../codex-skills/packages/creature-workshop/SKILL.md) · [character-visual-qa](../../codex-skills/packages/character-visual-qa/SKILL.md)
- Дальше — [Восстановить ракурс и локализовать дефект](#camera) · [Проверить сравнительный ролик](#video) · [Принять GLB в Godot и показать сборку](#glb)
- Поиск — материалы Борзые окраска В+ Гончая смешанный материал

<a id="mocap"></a>
### Получить движение из видео

- Взять — Известная форма и риг, синхронные виды, калибровка и контроль видимости.
- Передать — Наблюдения, доверие к меткам, восстановленные позы и интервалы без надёжной опоры.
- Проверить — Сверить стороны, проекцию, опоры и рабочую точку. Синтетическая запись известного рига не доказывает перенос на произвольное видео.
- Открыть — [workshop/mocap04](../../ustye/workshop/mocap04/README.md) · [workshop/mocap03/HANDOFF](../../ustye/workshop/mocap03/HANDOFF.md) · [workshop/mocap02](../../ustye/workshop/mocap02/README.md) · [workshop/mocap01](../../ustye/workshop/mocap01/README.md) · [workshop/video-rig](../../ustye/workshop/video-rig/README.md) · [creature-workshop](../../codex-skills/packages/creature-workshop/SKILL.md)
- Дальше — [Перенести или поправить движение](#transfer) · [Проверить действие с нагрузкой и опорами](#action) · [Восстановить ракурс и локализовать дефект](#camera)
- Поиск — мокап мокапа MoCap MoCap04 Косоходов Борзых видео захват окклюзия метки решатель Video2Rig

<a id="transfer"></a>
### Перенести или поправить движение

- Взять — Полный адрес исходного клипа, роли, целевой профиль и окна опор.
- Передать — Версия клипа, события, траектория корня и диапазон изменений по фазам.
- Проверить — Пересчитать опоры, оси и пределы для целевой формы. Клип, выделенная фаза и связка считаются отдельно.
- Открыть — [motion01/family](../../ustye/motion01/family/README.md) · [stride01](../../ustye/stride01/README.md) · [carriers01](../../ustye/carriers01/README.md) · [roll01](../../ustye/roll01/README.md) · [roll01/TRANSFER](../../ustye/roll01/TRANSFER.md) · [houndrun01](../../ustye/houndrun01/README.md) · [houndturn01](../../ustye/houndturn01/README.md) · [houndturn02](../../ustye/houndturn02/README.md) · [houndwrist01](../../ustye/houndwrist01/README.md) · [houndwrist02](../../ustye/houndwrist02/README.md) · [borzye](../../ustye/workshop/kinematics/borzye/README.md) · [creature-workshop](../../codex-skills/packages/creature-workshop/SKILL.md) · [motion-validation](../../codex-skills/packages/motion-validation/SKILL.md)
- Дальше — [Проверить действие с нагрузкой и опорами](#action) · [Принять GLB в Godot и показать сборку](#glb) · [Проверить сохранность модели Blender](#integrity)
- Поиск — перенос движения движений ретаргет анимация анимации Перевозчик Косоходы Косоходов stride01 К02 K02 Перевозчика Гончая прыжок кисть вынос перекат

<a id="integrity"></a>
### Проверить сохранность модели Blender

- Взять — Две версии .blend, SHA-256 исходника и точный список разрешённых изменений вращения по клипу, кости и времени.
- Передать — Список изменений за пределами плана и результаты независимой проверки целевого движения.
- Проверить — Без плана все кривые защищены. Сигнал SCOPE_ONLY подтверждает только границы правки. Сравнить правильность вращений с эталоном и опоры в действии.
- Открыть — [model-check](../../tools/model-check/README.md) · [houndrun01](../../ustye/houndrun01/README.md) · [houndturn02](../../ustye/houndturn02/README.md) · [stride01](../../ustye/stride01/README.md)
- Дальше — [Проверить действие с нагрузкой и опорами](#action) · [Принять GLB в Godot и показать сборку](#glb)
- Поиск — контроль сохранности моделей сетки рига скелета UV веса вершин защита клипов соседние ключи кости повреждения анимаций

<a id="action"></a>
### Проверить действие с нагрузкой и опорами

- Взять — Точная версия тела, движения, поверхности и комплекта. По возможности контрольная версия.
- Передать — Пары поверхностей, стороны, время сбоя, рабочая точка и кадр для разбора.
- Проверить — Motion01 применять для совместимых выгрузок. Для другого строения выбрать прямую проверку. Контакт сам по себе не доказывает видимый дефект.
- Открыть — [motion01](../../ustye/motion01/README.md) · [motion01/field](../../ustye/motion01/field/README.md) · [greaves01/climb](../../ustye/greaves01/climb/README.md) · [roll01/SPRING](../../ustye/roll01/SPRING.md) · [LABS-28](../../ustye/LABS-28.md) · [motion-validation](../../codex-skills/packages/motion-validation/SKILL.md) · [ustye-checks](../../codex-skills/packages/ustye-checks/SKILL.md)
- Дальше — [Восстановить ракурс и локализовать дефект](#camera) · [Принять GLB в Godot и показать сборку](#glb)
- Поиск — подъём уступ ClimbGear рукав пояс контакт лапа скольжение опоры Motion01

<a id="glb"></a>
### Принять GLB в Godot и показать сборку

- Взять — Файл выдачи и его хеш, профиль модели, клип и ожидаемые события.
- Передать — Отчёт по реальному импорту, инвентарю и воспроизведению, отдельно витрина.
- Проверить — Проверить стыки, путь корня и поверхность в целевом окружении. Витрина на месте не подтверждает движение в игре. Для Устья звук Dummy.
- Открыть — [workshop](../../ustye/workshop/README.md) · [workshop/RESULT-01](../../ustye/workshop/RESULT-01.md) · [phone01](../../ustye/phone01/README.md) · [ART-I-PRODUCTION](../../ustye/ART-I-PRODUCTION.md) · [dolya-art/import01](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/dolya-art/import01/README.md) · [dolya-art](../../codex-skills/packages/dolya-art/SKILL.md) · [ustye-checks](../../codex-skills/packages/ustye-checks/SKILL.md)
- Дальше — [Восстановить ракурс и локализовать дефект](#camera) · [Проверить сравнительный ролик](#video) · [Проверить игровой сценарий и интерфейс](#game) · [Передать результат и продолжить работу](#handoff)
- Поиск — экспорт импорт GLB Godot приёмка стенд бестиарий телефон просмотр Workshop01

## Мир и игра

<a id="design"></a>
### Сверить замысел и план прототипа

- Взять — Вопрос автора, последняя договорённость и затрагиваемые системы.
- Передать — Согласованное правило, открытые вопросы и минимальная проверка для прототипа.
- Проверить — Отделять решение от предложения и старого автономного опыта. Проверить последствия для соседних механик.
- Открыть — [START](../../ustye/START.md) · [GDD](../../ustye/GDD.md) · [GDD-DISCUSSIONS](../../ustye/GDD-DISCUSSIONS.md) · [PROTOTYPE-ARCHITECTURE](../../ustye/PROTOTYPE-ARCHITECTURE.md) · [PROTOTYPE-REUSE](../../ustye/PROTOTYPE-REUSE.md) · [PROTOTYPE-TECH-RISKS](../../ustye/PROTOTYPE-TECH-RISKS.md) · [NAVIGATION](../../../NAVIGATION.md)
- Дальше — [Построить карту лабиринта и проверить пути](#layers) · [Связать ресурсы, отряды и экономику](#economy) · [Проверить игровой сценарий и интерфейс](#game)
- Поиск — ГДД Доля искателя Устье архитектура механики канон П01

<a id="layers"></a>
### Построить карту лабиринта и проверить пути

- Взять — Версия генератора, зерно, границы участка или целого яруса и правила проходимости.
- Передать — Исходная раскладка, журнал исправлений и отдельные результаты трассировки до и после.
- Проверить — Эксперимент. Разделить участки и ярусы, разные раскладки и повторы, генерацию и исправления. Перепроверить путь по фактической поверхности.
- Открыть — [dolya-lab/TRACE](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/dolya-lab/TRACE.md) · [dolya-lab/LAYERS](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/dolya-lab/LAYERS.md) · [dolya-lab](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/dolya-lab/README.md) · [route-lab](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/route-lab/README.md) · [route-lab/02](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/route-lab/02/README.md) · [dolya-3d/CONFLUENCE](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/dolya-3d/CONFLUENCE.md) · [audit](../../ustye/audit/README.md) · [ustye-checks](../../codex-skills/packages/ustye-checks/SKILL.md)
- Дальше — [Превратить карту в игровой рельеф](#stone) · [Проверить маршрут и движение отряда](#party)
- Поиск — генератор путей генерация карт лабиринт ярус раскладка рельеф трассировка route-lab

<a id="stone"></a>
### Превратить карту в игровой рельеф

- Взять — Выбранный участок, идентификаторы проходов, профиль породы и вода.
- Передать — Собранный фрагмент, материал, масштабы и контрольный проход.
- Проверить — Сверить коллизии и узкий обход в движке. Один берег не подтверждает работоспособность всего яруса.
- Открыть — [mapstone01](../../ustye/mapstone01/README.md) · [strata01](../../ustye/strata01/README.md) · [geology01](../../ustye/geology01/README.md) · [geology02](../../ustye/geology02/README.md) · [speleology01](../../ustye/speleology01/README.md) · [dolya-3d](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/dolya-3d/README.md) · [dolya-art](../../codex-skills/packages/dolya-art/SKILL.md) · [ustye-checks](../../codex-skills/packages/ustye-checks/SKILL.md)
- Дальше — [Построить двор или сооружение](#props) · [Проверить маршрут и движение отряда](#party)
- Поиск — геология камень порода жила Strata берег пещера Каменный затон спелеология

<a id="props"></a>
### Построить двор или сооружение

- Взять — Назначение, эпоха, масштаб, проходы и модульные детали.
- Передать — Редактируемые части, сборка, материалы, точки обзора и проходы.
- Проверить — Проверить повторяемые стыки, дальний силуэт и коллизии. Для Устья отдельно сверить художественное направление и выпуск в игру.
- Открыть — [outpost01](../../ustye/outpost01/README.md) · [oldyard01](../../ustye/oldyard01/README.md) · [oldyard02](../../ustye/oldyard02/README.md) · [guildyard01](../../ustye/guildyard01/README.md) · [ART-I-SHIFT](../../ustye/ART-I-SHIFT.md) · [zamok/mill](https://github.com/MitallMar/seneschal/blob/6bec78f87ed309c46cbf436451e013d631d12fde/zamok/mill/README.md) · [environment-art-pipeline](../../codex-skills/packages/environment-art-pipeline/SKILL.md) · [dolya-art](../../codex-skills/packages/dolya-art/SKILL.md)
- Дальше — [Сравнить сжатие и стоимость окружения](#textures) · [Принять GLB в Godot и показать сборку](#glb) · [Проверить сцену и автоматизацию UE 5.9](#ue)
- Поиск — архитектура окружение мебель реквизит руины Немая застава XV Старый двор мельница

<a id="textures"></a>
### Сравнить сжатие и стоимость окружения

- Взять — Один набор текстур, одинаковая сцена, целевое устройство и штатный режим.
- Передать — Замеры памяти, времени и качества с версией режима и устройства.
- Проверить — Аппаратная доступность отдельно от выгоды в Godot. Сравнить одинаковый обзор, прогрев и качество.
- Открыть — [TEXTURE-COMPRESSION](../../ustye/TEXTURE-COMPRESSION.md) · [yard40](../../ustye/yard40/README.md) · [yardntc01](../../ustye/yardntc01/README.md) · [yardntc02](../../ustye/yardntc02/README.md) · [yardntc03](../../ustye/yardntc03/README.md) · [ustye-checks](../../codex-skills/packages/ustye-checks/SKILL.md)
- Дальше — [Спланировать сравнение и оценить исправление](#trial) · [Проверить игровой сценарий и интерфейс](#game)
- Поиск — текстуры NTC Vulkan VRAM 40 зданий производительность

<a id="party"></a>
### Проверить маршрут и движение отряда

- Взять — Проходимая поверхность, старт, приказ, состав и сценарий ввода.
- Передать — Трасса, факт прибытия каждого героя, расхождения в пути и застревания.
- Проверить — Проверить границы клеток, тесный проход и смену приказа. Автономный стенд не подтверждает текущее управление.
- Открыть — [dolya-3d/MARCH](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/dolya-3d/MARCH.md) · [stress05/auto](https://github.com/MitallMar/seneschal/blob/65a7911bdd8b92417859a934b980150bc478f4d9/stress05/auto/README.md) · [PROTOTYPE-REUSE](../../ustye/PROTOTYPE-REUSE.md) · [NAVIGATION](../../../NAVIGATION.md) · [ustye-checks](../../codex-skills/packages/ustye-checks/SKILL.md)
- Дальше — [Проверить игровой сценарий и интерфейс](#game) · [Спланировать сравнение и оценить исправление](#trial)
- Поиск — Cavern05 марш путь группы рамочное выделение застревание march движение героев

<a id="economy"></a>
### Связать ресурсы, отряды и экономику

- Взять — Сценарий мира, запас, конкуренты, состояние отряда и бюджет времени.
- Передать — Сопоставимые партии, траты времени и предметов, изменения состояния мира.
- Проверить — Сверить последствия для лечения, припасов, возврата и сведений игрока. Семь архивных веток разобраны в обзоре. Переносить только нужный расчёт.
- Открыть — [REVIEW-20](../../ustye/REVIEW-20.md) · [audit](../../ustye/audit/README.md) · [resource-lab](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/resource-lab/README.md) · [dolya/economy06](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/dolya/economy06/README.md) · [dolya/world](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/dolya/world/README.md) · [world-perf](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/world-perf/README.md) · [NAVIGATION](../../../NAVIGATION.md) · [ustye-checks](../../codex-skills/packages/ustye-checks/SKILL.md)
- Дальше — [Спланировать сравнение и оценить исправление](#trial) · [Проверить игровой сценарий и интерфейс](#game)
- Поиск — мир экономика добыча ресурсы фоновый бой цена глубины профессии u19

<a id="game"></a>
### Проверить игровой сценарий и интерфейс

- Взять — Версия прототипа, состояние игрока, команда, видимый ожидаемый результат.
- Передать — Отчёт со сценарием действий, итоговым состоянием и фактом отображения.
- Проверить — Разделить прямой вызов, реальный ввод и видимый эффект. Для практических задач Устья открыть профильные проверки и беречь сохранения.
- Открыть — [PROTOTYPE-REUSE](../../ustye/PROTOTYPE-REUSE.md) · [audit](../../ustye/audit/README.md) · [dolya-action](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/dolya-action/README.md) · [dolya-action/wick-tactics](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/dolya-action/wick-tactics/README.md) · [dolya-ux](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/dolya-ux/README.md) · [dolya](https://github.com/MitallMar/seneschal/blob/df1f854c7d65cbf9dd95b03d19bc9bb8277ccba2/dolya/README.md) · [ustye-checks](../../codex-skills/packages/ustye-checks/SKILL.md)
- Дальше — [Восстановить ракурс и локализовать дефект](#camera) · [Спланировать сравнение и оценить исправление](#trial) · [Передать результат и продолжить работу](#handoff)
- Поиск — Action01 Старое озеро интерфейс UX прототип игра тактика управление

## Персонажи и Unreal

<a id="anna"></a>
### Изменить персонажа MetaHuman

- Взять — Текущая карточка, версия лица и тела, одобренные черты и контроль выражений.
- Передать — Копия сборки, ревизия изменения и парные кадры эталонной мимики.
- Проверить — Сверить сохранность черт и крайние выражения. Работа с Анной на паузе, наличие маршрута не запускает испытаний.
- Открыть — [STATE](../../anna/c1/STATE.md) · [Анна C1](../../anna/c1/README.md) · [chin01](../../anna/c1/chin01/README.md) · [body01](../../anna/c1/body01/README.md) · [hair12](../../anna/c1/hair12/README.md) · [TRAIT](../../anna/c1/TRAIT.md) · [UE59](../../anna/c1/UE59.md) · [metahuman-development](../../codex-skills/packages/metahuman-development/SKILL.md) · [character-experiment](../../codex-skills/packages/character-experiment/SKILL.md) · [character-visual-qa](../../codex-skills/packages/character-visual-qa/SKILL.md)
- Дальше — [Проверить перенос из Blender в Unreal](#fbx) · [Проверить одежду на изменяемом персонаже](#wardrobe) · [Восстановить ракурс и локализовать дефект](#camera)
- Поиск — Анна C1 голова кожа подбородок волосы тело DNA морф мимика

<a id="wardrobe"></a>
### Проверить одежду на изменяемом персонаже

- Взять — Тело и его морф, одежда, веса, контрольная поза и движение.
- Передать — Сопоставимые замеры зазоров, видимости, деформации и сохранности движения.
- Проверить — Полевые C и D закрыты на E37 и E18. Выигрыш в итоговой правке не установлен. Для стандартного тела Устья перейти к его карточке посадки.
- Открыть — [wardrobe01](../../anna/c1/wardrobe01/README.md) · [wardrobe01/fit01](../../anna/c1/wardrobe01/fit01/README.md) · [wardrobe01/slim01](../../anna/c1/wardrobe01/slim01/README.md) · [FITTING](../../codex-skills/experience/FITTING.md) · [gear26/AB01](../../ustye/gear26/AB01.md) · [rig01/AB01](../../ustye/rig01/AB01.md) · [character-experiment](../../codex-skills/packages/character-experiment/SKILL.md) · [character-visual-qa](../../codex-skills/packages/character-visual-qa/SKILL.md)
- Дальше — [Проверить перенос из Blender в Unreal](#fbx) · [Одеть персонажа и проверить посадку](#fit) · [Восстановить ракурс и локализовать дефект](#camera)
- Поиск — Анна примерка куртка гардероб морф маска посадка C1 AB01

<a id="fbx"></a>
### Проверить перенос из Blender в Unreal

- Взять — Две сетки и соответствие вершин, оси, единицы, риг и LOD.
- Передать — Проверка соответствия геометрии, весов, силуэта и движения в целевой сборке.
- Проверить — До переноса подтвердить соответствие индексов или построить привязку. Сверить импорт в редакторе и контрольную деформацию.
- Открыть — [chin01/ue](../../anna/c1/chin01/ue/README.md) · [hair12/ue](../../anna/c1/hair12/ue/README.md) · [wardrobe01/rig01](../../anna/c1/wardrobe01/rig01/README.md) · [blender-unreal-pipeline](../../codex-skills/packages/blender-unreal-pipeline/SKILL.md)
- Дальше — [Проверить сцену и автоматизацию UE 5.9](#ue) · [Восстановить ракурс и локализовать дефект](#camera)
- Поиск — FBX LOD топология вершины деформация единицы UV нормали

<a id="ue"></a>
### Проверить сцену и автоматизацию UE 5.9

- Взять — Версия движка, ожидаемый проект и карта, проверяемая копия и границы записи.
- Передать — Проверенный результат в нужном редакторе и подтверждение сохранения при необходимости.
- Проверить — Сверить проект и процесс, фактическое состояние игры, отдельный запуск или повторное открытие по риску.
- Открыть — [research/polyana59/MIGRATION](https://github.com/MitallMar/seneschal/blob/6bec78f87ed309c46cbf436451e013d631d12fde/research/polyana59/MIGRATION.md) · [research/polyana59](https://github.com/MitallMar/seneschal/blob/6bec78f87ed309c46cbf436451e013d631d12fde/research/polyana59/README.md) · [forest01](../../anna/c1/forest01/README.md) · [seneschal-tools](../../codex-skills/packages/seneschal-tools/SKILL.md) · [unreal-editor-automation](../../codex-skills/packages/unreal-editor-automation/SKILL.md)
- Дальше — [Проверить свет и нагрузку Великого Леса](#forest) · [Восстановить ракурс и локализовать дефект](#camera) · [Передать результат и продолжить работу](#handoff)
- Поиск — Unreal Editor MCP Blueprint PIE AnimBP команда сохранение импорт

<a id="forest"></a>
### Проверить свет и нагрузку Великого Леса

- Взять — Карта, профиль, камера, устройство, прогрев и одна изменяемая настройка.
- Передать — Сопоставимые проходы с замерами времени кадра и изображениями.
- Проверить — Проверить в целевой сцене и выбранном режиме. Выигрыш из отдельного полигона не считать выигрышем в лесу.
- Открыть — [profiles59](https://github.com/MitallMar/seneschal/blob/6bec78f87ed309c46cbf436451e013d631d12fde/polyana/great-forest/profiles59/README.md) · [grass59](https://github.com/MitallMar/seneschal/blob/6bec78f87ed309c46cbf436451e013d631d12fde/polyana/great-forest/grass59/README.md) · [wind59](https://github.com/MitallMar/seneschal/blob/6bec78f87ed309c46cbf436451e013d631d12fde/polyana/great-forest/wind59/README.md) · [skinning59](https://github.com/MitallMar/seneschal/blob/6bec78f87ed309c46cbf436451e013d631d12fde/polyana/great-forest/skinning59/README.md) · [fire59](https://github.com/MitallMar/seneschal/blob/6bec78f87ed309c46cbf436451e013d631d12fde/polyana/great-forest/fire59/README.md) · [VSM59](https://github.com/MitallMar/seneschal/blob/6bec78f87ed309c46cbf436451e013d631d12fde/polyana/great-forest/VSM59.md) · [seneschal-tools](../../codex-skills/packages/seneschal-tools/SKILL.md)
- Дальше — [Восстановить ракурс и локализовать дефект](#camera) · [Спланировать сравнение и оценить исправление](#trial)
- Поиск — Forest59 трава ветер свет костёр пламя тени производительность skinning

<a id="voice"></a>
### Разобрать звук и голос персонажа

- Взять — Текст, источник, допустимое использование и версия звучания.
- Передать — Идентификаторы исходника, варианта и контекста прослушивания.
- Проверить — Сверить разборчивость и уровень в целевой сцене. Происхождение фонового звука и воспроизводимость голосовой пробы проверять отдельно.
- Открыть — [anna/voice](../../anna/voice/README.md) · [anna/voice/pilot01](../../anna/voice/pilot01/README.md) · [VOICE_RU](../../anna/c1/VOICE_RU.md) · [audio](../../audio/README.md)
- Дальше — [Спланировать сравнение и оценить исправление](#trial) · [Передать результат и продолжить работу](#handoff)
- Поиск — аудио озвучка голос Анны речь реплика звуки Полянки

## Общие инструменты

<a id="camera"></a>
### Восстановить ракурс и локализовать дефект

- Взять — Исходный PNG с паспортом, версия сцены, время и координаты дефекта.
- Передать — Проверенная пара, проекция или луч, сравнение ракурса и пикселей.
- Проверить — Для глубины нужна геометрия. Стенд статический. В UE проверен отдельный SceneCapture2D. Повторять на копии.
- Открыть — [tools/capture01](../../tools/capture01/README.md) · [character-visual-qa](../../codex-skills/packages/character-visual-qa/SKILL.md)
- Дальше — [Проверить сравнительный ролик](#video) · [Спланировать сравнение и оценить исправление](#trial) · [Передать результат и продолжить работу](#handoff)
- Поиск — камера камеры Capture01 кадр пиксель PNG ракурс ракурса восстановление сравнение проекция

<a id="video"></a>
### Проверить сравнительный ролик

- Взять — Исходные кадры, план съёмки, соответствующая разметка областей и оба MP4 одной серии.
- Передать — Измерения по фильму, номер сигнала и проверенный фрагмент для разбора.
- Проверить — Для мелкого движения дополнительно сверить последовательность. Совпадение монтажа не подтверждает качество анимации.
- Открыть — [video-check](../../tools/video-check/README.md) · [borzye01](../../ustye/borzye01/README.md) · [houndmix01](../../ustye/houndmix01/README.md) · [houndturn01](../../ustye/houndturn01/README.md)
- Дальше — [Спланировать сравнение и оценить исправление](#trial) · [Передать результат и продолжить работу](#handoff)
- Поиск — проверка видео сравнительный ролик MP4 монтаж кадров повтор кадра FFmpeg

<a id="trial"></a>
### Спланировать сравнение и оценить исправление

- Взять — Отдельный случай, контроль, ожидаемый эффект, цена регрессии и лимит.
- Передать — История гипотез и исправлений, результат, границы и решение о продолжении.
- Проверить — Отличить повторы от независимых случаев. Проверить изменённый фактор и соседний контроль. При сбое найти прежнее ограничение.
- Открыть — [experiments/ATTEMPTS](../../codex-skills/experience/experiments/ATTEMPTS.md) · [experiments](../../codex-skills/experience/experiments/README.md) · [negative](../../codex-skills/experience/negative.md) · [experiments/cavern05.json](../../codex-skills/experience/experiments/cavern05.json)
- Дальше — [Найти урок или обсудить новый навык](#experience) · [Передать результат и продолжить работу](#handoff) · [Проверить автономную работу DeepSeek](#autonomy)
- Поиск — контроль попыток эффективность повтор регрессия A/B лимит сравнение

<a id="experience"></a>
### Найти урок или обсудить новый навык

- Взять — Симптом, задача, версия, первичный отчёт и условия.
- Передать — Применимый пример или кандидат для отдельного сравнения, с указанием границ.
- Проверить — Совпадение текста не подтверждает перенос. Журнал Анны ограничен её областью. Изменения навыка обсуждать после независимой проверки.
- Открыть — [GUIDE](../../codex-skills/experience/GUIDE.md) · [negative](../../codex-skills/experience/negative.md) · [SHADOW](../../codex-skills/experience/SHADOW.md) · [FITTING](../../codex-skills/experience/FITTING.md) · [skill-quality-audit](../../codex-skills/packages/skill-quality-audit/SKILL.md)
- Дальше — [Сверить версию навыка в новом треде](#sync) · [Спланировать сравнение и оценить исправление](#trial)
- Поиск — поиск опыт поиск ошибок отрицательный опыт кандидаты теневой режим скилл

<a id="sync"></a>
### Сверить версию навыка в новом треде

- Взять — Пакет проекта и установленная копия.
- Передать — Список различий всех файлов по команде check, решение о переносе отдельно.
- Проверить — Сначала сверить рабочие правки и ревизию. Карта ничего не устанавливает. После согласованного обновления проверить резерв и откат.
- Открыть — [codex-skills/SYNC](../../codex-skills/SYNC.md) · [skill-quality-audit](../../codex-skills/packages/skill-quality-audit/SKILL.md)
- Дальше — [Передать результат и продолжить работу](#handoff)
- Поиск — синхронизация навыков версии скиллов установка расхождение Git

<a id="autonomy"></a>
### Проверить автономную работу DeepSeek

- Взять — Изолированная техническая задача, независимый эталон, разрешённые пути и ограничения по времени, расходам и повторам.
- Передать — Изменения по попыткам, статус контроля исходников, проверенный результат в копии или причину остановки.
- Проверить — Испытать саму проверку до повтора. При сбое учёта или изменении защищённых данных остановиться. Выдачу переносить только после ручной сверки.
- Открыть — [guard01](../../tools/dsh/guard01/README.md) · [dsh](../../tools/dsh/README.md) · [creatures01/auto](../../ustye/creatures01/auto/README.md) · [workshop02](../../ustye/workshop02/README.md)
- Дальше — [Спланировать сравнение и оценить исправление](#trial) · [Передать результат и продолжить работу](#handoff)
- Поиск — контроль автономной работы DeepSeek Дипсик Sail симуляция симуляции контроллер повтор попыток откат копия исполнитель приёмка Guard01

<a id="handoff"></a>
### Передать результат и продолжить работу

- Взять — Последнее решение, проверенный коммит, локальные файлы и нерешённый вопрос.
- Передать — Адрес исходника, версия, проверка, ограничения и первое следующее действие.
- Проверить — Различать локальное состояние, опубликованный исходник и реально проверенную сборку. Не передавать приватные материалы и адреса чатов в публичные файлы.
- Открыть — [NAVIGATION](../../../NAVIGATION.md) · [tools/dsh](../../tools/dsh/README.md) · [GUIDE](../../codex-skills/experience/GUIDE.md) · [project-handoff](../../codex-skills/packages/project-handoff/SKILL.md)
- Дальше — [Найти урок или обсудить новый навык](#experience) · [Проверить автономную работу DeepSeek](#autonomy)
- Поиск — передача между тредами продолжение Git ревизия отчёт DeepSeek
