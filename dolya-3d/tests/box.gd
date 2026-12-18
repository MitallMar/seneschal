extends SceneTree
# Headless checks for subset selection with the exploration LMB marquee.
const Selection=preload("res://party/selection.gd")
var scene
var party
var trail
var march
var checks:=0
var failures:=0
var started:=0
var mid:=Vector3.ZERO

func _initialize():
	run.call_deferred()

func check(ok:bool,label:String)->bool:
	checks+=1
	if not ok:
		failures+=1
		print("FAIL ",label)
	return ok

func send_button(pos:Vector2,button:MouseButton,down:bool,shift:=false)->void:
	var e:=InputEventMouseButton.new()
	e.position=root.get_final_transform()*pos
	e.global_position=e.position
	e.button_index=button
	e.pressed=down
	e.shift_pressed=shift
	Input.parse_input_event(e)
	await process_frame

func send_move(pos:Vector2,rel:Vector2,mask:int)->void:
	var e:=InputEventMouseMotion.new()
	e.position=root.get_final_transform()*pos
	e.global_position=e.position
	e.relative=root.get_final_transform().basis_xform(rel)
	e.button_mask=mask
	Input.parse_input_event(e)
	await process_frame

func click_at(pos:Vector2,button:=MOUSE_BUTTON_LEFT,shift:=false)->void:
	await send_button(pos,button,true,shift)
	await send_button(pos,button,false,shift)

func send_key(code:Key)->void:
	for down in [true,false]:
		var e:=InputEventKey.new()
		e.pressed=down
		e.keycode=code
		e.physical_keycode=code
		Input.parse_input_event(e)
		await process_frame

func key_state(code:Key,down:bool)->void:
	var e:=InputEventKey.new()
	e.pressed=down
	e.keycode=code
	e.physical_keycode=code
	Input.parse_input_event(e)
	await process_frame

func drag_box(a:Vector2,b:Vector2,steps:=6)->Dictionary:
	var info:={"pending_hidden":false,"saw_active":false,"ever_visible":false,"rect":Rect2(),"after_hidden":false}
	await send_button(a,MOUSE_BUTTON_LEFT,true)
	info.pending_hidden=not scene.marquee.visible and not scene.marquee.active
	info.ever_visible=scene.marquee.visible
	for i in range(1,steps+1):
		var t:=float(i)/steps
		var p:=a.lerp(b,t)
		var prev:=a.lerp(b,float(i-1)/steps)
		await send_move(p,p-prev,MOUSE_BUTTON_MASK_LEFT)
		if scene.marquee.active:
			info.saw_active=true
			info.rect=scene.marquee.rect()
		if scene.marquee.visible: info.ever_visible=true
	await send_button(b,MOUSE_BUTTON_LEFT,false)
	info.after_hidden=not scene.marquee.visible and not scene.marquee.active
	return info

func seg(i:int)->Array[Vector2]:
	var p:Vector3=party.actors[i].position
	var foot:Vector2=scene.camera.unproject_position(p)
	var head:Vector2=scene.camera.unproject_position(p+Vector3.UP*1.8)
	var out:Array[Vector2]=[foot,head]
	return out

func box_for(ids:Array,margin:float)->Rect2:
	var r:=Rect2()
	var first:=true
	for i in ids:
		for p in seg(i):
			if first:
				r=Rect2(p,Vector2.ZERO)
				first=false
			else: r=r.expand(p)
	return r.grow(margin)

func excludes(box:Rect2,ids:Array)->bool:
	for i in ids:
		var s:Array[Vector2]=seg(i)
		if Selection.hits(box,s[0],s[1]): return false
	return true

func empty_box()->Rect2:
	var size:Vector2=root.get_visible_rect().size
	var feet:Array[Vector2]=[]
	var heads:Array[Vector2]=[]
	for i in 3:
		var s:Array[Vector2]=seg(i)
		feet.append(s[0])
		heads.append(s[1])
	for fy in [.3,.4,.5,.6,.7]:
		for fx in [.62,.7,.78,.86,.92]:
			var a:=Vector2(size.x*fx,size.y*fy)-Vector2(24,24)
			var b:=a+Vector2(48,48)
			if a.x<4. or a.y<4. or b.x>size.x-4. or b.y>size.y-4.: continue
			if scene._on_hud(a) or scene._on_hud(b) or scene._on_hud((a+b)*.5): continue
			var r:=Rect2(a,(b-a).abs())
			if Selection.heroes(r,feet,heads).is_empty(): return r
	return Rect2()

func overview(span_v:float,follow_v:=false)->void:
	mid=Vector3.ZERO
	for a in party.actors: mid+=a.position
	mid/=3.
	scene.follow=follow_v
	scene.angle=170.
	scene.tilt=55.
	scene.span=span_v
	scene.focus=Vector3(mid.x,mid.y+1.,mid.z)
	scene._pose()
	scene.follow=follow_v
	await process_frame

