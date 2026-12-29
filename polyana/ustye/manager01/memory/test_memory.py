"""Independent, fictional sources. No profile, service, session, network or disk database."""
from pathlib import Path
from types import SimpleNamespace
import sqlite3
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import history
import journal
import lookup
import memory
import sources
import storage

KEY = "00000000-0000-0000-0000-000000000001"
OTHER = "00000000-0000-0000-0000-000000000002"
DOMAIN = ["sample", "Вымышленная сцена", "Фонари", "свет"]
CHOICE = ["light", "sample", "правило", "утверждено", "сцена", "Лазурный свет", "Выбран цвет", "1.1.1", {}]
NEXT = ["light@2", "sample", "правило", "принято", "сцена", "Медный свет", "Ответ на предложение",
        "1.1.2 1.2.1", {"level": "контекст"}]


class Fixture:
    def __init__(self, key=KEY):
        self.key = key
        self.counter = 0
        self.limit = 2
        self.issue = None
        self.version = "a"
        self.opened = []

    def call(self, method, params):
        self.counter += 1
        if method == "thread/list":
            data = [{"id": self.key, "cwd": "test", "updatedAt": 5, "name": "Показ"}]
            return {"data": [] if params["archived"] or self.issue == "missing" else data, "nextCursor": None}
        assert params["threadId"] == self.key
        offset = int(params["cursor"] or 0)
        if method == "thread/turns/list":
            assert params["itemsView"] == "notLoaded" and params["sortDirection"] == "asc"
            data = [{"id": str(n), "startedAt": n, "completedAt": n + 1, "status": "completed",
                     "items": [], "itemsView": "notLoaded"} for n in range(1, self.limit + 1)]
            if self.issue == "missing-turn":
                data.pop(0)
            return {"data": data[offset:offset+100], "itemsRevision": self.version,
                    "nextCursor": str(offset+100) if len(data) > offset+100 else None}
        assert method == "thread/items/list"
        uid = params["turnId"]
        self.opened.append((uid, offset))
        if self.issue == "break" and offset:
            raise OSError("обрыв")
        if self.issue == "wrong":
            uid = "1000"
        body = "Берём лазурный" if uid == "1" else "Так пойдёт, дальше"
        item = {"type": "userMessage", "id": "p1", "content": [{"type": "text", "text": body}]}
        if self.issue == "cut":
            item["textTruncated"] = True
        if offset:
            item = {"type": "agentMessage", "id": "p2", "phase": "final_answer",
                    "text": "Перейдём к медному? СЛУЖЕБНЫЙ_МАРКЕР"}
        return {"data": [{"turnId": uid, "item": item}], "nextCursor":
                "1" if not offset or self.issue == "repeat" else None}


class Handoff(Fixture):
    def call(self, method, params):
        if method != "thread/items/list":
            result = super().call(method, params)
            if self.issue == "live" and method == "thread/turns/list":
                result["data"][-1].update(completedAt=None, status="interrupted")
            return result
        uid = params["turnId"]
        self.opened.append(uid)
        pair = [{"id": "p1", "type": "userMessage",
                 "content": [{"type": "text", "text": "Начинай"}]},
                {"id": "p2", "type": "agentMessage", "phase": "commentary", "text": "Начинаю"}]
        if uid == "1":
            pair[0] = {"id": "p1", "type": "functionCallOutput", "kind": "delegation",
                       "output": "Передача"}
            pair[1].update(phase="final_answer", text="Получено")
        if self.issue == "changed":
            pair[1]["text"] = "Иное"
        return {"data": [{"turnId": uid, "item": x} for x in pair], "nextCursor": None}


class Legacy(Fixture):
    def call(self, method, params):
        page = super().call(method, params)
        if method != "thread/items/list" or params["cursor"] or params["turnId"] != "1":
            return page
        row = page["data"][0]
        if self.issue == "changed":
            row["item"]["content"][0]["text"] = "Иное"
        for ns, name, tag in (("agent", "automation_run", "heartbeat"),
                              ("codex_app", "send_message_to_thread", "codex_delegation")):
            item = {"type": "functionCallOutput", "id": name, "namespace": ns, "name": name,
                    "output": f"<{tag}>СЛУЖЕБНЫЙ_МАРКЕР</{tag}>"}
            if self.issue == "short":
                item["outputTruncated"] = True
            page["data"].insert(0, {"turnId": row["turnId"], "item": item})
        return page


def make():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript((storage.HERE / "schema.sql").read_text(encoding="utf-8"))
    return c


