extends "res://studio.gd"
func angles()->Vector2:
    var e=heads[bind_index["RadiusR"]]
    var w=heads[bind_index["CarpusR"]]
    var b=heads[bind_index["PawFR"]]
    var a=heads[bind_index["ArmR"]]
    return Vector2(rad_to_deg((w-e).angle_to(b-w)),100*(b-a).length())
