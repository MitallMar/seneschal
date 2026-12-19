extends Node3D
## Presentation only. The caller filters visible units and events in world metres.
## GLB bodies face local -Z. Each limb's origin is its anatomical joint.
const NAMES = ["radan","ruta","olesh","tala","veya","sava"]
const COLOURS = [Color("e0b56d"),Color("6bc6c3"),Color("e5a283"),
    Color("abce86"),Color("c4add6"),Color("8fb5e3")]
const HEIGHTS = [1.035,.97,1.,.956,.991,1.016]
const SKIN = preload("res://actors/skin.gdshader")
const FOOT = preload("res://actors/foot.gdshader")
const FLASH = preload("res://actors/flash.gdshader")
const VEIL = preload("res://actors/veil.gdshader")
var ground
var figures = {}
var assets = {}
var effects = []
var phase = 0.
var skin = ShaderMaterial.new()
var foot = ShaderMaterial.new()
var glint = ShaderMaterial.new()
var plane = PlaneMesh.new()
var lamp = OmniLight3D.new()
var orb = SphereMesh.new()
var shaft = BoxMesh.new()
var paints = {}
var veils = {}

func setup(land):
    ground=land
    skin.shader=SKIN
    foot.shader=FOOT
    glint.shader=FLASH
    glint.render_priority=3
    plane.size=Vector2.ONE
    orb.radius=.5
    orb.height=1.
    orb.radial_segments=9
    orb.rings=5
    shaft.size=Vector3.ONE
    for name_key in NAMES+["hound","brute","listener"]:
        assets[name_key]=load("res://actors/"+name_key+".glb")
    add_child(lamp)
    lamp.light_color=Color("ffc177")
    lamp.light_energy=2.4
    lamp.omni_range=6.8
    lamp.omni_attenuation=1.07
    lamp.shadow_enabled=false
    lamp.visible=false

func _piece(parent, geo, mat):
    var m=MeshInstance3D.new()
    m.mesh=geo
    m.material_override=mat
    m.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    parent.add_child(m)
    return m

func _ink(col):
    if not paints.has(col):
        var m=StandardMaterial3D.new()
        m.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
        m.albedo_color=col
        m.emission_enabled=true
        m.emission=col
        m.emission_energy_multiplier=.86
        paints[col]=m
    return paints[col]

func _occluded_style(id):
    var key=mini(id,6)
    if not veils.has(key):
        var mat=ShaderMaterial.new()
        mat.shader=SKIN
        var veil=ShaderMaterial.new()
        veil.shader=VEIL
        veil.set_shader_parameter("pigment",COLOURS[key] if key<6 else Color("f25040"))
        veil.set_shader_parameter("hostile",key==6)
        mat.next_pass=veil
        veils[key]=mat
    return veils[key]

func _costume(u):
    return int(u.get("costume",0))%6 if u.id<0 else u.id

func _spawn(u):
    var id=int(u.id)
    var human=id<6
    var style=_costume(u)
    var key=NAMES[style] if human else u.get("kind","hound")
    if not assets.has(key):key="hound"
    var root=Node3D.new()
    add_child(root)
    var body=assets[key].instantiate()
    root.add_child(body)
    var scale_body=HEIGHTS[style] if human else ({"brute":1.24,"listener":.93,"hound":.895}[key])
    body.scale=Vector3.ONE*scale_body
    var bones={}
    for m in body.find_children("*","MeshInstance3D",true,false):
        bones[String(m.name)]=m
        m.material_override=skin
        if id<0:m.set_instance_shader_parameter("variant",1.)
    var legs=[]
    if human:
        for side in ["L","R"]:
            var leg=bones["Thigh"+side]
            var shin=bones["Shin"+side]
            var boot=bones.get("Foot"+side)
            leg.rotation_order=EULER_ORDER_ZXY
            if style>=4:
                # The long coat fully encloses the thighs. Only the boots show.
                leg.layers=0
                shin.set_instance_shader_parameter("gait",Vector2(0.,-1.))
            var a=shin.position
            var b=boot.position if boot else Vector3(0.,-.405,.05)
            legs.append({"leg":leg,"shin":shin,"boot":boot,"l1":a.length(),"l2":b.length(),
                "rest_a":atan2(-a.z,-a.y),"rest_b":atan2(-b.z,-b.y)})
    var ring=_piece(root,plane,foot)
    var tint=COLOURS[style] if human else Color("dc5f3d")
    ring.set_instance_shader_parameter("dye",tint if id>=0 else Color.TRANSPARENT)
    var warning=null
    if not human:
        warning=_piece(root,plane,foot)
        warning.set_instance_shader_parameter("state",4.)
        warning.visible=false
    return {"node":root,"body":body,"part":bones,"style":style,"ring":ring,"warning":warning,
        "dir":atan2(-u.face.x,-u.face.y),"gait":id*1.52,"prev":u.pos,"pace":0.,"run":0.,"fall":0. if u.get("hp",1)>0 else 1.,
        "ground_pos":Vector2.INF,"surface":Vector3.UP,"condition":Vector4.ZERO,"mine":0.,"swing":0.,"shield":0.,
        "stride_dir":Vector2(0.,-1.),"legs":legs,"elapsed":0.,"key":key,"covered":false}