class Check(unittest.TestCase):
    def setUp(self):
        self.api = Fixture()
        self.c = make()
        self.addCleanup(self.c.close)
        reg = {"id": KEY, "title": "Свет", "role": "review", "cwd": "test", "updated": 5,
               "registered": True, "section": "Пример", "archived": False}
        with self.c:
            storage.register(self.c, {1: reg, 2: dict(reg, id=OTHER, role="reports")})
            journal.apply(self.c, {"domains": [DOMAIN]})
        self.assertEqual(history.sync(self.c, self.api)["new"], {1: 2})

    def receive(self):
        batch, code = history.collect(self.c, self.api, 1)
        self.assertEqual(len(batch), 2)
        with self.c:
            history.acknowledge(self.c, code)
        return code

    def fill(self):
        self.receive()
        with self.c:
            journal.apply(self.c, {"facts": [CHOICE, NEXT], "links": [["light@2", "замена", "light"]],
                                   "review": [[1, 1, 2]], "note": "Смена цвета"})

    def test_selected_inventory(self):
        opts = SimpleNamespace(action="status", t=None)
        before = memory.run(self.c, opts)
        self.assertEqual(before["coverage"]["active"],
                         dict(threads=1, seen=2, read=0, reviewed=0, gaps=0, complete=0))
        self.assertEqual(before["coverage"]["archived"], dict.fromkeys(before["coverage"]["active"], 0))
        self.fill()
        with self.c:
            self.c.execute("UPDATE threads SET archived=1 WHERE alias=1")
        status = memory.run(self.c, opts)
        self.assertEqual(status["coverage"]["active"]["threads"], 0)
        self.assertEqual(status["coverage"]["archived"],
                         dict(threads=1, seen=2, read=2, reviewed=2, gaps=0, complete=1))
        self.assertEqual((status["current"], status["facts"], status["links"]), (1, 2, 1))
        with self.c:
            self.c.execute("""UPDATE reads SET outcome='{"functionCallOutput":1}' WHERE n=2""")
        self.assertEqual(storage.inventory(self.c)["coverage"]["archived"]["complete"], 0)

    def test_intervals(self):
        self.assertEqual(storage.progress(self.c)["read"], 0)
        batch, token = history.collect(self.c, self.api, 1, 1)
        self.assertEqual(storage.progress(self.c)["read"], 0)
        self.assertRaises(ValueError, history.collect, self.c, self.api, 1)
        self.assertRaises(ValueError, history.acknowledge, self.c, token[:-1])
        history.acknowledge(self.c, token)
        self.assertEqual(storage.progress(self.c)["reviewed"], 0)
        self.assertEqual(history.collect(self.c, self.api, 1)[0][0][1], 2)

    def opening(self):
        api = Handoff()
        with self.c:
            self.c.execute("DELETE FROM turns WHERE t=1")
            self.c.execute("UPDATE threads SET role='in_progress' WHERE alias=1")
            history.opening(self.c, api, 1)
            journal.apply(self.c, {"facts": [CHOICE[:-2] + ["1.2.1", {}]]})
        api.opened.clear()
        return api

    def test_resume_review(self):
        api = self.opening()
        api.limit = 3
        self.assertEqual(history.resume_review(self.c, api, 1), {"pending": 3})
        self.assertEqual(api.opened, [])
        self.assertEqual(storage.progress(self.c)["reviewed"], 0)
        batch, code = history.collect(self.c, api, 1)
        self.assertEqual(len(batch), 3)
        self.assertRaises(ValueError, journal.evidence, self.c, "1.3.1")
        with self.c:
            journal.replay(self.c)
        memory.record(self.c, {"review": [[1, 1, 3]], "receipt": code, "note": "Прочитано"})
        self.assertEqual(storage.progress(self.c)["reviewed"], 3)
        self.assertEqual(storage.progress(self.c)["reads"]["reopened"], 2)
        api.opened.clear()
        self.assertFalse(history.sync(self.c, api)["problems"])
        self.assertEqual(history.collect(self.c, api, 1), ([], None))
        self.assertEqual(api.opened, [])

    def test_resume_denied(self):
        api = self.opening()
        api.issue = "live"
        for alias in (1, 2):
            self.assertRaises(ValueError, history.resume_review, self.c, api, alias)
        self.assertEqual(storage.progress(self.c, 1)["доступ"], "in_progress")
        self.assertEqual(storage.progress(self.c, 2)["доступ"], "reports")
        self.assertEqual(api.opened, [])

    def test_resume_changed(self):
        api = self.opening()
        history.resume_review(self.c, api, 1)
        api.issue = "changed"
        self.assertRaisesRegex(ValueError, "реплика изменилась", history.collect, self.c, api, 1)
        self.assertEqual(storage.progress(self.c)["read"], 0)
        self.assertEqual(storage.progress(self.c)["gaps"], 2)
        with self.c:
            journal.replay(self.c)

    def test_receipt_atomic(self):
        batch, token = history.collect(self.c, self.api, 1)
        self.assertIn("1.2.1 U", memory.transcript(batch, token))
        use = {"receipt": token, "review": [[1, 1, 1]], "note": "Свет"}
        self.assertRaises(ValueError, memory.record, self.c, use)
        self.assertEqual(storage.progress(self.c)["read"], 0)
        use.update(review=[[1, 1, 2]], facts=[CHOICE], links=[["light", "связано", "absent"]])
        self.assertRaises(ValueError, memory.record, self.c, use)
        self.assertEqual(storage.progress(self.c)["read"], 0)
        use.pop("links")
        memory.record(self.c, use)
        self.assertEqual(storage.progress(self.c)["reviewed"], 2)
        self.assertEqual(memory.record(self.c, use), "уже учтено")

    def test_hidden(self):
        self.assertRaises(ValueError, history.collect, self.c, self.api, 2)
        self.assertEqual(self.api.opened, [])
        self.assertFalse(sources.allowed("reports/any", "src/game.md"))
        self.assertFalse(sources.allowed("reports/any", "docs/../other.md"))
        self.assertFalse(sources.allowed(sources.MAIN, "polyana/other/report.md"))

    def test_lore_evidence(self):
        for path in ("yadro.md", "kanon/08-bogi.md", "kraya/kadrum.md", "teksty/175.md"):
            self.assertTrue(sources.allowed("lore2", path))
            for other in ("lore", "main", sources.MAIN, "reports/any"):
                self.assertFalse(sources.allowed(other, path))
        for path in ("teksty/174.md", "kraya/other.md", "arhiv/yadro.md",
                     "teksty/../yadro.md", "kanon/08-bogi.md/other.md"):
            self.assertFalse(sources.allowed("lore2", path))

    def test_art_references(self):
        for path in ("IMAGE_TO_3D.md", "REFERENCE_TO_VIEWS.md", "pixal_orc/README.md",
                     "pixal_kryazh/README.md"):
            self.assertTrue(sources.allowed(sources.MAIN, "polyana/comfy/" + path))
            self.assertFalse(sources.allowed("main", "polyana/comfy/" + path))
            self.assertFalse(sources.allowed("reports/any", "polyana/comfy/" + path))
        for path in ("pixal_orc/other.md", "pixal_kryazh/README.md.bak", "other/README.md",
                     "IMAGE_TO_3D.md/other.md", "pixal_orc/../README.md"):
            self.assertFalse(sources.allowed(sources.MAIN, "polyana/comfy/" + path))

    def test_noop_delta(self):
        self.fill()
        self.api.opened.clear()
        history.sync(self.c, self.api)
        self.assertEqual(history.collect(self.c, self.api, 1), ([], None))
        self.assertEqual(self.api.opened, [])
        self.api.limit += 1
        history.sync(self.c, self.api)
        self.assertEqual(len(history.collect(self.c, self.api, 1)[0]), 1)
        self.assertEqual(self.api.opened, [("3", 0), ("3", 1)])

    def test_page101(self):
        self.api.limit = 101
        history.sync(self.c, self.api)
        self.assertEqual(storage.progress(self.c)["seen"], 101)
        batch, receipt = history.collect(self.c, self.api, 1, maximum=100)
        history.acknowledge(self.c, receipt)
        self.assertEqual(len(batch), 100)
        self.assertEqual(history.collect(self.c, self.api, 1)[0][0][1], 101)

    def test_recovery(self):
        self.api.issue = "break"
        self.assertRaises(OSError, self.receive)
        self.assertEqual(storage.progress(self.c)["gaps"], 1)
        self.api.issue = None
        self.fill()
        self.assertEqual(storage.progress(self.c)["gaps"], 0)
        self.assertEqual(storage.progress(self.c)["reads"]["reopened"], 1)

    def test_invalid_page(self):
        for fault in ("wrong", "repeat"):
            self.api.issue = fault
            self.assertRaises(ValueError, self.receive)
            self.assertEqual(storage.progress(self.c)["reviewed"], 0)

    def test_cut(self):
        self.api.issue = "cut"
        self.receive()
        self.assertEqual(storage.progress(self.c)["gaps"], 2)
        self.assertRaises(ValueError, journal.apply, self.c, {"review": [[1, 1, 2]], "note": "обрыв"})

    def test_lost(self):
        self.fill()
        self.api.issue = "missing"
        self.assertIn(1, history.sync(self.c, self.api)["problems"])
        self.assertIn("пересверить", lookup.concise(self.c, "медный"))
        self.api.issue = "missing-turn"
        self.assertIn(1, history.sync(self.c, self.api)["problems"])
        self.assertEqual(storage.progress(self.c)["reviewed"], 2)

    def test_roles(self):
        self.assertEqual(history.extract({"type": "functionCallOutput", "kind": "delegation",
                                          "output": "просьба"})[0], "D")
        legacy = {"type": "functionCallOutput", "kind": None, "namespace": "codex_app",
                  "name": "create_thread", "output": "<codex_delegation>передача</codex_delegation>"}
        self.assertEqual(history.extract(legacy)[0], "D")
        self.assertEqual(history.extract(dict(legacy, name="send_message_to_thread"))[0], "D")
        self.assertIsNone(history.extract(dict(legacy, namespace="other"))[0])
        self.assertIsNone(history.extract(dict(legacy, name="other"))[0])
        self.assertIsNone(history.extract(dict(legacy, output="Выполнено"))[0])
        self.assertIsNone(history.extract({"type": "commandExecution", "command": "не исполнять"})[0])
        self.receive()
        for change in (CHOICE[:-2] + ["1.1.2", {}], CHOICE[:-2] + ["1.1.1", {"level": "контекст"}]):
            with self.assertRaises(ValueError), self.c:
                journal.apply(self.c, {"facts": [change]})

    def test_scope_and_trial(self):
        self.receive()
        for idx, value in ((3, "проба"), (4, "отдельная сцена")):
            new = NEXT.copy()
            new[idx] = value
            with self.assertRaises(ValueError), self.c:
                journal.apply(self.c, {"facts": [CHOICE, new], "links": [["light@2", "замена", "light"]]})
        self.assertFalse(list(self.c.execute("SELECT id FROM facts")))

    def flag_legacy(self):
        with self.c:
            self.c.execute("UPDATE reads SET outcome=? WHERE n=1",
                           (storage.encode({"functionCallOutput": 2}),))
        self.assertEqual(storage.unbound(self.c), {(1, 1): 2})
        self.assertIn("unbound", lookup.concise(self.c, "свет"))

    def test_incoming(self):
        api = Legacy()
        batch, code = history.collect(self.c, api, 1)
        self.assertEqual([x[0] for x in batch[0][4]], ["D", "H", "U", "A"])
        self.assertFalse(storage.unbound(self.c))
        with self.c:
            history.acknowledge(self.c, code)
        for ref in ("1.1.1", "1.1.2"):
            with self.assertRaises(ValueError), self.c:
                journal.apply(self.c, {"facts": [CHOICE[:-2] + [ref, {}]]})

    def test_legacy_extra(self):
        self.fill()
        self.flag_legacy()
        before = lookup.detail(self.c, "light@2")
        api = Legacy()
        extra = history.supplement(self.c, api, 1, 1)
        self.assertEqual([x[:3] for x in extra["messages"]], [["1.1.3", 1, "D"], ["1.1.4", 2, "H"]])
        self.assertRaises(ValueError, history.supplement, self.c, api, 1, 1)
        self.assertEqual(extra, history.supplement(self.c, api, 1, 1, retry=True))
        event = {"supplements": [extra["supplement"]], "note": "Сверены входы"}
        self.assertRaises(ValueError, memory.record, self.c, dict(event, links=[["x","связано","y"]]))
        self.assertEqual(storage.unbound(self.c), {(1, 1): 2})
        memory.record(self.c, event)
        self.assertEqual(memory.record(self.c, event), "уже учтено")
        self.assertFalse(storage.unbound(self.c))
        api.opened.clear()
        self.assertRaises(ValueError, history.supplement, self.c, api, 1, 1)
        self.assertEqual(api.opened, [])
        self.assertNotIn("СЛУЖЕБНЫЙ_МАРКЕР", "\n".join(self.c.iterdump()))
        with self.c:
            journal.replay(self.c)
        self.assertEqual(lookup.detail(self.c, "light@2"), before)
        self.assertEqual(lookup.ref(self.c, "1.1.4")["role"], "H")
        self.assertEqual(lookup.ref(self.c, "1.1.4")["supplement_position"], 2)

    def test_pending_extra(self):
        original, code = history.collect(self.c, self.api, 1)
        self.flag_legacy()
        use = {"receipt": code, "review": [[1,1,2]], "note": "Проверка"}
        self.assertRaisesRegex(ValueError, "unbound", memory.record, self.c, use)
        api = Legacy()
        self.assertRaises(ValueError, history.supplement, self.c, api, 2, 1)
        self.assertFalse(api.opened)
        for issue in ("changed", "short"):
            api.issue = issue
            self.assertRaises(ValueError, history.supplement, self.c, api, 1, 1)
        api.issue = None
        extra = history.supplement(self.c, api, 1, 1)["supplement"]
        self.assertEqual(history.collect(self.c, api, 1, retry=True), (original, code))
        self.assertRaises(ValueError, memory.record, self.c, dict(use, supplements=[extra[:-1]+["x"]]))
        self.assertEqual(storage.progress(self.c)["read"], 0)
        memory.record(self.c, dict(use, supplements=[extra]))
        self.assertEqual(storage.progress(self.c)["reviewed"], 2)
        self.assertFalse(storage.unbound(self.c))

    def test_evidence(self):
        self.fill()
        self.assertEqual(lookup.ref(self.c, "1.2.1")["item"], "p1")
        self.assertEqual(lookup.ref(self.c, "1.2.1")["turn"], "2")
        self.assertFalse(lookup.detail(self.c, "light")["current"])
        self.assertIn("Медный", lookup.concise(self.c, "свет"))
        self.assertNotIn("Лазурный", lookup.concise(self.c, "свет"))
        self.assertEqual(len(lookup.detail(self.c, "light")["history"]), 2)
        self.assertIn("совпадений нет", lookup.concise(self.c, 'нетданных " OR * --'))
        self.assertNotIn("СЛУЖЕБНЫЙ_МАРКЕР", "\n".join(self.c.iterdump()))

    def test_terms_replay(self):
        self.fill()
        before = lookup.detail(self.c, "light@2")
        event = {"terms": [["light@2", "фонарь смотрящий"], ["light", "пристань"]],
                 "note": "Слова из описания места"}
        with self.c:
            journal.apply(self.c, event)
            self.assertEqual(journal.apply(self.c, event), "уже учтено")
        for iteration in range(2):
            out = lookup.concise(self.c, "фонарь смотрящего")
            self.assertIn("[light@2]", out)
            self.assertNotIn("смотрящий", out)
            self.assertEqual(lookup.detail(self.c, "light@2"), before)
            self.assertNotIn("[light]", lookup.concise(self.c, "пристань"))
            self.assertEqual(lookup.search("words", self.c, "пристань", history=True)[0]["id"], "light")
            with self.c:
                journal.replay(self.c)
        with self.assertRaises(ValueError), self.c:
            journal.apply(self.c, {"terms": [["light@2", "причал"], ["нет", "маяк"]], "note": "место"})
        self.assertNotIn("[light@2]", lookup.concise(self.c, "причал"))

    def test_search_forms(self):
        self.fill()
        with self.c:
            journal.apply(self.c, {"terms": [["light@2", "управляющий запас воды и еды объём"]],
                                   "note": "Именительный и родительный падеж"})
        for q in ("запас управляющего", "вода и еда", "объем"):
            self.assertIn("[light@2]", lookup.concise(self.c, q))
        self.assertNotIn("[light@2]", lookup.concise(self.c, "управляющий якорем"))

    def test_variant_spelling(self):
        self.fill()
        with self.c:
            journal.apply(self.c, {"terms": [["light@2", "зелёный огонёк"]],
                                   "note": "Сочетание двух слов с ё"})
            sources.add_doc(self.c, "codex/ustye", "a", "ustye/example.md", "d",
                            "# Зелёный огонек\nОтключённый маяк")
        for q in ("зеленый огонек", "ЗЕЛЁНЫЙ ОГОНЁК", "огонек зелёный"):
            self.assertEqual([x["id"] for x in lookup.search("words", self.c, q)], ["light@2"])
            self.assertEqual([x["doc"] for x in lookup.search("paragraphs", self.c, q)], [1])
        self.assertIn("Отключённый", lookup.search("paragraphs", self.c, "отключенный маяк")[0]["snippet"])
        self.assertFalse(lookup.search("paragraphs", self.c, "зеленый фонарь"))

    def test_whole_word_before_limit(self):
        self.fill()
        # A rare noun in a search tag should survive many shorter prefix hits.
        rows = [[f"brief{i}", "sample", "наблюдение", "записано", "Сводка",
                 "Сводка за сутки", "", "1.2.2", {}] for i in range(24)]
        with self.c:
            journal.apply(self.c, {"facts": rows, "terms": [["light@2", "под сводом"]],
                                   "note": "Свет под аркой"})
        self.assertIn("[light@2]", lookup.concise(self.c, "свод", 1))
        self.assertNotIn("[brief", lookup.concise(self.c, "свод"))
        self.assertIn("[brief", lookup.concise(self.c, "сводки"))
        self.assertEqual(len(lookup.search("words", self.c, "свод", 30, history=True)), 25)
        self.assertNotIn("indexed", lookup.search("words", self.c, "свод")[0])

    def test_distinct_endings_and_fragments(self):
        self.fill()
        fence = ["fence", "sample", "наблюдение", "записано", "Двор",
                 "Плетень у ворот", "", "1.2.2", {}]
        with self.c:
            journal.apply(self.c, {"facts": [fence], "terms": [["light@2", "плетение абажура"]],
                                   "note": "Разные предметы"})
        for key, expected in (("плетень", "fence"), ("плетения", "light@2"),
                              ("плетений", "light@2"), ("плетение", "light@2")):
            self.assertEqual([x["id"] for x in lookup.search("words", self.c, key)], [expected])
        self.assertEqual(len(lookup.search("words", self.c, "плет")), 2)

    def test_short_case_forms(self):
        self.fill()
        with self.c:
            journal.apply(self.c, {"terms": [["light@2", "фонарь щиты посадка"]],
                                   "note": "Поиск по форме слова"})
        for q in ("щита", "щит", "щитом", "посадка щита", "фонар"):
            self.assertIn("[light@2]", lookup.concise(self.c, q))
        self.assertNotIn("[light@2]", lookup.concise(self.c, "посадка щитка"))

    def test_partial_question_is_a_hint(self):
        self.fill()
        q = "Когда поменяли медный свет на маяке?"
        before = storage.integrity(self.c)
        out = lookup.concise(self.c, q)
        self.assertIn("по части слов", out)
        self.assertIn("Совпали слова «медный свет»", out)
        self.assertIn("[light@2]", out)
        self.assertNotIn("[light]", out)
        self.assertFalse(lookup.search("words", self.c, q, history=True))
        self.assertNotIn("по части слов", lookup.concise(self.c, "медный свет"))
        self.assertEqual(before, storage.integrity(self.c))

    def test_partial_question_needs_two_distinct_words_and_current_evidence(self):
        self.fill()
        for q in ("медный якорь", "свет светом маяков", "медный парус светлячка",
                  "лазурный свет маяка", "ответ предложение маяк"):
            self.assertNotIn("[light", lookup.concise(self.c, q), q)
        self.c.execute("UPDATE threads SET error='проверка' WHERE alias=1")
        out = lookup.concise(self.c, "выбрали медный свет маяка")
        self.assertIn("пересверить 1.", out)
        self.assertIn("[light@2]", out)

    def test_partial_numbered_topic(self):
        self.receive()
        cases = [["pier", "sample", "вопрос", "открыто", "Б08.2 · причал",
                  "Где оставить шлюпку?", "", "1.1.1", {"next": "Сверить глубину"}],
                 ["pier_old", "sample", "наблюдение", "обнаружено", "Б08 · причал",
                  "Глубина причала", "", "1.2.2", {}]]
        with self.c:
            journal.apply(self.c, {"facts": cases})
        out = lookup.concise(self.c, "Какой вопрос Б08.2 ещё требует ответа?")
        self.assertIn("[pier]", out)
        self.assertNotIn("pier_old", out)
        self.assertNotIn("[pier", lookup.concise(self.c, "почему глубина причала Б08.4"))
        self.assertNotIn("[pier]", lookup.concise(self.c, "какой вопрос Б08 требует ответа"))

    def test_full_document_before_partial_question(self):
        self.fill()
        with self.c:
            sources.add_doc(self.c, "codex/ustye", "a", "ustye/example.md", "d",
                            "# Маяк\nМедный свет на маяке")
        out = lookup.concise(self.c, "медный свет на маяке")
        self.assertIn("Документ d", out)
        self.assertNotIn("[light@2]", out)
        self.assertNotIn("по части слов", out)

    def test_document_checks_do_not_crowd_out_topic(self):
        self.fill()
        cases = [[f"proof{i}", "sample", "проверка", "испытано", "Медный свет",
                  "Медный свет", "Прежний текст", "1.2.2", {"version": str(i)}] for i in range(24)]
        with self.c:
            journal.apply(self.c, {"facts": cases,
                                   "links": [[x[0], "сверено", "light@2"] for x in cases]})
        self.assertIn("[light@2]", lookup.concise(self.c, "медный свет", 1))
        self.assertIn("[light@2]", lookup.concise(self.c, "медный свет маяка", 1))
        self.assertIn("[proof", lookup.concise(self.c, "проверка медный свет", 1))
        self.assertEqual(len(lookup.search("words", self.c, "медный свет", 30, history=True)), 25)

    def test_first_start_after_handoffs(self):
        self.receive()
        second = Fixture(KEY[:-1] + "3")
        with self.c:
            storage.register(self.c, {3: {"id": second.key, "title": "Смена", "role": "review",
                                         "cwd": "test", "updated": 5, "registered": True,
                                         "section": "Пример", "archived": False}})
        self.assertEqual(history.sync(self.c, second, [3])["new"], {3: 2})
        _, code = history.collect(self.c, second, 3)
        with self.c:
            history.acknowledge(self.c, code)
        opts = {"mode": "продолжение", "left": "осмотр",
                "return": "после осмотра", "next": "осмотреть"}
        facts, links = [], []
        for i in range(9):
            key = "task" if not i else f"task@{i+1}"
            state = ("передано", "приём", "начато")[i % 3]
            owner = 1 if (i // 3 + int(i % 3 == 0)) % 2 == 0 else 3
            title = "Выход в море" if i == 2 else f"Смена {i}"
            if facts:
                links.append([key, "переход", facts[-1][0]])
            facts.append([key, "sample", "передача", state, "Парус", title, "",
                          f"{owner}.1.2", dict(opts, owner=owner, other=4-owner)])
        with self.c:
            journal.apply(self.c, {"facts": facts, "links": links})
        out = lookup.concise(self.c, "парус")
        self.assertIn("[task@9] начато", out)
        self.assertIn("task@3 начато", out)
        self.assertIn("Выход в море", out)
        self.assertNotIn("Смена 5", out)

    def test_transfer_summary(self):
        self.receive()
        opts = {"owner": 1, "other": 2, "mode": "часть", "left": "осмотр",
                "return": "после осмотра", "next": "осмотреть"}
        sent = ["boat", "sample", "передача", "передано", "Лодка", "Отправлено", "", "1.1.1", opts]
        start = ["boat@2", "sample", "передача", "начато", "Лодка", "В работе", "", "1.2.1", opts]
        with self.c:
            journal.apply(self.c, {"facts": [sent, start], "links": [["boat@2", "переход", "boat"]]})
        out = lookup.concise(self.c, "Лодка")
        self.assertIn("[boat@2] начато", out)
        self.assertIn("boat передано", out)
        self.assertNotIn("[boat] передано", out)

    def test_handoff_and_recipient_report(self):
        self.receive()
        opts = {"mode": "часть", "owner": 1, "other": 2, "left": "осмотр",
                "return": "после осмотра", "next": "осмотреть"}
        start = ["dock", "sample", "передача", "начато", "Верфь 09",
                 "Начали осмотр", "", "1.1.2", opts]
        def result(key, owner, ref):
            return [key, "sample", "работа", "сдано", "Осмотр",
                    "Результат " + key, "", ref, {"owner": owner, "next": "Ждать решения"}]
        with self.c:
            journal.apply(self.c, {"facts": [start, result("other", 2, "1.2.2"),
                                               result("earlier", 1, "1.1.2"),
                                               result("near", 1, "1.2.2")],
                                   "links": [["other", "отчёт", "dock"], ["earlier", "отчёт", "dock"],
                                             ["near", "связано", "dock"]]})
        self.assertNotIn("Связанный отчёт", lookup.concise(self.c, "Верфь 09"))
        with self.c:
            journal.apply(self.c, {"facts": [result("later", 1, "1.2.2")],
                                   "links": [["later", "отчёт", "dock"]]})
        out = lookup.concise(self.c, "Верфь 09", 1)
        self.assertIn("Шаг на момент передачи", out)
        self.assertIn("[later] сдано", out)
        self.assertIn("[dock] начато", out)
        self.assertNotIn("принято-заказчиком", out)
        self.assertNotIn("Результат other", out)
        self.assertNotIn("Результат earlier", out)
        self.assertNotIn("Результат near", out)
        self.assertEqual(lookup.detail(self.c, "dock")["status"], "начато")

    def test_numbered_kind(self):
        self.receive()
        opts = {"mode": "часть", "owner": 1, "other": 2, "left": "осмотр",
                "return": "после осмотра", "next": "осмотреть"}
        cases = [["watch", "sample", "передача", "начато", "Дозор 07",
                  "Получатель ведёт осмотр", "Сверить состав", "1.1.2", opts],
                 ["watch2", "sample", "передача", "сдано", "Дозор 07.2",
                  "Передача 07 в отчёте", "", "1.2.2", opts]]
        for i in range(24):
            cases.append([f"note{i}", "sample", "наблюдение", "обнаружено", "Наблюдения",
                          "Передача 07", "Передача 07", "1.2.2", {}])
        with self.c:
            journal.apply(self.c, {"facts": cases})
        self.assertIn("[watch] начато", lookup.concise(self.c, "передача 07", limit=1))
        self.assertIn("[watch2] сдано", lookup.concise(self.c, "передача 07.2", limit=1))
        self.assertIn("[note", lookup.concise(self.c, "наблюдение 07", limit=1))

    def test_numbered_heading_before_mentions(self):
        self.receive()
        cases = [[f"ref{i}", "sample", "наблюдение", "обнаружено", "Тара · Маяк 07",
                  "Маяк 07", "Маяк 07", "1.1.2", {}] for i in range(24)]
        cases.extend([
            ["lamp", "sample", "работа", "пауза", "Маяк 07 · лампа",
             "Нужны новые стёкла", "", "1.2.2", {"owner": 1, "next": "Сверить размер"}],
            ["lamp2", "sample", "работа", "начато", "Маяк 07.2 · копия",
             "Новый фитиль", "", "1.1.2", {"owner": 1, "next": "Показать"}],
            ["glow", "sample", "наблюдение", "обнаружено", "Маяк 07 · огонь",
             "Маяк 07", "", "1.1.2", {}],
        ])
        with self.c:
            journal.apply(self.c, {"facts": cases})
        self.assertIn("[lamp]", lookup.concise(self.c, "Маяк 07", 1))
        self.assertIn("[lamp2]", lookup.concise(self.c, "Маяк 07.2", 1))
        self.assertIn("[ref", lookup.concise(self.c, "Тара Маяк 07", 1))
        self.assertEqual(len(lookup.search("words", self.c, "маяк 07", 30, history=True)), 27)

    def test_prior_trial_points_to_revised_rule(self):
        self.fill()
        with self.c:
            journal.apply(self.c, {"facts": [
                ["trial", "sample", "проверка", "испытано", "Линза",
                 "Свет в тумане", "", "1.1.2", {"version": "v1"}],
                ["light@3", "sample", "правило", "принято", "сцена",
                 "Янтарный свет", "Согласовано", "1.2.1", {}],
                ["light@4", "sample", "правило", "идея", "сцена",
                 "Оранжевый свет", "", "1.2.2", {}]],
                "links": [["trial", "проверяет", "light"], ["light@3", "замена", "light@2"],
                          ["light@4", "связано", "light@3"]]})
        out = lookup.concise(self.c, "Линза", limit=1)
        self.assertIn("[trial] испытано", out)
        self.assertIn("По связи с light", out)
        self.assertIn("[light@3] принято", out)
        self.assertIn("Янтарный свет", out)
        self.assertNotIn("Медный", out)
        self.assertNotIn("Оранжевый", out)
        self.assertEqual(lookup.concise(self.c, "свет").count("[light@3]"), 1)
        self.assertEqual(lookup.detail(self.c, "trial")["links"][0]["id"], "light")
        # A check originally run against a prior revision stays there after replay.
        with self.c:
            journal.replay(self.c)
        self.assertEqual(out, lookup.concise(self.c, "Линза", limit=1))
        # A newer rule may become unavailable or leave the review entirely.
        with self.c:
            self.c.execute("UPDATE threads SET error='проверка' WHERE alias=1")
        self.assertIn("пересверить 1.2.1", lookup.concise(self.c, "Линза", 1))
        with self.c:
            journal.apply(self.c, {"domains": [["lab", "Оптика", "Стенд", "оптика"]]})
        memory.narrow(self.c, {"move": [["trial", "sample", "lab"]],
            "domains": {"sample": ["light", "light@2", "light@3", "light@4"]},
            "threads": [], "branches": {}, "note": "Сохранить только измерение"})
        out = lookup.concise(self.c, "Линза", 1)
        self.assertIn("[trial]", out)
        self.assertNotIn("Янтарный", out)
        self.assertNotIn("light", out)

    def test_historical_priority(self):
        self.fill()
        cases = [[f"sample{i}", "sample", "наблюдение", "открыто", "Ранняя проба",
                  "Свет", "Свет лампы", "1.2.2", {}] for i in range(20)]
        change = {"priority": [[f[0], "история"] for f in cases], "note": "Свет в ранней пробе"}
        with self.c:
            journal.apply(self.c, {"facts": cases})
        original = lookup.search("words", self.c, "свет", history=True)
        self.assertNotEqual(original[0]["id"], "light@2")
        with self.c:
            journal.apply(self.c, change)
            self.assertEqual(journal.apply(self.c, change), "уже учтено")
        for _ in range(2):
            self.assertIn("[light@2]", lookup.concise(self.c, "свет", 1))
            self.assertIn("[light@2]", lookup.concise(self.c, "sample", 1, domain=True))
            self.assertIn("история проекта", lookup.concise(self.c, "ранняя проба", 1))
            self.assertTrue(lookup.graph(self.c, "sample0")[0]["historical"])
            self.assertEqual([x["id"] for x in original],
                             [x["id"] for x in lookup.search("words", self.c, "свет", history=True)])
            with self.c:
                journal.replay(self.c)
        with self.c:
            journal.apply(self.c, {"priority": [["sample0", "обычный"]], "note": "Повторная сверка"})
        self.assertNotIn("historical", lookup.detail(self.c, "sample0")["extra"])
        self.assertEqual(lookup.search("words", self.c, "свет", 1)[0]["id"], "sample0")

    def test_historical_fallback(self):
        self.fill()
        with self.c:
            journal.apply(self.c, {"facts": [
                ["test", "sample", "наблюдение", "обнаружено", "Опыт", "Раненый", "", "1.2.2", {}]],
                "terms": [["light@2", "травма"]], "priority": [["test", "история"]],
                "note": "Словарь испытаний"})
        # A literal historical hit must not stop expansion to a current synonym.
        self.assertIn("[light@2]", lookup.concise(self.c, "раненый", 1))
        self.assertEqual(lookup.search("words", self.c, "раненый", 1, history=True)[0]["id"], "test")

    def test_priority_rollback(self):
        self.fill()
        before = lookup.detail(self.c, "light@2")
        for bad in ({"priority": [["light@2", "история"]]},
                    {"priority": [["light@2", "удалить"]], "note": "Ошибка"},
                    {"priority": [["light@2", "история"], ["missing", "обычный"]], "note": "Ошибка"}):
            with self.assertRaises(ValueError), self.c:
                journal.apply(self.c, bad)
            self.assertEqual(lookup.detail(self.c, "light@2"), before)

    def test_doc(self):
        with self.c:
            sources.add_doc(self.c, "codex/ustye", "a", "ustye/example.md", "d", "# Итог\nСвет")
        self.assertIn("Статус согласования", lookup.concise(self.c, "свет"))
        self.assertEqual(lookup.ref(self.c, "d1.2")["line"], 2)
        self.assertRaises(ValueError, lookup.ref, self.c, "d1.3")

    def test_review_time_and_snapshot_rows(self):
        self.receive()
        start = "2026-01-01T10:00:00+00:00"
        later = "2026-01-01T10:00:01+00:00"
        with patch.object(journal, "now", side_effect=[start, later, later]) as clock, self.c:
            journal.apply(self.c, {"review": [[1, 1, 2]], "note": "Свет проверен"})
        self.assertEqual(clock.call_count, 1)
        self.assertEqual([x[0] for x in self.c.execute("SELECT reviewed FROM turns")], [start, start])
        # A legacy reader could assign a later timestamp to a turn in the same event.
        with self.c:
            self.c.execute("UPDATE turns SET reviewed=? WHERE n=2", (later,))
        dst = make()
        self.addCleanup(dst.close)
        self.c.backup(dst)
        with dst:
            journal.replay(dst)
        memory.compare_snapshot(self.c, dst)
        with dst:
            dst.execute("UPDATE turns SET reviewed=? WHERE n=2", (start,))
        with self.assertRaisesRegex(ValueError, "turns"):
            memory.compare_snapshot(self.c, dst)
        # The journal alone decides whether there is a review at all.
        with dst:
            dst.execute("UPDATE turns SET reviewed=NULL WHERE n=1")
            journal.replay(dst)
        self.assertEqual(dst.execute("SELECT reviewed FROM turns WHERE n=1").fetchone()[0], start)

    def test_snapshot(self):
        self.fill()
        dst = make()
        self.addCleanup(dst.close)
        self.c.backup(dst)
        with dst:
            journal.replay(dst)
        self.assertEqual(storage.integrity(self.c), storage.integrity(dst))
        self.assertEqual(lookup.detail(self.c, "light"), lookup.detail(dst, "light"))
        dst.execute("UPDATE changes SET payload='{}' WHERE id=1")
        self.assertRaises(ValueError, storage.integrity, dst)

    def prepare_narrow(self):
        self.fill()
        with self.c:
            branch = "codex/ustye"
            self.c.execute("INSERT INTO branches VALUES(?,?,?,NULL)", (branch, "a", "2026-01-01"))
            sources.add_doc(self.c, branch, "a", "ustye/example.md", "d", "# Итог\nЛодка на реке")
            sources.add_doc(self.c, sources.MAIN, "b", "polyana/ustye/river.md", "r", "# Утро\nЛодка")
            journal.apply(self.c, {
                "domains": [["river", "Река", "Путь", "переход"]],
                "facts": [
                    ["boat", "sample", "вопрос", "открыто", "У берега", "Лодка на реке", "",
                     "d1.2", {"date": "2026-01-01", "next": "Проверить"}],
                    ["ship", "sample", "документ", "записано", "В пути", "Корабль", "",
                     "d2.2", {"date": "2026-01-01"}]],
                "links": [["boat", "связано", "ship"]]})
        return {"domains": {"sample": ["light", "light@2", "boat"]},
                "move": [["ship", "sample", "river"]], "threads": [[1, KEY]],
                "branches": {branch: "a"}, "note": "Сохранить только корабль"}

    def test_narrow_selection_and_replay(self):
        data = self.prepare_narrow()
        before = storage.integrity(self.c)
        status = memory.narrow(self.c, data)
        self.assertEqual((status["reviewed"], status["seen"], status["facts"], status["docs"]), (0, 0, 1, 1))
        active = storage.inventory(self.c)
        self.assertEqual((active["links"], active["current"], active["coverage"]["active"]["threads"]), (0, 1, 0))
        self.assertEqual(storage.progress(self.c, 1)["доступ"], "excluded")
        self.assertRaises(ValueError, history.collect, self.c, self.api, 1)
        calls = self.api.counter
        history.sync(self.c, self.api)
        self.assertEqual(self.api.counter - calls, 2)  # only the directory
        self.assertRaises(ValueError, sources.inspect_branch, self.c, None, "codex/ustye", "a"*40, True)
        for _ in range(2):
            self.assertEqual([x["id"] for x in lookup.project(self.c)], ["river"])
            for op in ("pending", "queue", "recheck"):
                self.assertEqual(memory.run(self.c, SimpleNamespace(action=op)), [])
            self.assertFalse(lookup.search("words", self.c, "свет", history=True))
            self.assertFalse(lookup.suggestions(self.c, "где лодка на реке вчера", 1))
            self.assertNotIn("[boat]", lookup.concise(self.c, "sample", domain=True))
            self.assertNotIn("[light", lookup.concise(self.c, "свет"))
            self.assertEqual([r["doc"] for r in lookup.search("paragraphs", self.c, "лодка")], [2])
            self.assertEqual([r["id"] for r in lookup.graph(self.c, "ship")], ["ship"])
            self.assertIn("[ship]", lookup.concise(self.c, "river"))
            self.assertEqual(lookup.detail(self.c, "ship")["domain"], "river")
            self.assertRaises(ValueError, lookup.detail, self.c, "boat")
            for src in ("1.1.1", "d1.2"):
                self.assertEqual(lookup.ref(self.c, src), {"source": src, "excluded": True})
            self.assertEqual(storage.integrity(self.c), dict(before, changes=before["changes"] + 1))
            with self.c:
                journal.replay(self.c)

    def test_narrow_failure_is_atomic(self):
        data = self.prepare_narrow()
        status = storage.progress(self.c)
        for invalid in ({"threads": [[1, OTHER]]}, {"threads": [[2, OTHER]]},
                        {"branches": {"codex/ustye": "b"}}, {"note": " "},
                        {"domains": {"sample": ["light"]}}, {"move": [["ship", "sample", "absent"]]}):
            with self.assertRaises(ValueError):
                memory.narrow(self.c, dict(data, **invalid))
            self.assertEqual(status, storage.progress(self.c))
            self.assertEqual(lookup.detail(self.c, "ship")["domain"], "sample")
            self.assertFalse(storage.excluded_branches(self.c))
            self.assertTrue(lookup.ref(self.c, "d1.2")["current"])

    def test_narrow_blocks_unconfirmed_read(self):
        history.collect(self.c, self.api, 1)
        with self.assertRaisesRegex(ValueError, "порцию"):
            memory.narrow(self.c, {"threads": [[1, KEY]], "branches": {}, "domains": {},
                                   "move": [], "note": "Проверка границы"})
        self.assertEqual(storage.progress(self.c, 1)["доступ"], "review")

    def test_calendar_path_and_mixed_reference(self):
        self.assertTrue(sources.allowed("lore2", "kanon/01-priliv.md"))
        self.assertFalse(sources.allowed("main", "kanon/01-priliv.md"))
        self.assertFalse(sources.allowed("lore2", "kanon/other.md"))
        data = self.prepare_narrow()
        with self.c:
            journal.apply(self.c, {"facts": [
                ["mixed", "river", "документ", "записано", "В пути", "Пристань", "",
                 "d1.2 d2.2", {"date": "2026-01-01"}]]})
        memory.narrow(self.c, data)
        card = lookup.detail(self.c, "mixed")
        self.assertEqual(card["warnings"], ["вне текущей области d1.2"])
        self.assertTrue(any(r.get("current") for r in card["sources"]))
        self.assertNotIn("ustye/example.md", str(card))

    def test_repeat(self):
        self.receive()
        event = {"facts": [CHOICE]}
        journal.apply(self.c, event)
        self.assertEqual(journal.apply(self.c, event), "уже учтено")
        self.assertEqual(storage.progress(self.c)["facts"], 1)

    def test_change_tracking(self):
        self.fill()
        proof = ["lab", "sample", "проверка", "испытано", "фонарь", "Лазурный", "Старый опыт",
                 "1.1.2", {"version": "001"}]
        with self.c:
            journal.apply(self.c, {"facts": [proof], "links": [["lab", "проверяет", "light"]]})
        self.assertIn("сверить", lookup.detail(self.c, "lab")["warnings"][0])
        self.assertEqual({r["id"] for r in lookup.graph(self.c, "light@2")}, {"lab", "light", "light@2"})

    def test_time_correction(self):
        self.receive()
        event = {"facts": [CHOICE[:-2] + ["1.1.1 1.2.1", {}]]}
        journal.apply(self.c, event)
        err = lookup.detail(self.c, "light")["at"]
        journal.apply(self.c, {"times": [["light", err, "1.1.1", "второе сообщение — отчёт"]]})
        self.assertLess(lookup.detail(self.c, "light")["at"], err)
        journal.replay(self.c)
        self.assertLess(lookup.detail(self.c, "light")["at"], err)

    def test_live_tail(self):
        self.c.execute("UPDATE turns SET ended=NULL,state='interrupted' WHERE n=2")
        self.c.commit()
        batch, receipt = history.collect(self.c, self.api, 1)
        self.assertEqual(len(batch), 1)
        history.acknowledge(self.c, receipt)
        self.c.commit()
        self.api.version = "new"
        self.assertFalse(history.sync(self.c, self.api)["problems"])
        self.assertEqual(history.collect(self.c, self.api, 1)[0][0][1], 2)

    def test_change_after_read(self):
        self.fill()
        self.api.version = "new"
        sync = history.sync(self.c, self.api)
        self.assertIn(1, sync["problems"])
        self.assertIn("пересверить", lookup.concise(self.c, "медный"))

    def test_reports(self):
        self.receive()
        wrong = ["transfer", "sample", "передача", "приём", "сцена", "Получено", "",
                 "1.1.2", {"owner": 2, "other": 1, "next": "ждать", "left": "проверка",
                 "return": "после остановки", "mode": "часть"}]
        with self.assertRaises(ValueError), self.c:
            journal.apply(self.c, {"facts": [wrong]})

    def test_shared_document_check_is_not_a_topic(self):
        self.fill()
        with self.c:
            journal.apply(self.c, {"facts": [
                ["boat", "sample", "наблюдение", "обнаружено", "Причал", "Лодка", "", "1.2.2", {}],
                ["lamp", "sample", "наблюдение", "обнаружено", "Свет", "Фонарь", "", "1.2.2", {}],
                ["check", "sample", "проверка", "испытано", "Версия", "Сверка", "Текст тот же",
                 "1.2.2", {"version": "2"}]],
                "links": [["check", "сверено", "light@2"], ["check", "сверено", "boat"],
                          ["lamp", "связано", "light@2"]]})
        rows = lookup.graph(self.c, "light@2", depth=3)
        self.assertEqual({r["id"] for r in rows}, {"light", "light@2", "lamp"})
        self.assertTrue(any(x["id"] == "check" for x in rows[0]["links"]))
        self.assertEqual({x["id"] for x in lookup.detail(self.c, "check")["links"]},
                         {"light@2", "boat"})

    def test_document_update(self):
        with self.c:
            for n in (1, 2):
                sources.add_doc(self.c, "codex/ustye", str(n), "ustye/example.md",
                                str(n), "# Итог\nСвет")
            self.c.execute("UPDATE docs SET active=0 WHERE id=1")
            journal.apply(self.c, {"facts": [
                ["draft", "sample", "документ", "записано", "сцена", "Эскиз", "",
                 "d1.2", {"date": "2026-01-01"}]]})
        self.assertTrue(lookup.detail(self.c, "draft")["warnings"])
        journal.apply(self.c, {"facts": [["r", "sample", "проверка", "испытано", "сцена", "Сверка",
            "Цвет прежний", "d2.2", {"date": "2026-01-02", "version": "2"}]],
            "links": [["r", "сверено", "draft"]]})
        self.assertFalse(lookup.detail(self.c, "draft")["warnings"])


if __name__ == "__main__":
    unittest.main()