func target_candidates(center:Vector2)->Array[Vector2]:
	var raw:Array[Vector2]=[]
	for dy in range(-7,8):
		for dx in range(-7,8):
			if dx==0 and dy==0: continue
			raw.append(center+Vector2(dx,dy)*1.25)
	raw.sort_custom(func(a,b): return a.distance_squared_to(center)<b.distance_squared_to(center))
	var out:Array[Vector2]=[]
	var view:Vector2=root.get_visible_rect().size
	var reach:=maxf(12.,.68*view.y/scene.span)
	for p in raw:
		if not trail.known(p) or not trail.free_at(p): continue
		var fp:Vector3=trail.floor_at(p)
		if not fp.is_finite(): continue
		var sp:Vector2=scene.camera.unproject_position(fp)
		if sp.x<50. or sp.y<80. or sp.x>view.x-50. or sp.y>view.y-90.: continue
		if scene._on_hud(sp): continue
		var safe:=true
		for i in 3:
			var s:Array[Vector2]=seg(i)
			if sp.distance_to(Geometry2D.get_closest_point_to_segment(sp,s[0],s[1]))<reach+6.:
				safe=false
				break
		if safe: out.append(p)
	return out

func walk_to(p:Vector2,append:=false,button:=MOUSE_BUTTON_LEFT)->bool:
	var before:int=march.sequence
	var fp:Vector3=trail.floor_at(p)
	if not check(fp.is_finite(),"target on floor "+str(p)): return false
	var at:Vector2=scene.camera.unproject_position(fp)
	if not check(root.get_visible_rect().has_point(at),"target in viewport"): return false
	await click_at(at,button,append)
	var ok:bool=march.sequence==before+1
	if not ok: print("REJECT ",p," ",button," append=",append," ",scene.warning.text)
	return ok

func order_any(cands:Array[Vector2],append:=false,button:=MOUSE_BUTTON_LEFT)->Vector2:
	for p in cands:
		var ok:bool=await walk_to(p,append,button)
		if ok: return p
	return Vector2.INF

func finish():
	var ms:=Time.get_ticks_msec()-started
	if failures==0:
		print("PASS box %d checks in %d ms" % [checks,ms])
		quit(0)
	else:
		print("FAIL box %d of %d checks failed in %d ms" % [failures,checks,ms])
		quit(1)