func _normal(p):
    var sx=ground.altitude(p+Vector2(.33,0))-ground.altitude(p-Vector2(.33,0))
    var sz=ground.altitude(p+Vector2(0,.33))-ground.altitude(p-Vector2(0,.33))
    return Vector3(-clampf(sx,-.32,.32),.66,-clampf(sz,-.32,.32)).normalized()

func _floor_basis(normal,heading):
    var back=Vector3(sin(heading),0.,cos(heading)).slide(normal).normalized()
    return Basis(normal.cross(back),normal,back)

func _plant(f,side,hip_y,advance,swing,brace):
    # Solve thigh and calf in the vertical plane through the ankle. Heel lift
    # peaks half a cycle before planting. The planted sole stays horizontal.
    var limb=f.legs[side]
    var sideways=advance*f.stride_dir.x
    var forward=-advance*f.stride_dir.y+.027*brace
    var local=Vector2(limb.leg.position.x+sideways,-forward).rotated(-f.dir)
    var tilt=Vector2(f.surface.x,f.surface.z).dot(local)/f.surface.y
    var down=hip_y-.1105-swing+clampf(tilt,-.08,.08)
    var lower=sqrt(down*down+sideways*sideways)
    var length=clampf(sqrt(lower*lower+forward*forward),.123,limb.l1+limb.l2-.0001)
    var alpha=acos(clampf((limb.l1*limb.l1+length*length-limb.l2*limb.l2)/(2.*limb.l1*length),-1.,1.))
    var beta=acos(clampf((limb.l2*limb.l2+length*length-limb.l1*limb.l1)/(2.*limb.l2*length),-1.,1.))
    var pitch=atan2(forward,lower)
    var angle_a=pitch+alpha-limb.rest_a
    var angle_b=pitch-beta-limb.rest_b
    limb.leg.position.y=hip_y
    limb.leg.rotation=Vector3(angle_a,0.,atan2(sideways,down)+(.009+.087*brace)*(-1 if side==0 else 1))
    limb.shin.rotation.x=angle_b-angle_a
    if limb.boot:
        limb.boot.rotation.x=-angle_b-2.27*swing

