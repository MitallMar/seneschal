"""Local authoring UI. Sculta compiles previews. Blender runs only on explicit draft builds."""
from pathlib import Path
import tkinter as tk
from tkinter import ttk
from PIL import Image,ImageTk
import sys,os,subprocess,json,time,secrets,threading,queue,datetime
src=Path(__file__).parent.resolve()
sys.path.insert(0,str(src))
import forge,make
base=src.parent if (src.parent/'catalog.json').exists() else Path('C:/Polyana/Dolya/art/Hammer01')
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
family=read(src/'family.json')
catalog=read(base/'catalog.json')
choices=catalog['items']
fields={'reach':'До оси бойка, мм','half':'Вылет бойка, мм','cheek':'Длина накладки, мм','turns':'Витки обмотки','span':'Пролёт арки, мм','rise':'Подъём арки, мм','bulk':'Толщина бойка, ×','split':'Разрез, мм','crest':'Высота гребня, мм'}
work=Path('C:/Polyana/_work/Ustye/HammerDrafts')
night='#101d1c';slate='#192b29';wheat='#f2e6cd';gold='#e2bf7b';muted='#a9bbb0'
def coords(r):
    return [k+'='+str(r[k]) for k in fields if k in r]
def build_preview(r,dest,view,low=False):
    h=forge.Hammer(r,low)
    p=subprocess.run([str(forge.SC),'eval','--strict','--no-fs','--scene','--render',str(dest),'--size','784','--aa','--view',view,'-'],
      input=h.build(),capture_output=True,encoding='utf-8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if p.returncode or not dest.is_file():raise RuntimeError(p.stderr[:320] or 'Sculta не вернула кадр')
    with Image.open(dest) as im:return im.copy(),len(h.parts)
def draft(row,r,dest):
    dest.mkdir(exist_ok=False,parents=True)
    ref=row['di']+'@'+row['rev']
    (dest/'source.json').write_text(json.dumps(dict(parent=ref,slug=row['slug'],settings=coords(r),status='draft'),ensure_ascii=False,indent=2),encoding='utf-8')
    args=[str(Path(sys.executable).with_name('python.exe')),'-I','-B','-X','utf8',str(src/'make.py'),row['slug'],str(dest/'items'),'--work',str(dest/'audit')]
    for v in coords(r):args+=['--set',v]
    with (dest/'build.log').open('wb') as f:
        p=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if p.returncode:raise RuntimeError('Сборка остановлена. Журнал в '+str(dest))
    (dest/'draft.json').write_text(json.dumps(dict(parent=ref,recipe='items/recipe.json',files={p.name:forge.sha(p) for p in (dest/'items').iterdir() if p.is_file()}),indent=2),encoding='utf-8')
class Window:
    def __init__(self,root,testing=False):
        self.root=root;self.testing=testing
        self.session=work/('view-'+secrets.token_hex(4)) if not testing else Path(sys.argv[-1])
        self.session.mkdir(exist_ok=True,parents=True)
        self.events=queue.Queue();self.pending=None;self.last=None;self.values={}
        self.view='front';self.low=False;self.busy=False;self.saved=None
        root.configure(bg=night);root.title('Доля искателя   /   Конструктор молотов')
        root.geometry('1100x786');root.minsize(910,685)
        root.columnconfigure(1,weight=1);root.rowconfigure(1,weight=1)
        def label(parent,text,font=('Segoe UI',11),fg=wheat,**args):
            return tk.Label(parent,text=text,font=font,bg=parent['bg'],fg=fg,anchor='w',**args)
        self.label=label
        head=tk.Frame(root,bg=night);head.grid(row=0,column=0,columnspan=2,sticky='ew',padx=24,pady=(14,11))
        label(head,'Устье    /    Оружейная мастерская',('Georgia',20)).pack(side='left')
        label(head,'SCULTA     →     BLENDER',('Segoe UI Semibold',10),gold).pack(side='right')
        panel=tk.Frame(root,bg=slate,padx=22,pady=14,width=385)
        panel.grid(row=1,column=0,sticky='ns',padx=(20,12),pady=(0,12));panel.grid_propagate(False);panel.pack_propagate(False)
        label(panel,'КОНСТРУКЦИЯ',('Segoe UI Semibold',10),gold).pack(fill='x',pady=(0,6))
        self.select=ttk.Combobox(panel,font=('Segoe UI',12),state='readonly',values=[r['title']+'  ·  '+r['di']+'@'+r['rev'] for r in choices])
        self.select.pack(fill='x',ipady=4)
        self.select.bind('<<ComboboxSelected>>',lambda _:self.choose(self.select.current()))
        self.info=label(panel,'',('Segoe UI',10),muted,wraplength=327,justify='left',height=3);self.info.pack(fill='x',pady=4)
        self.rows=tk.Frame(panel,bg=slate);self.rows.pack(fill='x')
        def btn(frame,title,command,solid=False):
            return tk.Button(frame,text=title,bg=gold if solid else '#283f39',fg=night if solid else wheat,font=('Segoe UI Semibold',10),padx=10,pady=6,bd=0,activebackground='#c6a463',activeforeground=night,relief='flat',cursor='hand2',command=command)
        self.openbutton=btn(panel,'Открыть папку пробы',self.open);self.openbutton.pack(side='bottom',fill='x',pady=(6,0));self.openbutton['state']='disabled'
        self.create=btn(panel,'Собрать пробу в Blender',self.make,True);self.create.pack(side='bottom',fill='x')
        label(panel,'Новая папка для каждой пробы. Библиотека и основные версии сохраняются без изменений.',('Segoe UI',9),muted,wraplength=325,justify='left').pack(side='bottom',fill='x',pady=6)
        tools=tk.Frame(panel,bg=slate);tools.pack(side='bottom',fill='x',pady=(8,0))
        btn(tools,'Сбросить',lambda:self.choose(self.select.current())).pack(side='left')
        btn(tools,'Запомнить',self.remember).pack(side='left',padx=5)
        self.compare=btn(tools,'Сравнить',self.swap);self.compare.pack(side='left');self.compare['state']='disabled'
        pane=tk.Frame(root,bg=night);pane.grid(row=1,column=1,sticky='nsew',padx=(0,20),pady=(0,12))
        nav=tk.Frame(pane,bg=night);nav.pack(side='top',fill='x',pady=(0,7))
        self.angles={}
        for title,key in [('Анфас','front'),('Объём','iso'),('Профиль','right'),('Четыре вида','quad')]:
            self.angles[key]=btn(nav,title,lambda k=key:self.angle(k));self.angles[key].pack(side='left',padx=(0,4))
        self.quality=btn(nav,'В походе',self.toggle);self.quality.pack(side='right')
        self.status=label(pane,'',('Segoe UI',10),wheat,wraplength=490,height=3,justify='left');self.status.pack(side='bottom',fill='x')
        self.screen=tk.Canvas(pane,bg='#ebeff5',highlightthickness=0);self.screen.pack(fill='both',expand=True)
        self.screen.bind('<Configure>',lambda _:self.draw())
        self.choose(next(i for i,v in enumerate(choices) if v['slug']==catalog['default']))
        self.angle('front')
        root.bind('<Tab>',lambda _:self.swap())
        root.after(100,self.poll)
    def angle(self,v):
        self.view=v
        for k,b in self.angles.items():b.configure(fg=gold if k==v else wheat,bg='#385148' if k==v else '#283f39')
        self.schedule()
    def toggle(self):
        self.low=not self.low;self.quality.configure(text='Подробно' if self.low else 'В походе');self.schedule()
    def choose(self,i,values=None):
        self.select.current(i);self.item=choices[i];r=values or forge.recipe(self.item['slug'])
        self.info.configure(text=self.item['note'])
        for w in self.rows.winfo_children():w.destroy()
        self.values={};self.scales={}
        for k,t in fields.items():
            if k not in r:continue
            a,b=family['limits'][k]
            var=tk.DoubleVar(value=r[k]);self.values[k]=var
            row=tk.Frame(self.rows,bg=slate);row.pack(fill='x',pady=1)
            self.label(row,t,('Segoe UI',10)).pack(side='left')
            self.label(row,'',('Segoe UI Semibold',11),gold,textvariable=var).pack(side='right')
            sc=tk.Scale(self.rows,from_=a,to=b,variable=var,resolution=.01 if k=='bulk' else 1,orient='horizontal',showvalue=False,bg=slate,fg=gold,highlightthickness=0,bd=0,sliderlength=19,troughcolor='#081615',activebackground=gold,width=13,command=lambda _:self.schedule())
            sc.pack(fill='x',pady=(0,4));self.scales[k]=sc
        self.schedule()
    def schedule(self):
        if self.pending:self.root.after_cancel(self.pending)
        self.pending=self.root.after(85,self.render)
    def parameters(self):
        if 'span' in self.values:
            cap=min(148,int(2*(self.values['half'].get()-47)))
            self.scales['span'].configure(to=cap)
            if self.values['span'].get()>cap:self.values['span'].set(cap)
        return forge.recipe(self.item['slug'],[k+'='+str(int(x.get()) if k=='turns' else x.get()) for k,x in self.values.items()])
    def render(self):
        self.pending=None
        try:
            r=self.parameters()
            self.last,n=build_preview(r,self.session/'preview.png',self.view,self.low)
            self.draw()
            if not self.busy:self.status.configure(text=self.item['title']+'    /    '+('Походная' if self.low else 'Подробная')+' сборка Sculta    /    Деталей '+str(n))
        except Exception as e:self.status.configure(text=str(e)[:195])
    def draw(self):
        if not self.last:return
        w=self.screen.winfo_width();h=self.screen.winfo_height();d=max(1,min(w,h))
        self.photo=ImageTk.PhotoImage(self.last.resize((d,d),Image.Resampling.LANCZOS))
        self.screen.delete('all');self.screen.create_image(w/2,h/2,image=self.photo)
    def remember(self):
        self.saved=(self.select.current(),self.parameters());self.compare['state']='normal'
        self.status.configure(text='Запомнен вариант «'+self.item['title']+'». Измените форму и нажмите Tab для сравнения.')
    def swap(self):
        if self.saved is not None:
            v=self.saved;self.remember();self.choose(*v)
        return 'break'
    def make(self):
        if self.busy:return
        row=self.item.copy();r=self.parameters()
        dest=work/(row['di']+'-'+row['rev']+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(3))
        self.busy=True;self.create['state']='disabled';self.openbutton['state']='disabled'
        self.status.configure(text='Идёт сборка «'+row['title']+'». Sculta, проверка, две отделки в Blender и съёмка.')
        def job():
            try:draft(row,r,dest);self.events.put((dest,'Готово. '+str(dest)))
            except Exception as e:self.events.put((None,str(e)[:220]))
        threading.Thread(target=job).start()
    def poll(self):
        if not self.events.empty():
            self.result,message=self.events.get();self.busy=False;self.status.configure(text=message)
            self.create['state']='normal';self.openbutton['state']='normal' if self.result else 'disabled'
        self.root.after(100,self.poll)
    def open(self):
        if self.result:os.startfile(str(self.result/'items'))
if __name__=='__main__':
    root=tk.Tk()
    if '--test' in sys.argv:
        root.withdraw()
        ui=Window(root,True)
        for i,row in enumerate(choices):
            ui.choose(i);ui.render()
            assert ui.status['text'].startswith(row['title']),ui.status['text']
            ui.remember();ui.values['reach'].set(460);ui.render();ui.swap();assert ui.parameters()['reach']==forge.recipe(row['slug'])['reach']
        ui.choose(next(i for i,row in enumerate(choices) if row['slug']=='svod2'))
        ui.values['half'].set(112);ui.render();assert ui.parameters()['span']==130
        for v in ui.angles:
            ui.angle(v);ui.render();assert ui.status['text'].startswith('Свод'),ui.status['text']
            ui.toggle();ui.render();assert ui.status['text'].startswith('Свод'),ui.status['text']
        print('PANEL_OK',len(choices),'presets',len(ui.angles),'views')
        root.destroy()
    else:
        ui=Window(root);root.mainloop()
