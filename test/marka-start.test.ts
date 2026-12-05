// Генератор старта нового ядра (задача И36; docs/design/svyazi.md, 48): одно семя — одна партия, числа населения 48.4,
// связность людей, дворов, должностей и родства, люди вокруг ядра, ленивая натура, первые нити.
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { BALANCE as B, resetBalance } from "../src/sim/balance";
import { ROLE_WORDS } from "../src/data/deck";
import { STATE_WORDS } from "../src/data/conditions";
import { threadDef } from "../src/data/threads";
import { CHELYAD, DEREVNI, FORCE_CORES, MASTERA, SLUZHBA_DEREVNI, VOSPITANNIKI } from "../src/data/marka/people";
import { PLACE_DEFS } from "../src/data/marka/places";
import { START } from "../src/data/marka/start";
import { startMarka } from "../src/sim/marka/start";
import { chelovek, seat, vozrast, vseLyudi, zdes, znakomstvo, type Marka, type Person } from "../src/sim/marka/state";
import {
  datChertu, deti, estCherta, polyus, razvernut, rodnya, rodnyaDvorov, rodstvo, vesy, vyrastitSeneshalya, yadroSeneshalya, zapretSeneshalya,
} from "../src/sim/marka/people";
import { traitVis } from "../src/sim/portrait";
import { growSeneschal } from "../src/sim/natura";
import { NATURES } from "../src/data/natura";
import { naLgote, nuzhda, rtyDvora, rukiDvora, slovoDerevniText, smotr, zapasText, zhilyeDvory } from "../src/sim/marka/derive";
import { privyazan } from "../src/sim/marka/dvory";
import { blizkayaKrov } from "../src/sim/marka/start-dvory";
import { naRoli } from "../src/sim/marka/roles";
import { zapis } from "../src/sim/marka/journal";
import { SEMENA, digest, dump, nachalo } from "./_marka";

afterEach(() => resetBalance());
const M = B.marka;
const kazhdyy = (f: (m: Marka, semya: string) => void) => { for (const s of SEMENA) f(nachalo(s), s); };

test("одно семя — одна партия; другое семя — другие люди при том же сценарии", () => {
  const a = startMarka("ледоход"), b = startMarka("ледоход"), c = nachalo("замок");
  assert.deepEqual(a, b);
  assert.equal(dump(a), dump(b));
  const sovet = (m: Marka) => m.sovet.map((s) => chelovek(m, s.kto!).imya).join(",");
  assert.notEqual(sovet(a), sovet(c));
  // каркас бумажного месяца — у каждого семени тот же; жетон уплаты примеряется по прогнозу к торгу, а серебро и добро у семени свои (И37г1)
  const karkas = (m: Marka) => ({
    vremya: m.vremya, mesta: PLACE_DEFS.map((p) => m.mesta[p.id].stupen), ukrytie: m.kromka.ukrytie, storony: m.storony, shkaly: [m.sily.svetlost.shkaly, m.sily.ratsha.shkaly],
    zhetony: m.zhetony.map((z) => [z.vid, z.srok.pora, z.zakryt.includes("uplata") ? "по прогнозу" : z.sostoyanie]), prava: m.ramka.prava, ushi: m.ushi.map((u) => [u.gde, u.yasnost]), avtoritet: m.avtoritet, natisk: m.kromka.natisk,
  });
  assert.deepEqual(karkas(a), karkas(c));
});

test("сценарий старта (48.1): время, ступени мест, укрытие, стороны, шкалы сил, жетоны, рамка, авторитет", () => kazhdyy((m) => {
  assert.deepEqual(m.vremya, { god: 1, mesyats: 1, dekada: 1, otrezok: 1 });
  assert.deepEqual([m.mesta.zamok.stupen, m.mesta.chasovnya.stupen, m.mesta.shakhta.stupen, m.mesta.melnitsa.stupen], ["ispravno", "zapushcheno", "brosheno", "ispravno"]);
  assert.deepEqual(m.kromka.ukrytie, { nizhnyaya: "tyn", verkhnyaya: "net" });
  assert.equal(STATE_WORDS.natisk[m.kromka.natisk], "зверь у кромки");
  assert.deepEqual([m.storony.nizhnyaya, m.storony.verkhnyaya, m.storony.khram, m.storony.palata], ["ladyat", "terpyat", null, null]);
  assert.deepEqual(m.sily.svetlost.shkaly, { raspolozhenie: "ждёт", podozrenie: "присматривается" });
  assert.deepEqual(m.sily.ratsha.shkaly, { napor: "копает", ves: "слушают" });
  assert.deepEqual(m.zhetony.map((z) => [z.vid, z.srok.pora, z.polozhil]), [["lyudi_k_smotru", "ledokhod", "kalendar"], ["podat", "torg", "kalendar"], ["rost_zaimodavtsu", "torg", "kalendar"]]);
  assert.deepEqual([m.avtoritet, m.ramka.nakazy, m.ramka.nadzor, m.ramka.uStola], [10, [], [], []]);
  assert.equal(m.ramka.zaGlavnogo, seat(m, "klyuchnik")!.kto);
  assert.equal(m.seneschal.gde, "zamok");
  // первая запись журнала — старт; жетоны календаря ссылаются на неё
  assert.equal(zapis(m, 1).chto.rod, "bez_kartochki");
  for (const z of m.zhetony) assert.equal(z.otkuda, 1);
}));