func _pose_man(f,u,t,move_phase,bob):
    var b=f.part
    var role=f.style
    var step=f.pace
    var shield=f.shield
    var swing=f.swing
    var work=f.mine
    var dodge=u.get("dash",Vector2.ZERO)
    var evade=sin(PI*clampf((u.get("evade",.0)-.14)/.24,0.,1.)) if not dodge.is_zero_approx() else .0
    var dash=dodge.rotated(f.dir)*evade
    var recoil=f.condition.x
    var cut=sin(swing*PI*.97)
    # Walking has double support. At speed the body passes over a flexed
    # knee and rises between supports, allowing the stride to lengthen.
    var walk_height=-.014-.101*move_phase*move_phase
    var run_height=-.077+.064*pow(absf(move_phase),4.)
    var lift=step*lerpf(walk_height,run_height,f.run)-.136*evade
    var beat=sin(t*3.1)
    var strike=(.5+.5*cos(t*5.12))*work
    b.Pack.visible=u.get("packed",true) and f.fall<.56
    b.Pick.visible=work>.25
    var holster=b.has("Sheath") and b.Pack.visible and swing<=.0 and shield<=.0
    if b.has("Sheath"):
        b.Sheath.visible=holster
        b.Sheath.rotation.x=.081*move_phase
    b.GearL.visible=not b.Pick.visible and (role!=2 or not holster)
    if b.has("GearR"):b.GearR.visible=not b.Pick.visible and not holster
    b.Chest.position.y=.916+.009*beat+lift-.091*strike-.055*shield
    if role>=4:b.Chest.set_instance_shader_parameter("gait",Vector2(move_phase,step))
    b.Chest.rotation=Vector3(-(.081+.109*f.run)*step-.15*cut-.393*strike+.147*recoil-.23*evade+.17*dash.y,
        -.106*move_phase+.34*cut-.21*shield,.029*move_phase-.133*recoil-.32*dash.x)
    b.Pack.rotation.x=.042*step*bob
    b.Pack.position.y=.4+.015*step*sin(2.*f.gait-.8)
    b.Head.rotation=Vector3(.019*beat+.053*step+.021*move_phase-.08*recoil,
        .049*sin(t*1.35)-b.Chest.rotation.y*.65,0.)
    # Hips lead the stride. The heel folds back during recovery.
    var stride=.336 if role<4 else .304
    for side in 2:
        var direction=1. if side==0 else -1.
        var walk=asin(.954*direction*move_phase)*stride
        var bound=asin(.79*direction*move_phase)*.572
        var advance=lerpf(walk,bound,f.run)
        var carry=maxf(0.,direction*bob)
        var walk_lift=pow(carry,1.6)*(.238 if role<4 else .119)
        var run_lift=.153*smoothstep(-.732,.064,direction*bob)+(.11 if role<4 else .054)*carry
        var toe_lift=step*lerpf(walk_lift,run_lift,f.run)
        var brace=shield*(1.-step)
        _plant(f,side,.908+lift-.058*brace,advance+.119*brace*direction,toe_lift,brace)
    b.ArmR.rotation=Vector3(.047+move_phase*.47,.11,.041)
    b.ArmL.rotation=Vector3(.049-move_phase*.31,-.1,-.051)
    b.HandR.rotation=Vector3(-.219+.084*move_phase,.01,-.023)
    b.HandL.rotation=Vector3(.02+.046*move_phase,.0,.0)
    b.GearL.rotation=Vector3.ZERO
    if holster:
        b.ArmR.rotation.x+=.112*step
        b.HandR.rotation.x+=.281*step-.163
        if role==2:
            b.ArmL.rotation.x-=.138*move_phase
            b.HandL.rotation.x+=.27*step-.109
    if work>.0:
        b.ArmR.rotation.x=1.86*work-strike*.91
        b.HandR.rotation.x=-.91*strike-.27*work
        b.ArmL.rotation.x=.74*work-.43*strike
        b.HandL.rotation.y=-.83*work
    elif role<3:
        # Draw back, then cut diagonally. A shield closes across the chest.
        b.ArmR.rotation.x+=.82*cut+.32*swing
        b.HandR.rotation.x+=.75*swing-.939*cut
        b.ArmR.rotation.y+=.53*cut-.69*swing
        b.HandR.rotation.y+=.504*cut-.219*swing
        b.GearR.rotation=Vector3(.17,-.33+.13*cut,.53*cut)
        if role<2:
            b.ArmL.rotation.x+=shield*.893+cut*.13
            b.HandL.rotation.x-=.193*shield
            b.HandL.rotation.y=-.65*shield
            b.GearL.rotation=Vector3(-shield*.58,-.38-.502*shield,.014)
        else:
            b.ArmL.rotation.x+=.556*(1.-swing)*cut
            b.HandL.rotation.y-=.49*cut
            b.GearL.rotation.y=.54
    elif role==3:
        # Nock alongside the cheek and extend the bow arm.
        b.ArmL.rotation.x+=1.374*cut
        b.HandL.rotation.x-=1.04*cut
        b.GearL.rotation=Vector3(-.367*cut,.406,.633-.547*cut)
        b.ArmR.rotation=Vector3(.89*cut,.71*cut,.25*cut)
        b.HandR.rotation=Vector3(.82*cut-.22,.701*cut,.0)
    else:
        b.ArmL.rotation.x=.096*step+.171*cut+.18*swing
        b.GearL.rotation.x=-b.ArmL.rotation.x-.329*cut+.07*step
        b.ArmR.rotation.x+=1.212*cut
        b.HandR.rotation.x-=.672*cut
        b.HandR.rotation.y+=.18*cut
    f.body.position=Vector3(.71*f.fall,.35*f.fall,.018*step-.084*cut).rotated(Vector3.UP,f.dir)
    f.body.rotation.z=f.fall*1.524