func run():
	started=Time.get_ticks_msec()
	scene=load("res://cavern.tscn").instantiate()
	if scene==null:
		check(false,"scene load")
		finish()
		return
	root.add_child(scene)
	await process_frame
	party=scene.party
	if party==null:
		check(false,"party exists")
		finish()
		return
	trail=party.sight.trail
	march=party.march

	# A. Initial state, keys, HUD buttons, single clicks and drag threshold.
	check(scene.trial and party.actors.size()==3,"exploration starts")
	check(party.ids()==[0,1,2] and party.all,"all three picked initially")
	check(not march.paused and scene.follow,"running and following initially")
	check(scene.hint.text.contains("рамка ЛКМ") and scene.hint.text.contains("СКМ / WASD"),"exploration hint names marquee and middle-mouse pan")
	check(Selection.FILL.a>0. and Selection.FILL.a<.5 and Selection.FRAME.a>.8,"marquee fill translucent, outline visible")
	await send_key(KEY_2)
	check(party.ids()==[1] and party.chosen==1 and not party.all,"key 2 picks scout only")
	check(scene.buttons[1].button_pressed and not scene.buttons[0].button_pressed and not scene.buttons[3].button_pressed,"HUD button 2 pressed")
	check(party.rings[1].visible and not party.rings[0].visible and not party.rings[2].visible,"ring only under scout")
	check(scene.info.text.begins_with("Разведчик") and scene.info.text.contains("Слежение"),"HUD names scout and follow mode")
	await send_key(KEY_3)
	check(party.ids()==[2] and party.chosen==2,"key 3 picks mage only")
	await send_key(KEY_1)
	check(party.ids()==[0] and party.chosen==0,"key 1 picks guard only")
	await send_key(KEY_0)
	check(party.ids()==[0,1,2] and party.all and party.chosen==0,"key 0 picks whole party")
	check(scene.buttons[3].button_pressed and scene.info.text.begins_with("Весь отряд"),"HUD shows whole party")
	await click_at(scene.buttons[1].get_global_rect().get_center(),MOUSE_BUTTON_LEFT)
	check(party.ids()==[1] and party.chosen==1 and scene.follow,"HUD button picks scout")
	check(not scene.marquee.active and not scene.marquee.visible and scene.pressed_at==Vector2.INF,"HUD click starts no marquee")
	await click_at(scene.buttons[3].get_global_rect().get_center(),MOUSE_BUTTON_LEFT)
	check(party.ids()==[0,1,2] and party.all and scene.buttons[3].button_pressed,"all-party button restores all")
	await overview(22.,false)
	var before_seq:int=march.sequence
	var s1:Array[Vector2]=seg(1)
	await click_at((s1[0]+s1[1])*.5,MOUSE_BUTTON_LEFT)
	check(party.ids()==[1] and party.chosen==1 and not party.all,"single click picks scout")
	check(scene.follow and march.sequence==before_seq,"single click on hero centres and issues no order")
	check(march.squad[0].orders.is_empty() and march.squad[1].orders.is_empty() and march.squad[2].orders.is_empty(),"single click leaves queues empty")
	var s0:Array[Vector2]=seg(0)
	var m0:Vector2=(s0[0]+s0[1])*.5
	var small_hero:Dictionary=await drag_box(m0+Vector2(-2,0),m0+Vector2(2.5,0),3)
	check(small_hero.pending_hidden and not small_hero.saw_active and not small_hero.ever_visible and small_hero.after_hidden,"sub-threshold drag shows no marquee")
	check(party.ids()==[0] and party.chosen==0 and march.sequence==before_seq,"sub-threshold drag acts as a hero click")
	await send_key(KEY_SPACE)
	check(march.paused and scene.paused_badge.visible,"space pauses")
	await overview(22.,false)
	var cands:Array[Vector2]=target_candidates(Vector2(mid.x,mid.z))
	check(cands.size()>=12,"enough scouted targets near camp")
	var tiny_target:=Vector2.INF
	for p in cands:
		var fp:Vector3=trail.floor_at(p)
		var at:Vector2=scene.camera.unproject_position(fp)
		var a:=at+Vector2(-2,0)
		var b:=at+Vector2(2.5,0)
		if scene._on_hud(a) or scene._on_hud(b): continue
		var seq0:int=march.sequence
		var small_ground:Dictionary=await drag_box(a,b,3)
		check(not small_ground.saw_active and not small_ground.ever_visible and small_ground.after_hidden,"sub-threshold ground drag shows no marquee")
		if march.sequence==seq0+1:
			tiny_target=p
			check(march.squad[0].orders.size()==1 and march.squad[1].orders.is_empty() and march.squad[2].orders.is_empty(),"sub-threshold ground drag orders only the picked hero")
			break
	check(tiny_target!=Vector2.INF,"sub-threshold drag on ground issues an order")
	await send_key(KEY_X)
	check(march.squad[0].orders.is_empty(),"X clears the tiny-drag order")

	# B1. Pair marquee, preserved queues, subset orders, Shift append, X.
	await send_key(KEY_0)
	await send_key(KEY_X)
	for i in 3: check(march.squad[i].orders.is_empty(),"queue empty before subset orders %d"%i)
	await overview(22.,true)
	cands=target_candidates(Vector2(mid.x,mid.z))
	check(cands.size()>=12,"enough targets for subset orders")
	var first_target:Vector2=await order_any(cands,false,MOUSE_BUTTON_LEFT)
	check(first_target!=Vector2.INF,"all-party LMB order accepted")
	for i in 3: check(march.squad[i].orders.size()==1,"all-party order queued %d"%i)
	var seq_all:int=march.sequence
	var cam0:Vector3=scene.camera.position
	var focus0:Vector3=scene.focus
	var angle0:float=scene.angle
	var tilt0:float=scene.tilt
	var span0:float=scene.span
	var snap:Array=[]
	for i in 3: snap.append(hash(march.squad[i].orders))
	var pair_box:Rect2=box_for([0,1],8.)
	check(excludes(pair_box,[2]),"pair box excludes mage")
	var drag:Dictionary=await drag_box(pair_box.position,pair_box.end,8)
	check(drag.pending_hidden and drag.saw_active and drag.after_hidden,"marquee hidden before threshold, visible while dragging, hidden after release")
	check(drag.rect.is_equal_approx(pair_box),"marquee rect covers drag bounds in either direction")
	check(party.ids()==[0,1] and not party.all,"marquee picks guard and scout only")
	check(party.rings[0].visible and party.rings[1].visible and not party.rings[2].visible,"rings mark the picked pair")
	check(not scene.buttons[0].button_pressed and not scene.buttons[1].button_pressed and not scene.buttons[2].button_pressed and not scene.buttons[3].button_pressed,"no single or all-party button pressed for a pair")
	check(scene.info.text.begins_with("Страж, Разведчик") and scene.info.text.contains("Обзор"),"HUD lists the picked pair")
	check(scene.camera.position.is_equal_approx(cam0) and scene.focus.is_equal_approx(focus0),"marquee release keeps camera position")
	check(is_equal_approx(scene.angle,angle0) and is_equal_approx(scene.tilt,tilt0) and is_equal_approx(scene.span,span0),"marquee release keeps camera angles and zoom")
	check(not scene.follow,"marquee selection leaves follow mode")
	for i in 3: check(hash(march.squad[i].orders)==snap[i],"queued route preserved on selection %d"%i)
	check(march.sequence==seq_all,"marquee release issues no order")
	check(not scene.marquee.active and not scene.marquee.visible and scene.pressed_at==Vector2.INF,"marquee released cleanly")
	var third_hash:int=hash(march.squad[2].orders)
	var app_target:Vector2=await order_any(cands,true,MOUSE_BUTTON_LEFT)
	check(app_target!=Vector2.INF,"shift+LMB append accepted")
	check(march.squad[0].orders.size()==2 and march.squad[1].orders.size()==2,"shift+LMB appends to both picked heroes")
	check(march.squad[2].orders.size()==1 and hash(march.squad[2].orders)==third_hash,"third hero queue untouched by append")
	check(party.ids()==[0,1] and march.sequence==seq_all+1,"selection kept and one batch issued for append")
	var rmb_target:Vector2=await order_any(cands,false,MOUSE_BUTTON_RIGHT)
	check(rmb_target!=Vector2.INF,"RMB order accepted")
	check(march.squad[0].orders.size()==1 and march.squad[1].orders.size()==1,"RMB replaces queues of the picked heroes")
	check(march.squad[2].orders.size()==1 and hash(march.squad[2].orders)==third_hash,"third hero queue untouched by RMB order")
	var ap_target:Vector2=await order_any(cands,true,MOUSE_BUTTON_RIGHT)
	check(ap_target!=Vector2.INF,"shift+RMB append accepted")
	check(march.squad[0].orders.size()==2 and march.squad[1].orders.size()==2,"shift+RMB appends to the picked heroes")
	check(march.squad[2].orders.size()==1 and hash(march.squad[2].orders)==third_hash,"third hero queue untouched by shift+RMB")
	var rep_target:Vector2=await order_any(cands,false,MOUSE_BUTTON_LEFT)
	check(rep_target!=Vector2.INF,"plain LMB replacement order accepted")
	check(march.squad[0].orders.size()==1 and march.squad[1].orders.size()==1,"plain LMB replaces queues of the picked heroes")
	check(march.squad[2].orders.size()==1 and hash(march.squad[2].orders)==third_hash,"third hero queue untouched by plain LMB")
	var seq_before_x:int=march.sequence
	await send_key(KEY_X)
	check(march.squad[0].orders.is_empty() and march.squad[1].orders.is_empty(),"X stops the picked heroes only")
	check(march.squad[2].orders.size()==1 and hash(march.squad[2].orders)==third_hash,"X keeps the third hero queue")
	check(party.ids()==[0,1] and march.sequence==seq_before_x,"X keeps selection and issues nothing")

	# B2. Orders apply to the picked pair only; the third hero stays untouched.
	await send_key(KEY_0)
	await send_key(KEY_X)
	for i in 3: check(march.squad[i].orders.is_empty(),"queue empty before movement test %d"%i)
	await overview(22.,false)
	cands=target_candidates(Vector2(mid.x,mid.z))
	var move_box:Rect2=box_for([0,1],8.)
	check(excludes(move_box,[2]),"movement box excludes mage")
	var cam_a:Vector3=scene.camera.position
	var drag2:Dictionary=await drag_box(move_box.position,move_box.end,8)
	check(drag2.saw_active and party.ids()==[0,1],"marquee picks the pair before movement")
	check(scene.camera.position.is_equal_approx(cam_a),"second marquee keeps camera")
	var before_pos:=[party.actors[0].position,party.actors[1].position,party.actors[2].position]
	var seq_m:int=march.sequence
	var center_b2:=Vector2(mid.x,mid.z)
	var far_cands:Array[Vector2]=[]
	for p in cands:
		if p.distance_to(center_b2)>=2.5: far_cands.append(p)
	check(far_cands.size()>=4,"enough distant targets for the movement test")
	var move_target:Vector2=await order_any(far_cands,false,MOUSE_BUTTON_LEFT)
	check(move_target!=Vector2.INF and march.sequence==seq_m+1,"subset order accepted while paused")
	check(march.squad[0].orders.size()==1 and march.squad[1].orders.size()==1 and march.squad[2].orders.is_empty(),"order queued for the picked pair only")
	march.paused=false
	var guard:=0
	while march.moving() and guard<5000:
		march.advance(1./60.)
		guard+=1
	march.paused=true
	party.refresh()
	check(not march.moving() and guard<5000,"subset orders completed")
	check(party.actors[0].position.distance_to(before_pos[0])>.5 and party.actors[1].position.distance_to(before_pos[1])>.5,"both picked heroes walked")
	check(party.actors[2].position==before_pos[2] and march.squad[2].orders.is_empty(),"third hero untouched")
	check(scene.camera.position.is_equal_approx(cam_a),"walking the pair does not move the camera")

	# C. Marquee while running: camera stays, queues stay empty; then paused variants.
	await send_key(KEY_SPACE)
	check(not march.paused and not scene.paused_badge.visible,"space resumes")
	await overview(30.,true)
	var cam_run:Vector3=scene.camera.position
	var focus_run:Vector3=scene.focus
	var run_box:Rect2=box_for([2],6.)
	check(excludes(run_box,[0,1]),"running box excludes the other heroes")
	var drag3:Dictionary=await drag_box(run_box.position,run_box.end,8)
	check(drag3.saw_active and party.ids()==[2],"running marquee picks mage only")
	check(scene.camera.position.is_equal_approx(cam_run) and scene.focus.is_equal_approx(focus_run),"camera stays at marquee release while running")
	for k in 6: await process_frame
	check(scene.camera.position.is_equal_approx(cam_run) and scene.focus.is_equal_approx(focus_run),"camera stays in frames after marquee release")
	check(not scene.follow and party.ids()==[2] and march.sequence==seq_m+1,"running marquee keeps selection and issues no order")
	check(march.squad[0].orders.is_empty() and march.squad[1].orders.is_empty() and march.squad[2].orders.is_empty(),"queues stay empty during running selection")
	await send_key(KEY_SPACE)
	check(march.paused and scene.paused_badge.visible,"space pauses again")
	await overview(30.,false)

	# Reverse drag, empty marquee, single hero, all heroes.
	var cam_c:Vector3=scene.camera.position
	var rev_box:Rect2=box_for([0,1],8.)
	check(excludes(rev_box,[2]),"reverse box excludes mage")
	check(not scene._on_hud(rev_box.end) and not scene._on_hud(rev_box.position),"reverse box clear of HUD")
	var rev:Dictionary=await drag_box(rev_box.end,rev_box.position,8)
	check(rev.pending_hidden and rev.saw_active and rev.after_hidden,"reverse marquee lifecycle")
	check(rev.rect.is_equal_approx(rev_box),"reverse marquee rect normalized")
	check(party.ids()==[0,1] and party.chosen==0,"reverse drag picks guard and scout")
	check(party.rings[0].visible and party.rings[1].visible and not party.rings[2].visible,"reverse drag rings")
	check(scene.info.text.begins_with("Страж, Разведчик"),"HUD lists the reverse-drag pair")
	check(scene.camera.position.is_equal_approx(cam_c),"reverse marquee keeps camera")
	cands=target_candidates(Vector2(mid.x,mid.z))
	var q_target:Vector2=await order_any(cands,false,MOUSE_BUTTON_LEFT)
	check(q_target!=Vector2.INF,"order for the pair before the empty marquee")
	check(march.squad[0].orders.size()==1 and march.squad[1].orders.size()==1 and march.squad[2].orders.is_empty(),"pair queues before the empty marquee")
	var empty:Rect2=empty_box()
	check(empty.size!=Vector2.ZERO,"found an empty marquee area")
	var snap_c:Array=[]
	for i in 3: snap_c.append(hash(march.squad[i].orders))
	var seq_c:int=march.sequence
	var cam_empty:Vector3=scene.camera.position
	var focus_empty:Vector3=scene.focus
	var follow_empty:bool=scene.follow
	var em:Dictionary=await drag_box(empty.position,empty.end,6)
	check(em.saw_active and em.after_hidden,"empty marquee drawn then hidden")
	check(party.ids()==[0,1] and party.chosen==0,"empty marquee keeps previous selection")
	check(scene.camera.position.is_equal_approx(cam_empty) and scene.focus.is_equal_approx(focus_empty),"empty marquee keeps camera")
	check(scene.follow==follow_empty and march.sequence==seq_c,"empty marquee changes nothing else")
	for i in 3: check(hash(march.squad[i].orders)==snap_c[i],"empty marquee keeps queue %d"%i)
	check(march.squad[0].orders.size()==1 and march.squad[1].orders.size()==1 and march.squad[2].orders.is_empty(),"empty marquee leaves pair queues intact")
	await send_key(KEY_X)
	check(march.squad[0].orders.is_empty() and march.squad[1].orders.is_empty(),"X clears the pair before single marquee")
	await overview(30.,false)
	var single_box:Rect2=box_for([2],6.)
	check(excludes(single_box,[0,1]),"single box excludes the other heroes")
	cam_c=scene.camera.position
	var sm:Dictionary=await drag_box(single_box.position,single_box.end,6)
	check(sm.pending_hidden and sm.saw_active and sm.after_hidden and sm.rect.is_equal_approx(single_box),"single marquee lifecycle and rect")
	check(party.ids()==[2] and party.chosen==2 and not party.all,"single marquee picks mage")
	check(scene.buttons[2].button_pressed and not scene.buttons[3].button_pressed,"HUD button 3 pressed for single mage")
	check(party.rings[2].visible and not party.rings[0].visible and not party.rings[1].visible,"ring only under mage")
	check(scene.info.text.begins_with("Маг"),"HUD names mage")
	check(scene.camera.position.is_equal_approx(cam_c),"single marquee keeps camera")
	await overview(30.,false)
	var all_box:Rect2=box_for([0,1,2],8.)
	check(not scene._on_hud(all_box.position) and not scene._on_hud(all_box.end),"all-heroes box clear of HUD")
	cam_c=scene.camera.position
	var am:Dictionary=await drag_box(all_box.position,all_box.end,8)
	check(am.saw_active and am.after_hidden and am.rect.is_equal_approx(all_box),"all-heroes marquee lifecycle and rect")
	check(party.ids()==[0,1,2] and party.all,"all-heroes marquee picks all three")
	check(scene.buttons[3].button_pressed and not scene.buttons[0].button_pressed and not scene.buttons[1].button_pressed and not scene.buttons[2].button_pressed,"HUD shows whole party after all-heroes marquee")
	check(party.rings[0].visible and party.rings[1].visible and party.rings[2].visible,"rings under all heroes")
	check(scene.info.text.begins_with("Весь отряд"),"HUD names whole party")
	check(scene.camera.position.is_equal_approx(cam_c),"all-heroes marquee keeps camera")
	await click_at(scene.buttons[1].get_global_rect().get_center(),MOUSE_BUTTON_LEFT)
	check(party.ids()==[1] and not party.all,"HUD button narrows selection to scout")
	await click_at(scene.buttons[3].get_global_rect().get_center(),MOUSE_BUTTON_LEFT)
	check(party.ids()==[0,1,2] and party.all,"HUD all-party button restores the group")

	# D. Camera controls, RMB click and pause stay intact.
	await overview(30.,false)
	cam_c=scene.camera.position
	focus_empty=scene.focus
	var ids_d:Array=party.ids()
	var seq_d:int=march.sequence
	var mid_screen:Vector2=root.get_visible_rect().size*.5
	await send_button(mid_screen,MOUSE_BUTTON_MIDDLE,true)
	await send_move(mid_screen+Vector2(12,4),Vector2(12,4),MOUSE_BUTTON_MASK_MIDDLE)
	check(not scene.marquee.active and not scene.marquee.visible and scene.pressed_at==Vector2.INF,"MMB drag starts no marquee")
	await send_move(mid_screen+Vector2(48,16),Vector2(36,12),MOUSE_BUTTON_MASK_MIDDLE)
	await send_button(mid_screen+Vector2(48,16),MOUSE_BUTTON_MIDDLE,false)
	check(scene.focus.distance_to(focus_empty)>.05 and not scene.camera.position.is_equal_approx(cam_c),"MMB drag pans camera in exploration")
	check(is_equal_approx(scene.angle,170.) and is_equal_approx(scene.tilt,55.) and is_equal_approx(scene.span,30.),"MMB pan changes only focus")
	check(not scene.follow and party.ids()==ids_d and march.sequence==seq_d,"MMB pan keeps selection and orders")
	focus_empty=scene.focus
	var cam_before_w:Vector3=scene.camera.position
	await key_state(KEY_D,true)
	for k in 6: await process_frame
	await key_state(KEY_D,false)
	check(scene.focus.distance_to(focus_empty)>.001 and not scene.camera.position.is_equal_approx(cam_before_w),"WASD still pans in exploration")
	check(not scene.marquee.active and party.ids()==ids_d and march.sequence==seq_d,"WASD keeps selection and orders")
	var ang_before:float=scene.angle
	var tilt_before:float=scene.tilt
	await send_button(mid_screen,MOUSE_BUTTON_RIGHT,true)
	await send_move(mid_screen+Vector2(10,4),Vector2(10,4),MOUSE_BUTTON_MASK_RIGHT)
	await send_move(mid_screen+Vector2(40,14),Vector2(30,10),MOUSE_BUTTON_MASK_RIGHT)
	await send_button(mid_screen+Vector2(40,14),MOUSE_BUTTON_RIGHT,false)
	check(not is_equal_approx(scene.angle,ang_before) and not is_equal_approx(scene.tilt,tilt_before),"RMB drag still rotates and tilts")
	check(is_equal_approx(scene.span,30.) and party.ids()==ids_d and march.sequence==seq_d,"RMB rotation keeps zoom, selection and orders")
	check(not scene.marquee.active and scene.right_at==Vector2.INF,"RMB rotation leaves no marquee")
	await overview(30.,false)
	var rbox:Rect2=box_for([0,1],8.)
	check(excludes(rbox,[2]),"RMB pair box excludes mage")
	await drag_box(rbox.position,rbox.end,8)
	check(party.ids()==[0,1],"pair selected for RMB order")
	cands=target_candidates(Vector2(mid.x,mid.z))
	seq_d=march.sequence
	var rclick:Vector2=await order_any(cands,false,MOUSE_BUTTON_RIGHT)
	check(rclick!=Vector2.INF and march.sequence==seq_d+1,"RMB click issues a direct order")
	check(march.squad[0].orders.size()==1 and march.squad[1].orders.size()==1 and march.squad[2].orders.is_empty(),"RMB click orders the picked pair only")
	await send_key(KEY_X)
	check(march.squad[0].orders.is_empty() and march.squad[1].orders.is_empty(),"X clears the pair after RMB order")
	check(march.paused,"still paused before pause keys")
	await send_key(KEY_SPACE)
	check(not march.paused and not scene.paused_badge.visible and scene.buttons[4].text.contains("Пауза"),"space resumes and HUD updates")
	await send_key(KEY_SPACE)
	check(march.paused and scene.paused_badge.visible and scene.buttons[4].text.contains("Продолжить"),"space pauses and HUD updates")
	await send_key(KEY_SPACE)
	check(not march.paused and not scene.paused_badge.visible,"space resumes again before HUD guard checks")
	await send_key(KEY_SPACE)
	check(march.paused and scene.paused_badge.visible,"space pauses before HUD guard checks")

	# E. Dragging from a HUD control never starts a marquee; HUD buttons still work.
	await overview(30.,false)
	var gbox:Rect2=box_for([0,1],8.)
	check(excludes(gbox,[2]),"guard-test box excludes mage")
	await drag_box(gbox.position,gbox.end,8)
	check(party.ids()==[0,1],"pair selected before HUD guard test")
	cam_c=scene.camera.position
	focus_empty=scene.focus
	seq_d=march.sequence
	var paused_before:bool=march.paused
	var btn4:Vector2=scene.buttons[4].get_global_rect().get_center()
	var over_hero:Vector2=(seg(0)[0]+seg(0)[1])*.5
	await send_button(btn4,MOUSE_BUTTON_LEFT,true)
	await send_move(btn4.lerp(over_hero,.5),(over_hero-btn4)*.5,MOUSE_BUTTON_MASK_LEFT)
	check(not scene.marquee.active and not scene.marquee.visible and scene.pressed_at==Vector2.INF,"drag from HUD button starts no marquee")
	await send_move(over_hero,(over_hero-btn4)*.5,MOUSE_BUTTON_MASK_LEFT)
	await send_button(over_hero,MOUSE_BUTTON_LEFT,false)
	check(not scene.marquee.active and not scene.marquee.visible and scene.pressed_at==Vector2.INF,"drag from HUD button ends without marquee")
	check(party.ids()==[0,1] and scene.camera.position.is_equal_approx(cam_c) and scene.focus.is_equal_approx(focus_empty),"HUD-origin drag changes no selection or camera")
	check(march.paused==paused_before and march.sequence==seq_d,"HUD-origin drag issues nothing and toggles no pause")
	await click_at(scene.buttons[3].get_global_rect().get_center(),MOUSE_BUTTON_LEFT)
	check(party.ids()==[0,1,2] and party.all,"HUD all-party click still works")
	check(not scene.marquee.active and scene.pressed_at==Vector2.INF and march.paused==paused_before,"HUD all-party click starts no marquee and keeps pause")
	await click_at(scene.buttons[4].get_global_rect().get_center(),MOUSE_BUTTON_LEFT)
	check(march.paused!=paused_before and not scene.marquee.active and scene.pressed_at==Vector2.INF,"HUD pause click still works")
	await click_at(scene.buttons[4].get_global_rect().get_center(),MOUSE_BUTTON_LEFT)
	check(march.paused==paused_before,"HUD pause click restores state")

	# F. Cancellation by Tab, by RMB and by focus loss applies nothing.
	await overview(30.,false)
	var cbox:Rect2=box_for([0,1],8.)
	check(excludes(cbox,[2]),"cancel box excludes mage")
	var sel_before:Array=party.ids()
	var cam_f:Vector3=scene.camera.position
	await send_button(cbox.position,MOUSE_BUTTON_LEFT,true)
	await send_move(cbox.position+cbox.size*.5,cbox.size*.5,MOUSE_BUTTON_MASK_LEFT)
	check(scene.marquee.active and scene.marquee.visible,"marquee active before Tab")
	await send_key(KEY_TAB)
	check(not scene.trial and not scene.marquee.active and not scene.marquee.visible and scene.pressed_at==Vector2.INF,"Tab cancels active marquee and enters lab")
	check(party.ids()==sel_before,"Tab cancellation keeps selection")
	check(scene.hint.text.contains("ЛКМ или WASD"),"lab keeps its own hint")
	await send_button(cbox.position+cbox.size*.5,MOUSE_BUTTON_LEFT,false)
	await send_key(KEY_TAB)
	check(scene.trial and not scene.marquee.active and not scene.marquee.visible and scene.pressed_at==Vector2.INF,"return to exploration with clean marquee state")
	check(party.ids()==sel_before and scene.hint.text.contains("рамка ЛКМ"),"selection and exploration hint survive Tab round trip")
	await overview(30.,false)
	cbox=box_for([0,1],8.)
	sel_before=party.ids()
	cam_f=scene.camera.position
	focus_empty=scene.focus
	seq_d=march.sequence
	await send_button(cbox.position,MOUSE_BUTTON_LEFT,true)
	await send_move(cbox.end,cbox.size,MOUSE_BUTTON_MASK_LEFT)
	check(scene.marquee.active and scene.marquee.visible,"marquee active before RMB")
	await send_button(mid_screen,MOUSE_BUTTON_RIGHT,true)
	check(not scene.marquee.active and not scene.marquee.visible and scene.pressed_at==Vector2.INF,"RMB press cancels active marquee")
	await send_button(cbox.end,MOUSE_BUTTON_LEFT,false)
	await send_button(mid_screen,MOUSE_BUTTON_RIGHT,false)
	check(party.ids()==sel_before and scene.focus.is_equal_approx(focus_empty) and scene.camera.position.is_equal_approx(cam_f),"cancelled marquee keeps selection and camera")
	check(march.sequence==seq_d and scene.right_at==Vector2.INF and not scene.marquee.active,"cancelled marquee issues no order")
	await send_button(cbox.position,MOUSE_BUTTON_LEFT,true)
	await send_move(cbox.end,cbox.size,MOUSE_BUTTON_MASK_LEFT)
	check(scene.marquee.active and scene.marquee.visible,"marquee active before focus loss")
	scene.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	check(not scene.marquee.active and not scene.marquee.visible and scene.pressed_at==Vector2.INF,"focus loss cancels active marquee")
	await send_button(cbox.end,MOUSE_BUTTON_LEFT,false)
	check(party.ids()==sel_before and scene.camera.position.is_equal_approx(cam_f) and march.sequence==seq_d,"cancelled marquee after focus loss applies nothing")

	# G. Laboratory controls are unchanged by the exploration pan move.
	sel_before=party.ids()
	await send_key(KEY_TAB)
	check(not scene.trial and not scene.marquee.active,"Tab enters lab for control checks")
	focus_empty=scene.focus
	var cam_l:Vector3=scene.camera.position
	var lab_seq:int=march.sequence
	await send_button(mid_screen,MOUSE_BUTTON_LEFT,true)
	await send_move(mid_screen+Vector2(30,0),Vector2(30,0),MOUSE_BUTTON_MASK_LEFT)
	await send_button(mid_screen+Vector2(30,0),MOUSE_BUTTON_LEFT,false)
	check(scene.focus.distance_to(focus_empty)>.01 and not scene.camera.position.is_equal_approx(cam_l),"lab LMB drag still pans")
	check(not scene.marquee.active and not scene.marquee.visible,"lab LMB drag shows no marquee")
	check(party.ids()==sel_before and march.sequence==lab_seq,"lab pan keeps party selection and orders")
	var lab_angle:float=scene.angle
	await send_button(mid_screen,MOUSE_BUTTON_RIGHT,true)
	await send_move(mid_screen+Vector2(25,0),Vector2(25,0),MOUSE_BUTTON_MASK_RIGHT)
	await send_button(mid_screen+Vector2(25,0),MOUSE_BUTTON_RIGHT,false)
	check(not is_equal_approx(scene.angle,lab_angle),"lab RMB drag still rotates")
	await send_key(KEY_TAB)
	check(scene.trial and scene.follow and is_equal_approx(scene.span,14.) and is_equal_approx(scene.tilt,49.),"Tab returns to exploration home view")
	check(party.ids()==sel_before and not scene.marquee.active,"return keeps party selection and clean marquee")
	check(scene.hint.text.contains("рамка ЛКМ") and scene.hint.text.contains("СКМ / WASD"),"return shows the updated exploration hint")

	finish()
