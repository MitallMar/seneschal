"""Проверка с независимым перебором назначений, путей и контрольными расчётами."""
from itertools import product, permutations, combinations_with_replacement
from dataclasses import replace
from unittest import TestCase, main

from career import KIT, Person, learn, prepare, take_command, reputation, offer, dispatch, physiology
from model import (Conditions, BASE, MAGIC, MUNDANE, ROOTS, key, variants, parties,
                   extract, route, measure, options, gaps, manual)
from audit import EXAMPLES, frontier, late, pass_all, summarise

VETS = EXAMPLES["Ветераны"]
GEN = EXAMPLES["Универсалы"]


class Progression(TestCase):
    def test_retool(self):
        p = Person()
        for case,skill in enumerate("GDGD",1):
            p = learn(p,skill,case,mentor=skill*2,practised=True)
        self.assertEqual(p.profile,"GGDD")
        self.assertEqual(prepare(p,"D"),"GDD")
        self.assertEqual(prepare(p,"G"),"GGD")
        with self.assertRaises(ValueError):
            prepare(p,"R")
        rows, maximum = late()
        self.assertEqual((len(rows), len(set(frontier(rows)))),(105,14))
        self.assertNotIn(tuple(map(min,zip(*rows))),rows)
        self.assertEqual(maximum,(85,90,45,110,130,390))

    def test_from_service(self):
        p = Person(mark="ночное зрение")
        guard = learn(p,"G","строй",mentor="GG",practised=True)
        helper = learn(guard,"D","жила",practised=True,debrief=True)
        captain = take_command(helper,led=True,introduction=True)
        veteran = learn(captain,"G","отход",mentor="GG",practised=True)
        self.assertEqual((veteran.profile, veteran.mark, veteran.captain),("GGD",p.mark,True))
        self.assertFalse(guard.captain)
        with self.assertRaises(ValueError):
            take_command(veteran,led=True,introduction=True)
        with self.assertRaises(ValueError):
            take_command(helper,led=False,introduction=True)

    def test_no_farming(self):
        p = learn(Person(),"R","след",mentor="RR",practised=True)
        for args in (dict(case="след",practised=True,mentor="RR"),
                     dict(case="развилка",practised=False,mentor="RR"),
                     dict(case="развилка",practised=True,mentor="R",debrief=True)):
            with self.assertRaises(ValueError):
                learn(p,"R",**args)

    def test_training_enumeration(self):
        for gifted in (False,True):
            real = set()
            for a,b,c in product(ROOTS,MUNDANE+MAGIC,MUNDANE+MAGIC):
                person = Person(talent=gifted)
                try:
                    for case,skill in enumerate((a,b,c),1):
                        person = learn(person,skill,case,mentor=skill*2,practised=True)
                except ValueError:
                    continue
                real.add(person.profile)
            self.assertEqual(real,set(variants("guild",gifted)))
            self.assertTrue(set(variants("fixed",gifted)) <= real <= set(variants("free",gifted)))
            letters = MUNDANE+(MAGIC if gifted else "")
            self.assertEqual(set(variants("free",gifted)),
                             {key("".join(q)) for q in combinations_with_replacement(letters,3)
                              if len(set(q))>1})

    def test_gift(self):
        for p in (Person(mark="ночь"), Person("орк",True), Person("тулл",True),
                  Person(talent=True,mark="рассеяние")):
            with self.assertRaises(ValueError):
                learn(p,"V","свет",mentor="VV",practised=True)
        with self.assertRaises(ValueError):
            learn(Person(talent=True),"T","камень",debrief=True,practised=True)
        self.assertEqual(learn(Person(talent=True),"V","свет",mentor="V",practised=True).profile,"V")

    def test_bodies(self):
        self.assertTrue(physiology("орк")["hand_silent"])
        self.assertEqual(physiology("орк")["healing"],"слабо")
        self.assertTrue(physiology("гном",dry_self=True)["drained_immune"])
        self.assertFalse(physiology("гном")["drained_immune"])
        self.assertFalse(physiology("тулл")["descent"])
        self.assertEqual(physiology("тулл")["healing"],"нет")
        self.assertEqual(physiology("человек",dry_near=True)["healing"],"нет")
        self.assertTrue(physiology("Сайвэ",dry_near=True)["discomfort"])
        self.assertEqual(physiology("Иссар",native=True)["step"],"своя")
        self.assertEqual(physiology("Иссар")["step"],"чужая")
        self.assertEqual(physiology("Иссар",native=True)["pull"],physiology("Иссар")["pull"])

    def test_conflicting_opinions(self):
        r = reputation(returned=True,paid=True,kept=False,rescue=True,witness=True,client_knows=True)
        self.assertEqual(list(r.values()),["рекомендуют","помнит помощь","претензия"])
        self.assertFalse(offer(available=False,word=r["word"]))
        self.assertTrue(offer(available=True,word=r["word"]))
        self.assertFalse(offer(available=True,word="не знают"))
        self.assertTrue(offer(available=True,word="не знают",referred=True))


