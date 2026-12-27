"""Local Sculta preview and non-destructive Blender drafts. The release root is read-only."""
import sys, os, queue, threading, secrets, subprocess, datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk
from PIL import Image,ImageTk
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from bridge import HERE, FAMILY, SCULTA, read, save, fresh, require
from forms import recipe, Shield

ROOT=HERE.parent
WORK=Path('C:/Polyana/_work/Ustye/ShieldDrafts')
FIELDS={'width':'Ширина основы','height':'Высота','notch':'Вырез между плечами','bow':'Стрела изгиба',
        'diameter':'Диаметр','boss':'Радиус умбона','lip':'Ширина канта','backbone':'Ширина ребра','rise':'Подъём граней'}
DARK='#101c1d'
PANEL='#1d302f'
GOLD='#e4bf79'
INK='#ece4cd'
MUTED='#b4c6be'

def preview(code,values,view,low,file):
    shield=Shield(recipe(code,values),low)
    p=subprocess.run([SCULTA,'eval','--strict','--no-fs','--scene','--render',file,'--size','800','--aa','--view',view,'-'],
                     input=shield.program().encode(),capture_output=True,timeout=20,
                     creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    require(p.returncode==0 and file.is_file(),p.stderr.decode('utf8','replace')[-250:])
    with Image.open(file) as im:
        require(im.getextrema()[0][0]<im.getextrema()[0][1],'пустой вид Sculta')
        return im.copy(),len(shield.parts)

def draft(code,values,parent,dest):
    recipe(code,values)
    fresh(dest)
    save(dest/'draft.json',dict(parent=parent,code=code,settings=values,approved=False))
    args=[str(Path(sys.executable).with_name('python.exe')),'-B','-X','utf8',HERE/'forge.py',code,dest/'item','--finish']
    for k,v in values.items():args+=['--set',f'{k}={v}']
    with (dest/'build.log').open('xb') as f:
        p=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,timeout=1500,
                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    require(p.returncode==0 and (dest/'item/report.json').is_file(),'Проверьте журнал в '+str(dest))
    from equipment.delivery import verify
    require(verify(dest/'item')['finished'],'незавершённая сборка')

class Panel:
    def __init__(self,root,folder):
        self.root=root
        self.dir=fresh(folder)
        self.queue=queue.Queue()
        self.pending=None
        self.memory=None
        self.busy=False
        self.low=False
        self.view='front'
        self.last=None
        self.parents=read(ROOT/'catalog.json')['versions'] if (ROOT/'catalog.json').is_file() else {}
        root.title('Щиты Устья   /   Конструктор')
        root.configure(bg=DARK)
        root.geometry('1140x806')
        root.minsize(1000,760)
        root.columnconfigure(1,weight=1)
        root.rowconfigure(1,weight=1)
        def label(parent,text,size=11,fg=INK,**opt):
            return tk.Label(parent,bg=parent['bg'],fg=fg,text=text,font=('Segoe UI',size),anchor='w',**opt)
        self.label=label
        def button(parent,s,fn,gold=False):
            return tk.Button(parent,text=s,command=fn,bg=GOLD if gold else '#294540',fg=DARK if gold else INK,
                             activebackground=INK,activeforeground=DARK,bd=0,padx=10,pady=7,
                             font=('Segoe UI Semibold',10),cursor='hand2')
        header=tk.Frame(root,bg=DARK)
        header.grid(row=0,column=0,columnspan=2,sticky='ew',padx=22,pady=14)
        label(header,'Щиты Устья   /   Конструктор',18).pack(side='left')
        label(header,'SCULTA   →   BLENDER',10,GOLD).pack(side='right')
        panel=tk.Frame(root,bg=PANEL,width=390,padx=20,pady=15)
        panel.grid(row=1,column=0,sticky='ns',padx=(20,12),pady=(0,18))
        panel.pack_propagate(False)
        label(panel,'ОСНОВА',10,GOLD).pack(fill='x')
        self.picker=ttk.Combobox(panel,values=[c+'   '+r['title'] for c,r in FAMILY.items()],state='readonly',font=('Segoe UI',12))
        self.picker.pack(fill='x',pady=6)
        self.picker.bind('<<ComboboxSelected>>',lambda _:self.choose(self.picker.current()))
        self.info=label(panel,'',10,MUTED,wraplength=345,justify='left',height=3)
        self.info.pack(fill='x')
        self.sliders=tk.Frame(panel,bg=PANEL)
        self.sliders.pack(fill='x',pady=8)
        line=tk.Frame(panel,bg=PANEL)
        line.pack(fill='x')
        for s,fn in [('Сброс',lambda:self.choose(self.idx)),('Другой размер',self.sample),('Сравнить',self.compare)]:
            button(line,s,fn).pack(side='left',padx=(0,5))
        button(panel,'Запомнить форму',self.keep).pack(fill='x',pady=7)
        self.openbutton=button(panel,'Открыть папку пробы',self.open)
        self.openbutton.pack(side='bottom',fill='x',pady=(6,0))
        self.openbutton['state']='disabled'
        self.create=button(panel,'Собрать пробу в Blender',self.make,True)
        self.create.pack(side='bottom',fill='x')
        label(panel,'Новая папка для каждой пробы. Перед регистрацией проверьте хват и движение на фигуре.',10,MUTED,wraplength=341,justify='left').pack(side='bottom',fill='x',pady=7)
        pane=tk.Frame(root,bg=DARK)
        pane.grid(row=1,column=1,sticky='nsew',padx=(0,20),pady=(0,18))
        nav=tk.Frame(pane,bg=DARK)
        nav.pack(fill='x',pady=(0,8))
        self.nav={}
        for s,v in [('Лицо','front'),('Оборот','back'),('Объём','iso'),('Профиль','right'),('4 вида','quad')]:
            b=self.nav[v]=button(nav,s,lambda v=v:self.angle(v))
            b.pack(side='left',padx=(0,4))
        self.quality=button(nav,'В походе',self.toggle)
        self.quality.pack(side='right')
        self.status=label(pane,'',10,INK,wraplength=540,justify='left',height=3)
        self.status.pack(fill='x',side='bottom')
        self.screen=tk.Canvas(pane,bg='#ebeff5',highlightthickness=0)
        self.screen.pack(fill='both',expand=True)
        self.screen.bind('<Configure>',lambda _:self.draw())
        root.bind('<Tab>',lambda _:self.compare())
        self.choose(1)
        self.angle('front')
        root.after(100,self.poll)

    def choose(self,i,values=None):
        self.idx=i
        self.picker.current(i)
        self.code=list(FAMILY)[i]
        spec=FAMILY[self.code]
        self.info['text']=spec['note']
        self.values={}
        for w in self.sliders.winfo_children():w.destroy()
        for k,(a,b) in spec['limits'].items():
            v=self.values[k]=tk.IntVar(value=(values or spec['base'])[k])
            row=tk.Frame(self.sliders,bg=PANEL)
            row.pack(fill='x')
            self.label(row,FIELDS[k]+', мм',10).pack(side='left')
            self.label(row,'',11,GOLD,textvariable=v).pack(side='right')
            tk.Scale(self.sliders,variable=v,from_=a,to=b,orient='horizontal',resolution=1,
                     showvalue=False,bg=PANEL,fg=GOLD,highlightthickness=0,bd=0,sliderlength=19,
                     troughcolor=DARK,activebackground=GOLD,width=14,command=lambda _:self.schedule()).pack(fill='x',pady=(1,7))
        self.schedule()

    def schedule(self):
        if self.pending:self.root.after_cancel(self.pending)
        self.pending=self.root.after(115,self.render)

    def params(self):
        return {k:v.get() for k,v in self.values.items()}

    def angle(self,key):
        self.view=key
        for v,b in self.nav.items():b.configure(fg=GOLD if key==v else INK)
        self.schedule()

    def toggle(self):
        self.low=not self.low
        self.quality['text']='Подробно' if self.low else 'В походе'
        self.schedule()

    def render(self):
        self.pending=None
        try:
            self.last,n=preview(self.code,self.params(),self.view,self.low,self.dir/'view.png')
            self.draw()
            if not self.busy:
                self.status['text']=self.parents.get(self.code,self.code)+'    /    '+('Походная' if self.low else 'Подробная')+' сборка Sculta    /    Деталей  '+str(n)
        except Exception as exc:
            self.status['text']=str(exc)[:240]

    def draw(self):
        if self.last is None:return
        w,h=self.screen.winfo_width(),self.screen.winfo_height()
        size=max(1,min(w,h))
        self.photo=ImageTk.PhotoImage(self.last.resize((size,size),Image.Resampling.LANCZOS))
        self.screen.delete('all')
        self.screen.create_image(w/2,h/2,image=self.photo)

    def keep(self):
        self.memory=(self.idx,self.params())
        self.status['text']='Форма запомнена. Нажмите Tab для сравнения.'

    def sample(self):
        self.keep()
        self.choose(self.idx,FAMILY[self.code]['sample'])

    def compare(self):
        if self.memory:
            prev=self.memory
            self.keep()
            self.choose(*prev)
        else:self.status['text']='Сначала запомните одну из форм.'
        return 'break'

    def make(self):
        if self.busy:return
        code,values=self.code,self.params()
        parent=self.parents.get(code,code)
        dest=WORK/(parent.replace('@','-')+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+secrets.token_hex(4))
        self.busy=True
        self.create['state']=self.openbutton['state']='disabled'
        self.status['text']='Сборка «'+FAMILY[code]['title']+'». Проверка геометрии, две отделки и иконки…'
        def job():
            try:
                draft(code,values,parent,dest)
                self.queue.put((dest,'Готово. '+str(dest)))
            except Exception as exc:
                self.queue.put((None,str(exc)[:240]))
        threading.Thread(target=job).start()

    def poll(self):
        if not self.queue.empty():
            self.result,message=self.queue.get()
            self.busy=False
            self.status['text']=message
            self.create['state']='normal'
            if self.result:self.openbutton['state']='normal'
        self.root.after(100,self.poll)

    def open(self):
        if self.result:os.startfile(str(self.result/'item/coat'))

if __name__=='__main__':
    root=tk.Tk()
    if '--test' in sys.argv:
        root.withdraw()
        ui=Panel(root,Path(sys.argv[-1]))
        for i,k in enumerate(FAMILY):
            ui.choose(i)
            ui.sample()
            assert ui.params()==FAMILY[k]['sample']
            ui.compare()
            assert ui.params()==FAMILY[k]['base']
            for v in ui.nav:
                ui.angle(v)
                ui.render()
                assert 'Sculta' in ui.status['text'],ui.status['text']
            ui.toggle()
            ui.render()
            assert 'Sculta' in ui.status['text']
            ui.toggle()
        root.destroy()
        print('PANEL_OK 3 forms, 5 views and 2 meshes')
    else:
        Panel(root,WORK/('view-'+secrets.token_hex(6)))
        root.mainloop()
