extends RefCounted

const LIMIT := 4800 # grams
var rows: Array[Dictionary] = []

func mass() -> int:
	var total := 0
	for row in rows:
		total += row.grams * row.count
	return total

func add(kind:String, quality:int, charge:int, grams:int, count:int) -> int:
	if grams <= 0 or count <= 0: return 0
	var fit := mini(count, floori(float(LIMIT - mass()) / grams))
	if fit <= 0: return 0
	for row in rows:
		if row.kind == kind and row.quality == quality and row.charge == charge and row.grams == grams:
			row.count += fit
			return fit
	rows.append({"kind":kind,"quality":quality,"charge":charge,"grams":grams,"count":fit})
	return fit

func drop(index:int):
	if index < 0 or index >= rows.size(): return
	rows[index].count -= 1
	if rows[index].count == 0: rows.remove_at(index)
