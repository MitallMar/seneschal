extends RefCounted
## Temporary specimens, distances in metres, time in seconds.
const TITLES = ["Следы у развилки", "Хозяин жилы", "Под сводом"]
const BRIEF = [
	"Следы ведут прямо. За длинной скалой на юге песок цел.",
	"Панцирь держит лобовой удар. Зайдите сбоку или ударьте грозой.",
	"Разведчик упал. Сначала поднимите его. Следите за сводом."
]
const ROLES = [
	# id, name, health, speed, reach, damage, cost, recovery
	["combat_guard","Страж",138,3.55,1.95,21,15,1.2],
	["combat_scout","Разведчик",89,4.35,10.5,15,17,1.35],
	["combat_mage","Маг",79,3.65,8.5,17,19,1.6],
	["combat_hound","Борзая",82,4.15,1.45,17,0,1.35],
	["combat_shell","Панцирник",195,2.4,7.2,29,0,1.95],
	["combat_drop","Скок",130,4.5,1.6,22,0,1.35]
]
const POWERS = {
	"shield":["combat_shield","Заслон",0,32,0.0,8.0],
	"pin":["combat_pin","Пригвоздить",1,35,12.0,7.0],
	"storm":["combat_storm","Гроза",2,48,10.0,10.0]
}
const HOME = Vector2(3.3,9)
const VEIN = Vector2(28.8,9)
const TRACK = Vector2(9,8.0)
const START = [Vector2(4.35,9),Vector2(2.85,7.5),Vector2(2.75,10.55)]
const PACK = [
	[[3,16,8,"lead"],[3,18.3,7,"rush"],[3,19.1,8.5,"flank"]],
	[[4,27.2,8.4,"watch"],[3,25.9,6.6,"rush"],[3,27,10.6,"flank"]],
	[[3,20.0,7.7,"lead"],[5,0,0,"drop"]]
]
const RULES = ["Прикрывать", "Самооборона", "Не вступать"]
const ALARMS = ["Пауза","Доклад","Стой"]
const COMMANDS = {"go":"Идти","attack":"Атака","mine":"Образец","aid":"Помощь","guard":"Защита","back":"Отход","shield":"Заслон","pin":"Выстрел","storm":"Гроза"}
