"""Isolated rules. No live Codex, files, cleaner actions or billable calls."""
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0,str(Path(__file__).resolve().parent))
import monitor as ui
import resources as res

NOW=datetime(2026,1,1,23,55,tzinfo=ui.MSK)
T=int(NOW.timestamp())
KEY="00000000-0000-0000-0000-000000000001"
META=dict(archived=False,section=dict(name=ui.SECTION),name="Пример",updatedAt=T,cwd="local")
USER=dict(role="review",updated=T-60,root="local")
ROW=dict(id=KEY,stamp=T,status="review",line="Проверить",title="Мост",result="Готов",next="Оценить")


class Desk(unittest.TestCase):
    def card(self,row=ROW,meta=META,who=USER,now=NOW):
        return ui.select({KEY:meta},{KEY:who} if who else {},{KEY:row} if row else {},set(),now,{"local"})

    def test_scoped(self):
        for m in (dict(META,archived=True), dict(META,section=None),dict(META,section={"name":"Архив"}),dict(META,cwd="other")):
            self.assertFalse(self.card(meta=m))
        for mode in ("excluded","in_progress"):
            self.assertFalse(self.card(who=dict(USER,role=mode)))

    def test_new(self):
        self.assertEqual(self.card(None,who=None)[0]["state"],"fresh")
        self.assertFalse(self.card(None,dict(META,cwd="unclassified"),None))
        self.assertFalse(self.card(None,who=dict(USER,updated=T)))
        self.assertFalse(self.card(None,who=dict(USER,role="reports")))
        self.assertTrue(self.card(who=dict(USER,role="reports"))[0]["limited"])

    def test_day(self):
        self.assertTrue(self.card(now=NOW+timedelta(minutes=6)))
        self.assertFalse(self.card(now=NOW+timedelta(days=1,minutes=6)))
        self.assertTrue(self.card(dict(ROW,hold=True),now=NOW+timedelta(days=6)))
        self.assertFalse(self.card(dict(ROW,hold=True),dict(META,updatedAt=T+10),now=NOW+timedelta(days=6)))

    def test_stale(self):
        item=self.card(meta=dict(META,updatedAt=T+5))[0]
        self.assertEqual(item["state"],"fresh")
        self.assertNotEqual(item["result"],ROW["result"])
        self.assertEqual(self.card(dict(ROW,fact="outdated"))[0]["state"],"check")

    def test_hidden(self):
        for state in ui.HIDDEN:
            self.assertFalse(self.card(dict(ROW,status=state,hold=True)))

    def test_results(self):
        records={}
        def add(row):
            return ui.register(row,records,{KEY:USER},{KEY:META},{"local"},T+60)
        self.assertTrue(add(ROW))
        self.assertFalse(add(ROW))
        self.assertTrue(add(dict(ROW,stamp=T+1,status="finished")))
        self.assertRaises(ValueError,add,ROW)
        self.assertFalse(self.card(records[KEY]))
        self.assertTrue(add(dict(ROW,stamp=T+2,status="ready")))
        self.assertEqual(self.card(records[KEY])[0]['state'],'ready')
        self.assertRaises(ValueError,add,dict(ROW,stamp=T+3,status="not-known"))
        self.assertRaises(ValueError,add,dict(ROW,stamp=T+20000))

    def test_order_and_brief(self):
        live={};records={}
        for i in range(10):
            uid=KEY[:-1]+str(i)
            live[uid]=dict(META)
            records[uid]=dict(ROW,id=uid,priority=i,title="Задача "+str(i))
        cards=ui.select(live,{},records,set(),NOW,{"local"})
        self.assertEqual(len(cards),10)
        self.assertEqual(cards[0]["priority"],9)
        s=ui.summary(cards,NOW)
        self.assertEqual(s.count("Задача"),7)
        self.assertNotIn("Задача 0",s)
        self.assertIn("ещё тем в мониторе — 3",s.lower())

    def test_bad_ids(self):
        self.assertRaises(ValueError,ui.check_record,dict(ROW,id="https://invalid"))
        self.assertRaises(ValueError,ui.check_record,dict(ROW,status="review",next=""))
        self.assertRaises(ValueError,ui.check_record,dict(ROW,title="\\x\np"))

    def test_empty_snapshot_replaces_both(self):
        files={}
        with patch.object(ui,"folder",lambda x:x),patch.object(ui,"atomic",lambda p,s:files.update({p.name:s})):
            for day,rows in [(0,self.card()),(1,[])]:
                ui.save(Path("local"),rows,NOW+timedelta(days=day),None)
            self.assertEqual(set(files),{ui.SNAPSHOT,ui.SUMMARY})
            self.assertEqual(json.loads(files[ui.SNAPSHOT])['brief']+'\n',files[ui.SUMMARY])
            self.assertNotIn("Мост",files[ui.SUMMARY])
            self.assertNotIn(KEY,files[ui.SNAPSHOT])


