"""Small independent transitions, all times relative to the local expedition."""
def cases(L,H,visit):
    def take(key,level,tool=True):
        if not tool:
            return None
        l=L[key]
        n=l['count']
        count=max(1,n-1) if level==0 else n
        return dict(count=count,grade=['сомнительная','обычная','отборная'][level],
                    seconds=40+(l['work_s']*[5,4,3][level]+3)//4,
                    g=(l['g']*count+n-1)//n,ml=(l['ml']*count+n-1)//n)
    assert take('iron',0)==dict(count=3,grade='сомнительная',seconds=265,g=4500,ml=1800)
    assert take('rose',0)['count']==1 and take('iron',2)['seconds']==175
    assert take('iron',1,False) is None
    def state(day,player,rival,inflow):
        stock=1
        for event in (player,rival):
            if event and stock:
                stock-=1
        if stock==0 and day>=L['iron']['renew_days'] and inflow:
            return 'слабая'
        return 'обычная' if stock else 'пусто'
    days=[state(*x) for x in [(1,True,False,True),(1,False,True,True),(1,False,False,True),
                               (18,True,False,False),(18,True,False,True)]]
    assert days==['пусто','пусто','обычная','пусто','слабая']
    def exposed(key,trigger,where,t):
        h=H[key]
        start=trigger+h['delay_s']
        target={'reply':'near','cross':'far','dust':'rail'}[key]
        return where==target and start<=t<start+h['active_s']
    assert [exposed('cross',480,'far',t) for t in (484,485,488,489)]==[False,True,True,False]
    assert not exposed('cross',480,'near',485)
    assert exposed('reply',0,'near',3) and not exposed('reply',0,'clay',3)
    assert exposed('dust',1215-110,'rail',visit('detour')['rail_s'])
    assert not exposed('dust',1215,'rail',visit('detour')['rail_s'])
    assert exposed('dust',1215,'rail',visit('carry')['rail_s'])
    return dict(levels=[take('iron',i) for i in range(3)],days=days,
                timing=dict(scan_s=20,pack_s=20,drop_s=10,loaded_extra_s=30,cart_s=1215),
                shifted_cart_s=1105,deadline_s=2065)
