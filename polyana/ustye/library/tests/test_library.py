"""Regression checks. Use an unused --out folder. Deliberate errors never touch the art tree."""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import os
import struct
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import library as cli
import registry as reg
from models import inspect_glb


def sample(offset=0.0,amount=1.0,external=False):
    data=struct.pack("<9f2f6f",0,0,0,1,0,0,0,1,0,0,1,0,0,0,amount,0,0)
    d=dict(asset=dict(version="2.0"),buffers=[dict(byteLength=len(data))],
        bufferViews=[dict(buffer=0,byteOffset=x,byteLength=y) for x,y in [(0,36),(36,8),(44,24)]],
        accessors=[dict(bufferView=i,componentType=5126,count=count,type=fmt) for i,(count,fmt) in enumerate([(3,"VEC3"),(2,"SCALAR"),(2,"VEC3")])],
        nodes=[dict(name="mesh",mesh=0),dict(name="joint",translation=[0,offset,0])],skins=[dict(joints=[1])],
        meshes=[dict(primitives=[dict(attributes=dict(POSITION=0))])],
        animations=[dict(name="run",channels=[dict(sampler=0,target=dict(node=1,path="translation"))],
                         samplers=[dict(input=1,output=2)])])
    if external:d["images"]=[dict(uri="../outside.png")]
    raw=json.dumps(d).encode()
    pad=raw+b" "*(-len(raw)%4)
    return struct.pack("<4sIII4s",b"glTF",2,28+len(pad)+len(data),len(pad),b"JSON")+pad+struct.pack("<I4s",len(data),b"BIN\0")+data


def build_draft(path="A/asset.glb",id="auto",rev="v1",alias="X-1",new=True):
    v=dict(rev=rev,origin="Контрольный образец",rights="review",state="study",note="Для проверки",poster="",primary="main",
        files=[dict(slot="main",role="model",path=path,label="Модель")])
    result=dict(id=id,version=v)
    if new:result.update(title="Тёмный пример",kind="creature",family="Образцы",tags=["поиск"],aliases=[alias],links=[])
    return result