test("числа населения (48.4): дворы и льгота, состав двора, достаток, ссуда и долги", () => {
  let dvorov = 0, vdovikh = 0;
  kazhdyy((m, semya) => {
    assert.deepEqual(DEREVNI.map((d) => zhilyeDvory(m, d).length), [26, 18], semya);
    assert.deepEqual(DEREVNI.map((d) => zhilyeDvory(m, d).filter((x) => naLgote(m, x)).length), [4, 8], semya);
    for (const d of m.dvory) {
      const ruki = rukiDvora(m, d), rty = rtyDvora(m, d), glava = chelovek(m, d.glava!);
      assert.ok(rty >= M.dvorEdokovOt && rty <= M.dvorEdokovDo, `${semya}, ${d.id}: едоков ${rty}`);
      assert.ok((ruki >= M.dvorRabotnikovOt && ruki <= M.dvorRabotnikovDo) || (ruki === 1 && glava.zh && !glava.suprug), `${semya}, ${d.id}: работников ${ruki}`);
      dvorov++;
      if (ruki === 1) vdovikh++;
      if (d.lgotaDo !== undefined) assert.ok(d.lgotaDo > 1 && d.lgotaDo <= 1 + M.lgotaLet, `${semya}, ${d.id}: льгота до года ${d.lgotaDo}`);
    }
    const dolya = (d: string, x: string) => m.dvory.filter((q) => q.derevnya === d && q.dostatok === x).length;
    assert.deepEqual([dolya("nizhnyaya", "krepkiy"), dolya("nizhnyaya", "bednyy"), dolya("verkhnyaya", "krepkiy"), dolya("verkhnyaya", "bednyy")], [7, 7, 3, 7], semya);
    const ssuda = m.dvory.filter((d) => d.ssuda), dolgi = m.dvory.filter((d) => d.dolgi.length);
    assert.ok(ssuda.length >= M.ssudaOt && ssuda.length <= M.ssudaDo && ssuda.every((d) => naLgote(m, d)), `${semya}: ссуда у ${ssuda.length}`);
    assert.ok(dolgi.length >= M.dolgiDvorovOt && dolgi.length <= M.dolgiDvorovDo && dolgi.every((d) => d.dostatok === "bednyy"), `${semya}: в долгу ${dolgi.length}`);
    for (const d of dolgi) assert.ok(d.dolgi.every((q) => q.komu === m.sily.ratsha.lyudi.zaimodavets && q.monet > 0 && q.monet <= M.dolgDvoraDo), `${semya}, ${d.id}: долг`);
    // двор набольшего и мастера бедным не бывает
    for (const p of zdes(m).filter((x) => x.dvor && (x.sluzhba && MASTERA.some((q) => q.slot === x.sluzhba) || m.sovet.some((s) => s.kto === x.id)))) {
      assert.notEqual(m.dvory.find((d) => d.id === p.dvor)!.dostatok, "bednyy", `${semya}: ${p.polnoe}`);
    }
  });
  assert.ok(vdovikh / dvorov > 0.03 && vdovikh / dvorov < 0.2, `вдовьих дворов с одним работником — около десятой доли, вышло ${vdovikh} из ${dvorov}`);
});

test("числа населения (48.4): челядь, служилые и конь, воспитанники; смотр — конного не хватает", () => kazhdyy((m, semya) => {
  const vZamke = zdes(m).filter((p) => p.gde === "zamok");
  const chelyad = vZamke.filter((p) => CHELYAD.some((c) => c.name === p.sluzhba)), sluzhilye = vZamke.filter((p) => p.sluzhba === "служилый");
  const vosp = vZamke.filter((p) => p.sluzhba === "воспитанник");
  assert.ok(chelyad.length >= M.chelyadOt && chelyad.length <= M.chelyadDo, `${semya}: челяди ${chelyad.length}`);
  for (const c of CHELYAD.filter((x) => x.nuzhen)) assert.ok(chelyad.filter((p) => p.sluzhba === c.name).length >= 1, `${semya}: нет «${c.name}»`);
  assert.deepEqual([sluzhilye.length, sluzhilye.filter((p) => p.kon).length], [4, 1], semya);
  assert.ok(vosp.length >= M.vospitannikiOt && vosp.length <= M.vospitannikiDo, `${semya}: воспитанников ${vosp.length}`);
  assert.ok(vosp.every((p) => p.origin === VOSPITANNIKI.origin && !p.otets && !p.mat));
  assert.ok(vozrast(m, vosp[0]) >= VOSPITANNIKI.starshiy[0] && vosp.slice(1).every((p) => vozrast(m, p) <= VOSPITANNIKI.mladshie[1]), `${semya}: старший воспитанник — взрослый`);
  assert.deepEqual(smotr(m), { nadoLyudey: 4, nadoKonnykh: 2, estLyudey: 4, estKonnykh: 1 });
  assert.deepEqual([m.zhetony[0].sostoyanie, m.zhetony[0].prichina, m.zhetony[0].nado, m.zhetony[0].srok.dekada], ["ugroza", "конных один из двух", { lyudey: 4, konnykh: 2 }, 2]);
  assert.equal(vseLyudi(m).length > 250 && vseLyudi(m).length < 340, true, `${semya}: людей ${vseLyudi(m).length}`);
}));

