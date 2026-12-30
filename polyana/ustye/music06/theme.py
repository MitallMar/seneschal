"""Narrow Gate. Each time unit is a sixteenth, 60 bars at 160 BPM."""
import json,sys,uuid
from pathlib import Path

# Capitals below middle C are marked with a comma. B is flat in D minor.
intro=[
('Dm','D,2 z1 D,1 A,2 D2 z2 D,2 F2 E2'),
('Dm','D2 z2 A,2 D2 F1 E1 D2 A,2 z2'),
('Eb','E2 z1 E1 G2 B2 G2 E2 B,2 G,2'),
('A','A,3 E2 ^C3 z4 A,2 ^C2')]
theme=[
('Dm','d3 A1 d2 f2 e3 d1 A2 c2'),
('Bb','B2 A2 F3 D1 F2 B2 d4'),
('Gm','g3 d1 B2 A2 G2 A1 B1 d2 g2'),
('A','e4 ^c2 A2 z2 A2 ^c2 e2'),
('Dm','f3 e1 d2 A2 d2 e2 f2 a2'),
('C','g2 e2 c3 G1 c2 d2 e4'),
('Bb','f3 d1 B2 d2 c2 B2 A2 G2'),
('A','A4 ^c2 e2 a2 z2 g1 f1 e2')]
chase=[
('Dm','d2 d1 e1 f2 A2 d2 d1 e1 f2 a2'),
('F','c2 c1 d1 f2 A2 c2 d2 f2 c2'),
('Gm','B1 A1 G2 d2 B2 g2 f2 d2 B2'),
('A','A2 ^c2 e2 a2 z2 e2 ^c2 A2'),
('Bb','B2 d2 f2 d2 B2 A1 G1 F2 D2'),
('Gm','G2 B2 d2 g2 f1 e1 d2 B2 G2'),
('Eb','B3 G1 E2 G2 B3 c1 B2 G2'),
('A','A2 z1 A1 ^c2 e2 a2 z6')]
breaks=[('Dm','D4 z6 A,2 D2 F2'),('Dm','E2 D6 z4 F2 E2'),
        ('Gm','G3 D1 G2 B2 A2 G2 D2 G2'),('A','A2 ^C2 E2 A2 z4 A2 ^c2')]
rise=[('Gm','G2 D2 G2 B2 d3 c1 B2 A2'),('Bb','F2 B2 d2 f2 B2 d2 f2 b2'),
      ('A','a4 e2 ^c2 A1 B1 ^c2 e2 a2'),('A','a2 z14')]
counter=[('F','a4 c2 f2 a3 g1 f2 e2'),('C','g3 c1 e2 g2 c2 e2 g4'),
         ('Dm','f2 e2 d2 A2 F1 G1 A2 d2 e2'),('Bb','f6 d2 B2 A2 F4'),
         ('Gm','g2 d1 e1 g2 b2 a2 g2 d2 B2'),('Dm','a4 f2 d2 A2 d2 f4'),
         ('Eb','g2 B2 G2 E2 B2 c2 B2 G2'),('A','A3 ^c1 e2 a2 e2 ^c2 A4')]
drums=[('Dm','D2 z6 D2 z2 F2 E2'),('Eb','E2 z2 G2 B2 z4 B2 G2'),
       ('Gm','G2 A2 B2 d2 e2 f2 g2 B2'),('A','A2 ^c2 e2 a2 z8')]
end=[('Bb','f3 d1 B2 F2 B2 d2 f2 b2'),('A','a2 e2 ^c2 A2 e2 ^c2 A2 E2'),
     ('Dm','D2 z2 A2 z2 d4 z4'),('Dm','z16')]
bars=intro+theme+chase+breaks+theme+rise+counter+drums+theme+end
assert len(bars)==60

def notes(b):
    t=0
    for token in bars[b][1].split():
        s=token.rstrip('0123456789')
        length=int(token[len(s):])
        if s!='z':
            n=s.strip('^,')
            p=dict(C=60,D=62,E=64,F=65,G=67,A=69,B=70)[n.upper()]
            p+=12*n.islower()-12*s.count(',')+int('^' in s)
            if bars[b][0]=='Eb' and n.upper()=='E': p-=1
            yield t,p,length
        t+=length
    assert t==16,(b,t)

def notation():
    abc='X:1\nT:\nM:4/4\nL:1/32\nQ:1/4=160\nV: Vocal clef=treble name="Vocal Melody" snm="Vocal"\nV: Ins clef=treble name="Ins Melody" snm="Inst."\nK:Dm\n'
    for b in range(0,60,4):
        if b in [0,4,12,20,24,32,36,44,48,56]:
            abc+='% '+{0:'intro',20:'interlude',44:'break',56:'outro'}.get(b,'chorus' if b in (4,24,48) else 'verse')+'\n'
        abc+='V: Vocal\n'+''.join('"'+h+'"z32|' for h,_ in bars[b:b+4])+'\nV: Ins\n'
        for j in range(b,b+4):
            cursor=0
            for t,p,l in notes(j):
                if t>cursor: abc+='z'+str(2*(t-cursor))
                pitch=['C','^C','D','_E','E','F','^F','G','^G','A','B','=B'][p%12]
                oct=p//12-5
                abc+=(pitch.lower()+"'"*(oct-1) if oct>0 else pitch+','*(-oct))+str(l*2)
                cursor=t+l
            if cursor<16:abc+='z'+str((16-cursor)*2)
            abc+='|'
        abc+='\n'
    return abc

if __name__=='__main__':
    base=Path(sys.argv[1])
    abc=notation()
    (base/'Gate.abc').write_text(abc,encoding='utf8')
    for i,seed in enumerate([371909,583271,81600],1):
        caption='An explosive orchestral combat score for a desperate hand-to-hand battle. Instrumental in D minor, 160 BPM in 4/4. Full symphony orchestra. Fierce, fast spiccato strings and galloping cellos, relentless offbeat brass punches, pounding bass drums and timpani runs. Immediate attack. A jagged eight bar violin battle cry answered by snarling horns. Frantic sixteenth-note runs. Abrupt breaks to a quiet bassoon and low strings, then a much louder counterattack. A full stop and a furious final reprise in octaves. Hard final unison hits, brief hall decay. Crisp attacks, wide dynamics, acoustic film scoring stage.'
        g=json.loads((Path(__file__).parent.parent/'music03/ACE_04_Eight.json').read_text(encoding='utf8'))
        g['id']=str(uuid.uuid5(uuid.NAMESPACE_URL,'Ustye/NarrowGate/'+str(seed)))
        vals={2:caption,3:'',4:90,5:seed,13:f'audio/Gate{i}',21:abc,
              22:f'bpm: 160\ncaption: {caption}\nduration: 90\nkeyscale: D minor\nlanguage: zxx\ntimesignature: 4',
              14:'## Бой в теснине',15:'60 тактов, 160 BPM. Паузы перед ответной атакой.'}
        for n in g['nodes']:
            if n['id']==2:n['title']='Бой в теснине'
            if n['id'] in vals:
                n['widgets_values'][0]=vals[n['id']]
                n['widgets_values_named'][next(iter(n['widgets_values_named']))]=vals[n['id']]
        (base/f'ACE_06_{i}.json').write_text(json.dumps(g,ensure_ascii=False),encoding='utf8')
