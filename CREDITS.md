# Реестр сторонних материалов — кого упоминать в титрах

Ведётся с 08.12.2026 для сцен ветки `unreal-blender` (Полянка, замок Бендзин). При импорте любого стороннего ассета сюда добавляется строка: что, откуда, лицензия, где используется.

Правило по лицензиям:
- **CC-BY** — упоминание автора обязательно (имя, название, ссылка, лицензия). Раздел 1.
- **CC0** (Poly Haven, ambientCG), **Fab Standard License** (Megascans, Megaplants и другие листинги Fab со стандартной лицензией), **контент Epic в движке** — упоминание не требуется; источник записываем для порядка. Раздел 2.
- **CC-BY-NC** — не брать.
- У моделей Sketchfab и BlenderKit лицензия у каждой своя — проверять и записывать при импорте.

## 1. Обязательно указать в титрах (CC-BY)

| Что | Автор | Источник | Лицензия | Где |
|---|---|---|---|---|

Готовая строка для титров: пока ничего (10.12.2026 пиленые дрова «Firewood Pile Scan», sixonetwo, CC-BY 4.0, убраны со стоянки — пиленые и старые, не для временной стоянки).

## 2. Без обязательного упоминания (для порядка)

### Полянка (Unreal)
| Что | Источник | Лицензия |
|---|---|---|
| Megascans: Old Axe, Wooden Bowl, Old Saddle, Old Metal Pot, Campfire, Fallen Log, Fallen Pine Tree, Fallen Pine Branches, Broken Stump, Dead Tree, Dead Tree Root, Dead Branches, валуны (Mossy Forest Boulder ×3, Mossy Rocks, Nordic Forest Cluster Rock Small), Small Pine Cones, Bolete Mushrooms; растения (Tundra Grass, Swamp Grass, Lady Fern, Grass Clumps, Cotton Grass, Clover Varieties, Dense Flat Sedge); поверхности земли | Quixel Megascans, Fab | Fab Standard License |
| Megaplants: Baltic Pine, Baltic Pine Saplings, Dead Pine, Norway Spruce, Bilberry, Hazel, Black Alder, Goat Willow, Silver Birch и др. (кора Baltic Pine — на брёвнах-сиденьях; Baltic Pine и Norway Spruce — также дальний лес `Far_Forest_*`) | Quixel Megaplants, Fab | Fab Standard License |
| Шаблоны Niagara Fluids (огонь), материалы и текстуры системы Water, образцы Procedural Vegetation Editor | Epic Games, плагины движка | лицензия Unreal Engine |

### Полянка — звуки (ролик 1)
| Что | Источник | Лицензия |
|---|---|---|
| 30 звуков: болото и лягушки, вечерний лес, ветер в кронах, костёр, скрип дерева, шатёр и флаг на ветру, цепь, свист пролёта, кваканье, хруст ветки, дыхание, вдох, сердцебиение, шорох одежды, шаги (лес, листья, ковёр) — список и ссылки в `polyana/audio/urls.json`, авторы на страницах Pixabay | [Pixabay Sound Effects](https://pixabay.com/sound-effects/) | Pixabay Content License (упоминание не требуется) |

### Полянка — Анна (Blender)
| Что | Источник | Лицензия |
|---|---|---|
| Human Face Skin Texture (Skin 0001), 4K — поры (высота, шероховатость) в материале головы `Anna_TripoHead_max` | [TextureCan](https://www.texturecan.com/details/574/) | CC0 |

### Замок Бендзин (Blender)
| Что | Источник | Лицензия |
|---|---|---|
| Трава, хвойные, папоротник, крапива, одуванчик, кусты; rock_moss_set_01/02, dead_tree_trunk_02, dry_branches_medium_01 и др. | Poly Haven | CC0 |
| Ива белая, берёза повислая (проба `vp_bk_trees`) | BlenderKit | лицензию каждой модели проверить и вписать сюда |

## 3. Наши и сгенерированные материалы (раскрытие)
- Текстуры шатра, щита с волком, штандарта (герб), референсы — художник «GPT Astra» (генерация ИИ по нашим заданиям).
- Меши, генераторы и материалы в этой ветке — свои (скрипты в `polyana/` и `zamok/`).