func _pad(t:Transform3D,center:Vector3):
    # Three ellipsoids and projecting claws, in the coordinates used by bake.py.
    var x=t.basis.x.y
    var y=t.basis.y.y
    var z=t.basis.z.y
    var pad=Vector3(x*.029,y*.047,z*.079).length()
    var claw=.037*y+.097*z
    return (t*center).y-.043*absf(x)-maxf(pad,claw)

func _pose_beast(f,u,t,move_phase,bob):
    var b=f.part
    var wind=u.get("wind",0.)
    var step=f.pace
    var attack=f.swing
    var lunge=sin(attack*PI)
    var kick=f.condition.x
    b.Chest.rotation=Vector3(.173*wind-.215*lunge+.065*bob*step-.181*kick,
        move_phase*.098,.034*sin(t*3.))
    b.Chest.position.y=.66+.046*absf(bob)*step+.017*sin(t*4.)-.128*wind
    b.Head.rotation=Vector3(.23*wind-.241*lunge+.044*cos(t*5.),sin(t*1.8)*.089,0.)
    b.Jaw.rotation.x=-.154-.514*wind-.318*attack
    b.Tail.rotation.y=sin(t*3.)*.331+move_phase*.42
    b.Tail.rotation.x=.512*wind-.451*lunge
    for side in 2:
        var left=side==0
        var m=move_phase if left else -move_phase
        var tuck=step*maxf(0.,bob if left else -bob)
        var thigh=b.ThighL if left else b.ThighR
        var leg=b.ShinL if left else b.ShinR
        var arm=b.ArmL if left else b.ArmR
        var paw=b.HandL if left else b.HandR
        thigh.rotation.x=m*.71+tuck*.34+.47*wind
        leg.rotation.x=-tuck*.77-.39*wind
        arm.rotation.x=-m*.723-tuck*.39+.624*lunge-.343*wind
        paw.rotation.x=.78*tuck+.44*wind
    f.body.position=Vector3(.34*f.fall,.27*f.fall,.116*wind-.282*lunge).rotated(Vector3.UP,f.dir)
    f.body.rotation.z=f.fall*1.51
    if f.fall==0.:
        # Keep at least one paw down in stance. At a gallop allow a short
        # suspension phase between the diagonal supports.
        var low=1.
        for side in 2:
            var x=1. if side==0 else -1.
            var fore=b.HandL if side==0 else b.HandR
            var rear=b.ShinL if side==0 else b.ShinR
            var toe_f=_pad(fore.global_transform,Vector3(.030*x,-.376,-.201))
            var toe_b=_pad(rear.global_transform,Vector3(.033*x,-.372,.136))
            low=minf(low,minf(toe_f,toe_b)-f.node.position.y)
        f.body.position.y-=clampf(low-.035*step*absf(move_phase),-.054,.131)

