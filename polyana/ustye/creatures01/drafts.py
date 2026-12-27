"""Prepare drafts outside the catalog. Registration and promotion are separate operations."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from forge.io_core import ART, read, require, write
from verify import verify


def prepare(release,out):
    info=verify(release)
    require(set(info["variants"])=={"taran","scoop","scoop_clay"},"M3 expected")
    out.mkdir(parents=True)
    for k,item_id in (("taran","DI-0008"),("scoop","DI-0009")):
        files=[]
        def item(slot,role,label,p):
            target=release/p
            require(target.is_file(),p)
            files.append(dict(slot=slot,role=role,label=label,path=target.relative_to(ART).as_posix()))
        item("glb","model","Игровая сетка",f"stage/{k}.glb")
        item("master","master","Мастер с упакованными картами",f"{k}/body.blend")
        item("motion","motion","Путь, события и фазы опор",f"{k}/route.json")
        for code in ("BaseColor","Normal","ORM"):
            item(code.lower(),"map",code,f"{k}/{code}.png")
        item("cover","image","Стойка",f"{k}/hero.png")
        item("action","image","Рабочая поверхность",f"{k}/action.png")
        item("field","image","Поле 16 м",f"{k}/field.png")
        item("video","movie","Все семь движений",f"{k}/movie.mp4")
        item("proof","report","Передача, оболочки и опоры",f"{k}/proof.json")
        if k=="scoop":
            item("clay","model","Проба окраски на том же риге","stage/scoop_clay.glb")
            item("finish","material","Оттенок и сверка зависимостей","scoop_clay/finish.json")
            item("shield","movie","Щит на направляющей","shield.mp4")
            item("gauge","report","Контакт с ковшом","gauge.json")
        desc=("Клин, разгон и удержание точки удара." if k=="taran" else
              "Ковш, парные бивни и подхват. Отдельно проверены щит на направляющей и пробный цвет глины.")
        v=dict(rev="forge01",state="tested",rights="review",origin="Мастерская существ 01 · Соляная арка",
               note=desc+" 18 костей, 7 клипов, 60 Гц. Путь route.json применять один раз. "
                         "Стендовая модель. Художественный выбор и бой в игре открыты.",
               primary="glb",poster="cover",files=files)
        write(out/(k+".json"),dict(id=item_id,version=v))


if __name__=="__main__":
    prepare(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
