extends Node

var bank
var hud
func _ready():
    bank=preload("res://bank.gd").new()
    add_child(bank)
    bank.compose()
    var layer=CanvasLayer.new()
    add_child(layer)
    hud=preload("res://interface.gd").new()
    layer.add_child(hud)
    hud.start(bank)
    if "--check-interface" in OS.get_cmdline_user_args():
        var runner=preload("res://smoke.gd").new()
        add_child(runner)
        runner.run.call_deferred(hud)