func update_view(units:Array,active:int,selected:Array,events:Array,dt:float):
    var seen={}
    phase+=dt
    lamp.visible=false
    var camera=get_viewport().get_camera_3d()
    var to_eye=Vector2.ZERO
    if camera:
        to_eye=Vector2(camera.global_basis.z.x,camera.global_basis.z.z).normalized()*3.8
    for u in units:
        var id=int(u.id)
        seen[id]=true
        if figures.has(id) and (figures[id].style!=_costume(u) or (id>=6 and figures[id].key!=u.get("kind","hound"))):
            figures[id].node.queue_free()
            figures.erase(id)
        if not figures.has(id):figures[id]=_spawn(u)
        var f=figures[id]
        var human=id<6
        var dead=u.get("hp",1.)<=0
        var pilot=id==active and id>=0 and not dead
        var covered=not dead and id>=0 and not to_eye.is_zero_approx() and not ground.ray(u.pos,u.pos+to_eye)
        if f.covered!=covered:
            var mat=_occluded_style(id) if covered else skin
            for m in f.part.values():m.material_override=mat
            f.covered=covered
        var pos=ground.point(u.pos)
        var walked=f.prev.distance_to(u.pos)
        f.node.position=pos
        if f.ground_pos!=u.pos:
            f.ground_pos=u.pos
            f.surface=_normal(u.pos)
        if dt>0.:
            if u.face.length_squared()>.01:
                var angle=atan2(-u.face.x,-u.face.y)
                f.dir=lerp_angle(f.dir,angle,minf(1.,dt*(27. if u.get("attack",0.)>0. else 14.)))
            if human and walked>.0001:
                f.stride_dir=f.prev.direction_to(u.pos).rotated(f.dir)
            if human:
                f.run=move_toward(f.run,smoothstep(1.86,3.98,walked/dt),dt*7.)
                var cadence=lerpf(3.46,2.17,f.run)/f.body.scale.y
                f.gait+=minf(walked*cadence,dt*13.8)
            else:
                f.gait+=minf(walked,dt*7.2)*3.47
            if not dead:f.elapsed+=dt
            f.pace=move_toward(f.pace,1. if u.get("moving",false) and not dead else 0.,dt*7.)
            f.fall=move_toward(f.fall,1. if dead else 0.,dt*3.7)
            f.mine=move_toward(f.mine,1. if u.get("working",false) and not dead else 0.,dt*6.)
            f.shield=move_toward(f.shield,1. if u.get("guard",false) else 0.,dt*9.)
        f.prev=u.pos
        f.body.rotation.y=f.dir
        f.swing=u.get("attack",0.) if not dead else .0
        var condition=Vector4(0. if dead else u.get("hit",0.),f.fall,
            1. if u.get("rage",false) else 0.,1. if u.get("slow",0.)>0. else 0.)
        if condition!=f.condition:
            for m in f.part.values():m.set_instance_shader_parameter("condition",condition)
            f.condition=condition
        if human:_pose_man(f,u,f.elapsed+id*1.673,sin(f.gait)*f.pace,cos(f.gait))
        else:_pose_beast(f,u,f.elapsed+id*1.673,sin(f.gait)*f.pace,cos(f.gait))
        var size=2.16 if human else f.body.scale.y*2.85
        f.ring.transform=Transform3D(_floor_basis(f.surface,f.dir).scaled(Vector3.ONE*size),Vector3.UP*.073)
        var state=2. if pilot else (1. if id>=0 and id in selected else 0.)
        if dead or not human:state=3.
        f.ring.set_instance_shader_parameter("state",state)
        if pilot:
            lamp.visible=true
            lamp.position=pos+Vector3(.36,2.52,.23)
        if not human:
            var wind=u.get("wind",0.)
            f.warning.visible=wind>0. and not dead
            if f.warning.visible:
                var dest=u.get("wind_to",u.pos+u.face)
                var diameter=2.*u.get("wind_radius",1.15)
                var at=ground.point(dest,.084)
                f.warning.global_transform=Transform3D(_floor_basis(_normal(dest),.0).scaled(Vector3.ONE*diameter),at)
                f.warning.set_instance_shader_parameter("progress",wind)
    for id in figures.keys():
        if not seen.has(id):
            figures[id].node.queue_free()
            figures.erase(id)
    for e in events:_event(e)
    _animate_effects(dt)

func _flash(where,col,shape,size,duration,angle=.0):
    var m=_piece(self,plane,glint)
    m.position=where
    m.set_instance_shader_parameter("shape",float(shape))
    m.set_instance_shader_parameter("dye",col)
    m.rotation.y=angle
    m.scale=Vector3.ONE*size
    effects.append({"node":m,"age":.0,"duration":duration,"size":size,"shape":shape})
    return m