class Stats(unittest.TestCase):
    def test_delay_boundaries(self):
        db=sqlite3.connect(":memory:")
        db.execute('create table files(path,stamp,status,due)')
        def insert(due,status='pending',drive='C:',size=123):
            db.execute("insert into files values(?,?,?,?)",(drive+'/x',json.dumps([1,2,size]),status,T+due))
        for seconds in (-50,0,1,86400,86401,2*86400,2*86400+1,3*86400,3*86400+1):
            insert(seconds)
        insert(1,'cancelled');insert(1,'changed');insert(1,'deleted');insert(1,drive="E:");insert(-1,'deleting')
        with patch.object(res,'read_only',return_value=db):
            q=res.cleanup(None,NOW)
        self.assertEqual(q['byTime'],[246,246,246,246,123,123])
        self.assertEqual(q['total'],9*123)
        self.assertEqual(q['count'],9)

    def billing(self,extra=(),turns=()):
        db=sqlite3.connect(":memory:")
        db.execute("create table sessions(thread,data)")
        tag=hashlib.sha256(KEY.encode()).hexdigest()[:8]
        for linked,stamp,nano in turns:
            db.execute("insert into sessions values(?,?)",(tag if linked else 'other',
                json.dumps([dict(start=stamp*1000,nano=nano,partial=False,route='Sail')])))
        ext=Mock()
        ext.read_text.return_value=json.dumps(extra)
        meter=Mock()
        meter.with_name.return_value.stat.return_value.st_mtime=T
        with patch.object(res,'read_only',return_value=db):
            return res.spending(meter,ext,{KEY:USER},NOW)

    def test_moscow_and_scope(self):
        p=self.billing(turns=[(True,T-86400,777),(False,T,825),(True,T,4500000),(True,T+300,800000)])
        self.assertEqual(p['lines'],["DeepSeek · 0,0045 USD (оценка)"])
        self.assertIn("вне подтверждённой",p["note"])

    def test_payment_replaces_estimate(self):
        a=dict(id="a",at=NOW.isoformat(),service="Сервис",kind="estimate",unit="USD",amount="2.32")
        b=dict(a,amount=3,kind="expense")
        c=dict(a,id="b",unit="баллов",amount=6,kind="credit")
        p=self.billing([a,b,a,c,b])
        self.assertEqual(len(p["lines"]),2)
        self.assertIn("Сервис · 3 USD (списано)",p["lines"])
        self.assertIn("Сервис · 6 баллов (кредиты)",p["lines"])

    def test_no_logs(self):
        self.assertEqual(self.billing()["label"],"Нет записей")
        with patch.object(res,'read_only',side_effect=FileNotFoundError()):
            self.assertEqual(res.spending(None,Path("nonexistent.json"),{},NOW)["label"],"Нет данных")
        text=ui.summary([],NOW,dict(queue=None,paid=None,disk=None))
        self.assertIn("нет данных",text)
        self.assertNotIn("0 ГБ",text)

    def test_bad_values(self):
        p=self.billing([{"service":"x","id":"i"}])
        self.assertIn("ошибка",p["note"])
        self.assertEqual(p["label"],"Нет данных")


if __name__=="__main__":
    unittest.main()