class Isolated(unittest.TestCase):
    def setUp(self):
        self.home=ROOT/self._testMethodName
        self.art=self.home/"art"
        self.catalog=self.home/"repo"/"catalog"
        (self.art/"A").mkdir(parents=True)
        self.catalog.mkdir(parents=True)
        self.path=self.art/"A/asset.glb"
        self.path.write_bytes(sample())
    def post(self,d=None,commit=True):
        return reg.admit(self.catalog,self.art,d or build_draft(),commit)
    def read(self):
        return reg.read_catalog(self.catalog)
    def test_sculta_source_slot(self):
        src=self.art/"A/hammer.sculta"
        src.write_text('units("m")\nHead = box(.1,.05,.04)\n',encoding="utf-8")
        d=build_draft()
        d['version']['files'].append(dict(slot="sculta",role="source",path="A/hammer.sculta",label="Исходник Sculta"))
        c,v=self.post(d)
        saved=reg.slot(reg.resolve(self.read(),c["id"]+"@v1")[1],"sculta")
        self.assertEqual(saved["sha256"],hashlib.sha256(src.read_bytes()).hexdigest())
        self.assertIn("hammer.sculta",reg.terms(c,v))
        with self.assertRaises(ValueError):
            reg.rel("A/hammer.sculta.exe")
        src.write_text("changed",encoding="utf-8")
        self.assertFalse(reg.check_files(self.art,[(c,v)])["ok"])
    def test_preview_has_no_entry(self):
        c,v=self.post(commit=False)
        self.assertEqual(self.read(),{})
        self.assertEqual(c["id"],"DI-0001")
    def test_preliminary_follows_only_reviewed_revision(self):
        c,old=self.post()
        (self.art/"A/new.glb").write_bytes(sample(.2))
        self.post(build_draft("A/new.glb",c["id"],"v2",new=False))
        cards=self.read()
        c=cards["DI-0001"]
        c["preliminary"]="v2"
        reg.validate(cards)
        self.assertNotIn("одобрено",reg.terms(c,old))
        self.assertIn("предварительно одобрено",reg.terms(c,reg.version(c,"v2")))
        c["preliminary"]="v3"
        with self.assertRaisesRegex(ValueError,"предварительно"):
            reg.validate(cards)
    def test_immutable_new_version_and_rollback(self):
        c,old=self.post()
        p=self.art/"A/new.glb"
        p.write_bytes(sample(.2))
        d=build_draft("A/new.glb",c['id'],"v2",new=False)
        self.post(d)
        self.assertEqual(reg.resolve(self.read(),"X-1")[1],old)
        self.assertEqual(reg.choose(self.catalog,self.art,"DI-0001@v2",True)["old"],"v1")
        self.assertEqual(reg.resolve(self.read(),"x-1")[1]["rev"],"v2")
        reg.choose(self.catalog,self.art,"x-1@v1",True)
        self.assertEqual(reg.resolve(self.read(),"DI-0001")[1],old)
        with self.assertRaises(ValueError):self.post(d)
    def test_alias_collision_duplicate(self):
        self.post()
        with self.assertRaises(ValueError):self.post(build_draft(alias="x-1"))
        self.post(build_draft(alias="Y-1"))
        index=reg.inventory(self.read())
        self.assertEqual(len(index),1)
        self.assertEqual(len(next(iter(index.values()))[0]["used"]),2)
    def test_lock(self):
        (self.catalog/".write.lock").write_text("another session")
        with self.assertRaises(FileExistsError):self.post()
        self.assertEqual(self.read(),{})
    def test_same_size_corruption(self):
        self.post()
        n=self.path.stat().st_size
        self.path.write_bytes(sample(amount=3.0))
        self.assertEqual(n,self.path.stat().st_size)
        self.assertFalse(reg.check_files(self.art,reg.selected(self.read()))["ok"])
        with self.assertRaises(ValueError):self.post(build_draft(id="DI-0001",rev="v2",new=False))
        with self.assertRaises(ValueError):reg.choose(self.catalog,self.art,"DI-0001@v1",True)
        with self.assertRaises(ValueError):cli.safe_copy(self.art,self.home/"kit",*reg.resolve(self.read(),"X-1"),[])
        self.assertFalse((self.home/"kit").exists())
    def test_missing(self):
        self.post()
        self.path.rename(self.path.with_name("relocated.glb"))
        self.assertFalse(reg.check_files(self.art,reg.selected(self.read()))["ok"])
    def test_pointer_and_card_change(self):
        self.post()
        cards=self.read()
        snap=cli.stored(cards)
        reg.write_json(self.catalog.parent/"snapshot.json",snap)
        self.assertTrue(cli.baseline(self.catalog,{}))
        self.assertTrue(cli.baseline(self.catalog,{},True))
        v=cards['DI-0001']['versions'][0]
        v['note']='Подмена описания'
        with self.assertRaises(ValueError):reg.validate(cards)
        v["fingerprint"]=reg.version_hash("DI-0001",v)
        self.assertTrue(cli.baseline(self.catalog,cards,True))
    def test_unsafe_inputs(self):
        for name in ("../../elsewhere.png","C:/Users/tmp.glb","/root/asset.glb","A/../asset.glb","A\\\\asset.glb","A/asset.glb:fork","A/.cache/p.png","NUL.glb","A/run.exe"):
            with self.subTest(path=name),self.assertRaises(ValueError):reg.rel(name)
        with patch.object(reg,"pending",return_value={"a/asset.glb"}):
            with self.assertRaisesRegex(ValueError,"очереди"):self.post()
        with self.assertRaises(ValueError):self.post(build_draft(id="../../target"))
        self.assertFalse((self.catalog/".write.lock").exists())
    def test_broken_glb(self):
        self.path.write_bytes(sample()[:-1])
        with self.assertRaises(ValueError):self.post()
        self.path.write_bytes(sample(external=True))
        with self.assertRaisesRegex(ValueError,"URI"):self.post()
    def test_changed_bind_not_a_clip(self):
        a=inspect_glb(self.path)
        self.path.write_bytes(sample(.125))
        b=inspect_glb(self.path)
        self.assertEqual(reg.classify(a,b),"remap")
        self.assertEqual(a["clips"],b["clips"])
        self.path.write_bytes(sample(amount=.6))
        c=inspect_glb(self.path)
        self.assertNotEqual(a["clips"],c["clips"])
        self.assertEqual(reg.classify(a,c),"same_bind")
    def test_incomplete_and_duplicate_codes(self):
        d=build_draft()
        d["version"]["state"]="tested"
        with self.assertRaises(ValueError):self.post(d)
        d=build_draft()
        d["links"]=[dict(to="DI-0010",note="Отсутствует")]
        with self.assertRaisesRegex(ValueError,"связь"):self.post(d)
        d=build_draft()
        d["version"]["files"].append(copy.deepcopy(d["version"]["files"][0]))
        with self.assertRaisesRegex(ValueError,"повтор"):self.post(d)
    def test_sidecar_mismatch(self):
        d=build_draft()
        reg.write_json(self.art/"times.json",dict(clips={"missing":{}}))
        d["version"]["files"].append(dict(slot="times",label="Путь",role="motion",path="times.json"))
        with self.assertRaisesRegex(ValueError,"Клипы"):self.post(d)
    def test_page_and_publication_guard(self):
        self.post()
        out=self.home/"book"
        cli.build(self.catalog,self.art,self.read(),out)
        p=out/"index.html"
        previous=p.read_bytes()
        self.path.write_bytes(sample(amount=5.0))
        with self.assertRaises(ValueError):cli.build(self.catalog,self.art,self.read(),out)
        self.assertEqual(previous,p.read_bytes())
    def test_copy_and_refusal_to_overwrite(self):
        c,v=self.post()
        target=self.home/"copy"
        cli.safe_copy(self.art,target,c,v,[])
        self.assertEqual((target/"A/asset.glb").read_bytes(),self.path.read_bytes())
        with self.assertRaises(ValueError):cli.safe_copy(self.art,target,c,v,[])
        with self.assertRaises(ValueError):cli.safe_copy(self.art,self.art/"bad",c,v,[])
    def test_search(self):
        self.post()
        for q in ["ТЕМНЫЙ","x-1","di-0001@v1#run","di-0001@v1/main","пример поиск","A/asset.glb"]:
            self.assertEqual(len(list(cli.find(self.read(),q))),1)
        self.assertEqual(len(list(cli.find(self.read(),"",clip="run",rigged=True))),1)
        self.assertEqual(len(list(cli.find(self.read(),"",state="concept"))),0)