test("хозяйство на старте: хлеб «впритык», сено «впритык» — до травы хватает, серебро и добро в монетах, тайна — умолчанный излишек", () => kazhdyy((m, semya) => {
  const kh = m.khozyaystvo, umolchano = kh.spryatano.reduce((s, x) => s + x.skolko, 0);
  assert.deepEqual([zapasText(m, "khleb"), zapasText(m, "seno")], ["впритык", "впритык"], semya);
  // сено «кончается», но до первой травы его хватает (И37е, ошибка «л»): запас — не меньше нужды
  assert.ok(kh.seno >= nuzhda(m, "seno") && kh.seno <= Math.ceil(nuzhda(m, "seno") * M.senoStartDo), `${semya}: сена ${kh.seno} при нужде ${nuzhda(m, "seno")}`);
  assert.ok(kh.serebro - umolchano >= M.serebroOt && kh.serebro - umolchano <= M.serebroDo, `${semya}: казна`);
  assert.ok(umolchano >= 0 && umolchano <= M.spryatanoDo);
  assert.deepEqual([kh.urok, kh.rost], [M.urok, M.rost]);
  assert.ok(kh.myod >= M.myodStartOt && kh.myod <= M.myodStartDo && kh.vosk <= M.voskStartDo && kh.shkury >= M.shkuryStartOt && kh.shkury <= M.shkuryStartDo);
  const tayna = m.tayny[0], pisar = chelovek(m, seat(m, "pisar")!.kto!);
  assert.deepEqual([m.tayny.length, tayna.id, tayna.monet, tayna.znayut[0]], [1, "izlishek", umolchano, m.seneschal.kto]);
  assert.equal(tayna.znayut.includes(pisar.id), estCherta(pisar, "chuet_vygodu"), `${semya}: писарь знает тайну, только если «чует выгоду»`);
  assert.deepEqual(kh.spryatano.map((x) => x.kem), umolchano ? [m.seneschal.kto] : []);
}));

test("связность: люди и дворы", () => kazhdyy((m, semya) => {
  const at = (p: Person) => `${semya}, ${p.id} ${p.polnoe}`;
  for (const d of m.dvory) {
    assert.ok(d.glava && d.lyudi.includes(d.glava), `${semya}, ${d.id}: глава живёт в доме`);
    assert.equal(new Set(d.lyudi).size, d.lyudi.length);
    for (const id of d.lyudi) assert.deepEqual([chelovek(m, id).dvor, chelovek(m, id).gde], [d.id, d.derevnya], `${semya}, ${d.id}: ${id}`);
    assert.equal(chelovek(m, d.glava!).krug === "ostalnye", false, `${semya}, ${d.id}: глава — не строка двора`);
  }
  for (const p of vseLyudi(m)) {
    assert.ok(p.id && p.zerno.startsWith(`${semya}/`) && p.imya && p.polnoe, at(p));
    if (p.dvor) assert.ok(m.dvory.find((d) => d.id === p.dvor)!.lyudi.includes(p.id), at(p));
    assert.ok(p.zdorovye.krepost >= 1 && p.zdorovye.state === "ok", at(p));
    assert.ok(vozrast(m, p) >= 0 && vozrast(m, p) <= 110, `${at(p)}: возраст ${vozrast(m, p)}`);
  }
  assert.equal(new Set(vseLyudi(m).map((p) => p.zerno)).size, vseLyudi(m).length, "зерно у каждого своё");
  // тёзок нет внутри одного места и поколения: полное имя различает
  const zovut = new Map<string, number>();
  for (const p of zdes(m)) { const k = `${p.gde}|${Math.floor(vozrast(m, p) / M.pokolenieLet)}|${p.polnoe}`; zovut.set(k, (zovut.get(k) ?? 0) + 1); }
  assert.deepEqual([...zovut].filter(([, n]) => n > 1), [], semya);
}));

