"""Build matched LiteGraph and API workflows. Run from Anna_Voice/tools."""
import json
from pathlib import Path
import uuid

root = Path(__file__).resolve().parents[1]
speech = "Подожди… Ты правда веришь, что я всё забыла? Посмотри на меня. Я помню."
reference = "Вечером стало тихо. Я открыла окно и услышала, как за рекой шумят деревья. Слышишь?"
woman = "A young adult woman speaking native Russian, warm clear mid-register voice, natural conversational pace, intimate and calm"
man = "An adult man speaking native Russian in a low resonant voice, a little surprised, then quietly and earnestly"
def vox(text, description, seed):
    return dict(text=text, description=description, steps=12, guidance=2., seed=seed)

def build(name,kind,title,values,group,with_ref=False):
    nodes, links, api = [], [], {}
    def node(typ,label,x,y,w,h,params,connections=None,out=True):
        id = len(nodes)+1
        inputs, args = [], {}
        for slot,(key,other) in enumerate((connections or {}).items()):
            n = len(links)+1
            links.append([n,other,0,id,slot,"AUDIO"])
            nodes[other-1]["outputs"][0]["links"].append(n)
            inputs.append(dict(name=key,type="AUDIO",link=n))
            args[key]=[str(other),0]
        if typ=="AnnaVoxCPM2" and not with_ref:
            inputs.append(dict(name="reference",type="AUDIO",link=None))
        color,bg=("#233844","#304b58") if typ=="LoadAudio" else ("#243e36","#305446")
        if typ=="PreviewAudio" or typ=="AnnaWAV":
            color,bg="#443452","#584460"
        widgets=list(params.values())
        if "seed" in params:
            widgets.append("fixed")
        if typ=="LoadAudio":
            widgets.append(None)
        nodes.append(dict(id=id,type=typ,pos=[x,y],size=[w,h],flags={},order=id-1,mode=0,
                 inputs=inputs,outputs=[dict(name="AUDIO",type="AUDIO",links=[],slot_index=0)] if out else [],
                 properties={"Node name for S&R":typ},widgets_values=widgets,title=label,color=color,bgcolor=bg))
        api[str(id)] = {"class_type":typ,"inputs":dict(**args,**params),"_meta":{"title":label}}
        return id
    sources = {}
    if kind!="AnnaVoxCPM2":
        sources["source"]=node("LoadAudio","1   •   Дубль с микрофона",30,60,350,180,dict(audio="Demo_Source.wav"))
    if with_ref:
        sources["reference"]=node("LoadAudio","Образец голоса  •  5–12 секунд",30,340 if sources else 120,350,180,
                                  dict(audio="Demo_Reference.wav"))
    x=455 if sources else 80
    main=node(kind,title,x,110,440,345 if kind=="AnnaVoxCPM2" else 255,values,sources)
    node("PreviewAudio","Прослушать",x+515,60,320,165,{},dict(audio=main))
    node("AnnaWAV","Сохранить в output  •  WAV",x+515,330,320,110,dict(group=group),dict(audio=main),False)
    graph=dict(id=str(uuid.uuid5(uuid.NAMESPACE_URL,"anna.voice/"+name)),revision=0,last_node_id=len(nodes),
               last_link_id=len(links),nodes=nodes,links=links,groups=[],config={},
               extra={"ds":{"scale":.81,"offset":[110,115]}},version=.4)
    for folder,obj in [("workflows",graph),("user/default/workflows",graph),("tools/api",api)]:
        path=root/folder/(name+".json")
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    build("01_Design_RU","AnnaVoxCPM2","VoxCPM2  •  Создать голос",vox(reference,woman,12345),"Design")
    build("02_Voice_Reference_RU","AnnaVoxCPM2","VoxCPM2  •  Текст и образец",vox(speech,"",8325),"Reference",True)
    build("03_Seed44_RU","AnnaSeed44","Seed-VC  •  Интонация дубля",
          dict(steps=30,guidance=.7,auto_pitch=True,semitones=0,seed=1543),"Seed44",True)
    build("04_SeedV2_RU","AnnaSeedV2","Seed-VC V2  •  Тембр и стиль",
          dict(steps=30,clarity=.7,similarity=.7,style=False,seed=1543),"SeedV2",True)