func _projectile(e,a,b):
    var arrow=e.type=="arrow"
    var slot=e.get("skill",-1)
    var col=Color("fdd79c") if arrow else (Color("cefa87") if e.id>=6 else Color("acd8ff"))
    var area=.0
    if e.id==3 and slot==1:
        col=Color("cbe383")
        area=2.2
    if e.id==4 and slot>=0:
        col=Color("ffe3a3") if slot==0 else Color("83caf6")
        area=3.15 if slot==0 else 4.
    if e.id==5 and slot==0:col=Color("7eedaf")
    var len_m=e.pos.distance_to(e.to)
    var span=clampf(len_m/27.,.07,.42)
    var root=Node3D.new()
    add_child(root)
    root.position=a
    var m=_piece(root,shaft,_ink(col))
    var width=.021 if arrow else .026
    m.scale=Vector3(width,width,.73 if arrow else .31)
    m.position.z=.37 if arrow else .15
    if arrow:
        var tip=_piece(root,orb,_ink(col))
        tip.scale=Vector3(.048,.048,.155)
        for side in [-1,1]:
            var feather=_piece(root,shaft,_ink(col))
            feather.position=Vector3(float(side)*.019,0.,.667)
            feather.rotation.y=float(side)*.46
            feather.scale=Vector3(.024,.024,.15)
    else:
        var core=_piece(root,orb,_ink(col))
        core.scale=Vector3.ONE*.106
        var haze=_piece(root,plane,glint)
        haze.set_instance_shader_parameter("shape",3.)
        haze.set_instance_shader_parameter("dye",col)
        haze.scale=Vector3.ONE*.49
        for i in range(1,6):
            var mote=_piece(root,orb,_ink(col))
            mote.scale=Vector3.ONE*(.057-.007*i)
            mote.position=Vector3(sin(i)*.037,.023*cos(i),i*.122)
    effects.append({"node":root,"age":-e.get("delay",.0),"duration":e.get("duration",span),"a":a,"b":b,
        "color":col,"height":minf(1.,len_m*.058),"shape":-1,"area":area})

func _event(e):
    var id=int(e.get("id",-1))
    var human=id<6
    var slot=e.get("skill",-1)
    var a=ground.point(e.pos)
    match e.type:
        "arrow","magic":
            _projectile(e,a+Vector3.UP*(1.28 if human else .94),ground.point(e.to,.88))
        "hit","kill":
            var col=Color("ffa374") if human else Color("f98552")
            var high=1.16 if human else .75
            _flash(a+Vector3.UP*high,col,2,1.54 if e.type=="kill" else .94,.188)
        "block":
            _flash(a+Vector3.UP*1.04,Color("ffefb9"),2,1.8,.193)
            _flash(a+Vector3.UP*.15,Color("f4d18c"),1,1.89,.38)
        "slash":
            var heading=e.to-e.pos
            if heading.is_zero_approx() and figures.has(id):
                heading=-Vector2(sin(figures[id].dir),cos(figures[id].dir))
            var size=clampf(heading.length()*1.97,2.63,4.6) if human else 2.92
            var color=Color("ffe6af") if human else Color("fc754a")
            if human and slot>=0:
                color=COLOURS[id].lightened(.31)
                if id==0 and slot==1:
                    _flash(a+Vector3.UP*.12,Color("e0b56d8e"),1,6.8,.39)
            var glow=_flash(a+Vector3.UP*(1.06 if human else .78),
                color,0,size,.235,atan2(-heading.x,-heading.y))
            glow.rotation.z=.196 if human else -.16
        "heal":
            _flash(a+Vector3.UP*.23,Color("7eedaf"),1,2.36,.63)
            _flash(a+Vector3.UP*1.05,Color("b1ffc8"),2,1.33,.476)
        "dodge":
            _flash(a+Vector3.UP*.26,Color("b9dfdb78") if human else Color("d18a685d"),1,1.5,.209)
        "down":
            _flash(a+Vector3.UP*.32,Color("ef544584"),1,2.2,.53)

func _animate_effects(dt):
    for i in range(effects.size()-1,-1,-1):
        var fx=effects[i]
        fx.age+=dt
        var t=clampf(fx.age/maxf(fx.duration,.001),0.,1.)
        var n=fx.node
        n.visible=fx.age>=0.
        if not n.visible:continue
        if t>=1.:
            if fx.shape==-1:
                _flash(fx.b,fx.color,2,.81,.157)
                if fx.area>0.:
                    var dye=fx.color
                    dye.a=.49
                    _flash(fx.b-Vector3.UP*.70,dye,1,fx.area*2.,.345)
            n.queue_free()
            effects.remove_at(i)
            continue
        if fx.shape==-1:
            var delta=fx.b-fx.a
            n.position=fx.a.lerp(fx.b,t)+Vector3.UP*(fx.height*t*(1.-t)*4.)
            var tangent=delta+Vector3.UP*(fx.height*(4.-8.*t))
            if Vector2(delta.x,delta.z).length()>.001:
                n.look_at(n.position+tangent,Vector3.UP)
        else:
            n.set_instance_shader_parameter("progress",t)
            if fx.shape==2:
                n.scale=Vector3.ONE*fx.size*(.31+1.23*sqrt(t))
                n.position.y+=dt*.68