test("связность: родство — супруги взаимны, родители старше детей, близкой крови в браке нет, свойство между дворами есть", () => {
  let svyazey = 0;
  kazhdyy((m, semya) => {
    for (const p of vseLyudi(m)) {
      const at = `${semya}, ${p.id} ${p.polnoe}`;
      if (p.suprug) {
        const s = chelovek(m, p.suprug);
        assert.deepEqual([s.suprug, !!s.zh], [p.id, !p.zh], `${at}: супруг`);
        assert.equal(blizkayaKrov(m, p, s), false, `${at}: в браке с близкой кровью`);
        assert.equal(rodstvo(m, p.id, s.id), "suprug");
      }
      for (const [id, zh] of [[p.otets, false], [p.mat, true]] as const) {
        if (!id) continue;
        const r = chelovek(m, id);
        assert.equal(!!r.zh, zh, `${at}: отец — мужчина, мать — женщина`);
        assert.ok(vozrast(m, r) - vozrast(m, p) >= M.roditelStarshe, `${at}: родитель ${r.polnoe} старше лишь на ${vozrast(m, r) - vozrast(m, p)}`);
        assert.equal(rodstvo(m, r.id, p.id), "roditel");
        assert.equal(rodstvo(m, p.id, r.id), "ditya");
      }
      if (p.otets && p.mat && !chelovek(m, p.otets).net) assert.equal(chelovek(m, p.otets).suprug, p.mat, `${at}: отец и мать — супруги`);
    }
    // дети в доме главы — его дети или внуки; братья и сёстры знают друг о друге
    const glava = chelovek(m, m.dvory[0].glava!), kids = deti(m, glava.id);
    if (kids.length > 1) assert.equal(rodstvo(m, kids[0].id, kids[1].id), "brat");
    for (const x of rodnya(m, glava.id)) assert.ok(rodstvo(m, x.kto, glava.id), "родство видно с обеих сторон");
    const mezhdu = rodnyaDvorov(m);
    for (const x of mezhdu) assert.ok(x.a !== x.b && rodstvo(m, x.kto[0], x.kto[1]), `${semya}: свойство дворов ${x.a} и ${x.b}`);
    svyazey += mezhdu.length;
  });
  assert.ok(svyazey / SEMENA.length > 15, `дворы связаны родством: в среднем ${svyazey / SEMENA.length} связей`);
  // люди лора: Ратша — младший брат барона Ратибора
  const m = nachalo(SEMENA[0]);
  assert.equal(rodstvo(m, m.sily.ratsha.lyudi.ratsha, m.sosedi.lyudi.ratibor), "brat");
});

test("связность: совет, помощники, свои уши, мастера при местах, служба — каждая должность ведёт на живого человека", () => kazhdyy((m, semya) => {
  assert.deepEqual(m.sovet.map((s) => [s.post, s.derevnya]), START.sovet.map((s) => [s.post, s.derevnya]));
  const naMeste = new Set<string>();
  for (const [i, s] of m.sovet.entries()) {
    const p = chelovek(m, s.kto!), pom = chelovek(m, s.pomoshchniki[0]!);
    assert.equal(!!p.zh, START.sovet[i].pol === "zh", `${semya}: ${s.post}`);
    assert.deepEqual([p.krug, pom.krug, pom.chey, s.pomoshchniki[1]], ["blizhnie", "blizhnie", p.id, null], `${semya}: ${s.post} и первый помощник — свой человек советника`);
    assert.ok(!naMeste.has(p.id) && !naMeste.has(pom.id), `${semya}: один человек — одно место`);
    naMeste.add(p.id).add(pom.id);
    assert.ok(vozrast(m, pom) >= M.rabotnikOt, `${semya}: помощник ${pom.polnoe} — взрослый`);
  }
  // старосты и ловчий держат двор в своей деревне; родич-помощник живёт в их доме
  for (const s of m.sovet.filter((x) => x.derevnya)) {
    const dvor = m.dvory.find((d) => d.glava === s.kto)!;
    assert.equal(dvor.derevnya, s.derevnya);
    assert.ok(dvor.lyudi.includes(s.pomoshchniki[0]!), `${semya}: помощник старосты — из его дома`);
  }
  assert.equal(chelovek(m, seat(m, "desyatnik")!.pomoshchniki[0]!).sluzhba, "служилый");
  // свои уши: трое, как в бумажном месяце; Сенешаль их знает, верность высокая
  assert.deepEqual(m.ushi.map((u) => [chelovek(m, u.kto).sluzhba, u.gde, u.yasnost]), [["воспитанник", "pisarskaya", "yasno"], ["истопник", "kukhnya", "smutno"], ["служанка", "pokoi", "yasno"]]);
  for (const u of m.ushi) assert.ok(chelovek(m, u.kto).vernost! >= M.vernostKrepka && znakomstvo(m, u.kto) === "znaet", `${semya}: свой человек верен`);
  // места: у каждого, кроме брошенной шахты, есть кто ведёт; мастер — глава двора своей деревни
  for (const def of PLACE_DEFS) assert.equal(m.mesta[def.id].vedut.length > 0, def.id !== "shakhta", `${semya}: ${def.id}`);
  for (const master of MASTERA) {
    const p = chelovek(m, m.mesta[master.mesto].vedut[0]);
    assert.deepEqual([p.sluzhba, p.pri, p.gde, m.dvory.some((d) => d.glava === p.id)], [master.slot, master.mesto, master.derevnya, true], `${semya}: ${master.slot}`);
    for (const id of master.cherty) assert.ok(estCherta(p, id), `${semya}: ${master.slot} умеет своё дело`);
  }
  for (const job of SLUZHBA_DEREVNI) for (const d of job.gde) assert.equal(zdes(m).filter((p) => p.sluzhba === job.slot && p.gde === d).length, 1, `${semya}: ${job.slot}, ${d}`);
  // словарь ролей: должности совета, помощники, служба и мастера при местах находят человека
  const pusto = ["жрец", "соперник"];
  for (const w of ROLE_WORDS.filter((x) => (x.rod === "dolzhnost" || x.rod === "sluzhba") && !pusto.includes(x.slots[0]))) {
    assert.ok(naRoli(m, w.slots[0]).length > 0, `${semya}: на роль «${w.slots[0]}» никого`);
  }
  assert.deepEqual(naRoli(m, "жрец"), []);
  assert.deepEqual(naRoli(m, "староста", { derevnya: "verkhnyaya" }), [seat(m, "starosta", "verkhnyaya")!.kto]);
  assert.deepEqual(naRoli(m, "мельничиха"), [chelovek(m, m.mesta.melnitsa.vedut[0]).suprug]);
  assert.ok(naRoli(m, "вдова").length > 0 && naRoli(m, "воевода").length === 1);
  // «поселенец» — глава двора, пришедшего на льготу: по происхождению («Откуда и чей»)
  assert.deepEqual(naRoli(m, "поселенец"), m.dvory.map((d) => d.glava!).filter((id) => chelovek(m, id).origin === "prishly_na_lgotu"));
}));

