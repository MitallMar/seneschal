from client import *
c=connect("Base")
t=time.perf_counter()
print(c.py("""import unreal as u
bp=u.EditorAssetLibrary.load_asset('/Game/Bench/BP_ForestWind')
assert bp.get_path_name()=='/Game/Bench/BP_ForestWind.BP_ForestWind'
u.BlueprintToolset.add_variable(bp,'WindActive','bool')
print(u.BlueprintToolset.compile_blueprint(bp))
assert u.EditorAssetLibrary.save_loaded_asset(bp)
print('BENCH_NATIVE',u.get_default_object(bp.generated_class()).get_editor_property('WindActive'))"""))
print("seconds",round(time.perf_counter()-t,3))
