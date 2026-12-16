def route(tag, modes):
    w=validate()
    out=work/tag
    out.mkdir()
    (out/"before.json").write_text(json.dumps(before()))
    assert not cv("t.OverrideFPS") and not cv("r.DynamicRes.OperationMode")
    poses=[(420,1080,240,-18,-125),(119.033916,839.202653,46.968847,1.75,-49.228258),(250,1150,20,-12,70)]
    moves=[(0,0,0,0,0),(34,26,34,3,14),(-68,40,58,8,20)]
    assert cv("r.GPUCsvStatsEnabled")==0
    u.SystemLibrary.execute_console_command(w,"r.GPUCsvStatsEnabled 1")
    assert cv("r.GPUCsvStatsEnabled")==1
    start=time.monotonic()
    rows=[]
    cam=None
    j=0
    def end():
        u.unregister_slate_post_tick_callback(handle)
        u.SystemLibrary.execute_console_command(w,"gf.Light.Mode 0")
        u.SystemLibrary.execute_console_command(w,'r.GPUCsvStatsEnabled 0')
        lev.editor_request_end_play()
    def tick(dt):
        nonlocal j,cam
        try:
            if time.monotonic()-start>300:raise TimeoutError()
            world=ed.get_game_world()
            if not world or g.get_time_seconds(world)<0.2:return
            assert world.get_path_name()=="/Game/Polyana/Maps/UEDPIE_0_L_TerrainTest.L_TerrainTest"
            pc=g.get_player_controller(world,0)
            cmd=lambda x:u.SystemLibrary.execute_console_command(world,x,pc)
            if j==0:
                cam,=[a for a in g.get_all_actors_of_class(world,u.SceneCapture2D) if a.get_actor_label()=="GF_Capture"]
                pc.set_view_target_with_blend(cam,0)
            stage,n=divmod(j,255)
            k,i=divmod(stage,3)
            key=tag+str(k)+str(i)
            if n==0 and i==0:cmd("gf.Light.Mode "+str(modes[k]))
            frac=min(1,max(0,(n-100)/119))
            x,y,z,p,yaw=[v+frac*m for v,m in zip(poses[i],moves[i])]
            cam.set_actor_location_and_rotation(u.Vector(x,y,z),u.Rotator(pitch=p,yaw=yaw),False,True)
            now=time.perf_counter()
            c=camera(world)
            rows.append([j,now,c,list(pc.get_viewport_size()),[x,y,z,p,yaw]])
            if n==64:
                snap=capture(world)
                check(snap,modes[k]!=2)
                assert max(abs(a-b) for a,b in zip(c,poses[i]))<.02
                (out/(key+".json")).write_text(json.dumps(snap))
            if n==100:
                mark(world,"BF_START_"+key)
                cmd("csvprofile frames=120")
            if n==220:mark(world,"BF_END_"+key)
            if n==237:cmd("shot -nosuffix filename="+(out/(key+".png")).as_posix())
            j+=1
            if j==255*3*len(modes):
                (out/"rows.json").write_text(json.dumps(rows))
                end()
        except Exception:
            (out/"error.txt").write_text(traceback.format_exc())
            end()
    handle=u.register_slate_post_tick_callback(tick)
    lev.editor_request_begin_play()
route("repeat",[0,2,0])
