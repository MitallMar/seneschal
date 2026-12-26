from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from kit import *
def barrier():
    base=Part('C03_Base')
    brace=Part('C03_Brace')
    panel=Part('C03_Panel')
    binding=Part('C03_Binding')
    for s in (-1,1):
        x=s*.972
        base.box('Oak',(x,0,.048),(.152,.747,.096),.009)
        base.box('Oak',(x,0,.474),(.132,.129,.789),.009)
        base.box('Iron',(x,0,.858),(.140,.137,.035),.005)
        base.box('Oak',(x,0,.885),(.114,.112,.049),.006,grain=2)
        for t in (-1,1):
            base.box('Iron',(x,t*.319,.05),(.161,.062,.1),.006)
            base.rivet((x,t*.319,.10),Z,.012)
            base.rivet((x,t*.065,.123),Y*t,.015)
            base.rivet((x,t*.066,.667),Y*t,.015)
        # Removable rear feet and braces leave the skids standing.
        brace.beam('Oak',(x,.273,.096),(x,.052,.428),.082,.071,.005)
        brace.box('Iron',(x,.271,.102),(.103,.087,.025),.003)
        brace.rivet((x,.25,.115),Z,.012)
        for i in range(4):
            z=.785+i*.012
            binding.path('Twine',[(x-.065,-.127,z),(x+.065,-.127,z-.007),(x+.078,-.105,z-.006),(x+.078,.049,z),(x+.059,.075,z),(x-.054,.075,z+.005),(x-.078,.057,z+.004),(x-.078,-.101,z)],.0064,6,True)
        binding.path('Flax',[(x-.037,-.13,.822),(x-.006,-.137,.782),(x+.028,-.132,.725),(x+.042,-.13,.706)],.009,6)
    # Three standing rails and nine removable planks. The gap below the boards remains open.
    for j,z in enumerate((.276,.536,.785)):
        brace.box('Oak',(0,-.093,z),(2.248,.058,.099),.005)
        for s in (-1,1):
            brace.rivet((s*.972,-.122,z),-Y,.014)
            brace.rivet((s*1.07,-.122,z),-Y,.010,'Char')
    for i in range(9):
        x=(i-4)*.193
        bot=.141+.012*sin(2.4*i);top=.85+.034*sin(3.41*i+1.81)
        h=top-bot
        panel.box('Oak',(x,-.147,(top+bot)*.5),(.174,.048,h),.006,rot(.64*sin(3.2*i+1),'Y'))
        for z in (.276,.785):panel.rivet((x,-.171,z),-Y,.012)
    # Outside marks and a diagonal face batten are fixed to the removable boards.
    for j in (-1,1):
        panel.beam('Oak',(.018*j,-.193,.288),(.835*j,-.193,.718),.074,.042,.005)
        for i in (.13,.74):
            x=.018+.817*i
            panel.rivet((x*j,-.216,.288+.43*i),-Y,.011,'Char')
        panel.box('Iron',(j*.775,-.175,.795),(.151,.010,.061),.004)
        panel.rivet((j*.775,-.183,.797),-Y,.014)
    panel.box('Iron',(0,-.217,.29),(.178,.019,.082),.006)
    for x in (-.051,.051):panel.rivet((x,-.227,.29),-Y,.013)
    # A two-colour pennon on the approach-facing side, no inscription or implied rules.
    binding.box('Indigo',(.0,-.176,.701),(.121,.011,.293),.004)
    binding.box('Bone',(.0,-.185,.678),(.12,.008,.021),.002,rot(-17,'Y'))
    binding.box('Bone',(.0,-.185,.622),(.12,.008,.021),.002,rot(-17,'Y'))
    binding.rivet((0,-.184,.785),-Y,.012,'Brass')
    return [base,brace,panel,binding]
if __name__=='__main__':
    tiles,d=sys.argv[-2:]
    init(tiles)
    write('C03',barrier(),d)