test("связность: ссылки описи ведут на существующих людей и записи", () => kazhdyy((m, semya) => {
  const est = (id: string | undefined | null, chto: string) => assert.ok(id && m.lyudi[id], `${semya}: ${chto} — нет человека ${id}`);
  est(m.seneschal.kto, "Сенешаль");
  for (const n of m.niti) { est(n.u, "нить"); if (n.derzhit) est(n.derzhit, "держатель нити"); n.znayut.forEach((x) => est(x, "знающий")); assert.ok(threadDef(n.nit).steps[n.stupen], `${semya}: ступень нити ${n.nit}`); }
  for (const key of Object.keys(m.otnosheniya)) key.split("|").forEach((x) => est(x, "отношения"));
  for (const id of Object.keys(m.zapisi.lyudi)) est(id, "записи Сенешаля");
  for (const f of Object.values(m.sily)) { Object.values(f.lyudi).forEach((x) => est(x, "представитель")); f.agenty.forEach((x) => est(x, "агент")); }
  Object.values(m.sosedi.lyudi).forEach((x) => est(x, "сосед"));
  m.likho.litsa.forEach((x) => est(x.kto, "лицо лиха"));
  m.tayny.forEach((t) => t.znayut.forEach((x) => est(x, "тайна")));
  for (const v of Object.values(m.otnosheniya)) assert.ok(v >= -10 && v <= 10 && v !== 0);
  assert.deepEqual([m.popravki, m.pamyat, m.sledy, m.stol, m.gosti, m.zapisi.sledy, m.zapisi.dogadki], [[], [], [], [], [], [], []], "на старте событий ещё не было");
  assert.deepEqual([slovoDerevniText(m, "nizhnyaya"), slovoDerevniText(m, "verkhnyaya")], ["держатся", "ворчат"], semya);
}));

test("люди вокруг ядра: полюса ядра заметны, черты ядра — у человека; совет — как в бумажном месяце", () => kazhdyy((m, semya) => {
  for (const [i, s] of m.sovet.entries()) {
    const p = chelovek(m, s.kto!);
    assert.deepEqual(p.yadro!.polyusa, START.sovet[i].polyusa);
    for (const k of p.yadro!.polyusa) assert.ok(polyus(p.natura!.signs, k) >= B.natura.portrait.notable, `${semya}: ${START.sovet[i].slovo} — полюс ${k} = ${polyus(p.natura!.signs, k)}`);
  }
  for (const c of FORCE_CORES) {
    const id = c.rep && c.sila ? m.sily[c.sila].lyudi[c.rep] : m.sosedi.lyudi[c.id], p = chelovek(m, id);
    for (const k of c.polyusa) assert.ok(polyus(p.natura!.signs, k) >= B.natura.portrait.notable, `${semya}: ${c.name} — полюс ${k} = ${polyus(p.natura!.signs, k)}`);
    for (const t of c.cherty) assert.ok(estCherta(p, t), `${semya}: ${c.name} — черта ${t}`);
    assert.ok(vozrast(m, p) >= c.vozrast[0] && vozrast(m, p) <= c.vozrast[1] && p.gde === c.gde && !p.dvor, `${semya}: ${c.name}`);
    if (c.imya) assert.deepEqual([p.imya, p.lor], [c.imya, true]);
  }
  // Сенешаль: 48 лет, ядро из трёх черт, происхождение — одно из четырёх
  const s = chelovek(m, m.seneschal.kto);
  assert.equal(vozrast(m, s), 48);
  for (const t of ["zolotoe_pravilo", "krepkaya_osnova", "mechta_o_doroge"]) assert.ok(estCherta(s, t), `${semya}: у Сенешаля ядро`);
  assert.ok(["sluzhily_rod", "vtoroy_syn", "khramovy_vyuchenik", "iz_vadely"].includes(s.origin) && s.vernost === undefined);
}));

