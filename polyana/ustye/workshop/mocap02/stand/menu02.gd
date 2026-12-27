extends RefCounted
# Lists and labels are separate from animation paths and from the reference data.
const MODES={
    "pair":"2 вида · 448 px",
    "trio":"3 вида · 448 px",
    "budget":"3 вида · 365 px",
    "small":"2 вида · 365 px",
    "seen":"Только уверенные",
    "anchors":"22 ориентира",
    "perfect":"Эталон · все точки",
    "occ":"Эталон · видимые"
}
const NAMES={
    "run":"Бег",
    "alert":"Настороженность",
    "strike":"Выпад",
    "leapLeft90":"Прыжок на 90°",
    "leapLeft360":"Полный оборот"
}
const METHODS={
    "edge":"Контуры",
    "plant":"Контуры и опоры",
    "joint":"Совместный расчёт",
    "stock":"Video2Rig",
    "kin":"Кинематика",
    "lock":"Кинематика и опоры",
    "filtered":"Фильтр",
    "gap":"Заполнение пропусков",
    "rigid":"Только длины",
    "raw":"Триангуляция"
}
const INFO={
    "ref":"Эталонная анимация из GLB.",
    "raw":"Пересечение лучей камер. Пропущенные направления получают начальную оценку.",
    "rigid":"Кости приведены к длинам рига сразу после пересечения лучей.",
    "gap":"Восстановлены недостающие направления между соседними кадрами.",
    "filtered":"Сглажены траектории точек с учётом доверия к каждой проекции.",
    "kin":"Сглаживание и обратная кинематика с подвижными плечами и бёдрами.",
    "lock":"После кинематики неподвижные низкие лапы удерживаются на земле.",
    "stock":"Штатный fit_clip Video2Rig на тех же точках и с теми же камерами.",
    "joint":"Весь клип подогнан по точкам с сохранением длин и подвижных креплений.",
    "edge":"К расчёту по точкам добавлена подгонка сетки по цветным границам.",
    "plant":"После уточнения по цветным границам добавлено удержание опор."
}
const ANGLES=["Справа","Три четверти","Слева","Анфас","Сверху","Крупно R","Поле 16 м","Поле 32 м"]
const LAYOUTS=["Исходник и захват","Два захвата","Два исходника","Два метода"]
const SPEEDS=[.125,.25,.5,1.,2.]
const LEGENDS=["1/8","1/4","1/2","1×","2×"]

static func font(family:String,w:int=400)->SystemFont:
    var s=SystemFont.new()
    s.font_names=PackedStringArray([family,"Arial"])
    s.font_weight=w
    return s

static func box(fill:Color,radius:int=7,border:Color=Color.TRANSPARENT)->StyleBoxFlat:
    var s=StyleBoxFlat.new()
    s.bg_color=fill
    s.set_corner_radius_all(radius)
    s.set_border_width_all(1)
    s.border_color=border
    s.content_margin_left=12
    s.content_margin_right=12
    return s
