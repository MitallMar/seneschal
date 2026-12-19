extends SceneTree
# Only writes to a new directory outside the player's save. Keep the two small samples as evidence.
var Campaign=preload("res://campaign.gd")
var g=preload("res://ground.gd").new()
var j=preload("res://journey.gd").new()
var total=0
var faults=0
func check(cond,label):
    total+=1
    if cond:return
    faults+=1
    print("FAIL ",label)
func _initialize():
    var base=OS.get_environment("DOLYA_SAVE_PROBE")
    if base=="" or DirAccess.dir_exists_absolute(base) or DirAccess.make_dir_recursive_absolute(base)!=OK:
        print("Need a fresh DOLYA_SAVE_PROBE folder.")
        quit(1)
        return
    var c=Campaign.new()
    c.save_file=base+"/probe.json"
    check(not c.restore(),"fresh")
    check(g.load_map(),"level")
    j.setup(g,c)
    j.collect("rare",2)
    j.notes["seam"]="rare"
    j.spent["seam"]=0
    j.kills=11
    c.arrive(j,false)
    check(c.saved,"arrival")
    var other=Campaign.new()
    other.save_file=c.save_file
    check(other.restore() and other.state.cargo.get("rare")==2 and other.state.wick,"cargo")
    other.sell()
    check(other.saved,"sale")
    other.service("home")
    check(other.saved,"pier")
    other.service("rest")
    check(other.saved,"recovery")
    other.service("hire")
    check(other.saved,"porter")
    other.service("medic")
    check(other.saved,"bandages")
    other.state.path_id=2
    other.persist()
    check(other.saved,"route")
    check(c.restore() and c.state.sorties==1 and c.state.purse==10 and c.state.home==1 and c.state.path_id==2,"reload")
    check(c.state.kills==11 and c.state.medic==2 and c.state.hired and c.state.rested and c.state.notes.has("seam"),"fields")
    var backup=Campaign.new()
    backup.save_file=base+"/broken.json"
    var temp=FileAccess.open(backup.save_file,FileAccess.WRITE)
    temp.store_string('{"v":99}')
    temp.close()
    DirAccess.copy_absolute(c.save_file+".bak",backup.save_file+".bak")
    check(backup.restore() and backup.state.purse==10 and backup.state.path_id==0,"backup")
    var j2=preload("res://journey.gd").new()
    j2.setup(g,c)
    check(j2.limit.x==42 and j2.meds==5 and j2.notes.has("seam"),"departure")
    print("SAVE checks ",total," fails ",faults)
    quit(1 if faults else 0)