class Live(unittest.TestCase):
    def test_existing(self):
        cards=reg.read_catalog()
        self.assertFalse(cli.baseline(reg.DEFAULT_CATALOG,cards))
        result=reg.check_files(ART,reg.selected(cards,True))
        self.assertEqual(result["issues"],[])
        hound=reg.resolve(cards,"M2-1@v08")
        matron=reg.resolve(cards,"M2-3@v07")
        current=reg.resolve(cards,"M2-3")
        self.assertEqual(current[1]["rev"],"v09")
        for code,old,new,n in [("M2-1","v08","v09",25),("M2-2","v02","v03",27),("M2-3","v08","v09",33)]:
            previous=reg.resolve(cards,code+"@"+old)
            selected=reg.resolve(cards,code+"@"+new if code=="M2-1" else code)
            self.assertEqual(selected[1]["rev"],new)
            delta=reg.compare(previous,selected)
            self.assertEqual((delta["rig"],len(delta["identical"])),("same_bind",n))
            self.assertFalse(delta["only_first"] or delta["only_second"] or delta["same_name_only"])
            self.assertNotEqual(reg.slot(previous[1])["sha256"],reg.slot(selected[1])["sha256"])
            self.assertEqual(reg.trajectory(ART,previous[1]),reg.trajectory(ART,selected[1]))
        live=reg.resolve(cards,"M2-1")
        self.assertEqual(live[1]["rev"],"v11")
        self.assertEqual(live[0]["preliminary"],"v11")
        self.assertEqual(len(reg.slot(live[1])["model"]["clips"]),33)
        changes=reg.compare(reg.resolve(cards,"M2-1@v10"),live)
        self.assertEqual(changes["rig"],"same_bind")
        self.assertEqual(len(changes["identical"]),28)
        self.assertEqual(set(changes["same_name_only"]),{"run","start","stop","runTrot","trotRun"})
        adult=reg.compare(hound,current)
        self.assertEqual((adult["rig"],len(adult["same_name_only"])),("remap",25))
        self.assertEqual(set(adult["only_second"]),{a+b for a in ("block","watch","pin","release") for b in ("Left","Right")})
        self.assertAlmostEqual(reg.trajectory(ART,current[1])["run"]["metres"],3.49533,4)
        pair=reg.compare(hound,matron)
        self.assertEqual((pair['rig'],pair["same_name_only"]),("remap",["bite","run"]))
        self.assertEqual(len(reg.slot(hound[1])["model"]["clips"]),25)
        self.assertAlmostEqual(reg.trajectory(ART,hound[1])['run']['metres'],2.45,4)
        self.assertAlmostEqual(reg.trajectory(ART,matron[1])['run']['metres'],3.49533,4)
        self.assertEqual(reg.trajectory(ART,reg.resolve(cards,'F01')[1]),{})
        self.assertNotIn("model",reg.slot(reg.resolve(cards,"M2-2@drawing01")[1]))
        self.assertEqual(len(reg.compare(reg.resolve(cards,"F01@F01_v02_ink"),reg.resolve(cards,"K01@v01"))["identical"]),3)
        self.assertGreaterEqual(len(list(cli.find(cards,"",kind="creature",clip="run"))),3)
        self.assertEqual(len(cli.files_by_digest(cards,"54a6cc12bf62")),1)
    def test_package(self):
        item=reg.resolve(reg.read_catalog(),"M2-1@v08")
        data=cli.safe_copy(ART,ROOT/"transfer",*item,[])
        profile=ROOT/"transfer/Hound01/00-contract/workshop.json"
        m=reg.load_json(profile)["models"][0]
        for k,d in [("file","sha256"),("anchors","anchors_sha256")]:
            p=profile.parent/m[k]
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),m[d])
        self.assertEqual(data["ref"],"DI-0001@v08")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--art",type=Path)
    opt=p.parse_args()
    ROOT=opt.out.resolve()
    ROOT.mkdir(parents=True,exist_ok=False)
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Isolated)
    if opt.art:
        ART=opt.art.resolve()
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Live))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
