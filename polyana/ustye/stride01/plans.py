"""One vocabulary for the four forms; aliases map to the unaltered source takes."""
from workpoints import *
import shutil

LABELS={
'Idle':'Стойка','StartR':'Начать шаг вправо','StepR':'Шаг вправо','BrakeR':'Торможение справа',
'StartL':'Начать шаг влево','StepL':'Шаг влево','BrakeL':'Торможение слева',
'PivotR':'Повернуть вправо на 90°','PivotL':'Повернуть влево на 90°','Hit':'Вздрагивание от удара',
'Sweep':'Взмах целиком','Ambush':'Засада целиком','Hide':'Поджать ноги','Lurk':'Затаиться',
'Surface':'Выйти из засады','Wind':'Занести лопату','Poise':'Выдержать замах','SweepOut':'Смести и вернуться',
'Lower':'Отменить замах','Nip':'Щипок малой клешнёй','Snatch':'Захват целиком','Reach':'Подать крюк',
'Latch':'Зажать ремень','Tension':'Натянуть ремень','Draw':'Потянуть к себе','Release':'Выпустить ремень',
'Slip':'Промах крюком','LetGo':'Отпустить до тяги','Cleave':'Удар с отскоком целиком','Bury':'Застревание целиком',
'Raise':'Поднять молот','Rock':'Отбить от камня','Sink':'Увязнуть в рыхлом грунте','Strain':'Дёрнуть застрявший молот',
'Free':'Высвободить молот','Relax':'Отвести молот','Close':'Сомкнуть створки','Hold':'Держать проход',
'Open':'Развести створки','TurnR':'Закрытый поворот вправо','TurnL':'Закрытый поворот влево',
'Press':'Толчок сомкнутыми плитами','Measure':'Пробное смыкание'}
PLANS={
'K01':[('Из засады','Hide Lurk Lurk Surface Poise SweepOut'),('Ложный замах','Wind Poise Lower Nip'),('После попадания','Hit Wind SweepOut')],
'K02':[('Удержать и потянуть','Reach Latch Tension Draw Release'),('Ранний отпуск','Reach Latch LetGo Nip'),('Пустой крюк','Reach Slip Hit')],
'K03':[('Молот увяз','Raise Sink Strain Free'),('По камню','Raise Rock'),('Отвод молота','Raise Relax Hit')],
'K04':[('Перехватить проход','Measure Close Press Hold TurnR Open'),('Смена стороны','Close TurnL Press Open'),('Проверка прохода','Measure Hit Close Open')]}
BASE=[('Сменить направление','StartR StepR StepR BrakeR StartL StepL StepL BrakeL'),
      ('Повернуть и пойти','PivotR StartL StepL BrakeL PivotL'),('Поворот туда и обратно','PivotL PivotR')]
CAPTIONS=dict(K01='Лопата и малая клешня',K02='Крюк и подвижный палец',K03='Молот и подпорка',K04='Две створки')
SPANS=dict(K01=2.58,K02=2.45,K03=3.68,K04=4.26)
VIEWS=dict(K01=[-25,28,.32,.40],K02=[-38,19,.49,.25],K03=[-18,24,.73,.41],K04=[3,33,.52,.52])

def describe(work,base,key):
    root=base/key
    spec=read(root/'route.json')
    roles=spec['roles']
    clips=spec['clips']
    moves={}
    choices=[]
    def plan(label,line):
        steps=line.split()
        origin=[0.,0.,0.]
        sequence=[]
        duration=0
        last=None
        for role in steps:
            clip=clips[roles[role]]
            if last is not None:assert last==clip['begin'],(key,line,role)
            last=clip['end']
            tick=round(clip['duration']*120)
            sequence.append(dict(role=role,start=duration,base=origin))
            duration+=tick
            t,x,z,yaw=clip['root'][-1]
            a,b,c=origin
            origin=[a+x*np.cos(c)+z*np.sin(c),b+z*np.cos(c)-x*np.sin(c),c+yaw]
        choices.append(dict(label=label,ticks=duration,parts=sequence))
    for label,seq in PLANS[key]+BASE:plan(label,seq)
    for role in LABELS:
        if role not in roles:continue
        name=roles[role]
        data=clips[name]
        plan(LABELS[role],role)
        moves[role]=dict(name=name,old=data['source'],label=LABELS[role],ticks=len(data['root'])-1,
                        root=np.round(np.array(data['root'])[:,1:],8).tolist(),contacts=data['contacts'])
    assert len(moves)==len(clips)
    if key=='K02':
        r=Rig(work,key)
        bind,trace=strip_ref(work)
        _,_,_,poses=result(base/'qa',key)
        for role,m in moves.items():
            name=m['name']
            mat,joint,p=poses[name]
            b=strip(mat,joint,role,clips[name],bind,trace)
            if b is None:continue
            t=b[0]
            rr=C@t
            m['strap']=np.round(np.column_stack([rr[:,:3,3],R.from_matrix(rr[:,:3,:3]).as_quat()]),8).tolist()
            offset=clips[name].get('strip_offset',0)*4
            m['visible']=[max(0,44-offset),min(len(t)-1,172-offset)] if 'strip_offset' in clips[name] else [0,len(t)-1]
    return dict(key=key,title=TITLES[key],tag=CAPTIONS[key],moves=moves,choices=choices,
                family=len(PLANS[key]+BASE),scale=SCALE[key],span=SPANS[key],view=VIEWS[key])

def install(work,base,key,blends,release):
    src=base/key
    out=release/key
    out.mkdir(parents=True,exist_ok=False)
    for file in [key+'.glb','route.json','proof.json','gesture.json','interference1.json','blender.json']:
        shutil.copyfile(src/file,out/file)
    shutil.copyfile(blends/key/(key+'.blend'),out/(key+'.blend'))
    for tag in ['feet']+(['sweep','limit','arc'] if key=='K01' else (['grip'] if key=='K02' else [])):
        shutil.copyfile(source(work,key,tag),out/(tag+'.json'))
    write(out/'program.json',describe(work,base,key))

if __name__=='__main__':
    work,base,blends,dst=map(Path,sys.argv[1:5])
    for key in KEYS:install(work,base,key,blends,dst)
    program=[read(dst/k/'program.json') for k in KEYS]
    write(base/'qa/stage/program.json',program)
    print([(d['key'],len(d['moves']),len(d['choices'])) for d in program])
