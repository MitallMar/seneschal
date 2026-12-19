extends SceneTree
# Exhaustive on the declared brief incident only. Each path is independently reconstructed in a clean model.
const M = preload("res://trip.gd")
var failures = []
var expectations = 0
var paths = 0
var totals = {}
func check(ok,details):
    expectations+=1
    if not ok and failures.size()<10:failures.append(details)

func one(plan,action,bale,route,gift,late):
    var m=M.new()
    var start=m.purse
    var reserve_before_prep=m.reserve+32
    var flags=[plan,action,bale,route,gift,late]
    if late:m.seconds+=5000
    check(m.mass()==23260 and m.volume()==27760,flags)
    check(not m.take("sell") and not m.take("retrieve") and not m.take("verify"),flags)
    if bale:check(m.change_bale(),flags)
    if plan!="pass":
        check(m.take("look"),flags)
        var s=m.seconds
        check(not m.take("look") and m.seconds==s,flags)
        check(m.take(plan),flags)
        check(not m.take("home") and not m.change_bale(),flags)
        if plan=="all":check(not m.take("shade"),flags)
        check(m.take(action) and not m.take(action),flags)
        if action=="block":
            check(m.injured and m.counts.cloth==2,flags)
            check(not m.take("home"),flags)
            check(m.take("bind") and not m.take("bind"),flags)
            check(m.counts.ore==0 and m.counts.cloth==1 and not m.change_bale(),flags)
        check(m.counts.wick+m.spent==3,flags)
    check(not m.overload() and m.counts.ore+int(m.ground)==1,flags)
    check(m.take("home") and m.take("rethink") and m.take("home"),flags)
    var forecast=m.quote(route,m.arrival(route))
    var old_bale=m.ground
    check(m.take(route) and forecast==m.invoice,flags)
    var bill=m.invoice
    var sale=(m.counts.ore*12+[0,6,12,36 if m.seconds<=18*3600 else 24][m.counts.wick])
    check(bill.gross==4*sale and bill.duty+bill.dues==sale,flags)
    var gain=3*sale-32-(16 if route=="boat" else 0)
    check(bill.share*3+bill.pot==gain,flags)
    check(not m.take("again") and not m.take("sleep"),flags)
    check(m.take("sell") and not m.take("sell"),flags)
    check(m.counts.ore==0 and m.counts.wick==0 and not m.change_bale(),flags)
    check(bill.share==m.purse-start and m.reserve-reserve_before_prep==bill.pot,flags)
    check(m.invoice.n+m.spent==3*int(m.taken),flags)
    check(m.invoice.bales+int(m.ground)==1,flags)
    var personal_cost=0
    var rest_cost=20 if action=="block" else 12
    if gift!="save":
        personal_cost=24 if gift=="light" else 20
        var valid=m.purse>=personal_cost+rest_cost and (gift!="light" or bill.n==3)
        check(m.take(gift)==valid,flags)
        if not valid:return
        check(not m.take("sister") and not m.take("light"),flags)
    check(m.take("sleep") and not m.take("sleep"),flags)
    check(m.heard==(gift!="save") and not m.verified,flags)
    check(m.purse==start+bill.share-rest_cost-personal_cost and m.purse>=0,flags)
    check(not m.injured and m.day==(14 if action=="block" else 13),flags)
    check(m.take("again") and not m.take("again") and not m.take("retrieve"),flags)
    check(m.slow_detour!=m.heard and not m.take("finish") and not m.take("sell"),flags)
    check(m.take("inspect") and not m.take("inspect"),flags)
    check(m.take("verify") and not m.take("verify"),flags)
    check(m.take("retrieve")==old_bale and not m.take("retrieve"),flags)
    check(m.invoice.bales+m.counts.ore==1 and not m.ground and m.counts.wick==0,flags)
    check(m.take("finish") and not m.take("finish") and not m.take("post"),flags)
    paths+=1
    totals[m.gesture]=totals.get(m.gesture,0)+1

func _initialize():
    for plan in ["post","all","pass"]:
        for action in ([""] if plan=="pass" else (["shade","flash","block"] if plan=="post" else ["flash","block"])):
            for bale in [false,true]:
                for r in ["boat","ridge"]:
                    for gift in ["sister","light","save"]:
                        for late in [false,true]:one(plan,action,bale,r,gift,late)
    var q=M.new()
    q.counts.wick=3
    check(q.quote("ridge",q.CLOSE).wick_q==144,"last second")
    check(q.quote("ridge",q.CLOSE+1).wick_q==96,"first late second")
    for x in range(10):
        check(q.change_bale() and q.counts.ore+int(q.ground)==1,"one parcel")
    for heard in [false,true]:
        for approach in ["again_ridge","again_boat"]:
            var b=M.new()
            for cmd in ["look","post","shade","home","boat","sell"]:
                check(b.take(cmd),cmd)
            if heard:check(b.take("light"),"gift")
            check(b.take("sleep"),"rest")
            var when=b.seconds
            check(b.take(approach) and b.slow_detour==(approach=="again_boat"),"choose a road")
            check(b.seconds-when==(90 if b.slow_detour else 70)*60,"travel time")
    print("RESULT completed=",paths," checks=",expectations," events=",totals," fails=",failures)
    quit(0 if not failures else 1)