test("черты Сенешаля (ответ автора на вопрос И36): пороки, тёмное прошлое и скрытые черты-тайны не растут; слабости остаются", () => {
  const zapret = zapretSeneshalya();
  assert.deepEqual(yadroSeneshalya(), ["chestnost+", "poryadok+", "lyubopytstvo+"]);
  for (const t of ["nechist_na_ruku", "gulyal_na_doroge", "beglyy_pod_imenem", "luchshie_dni", "charka", "igraet_v_kosti", "v_dolgakh", "gulyaka", "beryot_posuly", "khitrit", "vral", "pishet_v_palatu"]) {
    assert.ok(zapret.includes(t), `${t} — Сенешалю не растёт`);
  }
  // слабости: вспыльчив, горд, осторожен после беды — остаются
  for (const t of ["porokh", "skor_na_ruku", "shapku_ne_lomaet", "obzhyogsya", "khvastun", "ozhestochilsya", "nazhil_vragov"]) assert.equal(zapret.includes(t), false, `${t} — слабость, она остаётся`);
  const slabosti = new Set<string>();
  kazhdyy((m, semya) => {
    const s = chelovek(m, m.seneschal.kto);
    for (const t of s.natura!.traits) {
      assert.equal(zapret.includes(t.id), false, `${semya}: у Сенешаля «${t.name}»`);
      assert.notEqual(traitVis(t), "skrytaya", `${semya}: у Сенешаля скрытая черта «${t.name}»`);
      if (!t.seneschal) slabosti.add(t.id);
    }
    assert.ok(s.natura!.traits.length >= 8, `${semya}: черт у Сенешаля ${s.natura!.traits.length}`);
  });
  assert.ok(slabosti.size > 20, "сверх ядра черты у Сенешалей разные");
  // генератор натур сам запрета не знает: эмулятор натуры растит Сенешаля как прежде
  assert.deepEqual(growSeneschal("эмулятор", NATURES[0]), growSeneschal("эмулятор", NATURES[0], []));
  const bezZapreta = Array.from({ length: 60 }, (_, i) => growSeneschal(`эмулятор-${i}`, NATURES[i % NATURES.length]));
  assert.ok(bezZapreta.some((p) => p.traits.some((t) => zapret.includes(t.id))), "без запрета пороки из общего мешка выпадают");
});

test("«Пойман на лжи» (И37а, пункт 0): на старте у Сенешаля её нет — отдельно от правила «против ядра»; в партии она может прийти по делу", () => {
  assert.deepEqual(START.seneschal.neNaStarte, ["popalsya"]);
  // правило «против ядра» эту черту не ловит: её вектор — к прямоте
  assert.equal(zapretSeneshalya().includes("popalsya"), false);
  kazhdyy((m, semya) => assert.equal(estCherta(chelovek(m, m.seneschal.kto), "popalsya"), false, `${semya}: Сенешаль «пойман на лжи» с первого дня`));
  for (let i = 0; i < 40; i++) assert.equal(vyrastitSeneshalya(`ложь-${i}`).traits.some((t) => t.id === "popalsya"), false, `зерно ${i}`);
  // в партии — событием: черта даётся поверх натуры
  const m = startMarka("ложь в отписке");
  datChertu(m, m.seneschal.kto, "popalsya");
  assert.ok(estCherta(chelovek(m, m.seneschal.kto), "popalsya"));
});

test("круги на старте (ответ автора на вопрос И36): из челяди в ближних только свои уши; ближних около двадцати, в потолке", () => kazhdyy((m, semya) => {
  const blizhnie = zdes(m).filter((p) => p.krug === "blizhnie"), chelyad = zdes(m).filter((p) => CHELYAD.some((c) => c.name === p.sluzhba));
  assert.ok(blizhnie.length >= 19 && blizhnie.length <= 23, `${semya}: ближних ${blizhnie.length}`);
  const ushi = m.ushi.map((u) => u.kto);
  for (const p of chelyad) {
    assert.equal(p.krug, ushi.includes(p.id) ? "blizhnie" : "vidnye", `${semya}: ${p.sluzhba} ${p.polnoe}`);
    assert.ok(p.natura && znakomstvo(m, p.id) === "znaet" && p.blizost === M.blizostChelyad, `${semya}: челядь — с полной натурой, Сенешаль её знает`);
  }
  assert.equal(chelyad.filter((p) => p.krug === "blizhnie").length, 2);
  // ближние — Сенешаль, совет, первые помощники, воспитанники и двое своих людей из челяди
  const sostav = new Set([m.seneschal.kto, ...m.sovet.flatMap((s) => [s.kto!, s.pomoshchniki[0]!]), ...zdes(m).filter((p) => p.sluzhba === "воспитанник").map((p) => p.id), ...ushi]);
  assert.deepEqual(blizhnie.map((p) => p.id).sort(), [...sostav].sort(), semya);
}));

