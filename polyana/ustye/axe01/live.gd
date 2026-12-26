extends "res://bench.gd"
# Interactive host. Godot delivers viewport input to nodes.
class Controls extends Node:
    func _input(event):
        get_tree()._input(event)

func _initialize():
    super()
    attach.call_deferred()

func attach():
    while not ready:await process_frame
    root.title="Доля искателя   /   Одноручные топоры"
    var relay:=Controls.new()
    root.add_child(relay)
    if OS.get_environment("E05_TEST_INPUT")=="1":await test_input()

func tap(code:int):
    for pressed in [true,false]:
        var event:=InputEventKey.new()
        event.physical_keycode=code
        event.keycode=code
        event.pressed=pressed
        Input.parse_input_event(event)
        await process_frame
        await process_frame

func test_input():
    await tap(KEY_3)
    await tap(KEY_TAB)
    await tap(KEY_M)
    await tap(KEY_L)
    if current!=pieces["items/rasklin/special_lod"] or not warm or mode!=1:
        push_error("Physical key routing failed")
        quit(13)
        return
    await tap(KEY_SPACE)
    await tap(KEY_RIGHT)
    var prev=current
    if not blind or sample!=1:
        quit(14)
        return
    await tap(KEY_R)
    if blind or prev!=current:
        quit(15)
        return
    await tap(KEY_F)
    var mouse:=InputEventMouseButton.new()
    mouse.button_index=MOUSE_BUTTON_WHEEL_UP
    mouse.pressed=true
    Input.parse_input_event(mouse)
    await process_frame
    await process_frame
    if zoom>=1. or angle!=160.:
        quit(16)
        return
    await tap(KEY_0)
    await tap(KEY_H)
    if angle!=-20. or zoom!=1. or hud.visible:
        quit(17)
        return
    print("LIVE_OK keyboard wheel shuffle reveal reset")
    quit()
