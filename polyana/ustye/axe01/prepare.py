"""Assemble standalone E05 tools from the unchanged, adjacent Hammer01 templates."""
from pathlib import Path
import sys,zipfile
here=Path(__file__).resolve().parent
hammer=here.parent/'hammer01'
def load(name,root=hammer):return (root/name).read_text(encoding='utf-8')
def between(s,left,right,new):
    a=s.index(left)
    return s[:a]+new+s[s.index(right,a):]
def files():
    for k in ('forge.py','family.json','patina.py'):
        yield k,load(k,here)
    stock=load('forge.py')
    stock=between(stock,'    def shaft(self):','def generate(','''    def build(self):
        self.shaft()
        getattr(self,self.r['shape'])()
        return 'units("m")\\n'+'\\n'.join(n+' = '+f for n,f in self.parts.items())+'\\n'

''')
    stock=stock[:stock.index("if __name__")].replace('def generate(r,out,cli=SC):','def generate(r,out,cli,assembly):').replace('h=Hammer(r,bool(suffix))','h=assembly(r,bool(suffix))')
    yield 'stock.py','"""Common Sculta primitives and verification from Hammer01."""\n'+stock[stock.index('from __future__'):]
    yield 'make.py',load('make.py').replace('HAMMER_FINISH','AXE_FINISH')
    yield 'audit_mesh.py',load('audit_mesh.py')
    yield 'validate.py',load('validate.py')
    yield 'icons.py',load('icons.py').replace("rot(38,'Y')","rot(40,'Y')")
    s=load('finish/finish.py')
    s=between(s,'# Colour in sRGB','def paint(','''sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patina import PALETTES, grain

''')
    s=between(s,'            if special and m==0:', '            if low and coverage.any():','''            rgb,depth,finish=grain(np,smooth,noise,recipe,special,m,x,y,z,scale,medium,matte,rand,rgb,depth,finish)
''')
    s=s.replace('enumerate((ORDINARY,FANCY[tier-1]))',"enumerate(PALETTES[recipe['shape']])")
    s=s.replace("target,metal='Iron_table',1","target,metal='Iron_stamp',1")
    s=s.replace("recipe['tier'] not in (1,2,3)","recipe['tier'] not in (1,5,7)").replace('tier must be 1, 2 or 3','tier must be 1, 5 or 7')
    yield 'finish/finish.py',s.replace('HAMMER_FINISH','AXE_FINISH').replace('E31','E05')
    s=load('constructor.pyw')
    s=between(s,'fields=', 'work=Path',"""fields={'reach':'До оси проушины, мм','blade':'Вылет полотна, мм','turns':'Витки обмотки','beard':'Борода, мм','bend':'Изгиб, мм','rise':'Подъём, мм','poll':'Вылет обуха, мм','drop':'Серп, мм','bud':'Подъём дуги, мм'}
""")
    s=between(s,"        if 'span' in self.values:",'        return forge.recipe','')
    s=between(s,'        ui.choose(next(', '        for v in ui.angles:', '        ui.choose(0)\n')
    s=s.replace("startswith('Свод')","startswith(choices[0]['title'])").replace("family['limits'][k]","forge.bounds(r)[k]")
    s=s.replace("ui.values['reach'].set(460)","ui.values['reach'].set(forge.bounds(forge.recipe(row['slug']))['reach'][0])")
    s=s.replace("r['title']+'  ·  '","r.get('tier','')+'  ·  '+r['title']+'  ·  '")
    s=s.replace("        self.rows=tk.Frame", """        tk.Button(panel,text='Пример других размеров',command=self.example,bg='#283f39',fg=wheat,bd=0,pady=4,font=('Segoe UI',10)).pack(fill='x')
        self.rows=tk.Frame""")
    s=s.replace('    def schedule(self):',"""    def example(self):
        self.remember()
        for k,v in family['examples'][self.item['slug']].items():self.values[k].set(v)
        self.schedule()
    def schedule(self):""")
    s=s.replace('        ui.choose(0)',"""            ui.example();ui.render()
            assert all(ui.parameters()[k]==v for k,v in family['examples'][row['slug']].items())
            ui.swap();ui.render()
        ui.choose(0)""")
    yield 'constructor.pyw',s.replace('forge.Hammer','forge.Axe').replace('Hammer','Axe').replace('молотов','топоров')

def install(dest):
    dest.mkdir(parents=True,exist_ok=False)
    for name,value in files():
        path=dest/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(value,encoding='utf-8',newline='\n')
if __name__=='__main__':install(Path(sys.argv[1]))