test("сценарий (ответ автора на вопрос И36): два двора верхней говорят об уходе — нить «уйти» идёт, глава уже просит (И37е); один — вдовий двор на льготе", () => kazhdyy((m, semya) => {
  const ukhodyat = m.dvory.filter((d) => d.slovo === "sobiraetsya");
  assert.deepEqual(ukhodyat.map((d) => d.derevnya), ["verkhnyaya", "verkhnyaya"], semya);
  const vdovikh = ukhodyat.filter((d) => naLgote(m, d) && chelovek(m, d.glava!).zh && !chelovek(m, d.glava!).suprug && rukiDvora(m, d) === 1);
  assert.equal(vdovikh.length, 1, `${semya}: один из двух — вдовий двор на льготе`);
  for (const d of ukhodyat) {
    const nit = m.niti.find((n) => n.u === d.glava && n.nit === "uyti")!;
    // сценарий ставит нить на «Собирается», а двор, что собрался, идёт просить сам: к первому дню нить уже на «Просит» (ответ автора по сверке И37д, 1)
    assert.deepEqual([threadDef("uyti").steps[nit.stupen].name, nit.idyot, nit.otkuda.chto, privyazan(m, d)], ["Просит", true, "stsenariy", false], `${semya}, ${d.id}`);
    assert.ok(START.ukhodyat[0].prichiny.includes(nit.otkuda.id!) && d.prichiny.includes(nit.otkuda.id!), `${semya}, ${d.id}: причина ${nit.otkuda.id}`);
    assert.equal(m.sovet.some((s) => s.kto === d.glava) || MASTERA.some((x) => x.slot === chelovek(m, d.glava!).sluzhba), false, `${semya}: уходит не набольший и не мастер`);
  }
  assert.equal(START.ukhodyat.length, 2);
}));

test("ловчий — на жалованье владения и с двором в верхней деревне, в счёте дворов", () => kazhdyy((m, semya) => {
  const lovchiy = chelovek(m, seat(m, "lovchiy")!.kto!), dvor = m.dvory.find((d) => d.glava === lovchiy.id)!;
  assert.deepEqual([lovchiy.zhalovanye, dvor.derevnya, lovchiy.gde], [true, "verkhnyaya", "verkhnyaya"], semya);
  assert.ok(zhilyeDvory(m, "verkhnyaya").includes(dvor) && dvor.lyudi.includes(seat(m, "lovchiy")!.pomoshchniki[0]!));
  assert.deepEqual(zdes(m).filter((p) => p.zhalovanye).map((p) => p.id), [lovchiy.id]);
}));

test("знакомство на старте (15.1): совет, челядь и воспитанников Сенешаль знает, глав дворов и мастеров — в лицо, остальные — чужие", () => kazhdyy((m) => {
  for (const s of m.sovet) assert.equal(znakomstvo(m, s.kto!), "znaet");
  for (const p of zdes(m).filter((x) => x.sluzhba === "воспитанник" || CHELYAD.some((c) => c.name === x.sluzhba))) assert.equal(znakomstvo(m, p.id), "znaet", p.polnoe);
  for (const d of m.dvory) if (!m.sovet.some((s) => s.kto === d.glava)) assert.equal(znakomstvo(m, d.glava!), "v_litso");
  const stroki = zdes(m).filter((p) => p.krug === "ostalnye");
  assert.ok(stroki.length > 100 && stroki.every((p) => znakomstvo(m, p.id) === "chuzhoy"));
  assert.equal(Object.values(m.zapisi.lyudi).some((x) => x.znakomstvo === "znaet_khorosho" || x.otkryto.length > 0), false, "о тайных делах совета он не знает ничего");
}));

test("ленивая натура: человек разворачивается по своему зерну — когда и в каком порядке, неважно", () => {
  const a = startMarka("лес"), b = startMarka("лес");
  const svyornutye = (m: Marka) => zdes(m).filter((p) => !p.natura);
  assert.ok(svyornutye(a).length > 150, "строки дворов на старте не развёрнуты");
  assert.ok(zdes(a).filter((p) => p.natura).length < 110);
  const ids = svyornutye(a).map((p) => p.id);
  const pervyy = ids[3], vtoroy = ids[40];
  const n1 = razvernut(a, pervyy), n2 = razvernut(a, vtoroy);
  // во второй партии — в другом порядке, после всех остальных и два года спустя
  b.vremya = { god: 3, mesyats: 9, dekada: 2, otrezok: 1 };
  for (const id of ids.filter((x) => x !== pervyy).reverse()) razvernut(b, id);
  assert.deepEqual(razvernut(b, pervyy), n1);
  assert.deepEqual(b.lyudi[vtoroy].natura, n2);
  assert.equal(razvernut(a, pervyy), n1, "развёрнутый остаётся тем же");
  assert.equal(svyornutye(b).length, 0);
  // у ребёнка нажитого нет; у того, у кого в марке отец или мать, нет чужого имени
  for (const p of zdes(b)) {
    if (vozrast(b, p) - 2 < M.rabotnikOt) assert.ok(p.natura!.traits.every((t) => t.kind !== "life"), `${p.polnoe}, ${vozrast(b, p)}: нажитое у ребёнка`);
    if (p.otets || p.mat) assert.ok(!estCherta(p, "beglyy_pod_imenem") && !estCherta(p, "luchshie_dni"), p.polnoe);
    assert.equal(p.natura!.originShown, p.origin, `${p.polnoe}: на людях зовётся тем, кем записан`);
  }
  // весы — портрет с поправками весов (строка описи 8)
  const bylo = vesy(b, pervyy).holds.strakh;
  b.popravki.push({ u: pervyy, chto: "strakh", v: 2, prichina: "присмотр" });
  assert.equal(vesy(b, pervyy).holds.strakh, bylo + 2);
});

