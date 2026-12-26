extends "res://capture.gd"
const MOVES={
 "K01":[0.,.9,1.4,1.9],
 "F03":[0.,3.4,4.1,4.57],
 "M2":[0.,1.5,2.77,3.8],
 "M3":[0.,2.6,4.14,4.9],
 "M4":[0.,2.5,3.66,4.5],
 "M5":[0.,2.36,3.47,3.67],
 "M6":[0.,2.75,3.26,4.6],
 "F05":[0.,3.5,4.8,5.0]
}
func shoot():
    orders=OS.get_cmdline_user_args()
    headless=DisplayServer.get_name()=="headless"
    destination=orders[0]
    stage=preload("res://arena.gd").new()
    root.add_child(stage)
    stage.build(false)
    for arg in orders.slice(1):
        if not "=" in arg: continue
        var info=arg.split("=")
        var code=info[0]
        stage.set_unit(code,info[1])
        stage.yard(code)
        print("QA active ",code," length ",stage.observe())
        if headless:continue
        if orders.has("photos"):
            stage.direct(0.)
            for i in MOVES[code].size():
                stage.take(MOVES[code][i])
                await frame(code+"_"+str(i),8)
            for span in [16.,32.]:
                stage.direct(span)
                for k in [0,1,2]:
                    stage.take(MOVES[code][k])
                    await frame(code+"_"+str(int(span))+"_"+str(k),4)
        if orders.has("film"):
            var fps=30
            var count=roundi(stage.observe()*fps)+16
            var out=destination.path_join(code)
            DirAccess.make_dir_recursive_absolute(out)
            stage.take(0.)
            stage.direct(0.)
            for i in 12:await process_frame
            for i in count:
                var t=clampf((i-6.)/fps,0.,stage.observe())
                stage.take(t)
                await RenderingServer.frame_post_draw
                var image=root.get_texture().get_image()
                if image.save_jpg(out.path_join("%04d.jpg"%i),.969)!=OK:push_error("Failed movie image")
            print("PASS movie ",code," ",count)
            await frame("end_"+code)
    print("SUMMARY images ",counter)
    quit()
