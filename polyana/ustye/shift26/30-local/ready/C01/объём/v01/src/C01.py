from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from kit import *
def chest():
    base=Part('C01_Base')
    lid=Part('C01_Lid',(0,.296,.575))
    tag=Part('C01_Tag')
    lock=Part('C01_Lock')
    stock=Part('C01_Stores')
    for s in (-1,1):
        base.box('Oak',(s*.421,0,.038),(.143,.54,.076),.009)
        base.box('Iron',(s*.421,0,.010),(.149,.545,.020),.004)
    for i in range(4):base.box('Oak',(0,(i-1.5)*.136,.091),(1.075,.134,.042),.003)
    for i in range(4):
        z=.126+i*.1215
        for sign in (-1,1):
            base.box('Oak',(0,sign*.261,z),(1.088,.041,.119),.004)
            base.box('Oak',(sign*.523,0,z),(.042,.482,.119),.004)
    for s in (-1,1):
        # Base rails, end plates and forged corner straps.
        for j in (-1,1):
            base.box('Iron',(s*.512,j*.285,.310),(.066,.010,.471),.003)
            base.box('Iron',(s*.547,j*.247,.310),(.011,.076,.471),.003)
            base.box('Oak',(s*.484,j*.221,.326),(.032,.035,.43),.003)
            for z in (.116,.503):
                base.rivet((s*.519,j*.291,z),Y*j,.012)
                base.rivet((s*.553,j*.249,z),X*s,.012)
        for j in (-1,1):
            base.box('Iron',(s*.351,j*.285,.309),(.066,.012,.478),.003)
            for z in (.123,.285,.503):base.rivet((s*.351,j*.291,z),j*Y,.013)
        for y in (-.11,.11):
            base.box('Iron',(s*.548,y,.369),(.015,.057,.086),.003)
            base.rod('Rivet',(s*.549,y,.371),(s*.565,y,.371),.017,10)
        base.path('Twine',[(s*.556,-.11,.368),(s*.568,-.129,.32),(s*.568,-.111,.264),(s*.568,-.077,.237),(s*.568,0,.232),(s*.568,.077,.237),(s*.568,.111,.264),(s*.568,.129,.32),(s*.556,.11,.368)],.0115,8)
        for i in range(8):
            base.ring('Flax',(s*.568,-.054+i*.015,.233),Y,.012,.012,.0027,9,5)
        for i in range(3):
            a=s*.351+(i-1)*.025
            part=lid if i==1 else base
            part.rod('Iron',(a-.0117,.296,.575),(a+.0117,.296,.575),.016,10)
        base.rod('Rivet',(s*.351-.042,.296,.575),(s*.351+.042,.296,.575),.008,8)
        base.box('Iron',(s*.351,.289,.551),(.071,.011,.029),.002)
    # Thick plank lid with a stepped outline and two hand bent closures.
    for i in range(5):
        yy=(i-2)*.116
        lid.box('Oak',(0,yy,.593),(1.126,.114,.067),.005)
    for s in (-1,1):
        lid.box('Oak',(s*.509,0,.653),(.099,.578,.055),.005)
        lid.box('Iron',(s*.351,0,.648),(.079,.578,.043),.004)
        lid.box('Iron',(s*.351,-.290,.611),(.079,.019,.106),.003)
        lid.box('Iron',(s*.351,.288,.621),(.079,.015,.085),.003)
        for y in (-.236,-.066,.066,.235):
            lid.rivet((s*.351,y,.67),Z,.014)
        for y in (-.252,.252):lid.rivet((s*.51,y,.681),Z,.013)
        lid.rivet((s*.351,-.299,.596),-Y,.014)
    # Thumb plate and keeper.
    lid.box('Iron',(0,-.224,.637),(.107,.142,.019),.004)
    lid.box('Iron',(0,-.298,.542),(.104,.017,.19),.004)
    lid.box('Iron',(0,-.299,.447),(.071,.012,.035),.003)
    lid.rivet((0,-.199,.646),Z,.015)
    lid.rivet((0,-.307,.587),-Y,.015)
    base.box('Iron',(0,-.281,.424),(.146,.012,.109),.004)
    for s in (-1,1):base.rivet((s*.058,-.287,.405),-Y,.009)
    lock.box('Brass',(0,-.305,.439),(.069,.018,.065),.005)
    lock.box('Soot',(0,-.314,.435),(.011,.002,.023),.001)
    lock.rivet((0,-.315,.443),-Y,.009,'Soot')
    # Replaceable ochre tally, incised twice, fixed to the stationary body.
    tag.box('Hide',(.193,-.29,.333),(.179,.014,.134),.005)
    tag.box('Bone',(.193,-.298,.335),(.154,.005,.107),.002)
    for x in (.156,.19):tag.beam('Indigo',(x-.008,-.302,.305),(x+.017,-.302,.365),.006,.010,.001,Y)
    tag.rod('Clay',(.235,-.301,.333),(.235,-.307,.333),.022,10)
    tag.rivet((.235,-.307,.333),-Y,.008,'Brass')
    for x in (.124,.261):tag.rivet((x,-.3005,.372),-Y,.006)
    # Removable, tied packets resting on the bottom planks.
    for i in range(3):
        x=(i-1)*.309
        z=.111
        for k in range(2):
            h=.126+.018*((i+k)%2)
            stock.box('Canvas' if k==0 or i==1 else 'Blanket',(x,0,z+h*.5),(.289,.395,h),.028,rot((i-k)*2,'Z'))
            z+=h
        for y in (-.086,.086):stock.box('Hide',(x,y,z+.004),(.261,.026,.008),.002)
        stock.box('Twine',(x,0,z+.009),(.012,.35,.009),.003)
    return [base,lid,tag,lock,stock]
if __name__=='__main__':
    tiles,d=sys.argv[-2:]
    init(tiles)
    write('C01',chest(),d)