test("первые нити (niti.md, 1.4): у трети людей на движке — нить из предыстории; у писаря спит «деньги»; у кого-то из совета спит «Пишет в палату»", () => {
  kazhdyy((m, semya) => {
    const naDvizhke = zdes(m).filter((p) => p.natura && p.id !== m.seneschal.kto && !p.sila && !p.storona && vozrast(m, p) >= M.rabotnikOt);
    const sNityu = new Set(m.niti.map((n) => n.u));
    assert.ok(sNityu.size <= Math.round(naDvizhke.length * M.nitShare) + M.nitBlizhnikhDo + 4 && sNityu.size >= 8, `${semya}: людей с нитью ${sNityu.size} из ${naDvizhke.length}`);
    for (const n of m.niti) assert.ok(chelovek(m, n.u).natura && n.dekad === 0 && n.stupen < threadDef(n.nit).steps.length - 1, `${semya}: нить ${n.nit}`);
    const pisar = seat(m, "pisar")!.kto!;
    assert.ok(m.niti.some((n) => n.u === pisar && n.nit === "dengi"), `${semya}: у писаря «деньги»`);
    const idut = m.niti.filter((n) => n.idyot && chelovek(m, n.u).krug === "blizhnie").length;
    assert.ok(idut >= 1, `${semya}: у ближнего круга есть идущая нить`);
    // агент палаты: бывает не в каждой партии; если есть — один, из совета; черта скрытая, нить «соглядатай» спит на «Пишет», заказчик — подьячий палаты
    const agenty = m.sily.svetlost.agenty;
    assert.ok(agenty.length <= 1, semya);
    assert.equal(zdes(m).filter((p) => estCherta(p, "pishet_v_palatu")).length, agenty.length);
    assert.deepEqual(m.sily.ratsha.agenty, [], "у Ратши на старте агентов нет");
    if (!agenty.length) return;
    assert.ok(m.sovet.some((s) => s.kto === agenty[0]));
    const nit = m.niti.find((n) => n.u === agenty[0] && n.nit === "soglyadatay")!;
    assert.deepEqual([nit.idyot, threadDef("soglyadatay").steps[nit.stupen].name, nit.derzhit, nit.znayut], [false, "Пишет", m.sily.svetlost.lyudi.podyachiy, [m.sily.svetlost.lyudi.podyachiy]]);
  });
  // примерно две партии из трёх: подозрение в совете может оказаться пустым
  const sAgentom = SEMENA.filter((s) => nachalo(s).sily.svetlost.agenty.length).length;
  assert.ok(sAgentom >= SEMENA.length / 3 && sAgentom < SEMENA.length, `партий с агентом палаты ${sAgentom} из ${SEMENA.length}`);
  assert.ok(M.agentPalaty > 0.6 && M.agentPalaty < 0.72);
  const idut = SEMENA.map((s) => nachalo(s).niti.filter((n) => n.idyot && chelovek(nachalo(s), n.u).krug === "blizhnie").length);
  assert.ok(idut.filter((x) => x >= M.nitBlizhnikhOt).length >= SEMENA.length * 0.75, `идущих нитей у ближних: ${idut.join(", ")}`);
  // ручка: без агента палаты и с агентом наверняка
  B.marka.agentPalaty = 0;
  const bez = startMarka("ледоход");
  assert.deepEqual([bez.sily.svetlost.agenty, bez.niti.filter((n) => n.nit === "soglyadatay" && n.otkuda.chto === "sila")], [[], []]);
  B.marka.agentPalaty = 1;
  for (const s of SEMENA.slice(0, 3)) assert.equal(startMarka(s).sily.svetlost.agenty.length, 1, s);
});

const FILE = fileURLToPath(new URL("./marka.snapshot.json", import.meta.url));
test("отпечаток старта: те же семена — те же партии, что записаны в marka.snapshot.json", () => {
  const now = Object.fromEntries(SEMENA.slice(0, 4).map((s) => [s, digest(dump(nachalo(s)))]));
  if (process.env.UPDATE_SNAPSHOT) writeFileSync(FILE, `${JSON.stringify(now, null, 2)}\n`);
  assert.ok(existsSync(FILE), "нет test/marka.snapshot.json: записать его — UPDATE_SNAPSHOT=1 npm test");
  assert.deepEqual(now, JSON.parse(readFileSync(FILE, "utf8")), "старт партий нового ядра изменился; если так задумано — UPDATE_SNAPSHOT=1 npm test");
});
