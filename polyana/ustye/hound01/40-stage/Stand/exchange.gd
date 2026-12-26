extends RefCounted
## A deterministic rehearsal. Time can stop in the last wind-up pose indefinitely.
const Actor=preload("res://hound.gd")
const Guard=preload("res://defender.gd")
var dog
var guard
var branch="hold"
var point=Vector3.ZERO
var contact_time=0.
var lead
var from_start:Transform3D
var side_step=0.
var clock=0.
var previous=-1.
var events=[]
var waiting=false
var finished=false
var line_error=INF
var actual_gap=INF
var final_pose=Transform3D.IDENTITY
var hold_at=0.
var at=0.
var approach=[]
var site:Vector3

func build(field,unit):
    dog=unit
    guard=Guard.new().build(field)
    var strike=dog.clips.strike
    for cue in strike.events:
        if cue.name=="contact":contact_time=cue.t
    assert(contact_time>0.)
    point=Actor.path_sample(strike.fang,contact_time)
    dog.pose("strike",contact_time)
    guard.place(point,contact_time,dog.edge())
    site=guard.site
    reset()
    return self

func reset(long_run:=false,edge:=0.):
    branch="hold"
    side_step=edge
    guard.site=site+Vector3.RIGHT*edge
    approach=["alert","start","run","run","stop","prepare"] if long_run else ["prepare"]
    lead=dog.route(approach)
    from_start=lead.end.affine_inverse()
    hold_at=lead.length
    waiting=false
    finished=false
    clock=0.
    previous=-1.
    events=[]
    guard.actor.visible=true
    line_error=INF
    actual_gap=INF
    seek(0.)

func duration():
    return hold_at+(dog.clips[branch].duration if branch!="hold" else 0.)

func choose(response:String)->bool:
    if not waiting or response not in ["strike","miss","interrupt"]:return false
    branch=response
    if branch=="strike" and not is_finite(guard.pierce(guard.ridge)):
        branch="miss"
    waiting=false
    clock=hold_at
    previous=-1.
    return true

func seek(t:float):
    clock=clampf(t,0.,duration())
    at=clock-hold_at
    if at<-.000001 or branch=="hold":
        dog.sample(lead,clock,from_start)
        guard.act("hold",0.)
        waiting=clock>=hold_at-.000001
        return
    waiting=false
    # If advancing over an event, evaluate its geometry at the event itself,
    # even when the display never draws that particular instant.
    if previous<contact_time and at>=contact_time-1e-7 and events.is_empty():
        dog.pose(branch,contact_time)
        guard.act("hold" if side_step!=0. else branch,contact_time)
        var tip=dog.fang()
        line_error=tip.distance_to(point)
        actual_gap=dog.edge().z-guard.pierce(dog.edge())
        if branch=="strike" and absf(actual_gap)<.005 and line_error<.005:
            events.append("contact")
        elif branch=="miss":
            events.append("pass")
        elif branch=="interrupt":
            events.append("cancel")
    previous=at
    dog.pose(branch,at)
    guard.act("hold" if side_step!=0. else branch,at)
    finished=clock>=duration()-.000001
    final_pose=dog.transform

func tick(dt:float):
    if not waiting and not finished:seek(clock+dt)

func caption():
    if waiting:return "Выберите ответ"
    if at<0.:return "Вдоль тропы" if dog.phase!="prepare" else "Перед броском"
    if branch=="interrupt":return "Выпад прерван"
    if at<contact_time:return "Бросок"
    if branch=="strike":return "Удар в щит" if not events.is_empty() else "Вне контакта"
    if at<.45:return "Промах"
    if at<.85:return "Время для ответа"
    return "Возврат в стойку"
