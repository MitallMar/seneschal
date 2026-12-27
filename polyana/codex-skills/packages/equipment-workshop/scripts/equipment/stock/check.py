"""Roundtrip checks of the master stock. Writes only under a new QA directory."""
from .proof import *
from .cards import search
from .cli import validate
import csv
def test(site,dest):
    checked=validate(site,True)
    db=payload(site/'stock.js','equipmentStock')
    with (site/'parts.csv').open(encoding='utf-8-sig',newline='') as f:lines=list(csv.reader(f,delimiter=';'))
    require(lines[0]==['ID','Краткое описание','Теги'] and
            lines[1:]==[[id,c['desc'],', '.join(c['tags'])] for id,c in db['cards'].items()],'card drift')
    for key in ['молот','топор','меч']:
        require('DT-0001' in search(db,[key,'рукоять']),'grip not found')
    for title,id in [('обух','DT-0009'),('гарда','DT-0007'),('пряжка','DT-0002')]:
        require(id in search(db,[title]),'tag missing')
    keys=set()
    for ref,model in db['items'].items():
        for l,pieces in model['levels'].items():
            for r in pieces:
                require(r.get('dt') in db['cards'],'missing DT '+ref)
                keys.add(r['dt'])
    dest=fresh(dest)
    # Copy a corrupted artifact to test detection. Do not edit the installed library.
    copy=fresh(dest/'negative')
    shutil.copyfile(site/'manifest.json',copy/'manifest.json')
    first=next(iter(read(copy/'manifest.json')['files']))
    (copy/first).write_text('mutated','utf8')
    try:validate(copy)
    except ValueError as ex:require('changed' in str(ex),'negative reason')
    else:raise ValueError('tamper accepted')
    for bad in ['DT-0','DT-99999999','E02#NOT-A-PIECE']:
        try:resolve(db,bad)
        except ValueError:pass
        else:raise ValueError('bad id accepted')
    for id in ('DT-0001','DT-0007','DT-0010','DT-0012'):
        plan=dict(schema='equipment.mix/1',revision=db['revision'],base=id,add=[])
        emit(site,dest/id,plan,LEVELS)
    answer=dict(checked,negative=4,native_take=4,**prove(site,dest/'reuse'))
    save(dest/'results.json',answer)
    return answer
if __name__=='__main__':print(test(SITE,Path(sys.argv[1])))