class Interface(TestCase):
    def test_catalogue(self):
        ids = KIT["common"] + [a for d in KIT["roles"].values() for a in d["actions"]]
        self.assertEqual(len(set(ids)),11)
        self.assertEqual(set(ids),set(KIT["actions"]))
        for role in KIT["roles"].values():
            self.assertEqual(len(role["actions"]),2)
            for a in role["actions"]:
                self.assertEqual(role["skill"],KIT["actions"][a]["skill"])

    def test_actions_and_rejections(self):
        for action,card in KIT["actions"].items():
            facts = set(card["requires"]) | {"active"}
            skill = card.get("skill","")
            self.assertEqual(dispatch(action,skill,facts,free=2),(card["intent"],card.get("spend",0),"ready"))
            for k in card["requires"]:
                self.assertEqual(dispatch(action,skill,facts-{k},free=2),(None,0,k))
            self.assertEqual(dispatch(action,skill,facts|{"busy"},free=2)[2],"busy")
            self.assertEqual(dispatch(action,skill,facts-{"active"},free=2)[2],"inactive")
            if skill:
                self.assertEqual(dispatch(action,"",facts,free=2)[2],"skill")

    def test_no_telepathy(self):
        facts = {"active","known_route"}
        args = ("classes.withdraw","",facts)
        self.assertEqual(dispatch(*args)[2],"ready")
        self.assertEqual(dispatch(*args,automatic=True,allowed=True)[2],"order")
        self.assertEqual(dispatch(*args,automatic=True,received=True,allowed=True)[2],"ready")

    def test_reserve(self):
        args = ("classes.screen","V",{"active","sector","focus","can_cast"})
        self.assertEqual(dispatch(*args,free=1),(None,0,"reserve"))
        self.assertEqual(dispatch(*args,free=2),("sustain_screen",2,"ready"))

    def test_ore_for_everyone(self):
        for x in ("","G","R","V",*variants("guild",True)):
            self.assertIsNotNone(extract(x))
            self.assertIsNone(extract(x,tool=False))
        self.assertEqual([extract(s) for s in ("","D","DD")],[
            (180,2,"обычный"),(125,3,"чистый"),(85,4,"отборный")])
        self.assertIsNone(extract("DD",stock=0))
        self.assertIsNone(extract("DD",grams=499))
        self.assertIsNone(extract("DD",ml=299))
        for kw in (dict(stock=1),dict(grams=999),dict(ml=599)):
            self.assertEqual(extract("DD",**kw).units,1)


