g = u.GameplayStatics
world = ed.get_game_world()
assert world.get_path_name() == "/Game/Tests/UEDPIE_0_L_Anna_C1.L_Anna_C1"
actor, body, face = anna(world)
pc = g.get_player_controller(world, 0)
cmd = lambda s: u.SystemLibrary.execute_console_command(world, s, pc)