class Expeditions(TestCase):
    def test_opening_decision(self):
        methods = [options(VETS,i,Conditions(spend=0))[0] for i in range(4)]
        self.assertEqual(sum(a.seconds for a in methods),525)
        magic = options(VETS,1)[0]
        self.assertEqual((magic.spend,525-methods[1].seconds+magic.seconds),(4,505))
        plan = route(VETS,1)
        self.assertEqual(plan[:2],(480,1))
        self.assertEqual(plan[2][3].actors,(0,1,2))
        tight = route(VETS,4)
        self.assertEqual(tight[2][3].actors,(0,2,1))
        self.assertTrue(tight[0] <= 478 < plan[0])

    def test_control(self):
        self.assertEqual(measure(VETS),(115,160,45,135,285,540))
        self.assertEqual(measure(GEN),(140,190,63,155,215,708))
        self.assertEqual(measure(GEN,Conditions(drill=False)),(160,190,81,155,215,726))
        self.assertEqual(measure(("","","")),(265,335,135,220,335,995))

    def test_real_pairs(self):
        for t in (VETS,GEN,("GHD","GHD","GHD")):
            for i in range(5):
                self.assertTrue(all(len(set(p.actors))==len(p.actors) for p in options(t,i)))
                self.assertFalse(options(t,i,Conditions(visible=False)))
        self.assertEqual(options(VETS,3,Conditions(tool=False)),[])
        self.assertEqual(options(("G","P"),1,Conditions(known=False,rig=False)),[])
        self.assertEqual(options(("R",),0),[])

    def test_no_voice(self):
        lost = Conditions(signal=False)
        cord = replace(lost, line=True)
        self.assertEqual(measure(VETS,lost)[2],90)
        self.assertEqual(measure(VETS,cord)[:3],(145,160,45))
        self.assertEqual(measure(VETS,replace(cord,drill=False)),measure(VETS,replace(lost,drill=False)))
        self.assertEqual(measure(VETS,replace(cord,rig=False)),measure(VETS,replace(lost,rig=False)))
        self.assertEqual(measure(GEN,cord)[0],170)

    def test_turnover(self):
        self.assertEqual([options(GEN,2,Conditions(broken=(i,)))[0].seconds for i in range(3)],[63,81,63])
        self.assertEqual(options(GEN,0,Conditions(broken=(1,)))[0].seconds,160)
        self.assertEqual(manual(("GRH","PHD","RPT")),1)
        self.assertEqual(gaps("GRH","RPT",True),(3,))
        self.assertEqual(manual(VETS),7)
        self.assertEqual(manual(VETS,False),12)

    def test_weak_velis(self):
        a,b = (measure(VETS,c) for c in (BASE,Conditions(weak=True)))
        self.assertEqual((a[0],b[0]),(115,160))
        self.assertEqual(a[1],b[1])

    def test_absence_and_index(self):
        for t in EXAMPLES.values():
            for perm in permutations(t):
                self.assertEqual(measure(perm),measure(t))
                for c in (BASE,Conditions(drill=False,spend=0),Conditions(weak=True,known=False)):
                    whole = [options(perm,i,c)[0].seconds for i in range(4)]
                    lost = [[options(perm[:j]+perm[j+1:],i,c)[0].seconds for i in range(5)]
                            for j in range(3)]
                    expected = (*whole,max(z[4] for z in lost),max(sum(z[:4]) for z in lost))
                    self.assertEqual(measure(perm,c),expected)

    def test_shared_budget_by_cartesian_product(self):
        for t in (VETS, GEN, ("GP","RP","VT")):
            # Сверка динамического расчёта со всеми цепочками разных затрат.
            choices = [set((p.seconds,p.spend) for p in options(t,i)) for i in range(4)]
            raw = [tuple(map(sum,zip(*q))) for q in product(*choices)]
            for free in range(8):
                self.assertEqual(route(t,free)[:2], min(z for z in raw if z[1]<=free))
        self.assertEqual(route(VETS,4)[:2],(477,3))
        self.assertEqual(route(VETS,5)[:2],(460,5))
        self.assertIsNone(route(VETS,4,Conditions(tool=False)))

    def test_frontier(self):
        vectors = {measure(t) for t in parties("fixed")}
        slow = {row for row in vectors if not any(other!=row and all(a<=b for a,b in zip(other,row))
                                                   for other in vectors)}
        self.assertEqual(slow,set(frontier(vectors)))

    def test_catalogue_size(self):
        self.assertEqual([sum(1 for _ in parties(s)) for s in ("fixed","guild","free")],
                         [432,33945,35805])
        self.assertEqual(summarise(parties(),BASE),(3963,19,""))
        self.assertTrue(pass_all(measure(("PHH","RPP","RRT"))))
        self.assertTrue(pass_all(measure(("GGH","GGP","GRR"))))
        self.assertFalse(pass_all(measure(VETS)))


if __name__ == "__main__":
    main()
