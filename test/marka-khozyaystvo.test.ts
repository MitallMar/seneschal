// Жизнь марки, часть первая, — «месяц текстом», четвёртый слой (задача И37г1; docs/design/svyazi.md, разделы 4.1, 39–40, 44–45; docs/design/srez.md, раздел 29):
// потоки мест и расход замка, почерк ведущего, запись прихода и расхода, осенний торг, прогноз к сроку и примерка уплаты, подать серебром и добром,
// вклад в подать по правилу коня; погода месяца, урожай года и вести; нужды мест, недосмотр и беда; руки, занятые до срока, и очередь работ;
// запас по правде и по докладу ключника; новый слой в часах месяца и в тексте.
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { BALANCE as B, KNOBS, resetBalance } from "../src/sim/balance";
import { DECK, cardById, type OutcomeFields } from "../src/data/deck";
import { flatConds } from "../src/data/conditions";
import { GOD } from "../src/data/marka/calendar";
import { PLACE_DEFS, PLACE_NEEDS, WORKS, workDef } from "../src/data/marka/places";
import { BEDY_POGODY, DOBRO, POGODA, POTOKI, SENO_KARTOCHKA, VESTI } from "../src/data/marka/potoki";
import { neZhdyot, pravoKartochki } from "../src/data/marka/razmetka";
import { RABOTA_SLOVA, RUKI_DO, RUKI_KTO } from "../src/data/marka/iskhody";
import { Rng } from "../src/sim/rng";
import { startMarka } from "../src/sim/marka/start";
import { chelovek, cherezMesyatsev, seat, type Marka, type Zheton } from "../src/sim/marka/state";
import { byloRanshe, zapis, zapisat } from "../src/sim/marka/journal";
import { primenit } from "../src/sim/marka/outcome";
import { nuzhda, nuzhdaSeychas, poDokladu, poKnige, rukiDerevni, rukiZamka, sostoyanieSlovo, tsena, zhetonLezhit } from "../src/sim/marka/derive";
import { izKolody, uchest } from "../src/sim/marka/collect";
import { naStol } from "../src/sim/marka/resolve";
import {
  naZhalovanye, ostatokUplaty, otdacha, platyozh, pocherk, potokIdyot, prikhodMesyatsa, primerit, prognoz, raskhodMesyatsa, vedushchiy, zapasSeychas,
} from "../src/sim/marka/dokhod";
import { MESYATS_NOVI, pogodaSeychas, reshitUrozhay, stykMira } from "../src/sim/marka/mir";
import { METKA_V_OBKHOD, NEDOSTAYOT_ZHALOVANYE, mestaVKontse, postavitRabotu, smeta, rabotaIskhoda, rabotaSdelana, stykRabot, vOcheredi } from "../src/sim/marka/mesta";
import {
  METKA_GOLOD, VID_KHOZYAYSTVO, VID_VYRUCHKA, dokladKlyuchnika, epizodSena, khozyaystvoMesyatsa, kogdaVernyotsya, sveritZapasy, vyruchkaVernulas, zapasPoKlyuchniku,
} from "../src/sim/marka/khozyaystvo";
import { otmetit, stykZhetonov } from "../src/sim/marka/zhetony";
import { dolozhit, vskrytPristrastiya } from "../src/sim/marka/doklad";
import { datChertu, portretOf } from "../src/sim/marka/people";
import { sprosit } from "../src/sim/marka/ask";
import {
  avtomat, izlishek, kaznaNaVekhu, myodMimoPodati, rabotyAvtomata, rukKhvatitNaPashnyu, sovetAvtomata, uplataNeSkhoditsya, uplataSTratoy, uspeetKPrigovoru, vekhaNeZhdyot, MESYATS_PRIGOVORA,
} from "../src/sim/marka/player";
import { METKA_IZ_SVOEGO, METKA_VELEL, VID_DOPLATIL, VID_VELEL, VID_VOPROS_RUK, nelzyaVelet, otvetitORukakh, veletRaboty, voprosyRuk } from "../src/sim/marka/velit";
import { poFaylu, razobratVybory } from "../src/sim/marka/choices";
import { strengthWord } from "../src/sim/portrait";
import { provestiMesyats } from "../src/sim/marka/month";
import { mesyatsTekstom } from "../src/sim/marka/text";
import { SEMENA, nachalo } from "./_marka";

afterEach(() => resetBalance());
const M = B.marka;
const zheton = (m: Marka, vid: Zheton["vid"]): Zheton => m.zhetony.filter((z) => z.vid === vid).at(-1)!;
const pole = (m: Marka, o: OutcomeFields, derevnya?: "nizhnyaya" | "verkhnyaya"): string[] => {
  const s = zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "igrok" }, vidimost: "na_vidu" });
  return primenit(m, o, { card: cardById("kon_k_smotru"), roli: {}, reshal: { kto: "igrok" }, rng: new Rng("тест"), ...(derevnya ? { derevnya } : {}) }, s).map((x) => x.text);
};
const vMesyats = (m: Marka, mesyats: number, dekada = 1): void => { m.vremya = { god: m.vremya.god, mesyats, dekada, otrezok: 1 }; };
// Ровная марка: все ведут «как велено», места получили своё — число потока зависит только от ручки и дворов.
// Натура ведущих снята: почерк читает из неё порядок и желания; кому она понадобится, развернётся заново той же — по зерну человека.
const rovno = (m: Marka): Marka => {
  const vedut = new Set([...Object.values(m.mesta).flatMap((x) => x.vedut), ...m.sovet.map((s) => s.kto)]);
  for (const p of Object.values(m.lyudi)) { if (p.vernost !== undefined) p.vernost = M.vernostStart; if (vedut.has(p.id)) delete p.natura; }
  m.pamyat = [];
  for (const x of Object.values(m.mesta)) { x.nedostayot = []; delete x.osveshchenoDo; }
  return m;
};
// Сколько серебра нужно сейчас, чтобы все жетоны уплаты сошлись по прогнозу: подбором — прогноз считает и приход до срока.
const platyozhNado = (m: Marka): number => {
  const bylo = m.khozyaystvo.serebro;
  let n = 0;
  for (m.khozyaystvo.serebro = 0; m.zhetony.some((x) => x.zakryt.includes("uplata") && zhetonLezhit(x) && primerit(m, x)?.khvatit === false) && n < 5000; n++) m.khozyaystvo.serebro = n + 1;
  m.khozyaystvo.serebro = bylo;
  return n;
};
const potok = (m: Marka, mesyats: number, id: string): number => prikhodMesyatsa(m, mesyats).find((x) => x.id === id)?.v ?? 0;

// ---------- данные ----------
test("данные хозяйства: у потока есть ручка и место; погода — на каждый месяц года; слова повода из колоды есть в погоде и вестях", () => {
  const ruchki = new Set(KNOBS.map((k) => k.path));
  for (const p of POTOKI) {
    assert.ok(ruchki.has(`marka.${p.ruchka}`), `у потока ${p.id} нет ручки ${p.ruchka}`);
    assert.ok(p.mesto === "derevnya" || PLACE_DEFS.some((x) => x.id === p.mesto), p.id);
    assert.equal(p.mesto === "derevnya", p.id === "obrok_serebro");
  }
  assert.equal(new Set(POTOKI.map((p) => p.id)).size, POTOKI.length);
  assert.deepEqual(DOBRO, ["myod", "vosk", "shkury", "lesnoe"]);
  // каждый месяц года — хоть одна погода, и среди них обычная
  for (let mes = 1; mes <= GOD.length; mes++) {
    const pora = GOD[mes - 1], mozhet = POGODA.filter((p) => p.pora === pora && (!p.mesyats || mes === (p.mesyats === "pervyy" ? GOD.indexOf(pora) : GOD.lastIndexOf(pora)) + 1));
    assert.ok(mozhet.some((p) => p.chasto === "obychno"), `месяц ${mes}: нет обычной погоды`);
  }
  // слова повода: условие карточки находит погоду, весть и указ только по тем же словам
  const usloviya = DECK.flatMap((c) => [...flatConds(c.usl ?? []), ...c.variants.flatMap((v) => (v.outcome.otlozhen ?? []).flatMap((d) => flatConds(d.esli)))]);
  const slova = (chto: string): string[] => [...new Set(usloviya.filter((x) => x.rod === "mir" && x.chto === chto).map((x) => (x as { text?: string }).text ?? ""))].sort();
  for (const text of slova("pogoda")) assert.ok(POGODA.some((p) => p.text === text), `в погоде нет слов повода «${text}»`);
  assert.deepEqual(slova("vest"), VESTI.filter((v) => v.rod === "vest" && v.id !== "golod_za_rekoy").map((v) => v.text).sort());
  assert.deepEqual(slova("ukaz"), VESTI.filter((v) => v.rod === "ukaz").map((v) => v.text));
  // беда погоды бьёт только по угрозе, что есть у мест
  for (const ugroza of Object.keys(BEDY_POGODY)) assert.ok(PLACE_DEFS.some((p) => (p.ugroza as string[]).includes(ugroza)), ugroza);
  // просьба с мерой — из словаря нужд; сезонная — с порой
  for (const p of PLACE_DEFS) for (const x of p.prosit) if (x.mera) assert.ok(x.mera in PLACE_NEEDS, `${p.id}: ${x.mera}`);
  assert.deepEqual(PLACE_DEFS.flatMap((p) => p.prosit.filter((x) => x.mera && x.kogda).map((x) => `${p.id}: ${x.chto}`)),
    ["zamok: дрова", "pashnya: руки в сев и жатву", "pokosy: руки в межень", "delyanka: руки зимой"]);
});

test("слова исходов «руки» и «работа»: таблицы сходятся с колодой в обе стороны", () => {
  const iskhody = DECK.flatMap((c) => c.variants.flatMap((v) => [v.outcome, ...(v.outcome.otlozhen ?? []).flatMap((d) => [d.pole, ...(d.vetvi ?? []).map((b) => b.pole)])])).filter((o): o is OutcomeFields => !!o);
  const kto = new Set(iskhody.flatMap((o) => (o.ruki ? [o.ruki.kto] : []))), do_ = new Set(iskhody.flatMap((o) => (o.ruki?.do ? [o.ruki.do] : [])));
  const raboty = new Set(iskhody.flatMap((o) => (o.rabota ? [o.rabota.chto] : [])));
  assert.deepEqual([...kto].sort(), Object.keys(RUKI_KTO).sort());
  assert.deepEqual([...do_].sort(), Object.keys(RUKI_DO).sort());
  assert.deepEqual([...raboty].sort(), Object.keys(RABOTA_SLOVA).sort());
  for (const id of Object.values(RABOTA_SLOVA)) if (id) assert.ok(WORKS.some((w) => w.id === id), id);
});

// ---------- потоки и расход (44.2) ----------
test("поток идёт в свою пору и свой месяц: оброк хлебом — в первый месяц жатвы, серебром — в последний, мыто — по открытой воде", () => {
  const idut = (id: string): number[] => GOD.map((_, i) => i + 1).filter((mes) => potokIdyot(POTOKI.find((p) => p.id === id)!, mes));
  assert.deepEqual(idut("obrok_khleb"), [5]);
  assert.deepEqual(idut("obrok_seno"), [3]);
  assert.deepEqual(idut("obrok_serebro"), [6]);
  assert.deepEqual(idut("pomol"), [5, 6, 7]);
  assert.deepEqual(idut("myto"), [2, 3, 4, 5, 6, 7]);
  assert.deepEqual(idut("sbor_korchmy"), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]);
  assert.deepEqual(idut("myod"), [3, 4]);
  assert.deepEqual(idut("vosk"), [5]);
  assert.deepEqual(idut("shkury"), [8, 9, 10, 11, 12]);
  assert.deepEqual(idut("lesnoe"), [8]);
  assert.equal(MESYATS_NOVI, 5);
});

test("приход: оброк — по дворам не на льготе и по достатку; ступень, доля, недосмотр, почерк и погода правят отдачу", () => {
  const m = rovno(startMarka("ледоход"));
  const platyat = m.dvory.filter((d) => !d.pust && d.slovo !== "ushyol" && !(d.lgotaDo !== undefined && d.lgotaDo > m.vremya.god));
  const ves = platyat.reduce((a, d) => a + (d.dostatok === "krepkiy" ? M.obrokKrepkiy : d.dostatok === "bednyy" ? M.obrokBednyy : 1), 0);
  assert.equal(platyat.length, M.dvoryNizhnyaya + M.dvoryVerkhnyaya - M.lgotaNizhnyaya - M.lgotaVerkhnyaya);
  assert.equal(potok(m, 5, "obrok_khleb"), Math.round(M.obrokKhleb * ves));
  assert.equal(potok(m, 3, "obrok_seno"), Math.round(M.obrokSeno * ves));
  assert.equal(potok(m, 6, "obrok_serebro"), Math.round(M.obrokSerebro * ves * 10) / 10);
  assert.equal(potok(m, 5, "pomol"), M.pomolMesyats);
  assert.equal(potok(m, 1, "sbor_korchmy"), M.korchmaMesyats);
  assert.equal(potok(m, 1, "myto"), 0, "в ледоход перевоз мыта не даёт");
  // ручка действует сразу
  M.pomolMesyats = 100;
  assert.equal(potok(m, 5, "pomol"), 100);
  // ступень места: запущено — вполовину, брошено — ничего, крепко — с прибавкой
  m.mesta.melnitsa.stupen = "zapushcheno";
  assert.deepEqual(prikhodMesyatsa(m, 5).find((x) => x.id === "pomol"), { id: "pomol", name: "помол исполу", chto: "khleb", v: 100 * M.otdachaZapushcheno, pochemu: ["запущено"] });
  m.mesta.melnitsa.stupen = "brosheno";
  assert.equal(potok(m, 5, "pomol"), 0);
  m.mesta.melnitsa.stupen = "krepko";
  assert.equal(potok(m, 5, "pomol"), Math.round(100 * M.otdachaKrepko));
  // пополам с соседом и недосмотр
  m.mesta.melnitsa.stupen = "ispravno"; m.mesta.melnitsa.dolya = "popolam";
  assert.equal(potok(m, 5, "pomol"), 100 * M.otdachaPopolam);
  m.mesta.melnitsa.dolya = "svoyo"; m.mesta.melnitsa.nedostayot = ["плотина"];
  assert.deepEqual([potok(m, 5, "pomol"), otdacha(m, "melnitsa", vedushchiy(m, "melnitsa")).pochemu], [100 * M.otdachaNedosmotr, ["место просит: плотина"]]);
  m.mesta.melnitsa.nedostayot = [];
  // почерк мельника: с огоньком и без огонька
  const melnik = vedushchiy(m, "melnitsa")!;
  chelovek(m, melnik).vernost = M.vernostKrepka; m.mesta.melnitsa.osveshchenoDo = cherezMesyatsev(m.vremya, 1);
  assert.deepEqual([pocherk(m, melnik, "melnitsa"), potok(m, 5, "pomol")], [{ kak: "s_ogonkom", dovody: ["верность крепка", "Сенешаль был на месте"] }, Math.round(100 * M.pocherkOgonyok)]);
  // порог ровный (И37г1б): один довод «против» ведущего не опускает, два — опускают; кто слёг — без огонька в любом случае
  delete m.mesta.melnitsa.osveshchenoDo; chelovek(m, melnik).vernost = M.vernostSlaba - 1;
  assert.deepEqual([pocherk(m, melnik, "melnitsa"), potok(m, 5, "pomol")], [{ kak: "kak_veleno", dovody: ["верность слаба"] }, 100]);
  m.pamyat.push({ u: melnik, kto: m.seneschal.kto, chto: "тест", znak: "obida", ves: 1, s: 1, kogda: { ...m.vremya } });
  assert.deepEqual([pocherk(m, melnik, "melnitsa").kak, potok(m, 5, "pomol")], ["bez_ogonka", 100 * M.pocherkBez]);
  m.pamyat = []; chelovek(m, melnik).vernost = M.vernostKrepka; chelovek(m, melnik).slyogDo = cherezMesyatsev(m.vremya, 1);
  assert.deepEqual(pocherk(m, melnik, "melnitsa"), { kak: "bez_ogonka", dovody: ["верность крепка", "слёг"] });
  delete chelovek(m, melnik).slyogDo;
  assert.deepEqual(pocherk(m, undefined), { kak: "bez_ogonka", dovody: ["ведущего нет"] });
  chelovek(m, melnik).vernost = M.vernostStart;
  // погода года: урожай — в хлебе с пашни, покос — в сене; в прогнозе погода обычная
  const khleb = potok(m, 5, "obrok_khleb"), seno = potok(m, 3, "obrok_seno");
  m.mir.urozhay = "khudoy"; m.mir.pokos = 1;
  assert.deepEqual([potok(m, 5, "obrok_khleb"), potok(m, 3, "obrok_seno")], [Math.round(M.obrokKhleb * ves * M.urozhayKhudoy), Math.round(M.obrokSeno * ves * M.pokosVyodro)]);
  assert.deepEqual([prikhodMesyatsa(m, 5, true).find((x) => x.id === "obrok_khleb")!.v, prikhodMesyatsa(m, 3, true).find((x) => x.id === "obrok_seno")!.v], [khleb, seno]);
  m.mir.urozhay = "dobryy";
  assert.equal(prikhodMesyatsa(m, 5).find((x) => x.id === "obrok_khleb")!.pochemu[0], "добрый урожай");
});

test("расход: прокорм замка — каждый месяц, сено — пока скот в стойле, жалованье — служилым и тем, кто на жалованье владения", () => {
  const m = nachalo("ледоход"), edokov = Object.values(m.lyudi).filter((p) => !p.net && p.gde === "zamok").length;
  const r = (mes: number) => Object.fromEntries(raskhodMesyatsa(m, mes).map((x) => [x.id, x.v]));
  assert.equal(r(1).prokorm, Math.round(edokov * M.khlebNaEdoka));
  assert.ok(r(1).stoylo > 0 && r(12).stoylo > 0 && r(8).stoylo > 0);
  assert.deepEqual([r(2).stoylo, r(5).stoylo, r(7).stoylo], [undefined, undefined, undefined], "от сева до торга скот на траве");
  assert.equal(r(4).zhalovanye, naZhalovanye(m) * M.zhalovanyeMesyats);
  assert.ok(naZhalovanye(m) >= M.sluzhilykh);
});

// ---------- запись месяца ----------
test("хозяйство месяца: одна скрытая запись прихода и расхода; запас меняется на потоки; не хватило — пишется, жалованье — нужда замка", () => {
  const m = rovno(startMarka("ледоход")), kh = m.khozyaystvo;
  vMesyats(m, 5, 3);
  const bylo = { ...kh }, prikhod = prikhodMesyatsa(m, 5), raskhod = raskhodMesyatsa(m, 5), khr = khozyaystvoMesyatsa(m), z = zapis(m, khr.zapis);
  const summa = (list: typeof prikhod, chto: string): number => list.filter((x) => x.chto === chto).reduce((a, x) => a + x.v, 0);
  assert.deepEqual([z.chto, z.vidimost, z.reshal.kto], [{ rod: "bez_kartochki", vid: VID_KHOZYAYSTVO }, "skryto", "nikto"]);
  assert.deepEqual([khr.prikhod, khr.raskhod, khr.nekhvatilo, khr.prodano], [prikhod, raskhod, [], []]);
  for (const chto of ["khleb", "serebro", "vosk"] as const) assert.equal(kh[chto], Math.round((bylo[chto] + summa(prikhod, chto) - summa(raskhod, chto)) * 10) / 10, chto);
  assert.ok(kh.khleb > bylo.khleb + 400, "новь легла в закрома");
  assert.equal(z.izmenilos.filter((x) => x.stroka === 26).length, prikhod.length + raskhod.length);
  assert.match(z.text!, /^хозяйство за месяц: приход — оброк хлебом \d+ пуд\..*расход — прокорм замка \d+ пуд\./);
  // пусто в закромах и в казне: хлеба и серебра не хватило
  vMesyats(m, 1, 3);
  kh.khleb = 5; kh.seno = 1000; kh.serebro = 0; M.korchmaMesyats = 0;
  const pusto = khozyaystvoMesyatsa(m);
  assert.deepEqual(pusto.nekhvatilo, ["хлеба не хватило: замок недоедает", "жалованье не выплачено: серебра нет"]);
  assert.deepEqual([kh.khleb, kh.serebro, zapis(m, pusto.zapis).metki, m.mesta.zamok.nedostayot], [0, 0, ["хозяйство", METKA_GOLOD], [NEDOSTAYOT_ZHALOVANYE]]);
  assert.match(zapis(m, pusto.zapis).izmenilos.map((x) => x.text).join(" | "), /расход: прокорм замка — \d+ пуд\. — хватило на 5 пуд\./);
  // выплатили — нужда снята
  kh.serebro = 50;
  khozyaystvoMesyatsa(m);
  assert.deepEqual(m.mesta.zamok.nedostayot, []);
  assert.equal(byloRanshe(m, { vid: VID_KHOZYAYSTVO }).length, 3);
});

test("осенний торг: добро, что осталось после подати и роста, продаётся за серебро по торговой цене; спрятанного не больше, чем есть", () => {
  const m = rovno(startMarka("ледоход")), kh = m.khozyaystvo;
  vMesyats(m, 7, 3);
  kh.myod = 10; kh.vosk = 2; kh.shkury = 8; kh.lesnoe = 3; kh.serebro = 100;
  const prikhod = prikhodMesyatsa(m, 7).filter((x) => x.chto === "serebro").reduce((a, x) => a + x.v, 0), raskhod = raskhodMesyatsa(m, 7).find((x) => x.chto === "serebro")!.v;
  // дома добро берёт скупщик — по двум третям торговой цены: дешевле, чем его берут в подать (ответ автора на вопрос И37г1, 4)
  const tseny = [10 * tsena("myod"), 2 * tsena("vosk"), 8 * tsena("shkury"), 3 * tsena("lesnoe")], r1 = (x: number): number => Math.round(x * 10) / 10;
  const khr = khozyaystvoMesyatsa(m), vyruchka = tseny.reduce((a, x) => a + r1(x * M.torgSkupshchik), 0);
  assert.ok(M.torgSkupshchik < M.podatDobromDolya);
  assert.equal(khr.prodano.length, 4);
  assert.equal(khr.prodano[0], `мёд — 10 пуд. за ${String(r1(30 * M.torgSkupshchik)).replace(".", ",")} мон.`);
  // Сенешаль сам везёт добро в Ваделу — полная торговая цена
  const v = rovno(startMarka("ледоход"));
  vMesyats(v, 7, 3); v.khozyaystvo.myod = 10; v.khozyaystvo.vosk = v.khozyaystvo.shkury = v.khozyaystvo.lesnoe = 0; v.seneschal.poezdka = { delo: "v_vadelu", ostalos: 3 };
  assert.deepEqual(khozyaystvoMesyatsa(v).prodano, ["мёд — 10 пуд. за 30 мон. в Ваделе"]);
  assert.deepEqual([kh.myod, kh.vosk, kh.shkury, kh.lesnoe], [0, 0, 0, 0]);
  assert.equal(kh.serebro, Math.round((100 + prikhod - raskhod + vyruchka) * 10) / 10);
  // вне торга добро лежит
  vMesyats(m, 8, 3); kh.myod = 10;
  assert.deepEqual([khozyaystvoMesyatsa(m).prodano, kh.myod], [[], 10]);
  // серебро ушло — умолчанного излишка тоже нет: книга не уходит в минус
  kh.spryatano = [{ chto: "serebro", skolko: 40, kem: m.seneschal.kto }]; kh.serebro = 25;
  pole(m, { serebro: -2 });
  assert.ok(kh.spryatano[0].skolko <= kh.serebro && poKnige(m, "serebro") >= 0);
});

// ---------- прогноз и примерка ----------
test("прогноз к сроку: запас, каким он будет к месяцу срока, — тот же, что выйдет записями месяцев, если ничего не менять", () => {
  const m = rovno(startMarka("ледоход")), zhdyom = prognoz(m, { god: 1, mesyats: 8 });
  assert.deepEqual(prognoz(m, { god: 1, mesyats: 1 }), zapasSeychas(m), "срок в этом месяце — запас как есть");
  for (let mes = 1; mes <= 7; mes++) {
    vMesyats(m, mes, 3);
    for (const x of Object.values(m.mesta)) x.nedostayot = [];
    // торг в прогноз не входит: добро продаётся после срока уплаты
    M.torgProdano = 0;
    khozyaystvoMesyatsa(m);
  }
  vMesyats(m, 8);
  const stalo = zapasSeychas(m);
  for (const chto of ["khleb", "seno", "serebro", "myod", "vosk", "shkury", "lesnoe"] as const) assert.ok(Math.abs(stalo[chto] - zhdyom[chto]) < 1, `${chto}: ждали ${zhdyom[chto]}, стало ${stalo[chto]}`);
  // прогноз состояния не меняет и людей не разворачивает
  const a = nachalo("лес"), do_ = JSON.stringify(a.khozyaystvo), razvernuto = Object.values(a.lyudi).filter((p) => p.natura).length;
  prognoz(a, { god: 2, mesyats: 7 });
  assert.deepEqual([JSON.stringify(a.khozyaystvo), Object.values(a.lyudi).filter((p) => p.natura).length], [do_, razvernuto]);
});

test("примерка уплаты и рук — по прогнозу к сроку: подать, рост после подати, долг деревне сеном, руки на покос", () => {
  const m = rovno(startMarka("ледоход")), kh = m.khozyaystvo, podat = zheton(m, "podat"), rost = zheton(m, "rost_zaimodavtsu");
  const pr = prognoz(m, { god: 1, mesyats: 7 }), est = platyozh(m, podat, pr);
  // платёж — серебро и добро по цене, по которой его берут в уплату
  assert.equal(est, Math.floor(pr.serebro + (pr.myod * tsena("myod") + pr.vosk * tsena("vosk") + pr.shkury * tsena("shkury") + pr.lesnoe * tsena("lesnoe")) * M.podatDobromDolya));
  // урок выше прогноза — под угрозой с причиной «к сроку»; ниже — сходится
  // до срока больше трёх месяцев — это «впритык»; за три месяца до срока — «под угрозой» (ответ автора на вопрос И37г1, 2)
  kh.urok = podat.nado!.monet = est + 10;
  assert.deepEqual(primerit(m, podat), { khvatit: false, prichina: `к сроку серебра и добра ${est} мон. из ${est + 10}`, vprityk: true });
  assert.deepEqual([otmetit(podat, primerit(m, podat)!), podat.sostoyanie, podat.vprityk, sostoyanieSlovo(podat)], ["vprityk", "lezhit", true, "впритык"]);
  M.ugrozaUplatyMesyatsev = 6;
  assert.deepEqual(primerit(m, podat), { khvatit: false, prichina: `к сроку серебра и добра ${est} мон. из ${est + 10}` });
  assert.deepEqual([otmetit(podat, primerit(m, podat)!), podat.sostoyanie, podat.vprityk, sostoyanieSlovo(podat)], ["ugroza", "ugroza", undefined, "под угрозой"]);
  M.ugrozaUplatyMesyatsev = 3;
  assert.deepEqual([otmetit(podat, primerit(m, podat)!), podat.sostoyanie, podat.vprityk], ["vprityk", "lezhit", true]);
  podat.nado!.monet = est - 50;
  assert.deepEqual(primerit(m, podat), { khvatit: true });
  // рост платят после подати: что останется
  assert.deepEqual([primerit(m, podat) && otmetit(podat, primerit(m, podat)!), podat.vprityk, podat.prichina], ["tsel", undefined, undefined]);
  assert.deepEqual(primerit(m, rost), M.rost <= 50 ? { khvatit: true } : { khvatit: false, prichina: `к сроку серебра и добра 50 мон. из ${M.rost}`, vprityk: true });
  podat.nado!.monet = est - 10;
  assert.deepEqual(primerit(m, rost), { khvatit: false, prichina: `к сроку серебра и добра 10 мон. из ${M.rost}`, vprityk: true });
  // вопрос к состоянию «нужда перед податью» — та же примерка, когда срок близко
  const nuzhda = { rod: "khozyaystvo", chto: "nuzhda_pered_podatyu" } as const;
  assert.equal(sprosit(m, nuzhda), false, "в ледоход срок подати далеко");
  vMesyats(m, 7); kh.serebro = 10; kh.myod = kh.vosk = kh.shkury = kh.lesnoe = 0; podat.nado!.monet = 500;
  assert.equal(sprosit(m, nuzhda), true);
  // долг деревне сеном к осени: в ледоход сена нет, но покос даст
  vMesyats(m, 1); kh.seno = 0;
  pole(m, { zheton: "долг деревне к осени" }, "nizhnyaya");
  const dolg = zheton(m, "dolg_derevne");
  dolg.nado = { seno: 20 };
  assert.deepEqual(primerit(m, dolg), { khvatit: true });
  m.mesta.pokosy.stupen = "brosheno";
  assert.deepEqual(primerit(m, dolg), { khvatit: false, prichina: "к сроку сена 0 воз. из 20", vprityk: true });
  // руки на покос соседу — по страде: в межень свободных мало; заняты до торга — ещё меньше
  pole(m, { zheton: "подмога соседу на покосе" });
  const podmoga = zheton(m, "podmoga_sosedu"), vMezhen = Math.max(rukiDerevni(m, "nizhnyaya", { god: 1, mesyats: 4 }).svobodnykh, rukiDerevni(m, "verkhnyaya", { god: 1, mesyats: 4 }).svobodnykh);
  // руки — не уплата: у них «впритык» нет
  assert.deepEqual(primerit(m, podmoga), vMezhen >= M.zhetonRuk ? { khvatit: true } : { khvatit: false, prichina: `к сроку свободных рук ${vMezhen} из ${M.zhetonRuk}` });
  M.zhetonRuk = vMezhen;
  assert.deepEqual(primerit(m, podmoga), { khvatit: true });
  pole(m, { ruki: { kto: "мужики деревни", do: "до торга" } }, "nizhnyaya");
  pole(m, { ruki: { kto: "мужики деревни", do: "до торга" } }, "verkhnyaya");
  assert.equal(primerit(m, podmoga)!.khvatit, false);
});

// ---------- подать серебром и добром; правило коня ----------
test("подать серебром и добром: добро — по цене ниже торговой; не хватило — уходит всё, недоимкой пишется остаток; долг казны по головным зачитывается", () => {
  const novaya = (): Marka => { const m = rovno(startMarka("ледоход")); vMesyats(m, 7, 3); for (const z of m.zhetony) if (z.vid !== "podat") z.sostoyanie = "zakryt"; return m; };
  const srok = (m: Marka): string => zapis(m, stykZhetonov(m, new Rng("т")).zapisi[0]).izmenilos.map((x) => x.text).join(" | ");
  // хватило: серебро, потом мёд по цене сборщицы
  const a = novaya(), ka = a.khozyaystvo;
  ka.serebro = 400; ka.myod = 60; ka.vosk = 0; ka.shkury = 0; ka.lesnoe = 0;
  const zaPud = tsena("myod") * M.podatDobromDolya, pudov = Math.ceil(100 / zaPud);
  assert.match(srok(a), new RegExp(`жетон «подать» закрыт в срок: отдано серебром 400 мон\\., мёд — ${pudov} пуд\\. на ${Math.round(pudov * zaPud)} мон\\.`));
  assert.deepEqual([ka.serebro, ka.myod, zheton(a, "podat").sostoyanie], [0, 60 - pudov, "zakryt"]);
  // не хватило: уходит всё, что есть; недоимка — остаток, а не весь урок
  const b = novaya(), kb = b.khozyaystvo;
  kb.serebro = 300; kb.myod = 20; kb.vosk = 0; kb.shkury = 0; kb.lesnoe = 0;
  const nedoimka = 500 - 300 - 20 * zaPud, text = srok(b);
  assert.match(text, /жетон «подать» сорван: серебра и добра 345 мон\. из 500/);
  assert.match(text, new RegExp(`в счёт ушло: серебром 300 мон\\., мёд — 20 пуд\\. на 45 мон\\. — не хватило ${nedoimka} мон\\.`));
  assert.match(text, new RegExp(`недоимка записана в книгу — ${nedoimka} мон\\.`));
  assert.deepEqual([kb.serebro, kb.myod, b.sily.svetlost.dolgi.at(-1)!.monet, zheton(b, "podat").sostoyanie], [0, 0, nedoimka, "sorvan"]);
  // долг казны по головным зачитывается в подать
  const c = novaya(), kc = c.khozyaystvo;
  kc.serebro = 460; kc.myod = kc.vosk = kc.shkury = kc.lesnoe = 0; c.kromka.dolgKazny = 40;
  assert.deepEqual([ostatokUplaty(c, zheton(c, "podat")), primerit(c, zheton(c, "podat"))], [460, { khvatit: true }]);
  assert.match(srok(c), /закрыт в срок: отдано зачтён долг казны по головным — 40 мон\., серебром 460 мон\./);
  assert.deepEqual([kc.serebro, c.kromka.dolgKazny], [0, 0]);
});

test("три карточки подати — по правилу коня: вариант кладёт вклад в опись, жетон считает остаток и примеряется сразу", () => {
  // 101 «Подать мёдом по её цене»: мёд уходит сейчас и по её цене — ниже той, по какой добро берут к сроку
  const a = rovno(startMarka("ледоход")), ka = a.khozyaystvo, podat = zheton(a, "podat");
  vMesyats(a, 7); ka.serebro = 300; ka.myod = 400; ka.vosk = ka.shkury = ka.lesnoe = 0;
  const eyoTsena = tsena("myod") * M.podatMyodomDolya, pudov = Math.ceil(500 / eyoTsena);
  assert.ok(eyoTsena < tsena("myod") * M.podatDobromDolya, "её цена — ниже обычной цены уплаты");
  const myodom = pole(a, cardById("otsrochka_u_sborshchitsy").variants[1].outcome);
  assert.deepEqual([ka.myod, ka.podatVklad!.map((v) => v.monet), ostatokUplaty(a, podat), ka.serebro], [400 - pudov, [500], 0, 300]);
  assert.match(myodom.join(" | "), new RegExp(`в счёт подати: мёд сборщице по её цене — ${pudov} пуд\\. — 500 мон\\.; остаток урока — 0 мон\\.`));
  assert.deepEqual([podat.poKartochke, primerit(a, podat)], [undefined, { khvatit: true }]);
  // срок вышел: вклад зачтён, серебро цело; вклады года уходят вместе с жетоном
  a.vremya.dekada = 3;
  for (const z of a.zhetony) if (z !== podat) z.sostoyanie = "zakryt";
  assert.match(zapis(a, stykZhetonov(a, new Rng("т")).zapisi[0]).izmenilos[0].text, /закрыт в срок: отдано в счёт — мёд сборщице по её цене — \d+ пуд\.: 500 мон\./);
  assert.deepEqual([ka.serebro, ka.podatVklad, podat.sostoyanie], [300, undefined, "zakryt"]);
  // мёда мало — вклад на сколько хватило; мёда нет — вклада нет
  const b = rovno(startMarka("ледоход")), kb = b.khozyaystvo;
  kb.myod = 10;
  pole(b, { podat: { chto: "myod" } });
  assert.deepEqual([kb.myod, kb.podatVklad!.map((v) => v.monet), ostatokUplaty(b, zheton(b, "podat"))], [0, [Math.floor(10 * eyoTsena)], 500 - Math.floor(10 * eyoTsena)]);
  assert.match(pole(b, { podat: { chto: "myod" } }).join(" | "), /мёда нет — вклада нет/);
  // 79 «Доплатить подать из своего»: платит кошель Сенешаля, а не казна; что ушло из кошеля — в счёт подати (ответ автора на вопрос И37г1, 8)
  const c = rovno(startMarka("ледоход")), kc = c.khozyaystvo, bylo = kc.serebro;
  c.koshel = 100;
  const svoyo = pole(c, cardById("ne_khvataet_k_podati").variants[2].outcome), potracheno = 100 - c.koshel;
  assert.equal(kc.serebro, bylo, "казна цела");
  assert.ok(potracheno >= M.bolshayaTrataOt && potracheno <= M.bolshayaTrataDo);
  assert.match(svoyo[0], /^кошель Сенешаля: из своего \d+ мон\.; осталось \d+ мон\.$/);
  assert.deepEqual([kc.podatVklad!.map((v) => [v.chto, v.monet]), ostatokUplaty(c, zheton(c, "podat"))], [[["серебро Сенешаля", potracheno]], 500 - potracheno]);
  assert.match(svoyo.join(" | "), /в счёт подати: серебро Сенешаля — \d+ мон\.; остаток урока — \d+ мон\./);
  // 66 «Сначала зерно на подать»: без этого хлеб в подать не берут; смолото к сроку — излишек сверх зимы идёт в уплату
  const d = rovno(startMarka("ледоход")), kd = d.khozyaystvo, pd = zheton(d, "podat");
  vMesyats(d, 7); kd.serebro = 400; kd.myod = kd.vosk = kd.shkury = kd.lesnoe = 0; kd.khleb = 2000;
  assert.equal(primerit(d, pd)!.khvatit, false);
  assert.match(pole(d, cardById("ochered_k_zhernovam").variants[2].outcome).join(" | "), /зерно на подать смолото к сроку/);
  assert.deepEqual([!!kd.podatZerno, primerit(d, pd)], [true, { khvatit: true }]);
  d.vremya.dekada = 3;
  for (const z of d.zhetony) if (z !== pd) z.sostoyanie = "zakryt";
  const zaPud = tsena("khleb") * M.podatDobromDolya, zerna = Math.ceil(100 / zaPud);
  assert.match(zapis(d, stykZhetonov(d, new Rng("т")).zapisi[0]).izmenilos[0].text, new RegExp(`отдано серебром 400 мон\\., зерном ${zerna} пуд\\. на 100 мон\\.`));
  assert.deepEqual([kd.khleb, kd.podatZerno, pd.sostoyanie], [2000 - zerna, undefined, "zakryt"]);
  // слова «цел» о подати три карточки больше не говорят
  for (const id of ["ochered_k_zhernovam", "ne_khvataet_k_podati", "otsrochka_u_sborshchitsy"]) assert.ok(!cardById(id).variants.some((v) => v.outcome.zhetonHod?.zheton === "подать" && v.outcome.zhetonHod.chto === "tsel"), id);
});

// ---------- мир ----------
test("мир: погода месяца — по поре и семени; слова повода находят её; погода года решает урожай; сход — на торгу; вести приходят и уходят", () => {
  const m = startMarka("ледоход"), n = startMarka("ледоход");
  const god = (x: Marka): string[] => GOD.map((_, i) => { vMesyats(x, i + 1); stykMira(x, new Rng(`мир/${i}`)); return x.mir.pogoda[0].text!; });
  const a = god(m), b = god(n);
  assert.deepEqual(a, b, "одно семя — одна погода");
  for (const [i, text] of a.entries()) assert.equal(POGODA.find((p) => p.text === text)!.pora, GOD[i]);
  assert.deepEqual([a[7], a[8]], ["первый лёд", "лёд встал"]);
  // слова повода: «первый лёд» находит только свою погоду
  vMesyats(m, 8); stykMira(m, new Rng("м"));
  assert.deepEqual([sprosit(m, { rod: "mir", chto: "pogoda", text: "первый лёд" }), sprosit(m, { rod: "mir", chto: "pogoda", text: "мороз" }), pogodaSeychas(m)!.id], [true, false, "pervyy_lyod"]);
  // сход — в первый месяц торга, и только в нём
  vMesyats(m, 7); stykMira(m, new Rng("м"));
  assert.deepEqual([m.mir.dni.map((d) => d.chto), sprosit(m, { rod: "derevnya", chto: "skhod" })], [["skhod"], true]);
  vMesyats(m, 8); stykMira(m, new Rng("м"));
  assert.deepEqual([m.mir.dni, sprosit(m, { rod: "derevnya", chto: "skhod" })], [[], false]);
  // урожай: счёт погоды в плюсе — добрый, в минусе — худой, ноль — обычный; новый год начинает счёт с нуля
  m.mir.schyotUrozhaya = 2;
  assert.deepEqual([reshitUrozhay(m)!.text, m.mir.urozhay, sprosit(m, { rod: "khozyaystvo", chto: "urozhay", slovo: "добрый" })], ["урожай года — добрый", "dobryy", true]);
  m.mir.schyotUrozhaya = -1;
  assert.deepEqual([reshitUrozhay(m)!.text, sprosit(m, { rod: "khozyaystvo", chto: "urozhay", slovo: "худой" })], ["урожай года — худой: недород", true]);
  m.mir.schyotUrozhaya = 0;
  assert.deepEqual([reshitUrozhay(m), m.mir.urozhay], [null, undefined]);
  m.mir.schyotUrozhaya = 3; m.mir.pokos = -1;
  vMesyats(m, 1); stykMira(m, new Rng("м"));
  assert.deepEqual([m.mir.schyotUrozhaya, m.mir.pokos], [0, undefined]);
  // погода с меткой хлеба двигает счёт урожая до жатвы; с меткой сена в первый месяц межени — решает покос
  M.pogodaObychno = 0; M.pogodaRedko = 0;
  vMesyats(m, 2); stykMira(m, new Rng("м"));
  assert.equal(Math.abs(m.mir.schyotUrozhaya!), 1, "в сев без обычной погоды — весна поздняя или тёплая");
  resetBalance();
  // вести: шанс — ручка; весть держится свой срок и уходит; та же второй раз не приходит; после худой — передышка
  M.vestShans = 1;
  const v = startMarka("лес"), prishli: string[] = [];
  for (let i = 0; i < 12; i++) {
    stykMira(v, new Rng(`в/${i}`));
    for (const f of [...v.mir.vesti, ...v.mir.ukazy]) if (!prishli.includes(f.text!)) prishli.push(f.text!);
    assert.ok(v.mir.vesti.length + v.mir.ukazy.length <= M.vestMesyatsev, "вести уходят в свой срок");
    v.vremya = cherezMesyatsev(v.vremya, 1);
  }
  assert.ok(prishli.length >= 3 && prishli.every((t) => VESTI.some((x) => x.text === t)));
  assert.equal(new Set(prishli).size, prishli.length);
  assert.deepEqual(Object.keys(v.mir.vestiByli!).length, prishli.length);
  M.vestShans = 0;
  const tikho = startMarka("лес");
  assert.deepEqual([stykMira(tikho, new Rng("в")).map((x) => x.text.split(":")[0]), tikho.mir.vesti], [["Погода"], []]);
});

// ---------- руки и работы ----------
test("руки: исход «руки заняты» берёт их у деревни, служилых или челяди до срока; занятые сверх свободных — руки сняты со своих полей", () => {
  const m = startMarka("ледоход"), bylo = rukiDerevni(m, "nizhnyaya"), chelyad = rukiZamka(m);
  assert.deepEqual([bylo.nekhvatka, bylo.svobodnykh > 0, chelyad > 0], [0, true, true]);
  // мужики деревни до сева: в ледоход они взяты у нижней, с началом сева вернутся
  assert.match(pole(m, { ruki: { kto: "мужики деревни", do: "до сева" } }, "nizhnyaya")[0], new RegExp(`^руки заняты: мужики деревни — до сева: рук — ${M.rukiDerevnya}; нижняя деревня — «`));
  assert.deepEqual([m.rukiZanyaty!.map((r) => [r.chyi, r.skolko, r.do.mesyats]), rukiDerevni(m, "nizhnyaya").svobodnykh], [[["nizhnyaya", M.rukiDerevnya, 2]], Math.max(0, bylo.svobodnykh - M.rukiDerevnya)]);
  assert.equal(rukiDerevni(m, "verkhnyaya").nekhvatka, 0, "верхней это не касается");
  assert.equal(rukiDerevni(m, "nizhnyaya", { god: 1, mesyats: 2 }).nekhvatka, 0, "к севу руки вернутся");
  // челядь и служилые — свои счета
  pole(m, { ruki: { kto: "двое из челяди", do: "две декады" } });
  pole(m, { ruki: { kto: "четверо служилых", do: "до торга" } });
  assert.deepEqual([rukiZamka(m), m.rukiZanyaty!.map((r) => r.chyi)], [Math.max(0, chelyad - M.rukiNemnogo), ["nizhnyaya", "chelyad", "sluzhilye"]]);
  // слово не о руках и руки «на ночь» в опись не ложатся
  assert.deepEqual([pole(m, { ruki: { kto: "писарь", do: "месяц" } }), pole(m, { ruki: { kto: "служилые", do: "на ночь" } }), m.rukiZanyaty!.length],
    [["руки заняты: писарь — месяц"], ["руки заняты: служилые — на ночь: вернутся раньше, чем их хватятся"], 3]);
  // в страду свободных почти нет: те же руки — уже сверх свободных
  vMesyats(m, 2);
  pole(m, { ruki: { kto: "деревня" } }, "verkhnyaya");
  assert.ok(rukiDerevni(m, "verkhnyaya").nekhvatka > 0 && rukiDerevni(m, "verkhnyaya").svobodnykh === 0);
  // стык декад отпускает тех, чей срок вышел
  vMesyats(m, 8);
  stykRabot(m);
  assert.equal(m.rukiZanyaty, undefined);
});

test("очередь работ: работа встаёт в очередь места, берёт свободные руки, стоит не в сезон и без серебра; сделана — место получает своё", () => {
  const m = rovno(startMarka("ледоход")), s = zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "igrok" }, vidimost: "na_vidu" });
  // ямы на тропах: мало рук, сезон — ледоход; руки — верхней деревни, что у опушки
  const yamy = postavitRabotu(m, "yamy_na_tropakh", { velel: s });
  assert.deepEqual([yamy.mesto, yamy.novaya, yamy.r.derevnya, yamy.r.nado >= M.rukiMaloOt && yamy.r.nado <= M.rukiMaloDo], ["kromka", true, "verkhnyaya", true]);
  assert.deepEqual([postavitRabotu(m, "yamy_na_tropakh", { velel: s }).novaya, m.mesta.kromka.raboty.length], [false, 1], "та же работа второй раз не встаёт");
  const svobodnykh = rukiDerevni(m, "verkhnyaya").svobodnykh, ruk = Math.min(M.rabotaRukDo, svobodnykh);
  const nachata = stykRabot(m).map((n) => zapis(m, n).text);
  assert.deepEqual(nachata, [`работа начата: ямы на тропах (кромка) — рук ${ruk}`]);
  assert.deepEqual([yamy.r.sdelano, yamy.r.ruk, rukiDerevni(m, "verkhnyaya").svobodnykh], [ruk, ruk, svobodnykh - ruk]);
  assert.ok(m.sledy.some((x) => x.kanal === "mesto" && x.text === "ямы начаты"));
  // освещённое место работает быстрее; сделана — запись, след, новое на месте; ямы без тына укрытия не дают
  m.mesta.kromka.osveshchenoDo = cherezMesyatsev(m.vremya, 1);
  let stykov = 0;
  while (vOcheredi(m, "yamy_na_tropakh") && stykov++ < 20) stykRabot(m);
  assert.deepEqual([m.mesta.kromka.raboty, m.mesta.kromka.novoe, m.kromka.ukrytie.verkhnyaya], [[], ["ямы"], "net"]);
  assert.ok(m.sledy.some((x) => x.text === "ямы на тропах вырыты") && m.zhurnal.some((z) => z.text === "работа сделана: ямы на тропах (кромка)" && z.metki.includes("сделана")));
  // тын у верхней: серебро — трата, сезон — не ледоход; в сезон и с серебром — идёт, и тын при готовых ямах даёт «тын и ямы»
  const tyn = postavitRabotu(m, "tyn_derevni", { velel: s, derevnya: "verkhnyaya" });
  assert.deepEqual([tyn.mesto, tyn.r.derevnya], ["verkhnyaya", "verkhnyaya"]);
  assert.deepEqual([stykRabot(m).map((n) => zapis(m, n).text), tyn.r.stoit], [["работа стоит: тын у деревни (верхняя деревня у опушки) — не сезон"], "не сезон"]);
  assert.deepEqual(stykRabot(m), [], "причина та же — второй записи нет");
  vMesyats(m, 7); m.khozyaystvo.serebro = 0;
  assert.equal(zapis(m, stykRabot(m)[0]).text, "работа стоит: тын у деревни (верхняя деревня у опушки) — нет серебра");
  m.khozyaystvo.serebro = 100; M.rukiSredneOt = M.rukiSredneDo = 1; tyn.r.nado = 1;
  const zapisi = stykRabot(m).map((n) => zapis(m, n));
  assert.deepEqual(zapisi.map((z) => z.text), ["работа начата: тын у деревни (верхняя деревня у опушки) — рук 6", "работа сделана: тын у деревни (верхняя деревня у опушки)"]);
  assert.ok(m.khozyaystvo.serebro <= 100 - M.trataOt && m.khozyaystvo.serebro >= 100 - M.trataDo, "серебро за работу ушло разом");
  // новый тын — ещё и слава «здесь от зверя прячут» (И37г2): строка 31
  assert.deepEqual([m.kromka.ukrytie.verkhnyaya, zapisi[1].izmenilos.map((x) => x.stroka)], ["tyn_i_yamy", [3, 17, 31]]);
  // работа, что держит место, возвращает его к «исправно», а выше не поднимает
  m.mesta.zamok.stupen = "zapushcheno";
  assert.match(rabotaSdelana(m, "zamok", postavitRabotu(m, "pochinka_tyna_zamka", { velel: s }).r, s).map((x) => x.text).join(" | "), /место «замок» — исправно/);
  rabotaSdelana(m, "zamok", postavitRabotu(m, "pochinka_tyna_zamka", { velel: s }).r, s);
  assert.equal(m.mesta.zamok.stupen, "ispravno");
  // работа замка идёт руками челяди
  assert.equal(postavitRabotu(m, "pochinka_tyna_zamka", { velel: s }).r.derevnya, undefined);
});

test("исход «работа»: сделана — место получает своё, если исход не назвал этого сам; наполовину и не сделана — в очередь; жетон со сроком ставит работу", () => {
  const m = rovno(startMarka("ледоход"));
  // ямы сделаны: новое на кромке; не сделаны — работа ждёт рук; наполовину — половина счёта
  assert.deepEqual([pole(m, { rabota: { chto: "ямы", sdelana: "da" } }, "verkhnyaya"), m.mesta.kromka.novoe], [["работа «ямы на тропах» сделана — кромка"], ["ямы"]]);
  const b = rovno(startMarka("ледоход"));
  assert.match(pole(b, { rabota: { chto: "ямы", sdelana: "net" } })[0], /^работа «ямы на тропах»: не сделана — в очереди места «кромка», сделано 0 из \d+ человеко-декад$/);
  const r = vOcheredi(b, "yamy_na_tropakh")!.r;
  assert.deepEqual([r.sdelano, pole(b, { rabota: { chto: "ямы", sdelana: "napolovinu" } }).length, r.sdelano], [0, 1, r.nado / 2]);
  pole(b, { rabota: { chto: "ямы", sdelana: "da" } });
  assert.deepEqual([b.mesta.kromka.raboty, b.mesta.kromka.novoe], [[], ["ямы"]], "сделана — уходит из очереди");
  // тын сделан у верхней: укрытие «тын»; исход назвал укрытие сам — второй раз не даётся
  assert.match(pole(b, { rabota: { chto: "тын", sdelana: "da" } }, "verkhnyaya").join(" | "), /укрытие, верхняя деревня: тын и ямы/);
  const c = rovno(startMarka("ледоход"));
  pole(c, { ukrytie: { derevnya: "verkhnyaya", v: 1 }, rabota: { chto: "тын у деревни", sdelana: "da" } }, "verkhnyaya");
  assert.equal(c.kromka.ukrytie.verkhnyaya, "tyn");
  // жернов сделан, а ступень мельницы уже дал исход
  pole(c, { mesto: { mesto: "melnitsa", v: 1 }, rabota: { chto: "жернов", sdelana: "da" } });
  assert.equal(c.mesta.melnitsa.stupen, "krepko");
  // слово не о работе места — строка журнала
  assert.deepEqual(pole(c, { rabota: { chto: "дело сферы", sdelana: "napolovinu" } }), ["работа «дело сферы»: наполовину"]);
  assert.deepEqual(rabotaIskhoda(c, { chto: "книги набело", sdelana: "da" }, undefined, {}, 1), [{ stroka: 3, text: "работа «книги набело»: сделана" }]);
  // жетон «жрец к покосу» ставит работу «дом жрецу»
  const d = rovno(startMarka("ледоход"));
  assert.match(pole(d, { zheton: "жрец к покосу" }).join(" | "), /жетон ставит работу «дом жрецу при часовне» — в очередь места «часовня»/);
  assert.deepEqual(d.mesta.chasovnya.raboty.map((x) => [x.id, x.zheton]), [["dom_zhretsu", zheton(d, "zhrets_k_pokosu").id]]);
});

// ---------- нужды мест, недосмотр и беда ----------
test("нужды мест: постоянная — снижает отдачу; сезонная — к концу поры может уронить место; пашня без рук в сев — счёт урожая вниз", () => {
  const m = rovno(startMarka("ледоход"));
  M.vedushchiySam = 0;
  assert.deepEqual(mestaVKontse(m, new Rng("м")), [], "постоянные нужды записей не пишут");
  assert.deepEqual([m.mesta.chasovnya.nedostayot, m.mesta.verkhnyaya.nedostayot, m.mesta.korchma.nedostayot, m.mesta.pashnya.nedostayot], [["жреца"], ["укрытие от зверя"], ["присмотр"], []]);
  // присмотр: место освещено делом Сенешаля — нужда снята
  m.mesta.korchma.osveshchenoDo = cherezMesyatsev(m.vremya, 1);
  mestaVKontse(m, new Rng("м"));
  assert.deepEqual(m.mesta.korchma.nedostayot, []);
  // сев: руки деревни сняты сверх свободных — пашня не получила рук
  vMesyats(m, 2, 3);
  pole(m, { ruki: { kto: "деревня", do: "две декады" } }, "nizhnyaya");
  M.nedosmotrVniz = 1;
  const zapisi = mestaVKontse(m, new Rng("м")).map((n) => zapis(m, n));
  assert.deepEqual(zapisi.map((z) => z.text), [
    "пашня: не получило, что просит, — руки в сев и жатву",
    "недосмотр: пашня — в свой сезон не получило (руки в сев и жатву), место опускается",
  ]);
  assert.deepEqual([m.mesta.pashnya.stupen, m.mesta.pashnya.nedostayot, m.mir.schyotUrozhaya, zapisi[1].izmenilos.map((x) => x.text)], ["zapushcheno", [], -1, ["место «пашня» — запущено"]]);
  assert.ok(m.sledy.some((x) => x.kanal === "mesto" && x.text === "пашня: запущено"));
  // межень из двух месяцев: нужда держится до конца поры, место опускается только в её последний месяц
  const b = rovno(startMarka("ледоход"));
  M.vedushchiySam = 0;
  vMesyats(b, 3, 3);
  pole(b, { ruki: { kto: "деревня", do: "на месяц" } }, "verkhnyaya");
  assert.equal(mestaVKontse(b, new Rng("м")).length, 1);
  assert.deepEqual([b.mesta.pokosy.nedostayot, b.mesta.pokosy.stupen], [["руки в межень"], "ispravno"]);
  vMesyats(b, 4, 3);
  assert.equal(rukiDerevni(b, "verkhnyaya").nekhvatka, 0, "руки уже вернулись");
  const konets = mestaVKontse(b, new Rng("м")).map((n) => zapis(b, n).text);
  assert.deepEqual([konets, b.mesta.pokosy.stupen, b.mesta.pokosy.nedostayot], [["недосмотр: покосы — в свой сезон не получило (руки в межень), место опускается"], "zapushcheno", []]);
  // шанс — ручка: при нуле место стоит
  const c = rovno(startMarka("ледоход"));
  M.nedosmotrVniz = 0; M.vedushchiySam = 0;
  vMesyats(c, 2, 3);
  pole(c, { ruki: { kto: "деревня", do: "две декады" } }, "nizhnyaya");
  mestaVKontse(c, new Rng("м"));
  assert.deepEqual([c.mesta.pashnya.stupen, c.mir.schyotUrozhaya], ["ispravno", -1]);
});

test("беда погоды: угроза места срабатывает по шансу — место на ступень вниз сразу; бьёт только по месту, которое есть чем поднять; ведущий сам ставит работу", () => {
  const m = rovno(startMarka("ледоход"));
  M.vedushchiySam = 0; M.bedaShans = 1;
  m.mir.pogoda = [{ text: "половодье: брода нет, перевоз один", kogda: { ...m.vremya } }];
  const beda = mestaVKontse(m, new Rng("м")).map((n) => zapis(m, n));
  // разлив грозит нижней деревне и мельнице: у деревни нет работы на ступень — бьёт по мельнице; одна беда в месяц
  assert.deepEqual(beda.map((z) => [z.text, z.gde, z.metki]), [["беда: разлив — мельница у залома (половодье: брода нет, перевоз один)", "melnitsa", ["беда", "разлив"]]]);
  assert.deepEqual([m.mesta.melnitsa.stupen, m.mesta.nizhnyaya.stupen, m.mesta.perevoz.stupen, m.mir.bedy.map((f) => f.text)], ["zapushcheno", "ispravno", "ispravno", ["разлив"]]);
  assert.equal(sprosit(m, { rod: "mir", chto: "beda" }), true);
  // шанс — ручка; обычная погода угроз не будит
  const b = rovno(startMarka("ледоход"));
  M.bedaShans = 0;
  b.mir.pogoda = [{ text: "половодье: брода нет, перевоз один", kogda: { ...b.vremya } }];
  assert.deepEqual(mestaVKontse(b, new Rng("м")), []);
  M.bedaShans = 1;
  b.mir.pogoda = [{ text: "лёд сошёл ровно", kogda: { ...b.vremya } }];
  assert.deepEqual(mestaVKontse(b, new Rng("м")), []);
  // ведущий сам (шаг 34 бумажного месяца): зверь у кромки, ям нет — ловчий сам ставит ямы; право «всё ко мне» или без огонька — не ставит
  M.bedaShans = 0; M.vedushchiySam = 1;
  const lovchiy = seat(b, "lovchiy")!.kto!;
  assert.ok(b.kromka.natisk >= 1);
  const sam = mestaVKontse(b, new Rng("м")).map((n) => zapis(b, n));
  assert.deepEqual(sam.map((z) => [z.vidimost, z.reshal, z.metki]), [["skryto", { kto: "chelovek", id: lovchiy }, ["работа", "yamy_na_tropakh", "сам"]]]);
  assert.match(sam[0].text!, /^ловчий \S+ сам ставит работу: ямы на тропах \(кромка\)$/);
  assert.deepEqual(b.mesta.kromka.raboty.map((r) => [r.id, r.kto]), [["yamy_na_tropakh", lovchiy]]);
  assert.deepEqual(mestaVKontse(b, new Rng("м")), [], "работа уже в очереди");
  const c = rovno(startMarka("ледоход"));
  c.ramka.prava.kromka = "vsyo";
  assert.deepEqual(mestaVKontse(c, new Rng("м")), []);
  c.ramka.prava.kromka = "sam"; chelovek(c, seat(c, "lovchiy")!.kto!).slyogDo = cherezMesyatsev(c.vremya, 1);
  assert.deepEqual(mestaVKontse(c, new Rng("м")), []);
});

test("новые борти (И37г1г): порубленные борти ведущий поднимает сам — от весны до межени; ступень приходит, когда сядут пчёлы, — к меженю следующего года", () => {
  const m = rovno(startMarka("ледоход")), bortnik = vedushchiy(m, "borti")!;
  M.vedushchiySam = 1; M.bedaShans = 0; m.kromka.natisk = 0;
  assert.deepEqual(mestaVKontse(m, new Rng("м")), [], "борти исправны — ставить нечего");
  m.mesta.borti.stupen = "zapushcheno";
  const sam = mestaVKontse(m, new Rng("м")).map((n) => zapis(m, n));
  assert.deepEqual(sam.map((z) => [z.reshal, z.gde, z.metki]), [[{ kto: "chelovek", id: bortnik }, "borti", ["работа", "novye_borti", "сам"]]]);
  const r = m.mesta.borti.raboty[0];
  assert.deepEqual([r.id, r.kto, r.derevnya, r.nado >= M.rukiSredneOt && r.nado <= M.rukiSredneDo], ["novye_borti", bortnik, "verkhnyaya", true]);
  // руки деревни делают работу за несколько декад; сделана — ступень не двигается: место ждёт пчёл
  let sdelana: string[] = [];
  for (let i = 0; i < 12 && m.mesta.borti.raboty.length; i++) sdelana = stykRabot(m).flatMap((n) => zapis(m, n).izmenilos.map((x) => x.text));
  assert.ok(sdelana.some((t) => /^место «.+» поднимется позже — к меженю, год 2$/.test(t)), sdelana.join(" | "));
  assert.deepEqual([m.mesta.borti.stupen, m.mesta.borti.raboty, m.mesta.borti.zhdyot?.rabota, m.mesta.borti.zhdyot?.kogda], ["zapushcheno", [], "novye_borti", { god: 2, mesyats: 3, dekada: 1, otrezok: 1 }]);
  // пока место ждёт, ту же работу второй раз не ставят; отдача — прежняя, вполовину
  assert.deepEqual(mestaVKontse(m, new Rng("м")), []);
  assert.equal(potok(m, 3, "myod"), M.myodMesyats * M.otdachaZapushcheno);
  // срок не пришёл — ничего; первый стык декады межени следующего года — пчёлы сели: борти исправны
  m.vremya = { god: 2, mesyats: 2, dekada: 3, otrezok: 1 };
  assert.deepEqual([stykRabot(m), m.mesta.borti.stupen], [[], "zapushcheno"]);
  m.vremya = { god: 2, mesyats: 3, dekada: 1, otrezok: 1 };
  const seli = stykRabot(m).map((n) => zapis(m, n));
  assert.deepEqual(seli.map((z) => [z.vidimost, z.gde, z.metki, z.izmenilos.length]), [["na_vidu", "borti", ["работа", "novye_borti", "прижилось"], 1]]);
  assert.match(seli[0].text!, /^новые борти \(.+\): прижилось$/);
  assert.deepEqual([m.mesta.borti.stupen, m.mesta.borti.zhdyot, potok(m, 3, "myod")], ["ispravno", undefined, M.myodMesyats]);
  // не сезон — бортник работу не ставит; ручка срока действует сразу: ноль лет — к ближайшему меженю
  const b = rovno(startMarka("ледоход"));
  b.kromka.natisk = 0; b.mesta.borti.stupen = "zapushcheno"; vMesyats(b, 7);
  assert.deepEqual(mestaVKontse(b, new Rng("м")).map((n) => zapis(b, n).metki).filter((x) => x.includes("novye_borti")), []);
  M.rabotaPrizhivyotsyaLet = 0; vMesyats(b, 1);
  rabotaSdelana(b, "borti", postavitRabotu(b, "novye_borti", { velel: 1 }).r, 1);
  assert.deepEqual(b.mesta.borti.zhdyot?.kogda, { god: 1, mesyats: 3, dekada: 1, otrezok: 1 });
  // сделана уже в межень — срок считается от первого её месяца: через год, а не через год и месяц
  M.rabotaPrizhivyotsyaLet = 1; vMesyats(b, 4);
  rabotaSdelana(b, "borti", postavitRabotu(b, "novye_borti", { velel: 1 }).r, 1);
  assert.deepEqual(b.mesta.borti.zhdyot?.kogda, { god: 2, mesyats: 3, dekada: 1, otrezok: 1 });
  // мастер при своём месте ставит работу по своей ручке шанса, а не по общей
  const c = rovno(startMarka("ледоход"));
  c.kromka.natisk = 0; c.mesta.borti.stupen = "zapushcheno"; M.vedushchiySam = 1; M.masterSam = 0;
  assert.deepEqual(mestaVKontse(c, new Rng("м")), []);
});

// ---------- работы по слову Сенешаля (И37г1д) ----------
test("Сенешаль велит работу: любая работа из списка встаёт в очередь места с пометой; что поставить нельзя — в заметки", () => {
  const m = rovno(startMarka("ледоход")), zametki: string[] = [];
  m.mesta.borti.stupen = "zapushcheno";
  const n = veletRaboty(m, [{ id: "novye_borti" }, { id: "tyn_derevni", derevnya: "verkhnyaya" }, { id: "novye_borti" }, { id: "net_takoy" }], "sobranie", zametki)!, z = zapis(m, n);
  assert.deepEqual([z.chto, z.reshal, z.vidimost, z.gde, z.metki], [{ rod: "bez_kartochki", vid: VID_VELEL }, { kto: "igrok" }, "na_vidu", "zamok", ["работа", METKA_VELEL, "novye_borti", "tyn_derevni"]]);
  assert.match(z.text!, /^Сенешаль велел на собрании: новые борти \(.+\); тын у деревни \(.+\)$/);
  assert.deepEqual([m.mesta.borti.raboty.map((r) => [r.id, r.seneschal, r.velel]), m.mesta.verkhnyaya.raboty.map((r) => [r.id, r.seneschal, r.derevnya])],
    [[["novye_borti", true, n]], [["tyn_derevni", true, "verkhnyaya"]]]);
  assert.deepEqual(zametki, ["работы по слову Сенешаля: названа дважды", "работы по слову Сенешаля: работы «net_takoy» в списке работ нет"]);
  // второй раз ту же работу не ставят; место ждёт её плода или выше не поднять — тоже
  assert.equal(veletRaboty(m, [{ id: "novye_borti" }], "osmotr", zametki), null);
  assert.match(zametki.at(-1)!, /работа «новые борти» уже в очереди места/);
  rabotaSdelana(m, "borti", m.mesta.borti.raboty[0], n);
  assert.match(nelzyaVelet(m, { id: "novye_borti" })!, /сделана: место «.+» ждёт своего срока/);
  m.mesta.melnitsa.stupen = "krepko";
  assert.match(nelzyaVelet(m, { id: "plotina" })!, /выше не поднять/);
  // на месте, в «Осмотре работ», — та же запись, место — то, где работа
  m.mesta.perevoz.stupen = "zapushcheno";
  const osmotr = zapis(m, veletRaboty(m, [{ id: "lodka_i_kanat" }], "osmotr", zametki)!);
  assert.deepEqual([osmotr.gde, /^Сенешаль велел на месте: лодка и канат перевозу/.test(osmotr.text!)], ["perevoz", true]);
});

test("вопрос о руках: наряд стоит «всё ко мне» — ведущий не молчит, а спрашивает на собрании; «дай» ставит работу, отказ держится год", () => {
  const m = rovno(startMarka("ледоход")), bortnik = vedushchiy(m, "borti")!;
  M.vedushchiySam = 0; M.bedaShans = 0; m.kromka.natisk = 0; m.mesta.borti.stupen = "zapushcheno"; m.ramka.prava.naryad = "vsyo";
  assert.deepEqual([mestaVKontse(m, new Rng("м")), m.mesta.borti.raboty, m.ramka.prosyatRuk], [[], [], [{ kto: bortnik, rabota: "novye_borti", pravo: "naryad" }]]);
  mestaVKontse(m, new Rng("м"));
  assert.equal(m.ramka.prosyatRuk!.length, 1, "о той же работе дважды не просит");
  const voprosy = voprosyRuk(m);
  assert.deepEqual([voprosy.map((v) => [v.kto, v.rabota.id, v.mesto, v.pravo.id]), m.ramka.prosyatRuk], [[[bortnik, "novye_borti", "borti", "naryad"]], undefined]);
  // автомат людей даёт: работа серебра не просит
  assert.equal(sovetAvtomata().voprosRuk(m, { nMesyatsa: 1, ...m.vremya }, voprosy[0]), "day");
  const otkaz = otvetitORukakh(m, voprosy[0], "ne_dam"), zo = zapis(m, otkaz.zapis);
  assert.match(zo.text!, /^вопрос права: \S+ просит людей на работу «новые борти» \(.+\) — право «наряд мужиков на работы» стоит «всё ко мне»\. Сенешаль: не дам$/);
  assert.deepEqual([zo.metki, zo.vidimost, m.mesta.borti.raboty, m.ramka.otkazanoRuk!.map((x) => x.rabota)], [["вопрос права", "руки", "novye_borti"], "na_vidu", [], ["novye_borti"]]);
  // отказ держится marka.otkazRukMesyatsev месяцев: раньше он не спросит
  mestaVKontse(m, new Rng("м"));
  assert.equal(m.ramka.prosyatRuk, undefined);
  m.vremya = cherezMesyatsev(m.vremya, M.otkazRukMesyatsev);
  mestaVKontse(m, new Rng("м"));
  const snova = voprosyRuk(m);
  assert.equal(snova.length, 1);
  const dal = zapis(m, otvetitORukakh(m, snova[0], "day").zapis);
  assert.deepEqual([dal.metki, m.mesta.borti.raboty.map((r) => [r.id, r.seneschal, r.kto])], [["вопрос права", "руки", "novye_borti", METKA_VELEL], [["novye_borti", true, bortnik]]]);
  assert.ok(dal.izmenilos.some((x) => /Сенешаль дал людей/.test(x.text)));
  // работа уже в очереди — спрашивать не о чем
  m.ramka.prosyatRuk = [{ kto: bortnik, rabota: "novye_borti", pravo: "naryad" }];
  assert.deepEqual(voprosyRuk(m), []);
});

test("автомат велит работу: веху — по смете, из казны, а из кошеля — когда веха больше не ждёт; починку — если уплата сходится и с её сметой; устройство — из излишка", () => {
  const m = rovno(startMarka("ледоход")), kh = m.khozyaystvo, bortnik = vedushchiy(m, "borti")!, podat = zheton(m, "podat");
  const bogato = (): void => { kh.serebro = 5000; }, bedno = (): void => { kh.serebro = 0; };
  m.mesta.chasovnya.stupen = "krepko"; m.mesta.zamok.stupen = "krepko"; kh.spryatano = []; m.koshel = 0;
  // тын у верхней стоит: укрытие деревни автомат велит раньше починки — это правило проверяет test/marka-davleniya.test.ts
  m.kromka.ukrytie.verkhnyaya = "tyn";
  // смета известна до веления, в границах «траты» и «большой траты», и не меняется; работа без серебра — ноль
  const plotina = smeta(m, "plotina"), ostrog = smeta(m, "ostrog");
  assert.ok(plotina >= M.trataOt && plotina <= M.trataDo && ostrog >= M.bolshayaTrataOt && ostrog <= M.bolshayaTrataDo);
  assert.deepEqual([smeta(m, "plotina"), smeta(m, "ostrog"), smeta(m, "novye_borti")], [plotina, ostrog, 0]);
  // казна пуста: работу за серебро не велит; что серебра не просит и ведущий поставит сам — не трогает
  bedno();
  assert.deepEqual([uplataSTratoy(m, plotina), uplataSTratoy(m, 0), rabotyAvtomata(m)], [false, true, []]);
  m.mesta.borti.stupen = "zapushcheno";
  assert.deepEqual(rabotyAvtomata(m), [], "бортник в силе — поставит сам");
  chelovek(m, bortnik).slyogDo = cherezMesyatsev(m.vremya, 2);
  assert.deepEqual(rabotyAvtomata(m), [{ id: "novye_borti" }], "слёг — без огонька: велит Сенешаль");
  delete chelovek(m, bortnik).slyogDo;
  // починка за серебро: велит, когда уплата сходится и с её сметой — по смете, а не по верху
  m.mesta.melnitsa.stupen = "zapushcheno";
  assert.deepEqual(rabotyAvtomata(m), []);
  kh.myod = kh.vosk = kh.shkury = kh.lesnoe = 0; m.kromka.dolgKazny = 0;
  const nado = platyozhNado(m);
  kh.serebro = nado + plotina;
  assert.deepEqual([uplataSTratoy(m, plotina), uplataSTratoy(m, plotina + 1), rabotyAvtomata(m)], [true, false, [{ id: "plotina" }]]);
  assert.equal(kh.serebro, nado + plotina, "примерка траты казну не трогает");
  // веха испытания — острог — в две работы (И37г1з): сперва лес, он серебра не просит; стену велят, когда лес вывезен
  m.mesta.zamok.stupen = "ispravno"; m.mesta.melnitsa.stupen = "ispravno"; m.mesta.borti.stupen = "ispravno";
  assert.deepEqual(rabotyAvtomata(m), [{ id: "les_na_ostrog" }]);
  m.mesta.zamok.novoe.push("лес на острог");
  // казна даёт, сколько может, чтобы уплата сходилась; кошель — последний резерв: до последнего года испытания веха ждёт казну
  const nado2 = platyozhNado(m), mezhen = GOD.lastIndexOf("mezhen") + 1;
  kh.serebro = nado2 + 5; m.koshel = ostrog - 5;
  assert.equal(kaznaNaVekhu(m, ostrog), 5);
  assert.deepEqual([vekhaNeZhdyot(m, workDef("ostrog")), rabotyAvtomata(m)], [false, []], "год не последний");
  // срок вех — приговор по санному пути последнего года (И37г1и): из кошеля — с последнего месяца, с которого работа ещё успевает.
  // Храму до приговора остаются ледоход и торг, за один торг он не встанет — ледоход; стене — межень и торг: второй месяц межени
  M.ispytanieLet = m.vremya.god;
  const stena = workDef("ostrog"), khram = workDef("chasovnya_v_khram");
  assert.deepEqual([MESYATS_PRIGOVORA, uspeetKPrigovoru(khram, 1), uspeetKPrigovoru(khram, 2), uspeetKPrigovoru(stena, mezhen), uspeetKPrigovoru(stena, mezhen + 1)], [8, true, false, true, false]);
  assert.deepEqual([vekhaNeZhdyot(m, stena), vekhaNeZhdyot(m, khram), rabotyAvtomata(m)], [false, true, []], "стена ещё ждёт казну");
  vMesyats(m, mezhen - 1);
  assert.equal(vekhaNeZhdyot(m, stena), false, "с первого месяца межени стена ещё успеет и через месяц");
  // к приговору уже не успеть — кошель на веху не тратят; работе в очереди считают то, что ей осталось
  vMesyats(m, GOD.indexOf("torg") + 1);
  assert.deepEqual([vekhaNeZhdyot(m, stena), vekhaNeZhdyot(m, stena, M.rabotaRukDo * 3), vekhaNeZhdyot(m, khram)], [false, true, false]);
  vMesyats(m, mezhen);
  kh.serebro = platyozhNado(m) + 5;
  assert.deepEqual([vekhaNeZhdyot(m, workDef("ostrog")), kaznaNaVekhu(m, ostrog)], [true, 5]);
  m.koshel = ostrog - 6;
  assert.deepEqual(rabotyAvtomata(m), [], "кошеля не хватает");
  m.koshel = ostrog - 5;
  assert.deepEqual(rabotyAvtomata(m), [{ id: "ostrog", izSvoego: ostrog - 5 }]);
  bogato();
  assert.deepEqual([kaznaNaVekhu(m, ostrog), rabotyAvtomata(m)], [ostrog, [{ id: "ostrog" }]]);
  // стена велена из казны, а казна опустела: когда ждать нельзя, автомат доплачивает работе в очереди
  veletRaboty(m, [{ id: "ostrog" }], "sobranie", []);
  kh.serebro = platyozhNado(m) + 5; m.koshel = ostrog;
  assert.deepEqual(rabotyAvtomata(m), [{ id: "ostrog", izSvoego: ostrog - 5 }]);
  const doplata = zapis(m, veletRaboty(m, rabotyAvtomata(m), "sobranie", [])!);
  assert.deepEqual([doplata.chto, m.koshel, m.mesta.zamok.raboty[0].izSvoego, m.mesta.zamok.raboty.length], [{ rod: "bez_kartochki", vid: VID_DOPLATIL }, 5, ostrog - 5, 1]);
  assert.equal(doplata.text, `Сенешаль доплатил из своего на работу «острог — ступень замка»: ${ostrog - 5} мон.`);
  assert.deepEqual(rabotyAvtomata(m), [], "доплачено — больше не просит");
  m.mesta.zamok.raboty = []; m.mesta.zamok.novoe = []; vMesyats(m, 1); M.ispytanieLet = 3; bogato();
  // храм — при жреце; прочее «→ крепко» ждёт подати
  m.mesta.zamok.stupen = "krepko"; m.mesta.chasovnya.stupen = "ispravno"; m.storony.khram = null; m.sovet = m.sovet.filter((x) => x.post !== "zhrets");
  assert.deepEqual(rabotyAvtomata(m), []);
  // подать уплачена сполна — устройство, но только из излишка: серебра хватит и на смету, и на урок будущего года
  podat.sostoyanie = "zakryt";
  assert.equal(izlishek(m, plotina), true);
  const ustroystvo = rabotyAvtomata(m);
  assert.equal(ustroystvo.length, 1);
  assert.ok(workDef(ustroystvo[0].id).dayot.stupen && !workDef(ustroystvo[0].id).dayot.tolkoPochinka && m.mesta[workDef(ustroystvo[0].id).mesto].stupen === "ispravno");
  const urok = kh.urok;
  kh.urok = 100000;
  assert.deepEqual([izlishek(m, plotina), izlishek(m, 0), rabotyAvtomata(m)], [false, false, []], "серебро есть, а урок будущего года не сходится — излишка нет");
  kh.urok = urok; kh.serebro = plotina - 1;
  assert.equal(izlishek(m, plotina), false, "на саму трату серебра в казне нет");
  bogato(); podat.nedoimka = 10;
  assert.deepEqual(rabotyAvtomata(m), [], "недоимка в книгу — подать не уплачена");
  // расчистку пашни автомат велит, только если рук страды хватит и на новую просьбу
  delete podat.nedoimka; m.mesta.melnitsa.stupen = "krepko";
  const svobodno = Math.min(...(["nizhnyaya", "verkhnyaya"] as const).map((d) => rukiDerevni(m, d, { god: 2, mesyats: 2 }).svobodnykh));
  M.pashnyaKrepkoRuk = svobodno;
  assert.deepEqual([rukKhvatitNaPashnyu(m), rabotyAvtomata(m)], [false, []]);
  M.pashnyaKrepkoRuk = svobodno - 1;
  assert.deepEqual([rukKhvatitNaPashnyu(m), rabotyAvtomata(m)], [true, [{ id: "raschistka_pashni" }]]);
  // на собрании автомат велит в ответе рамки
  podat.sostoyanie = "lezhit"; m.mesta.zamok.stupen = "ispravno";
  assert.deepEqual(sovetAvtomata().ramka(m, { nMesyatsa: 1, ...m.vremya }, { repliki: [], mozhnoSdvinut: [] }).raboty, [{ id: "les_na_ostrog" }]);
});

test("веха из своего: кошель платит при велении, казна — остаток сметы; не веха и сверх сметы — в заметки; новые борти — только починка", () => {
  const m = rovno(startMarka("ледоход")), kh = m.khozyaystvo, zametki: string[] = [], tsena_ = smeta(m, "ostrog");
  m.koshel = 100; kh.serebro = 200; kh.spryatano = []; vMesyats(m, 7);
  // стену без леса не велят: причина — в заметки
  assert.equal(veletRaboty(m, [{ id: "ostrog", izSvoego: 20 }], "sobranie", zametki), null);
  assert.match(zametki.splice(0).join(" | "), /работе «острог — ступень замка» прежде нужно: лес на острог/);
  m.mesta.zamok.novoe.push("лес на острог");
  const n = veletRaboty(m, [{ id: "ostrog", izSvoego: 20 }, { id: "plotina", izSvoego: 5 }], "sobranie", zametki)!, z = zapis(m, n), r = m.mesta.zamok.raboty[0];
  assert.deepEqual([m.koshel, r.smeta, r.izSvoego, m.mesta.melnitsa.raboty[0].izSvoego, z.metki.includes(METKA_IZ_SVOEGO)], [80, tsena_, 20, undefined, true]);
  assert.ok(z.izmenilos.some((x) => x.text === `работа «острог — ступень замка» — в очереди места «замок»: Сенешаль велел; смета — ${tsena_} мон.`), z.izmenilos.map((x) => x.text).join(" | "));
  assert.ok(z.izmenilos.some((x) => x.stroka === 32 && x.text === "кошель Сенешаля: из своего 20 мон. на «острог — ступень замка»; осталось 80"));
  assert.match(zametki.join(" | "), /из своего на «плотина» — 0 мон\.: доплата — только на вехи испытания/);
  // работа начата — казна платит смету за вычетом доплаченного
  stykRabot(m);
  assert.deepEqual([r.oplacheno, kh.serebro], [true, 200 - (tsena_ - 20) - smeta(m, "plotina")]);
  // стена идёт руками деревень и челяди — поровну, не больше marka.rabotaRukDo; эти руки у деревень заняты
  assert.deepEqual([r.derevnya, r.ruk, Object.keys(r.rukPo!).sort()], [undefined, M.rabotaRukDo, ["chelyad", "nizhnyaya", "verkhnyaya"]]);
  assert.ok(Object.values(r.rukPo!).every((x) => x === M.rabotaRukDo / 3), JSON.stringify(r.rukPo));
  // сделана — ступень замку, лес ушёл в стену
  r.sdelano = r.nado;
  stykRabot(m);
  assert.deepEqual([m.mesta.zamok.stupen, m.mesta.zamok.novoe, m.mesta.zamok.raboty], ["krepko", [], []]);
  // новые борти исправным бортям не велят; место ждало пчёл, а уже исправно — выше не поднимается
  assert.match(nelzyaVelet(m, { id: "novye_borti" })!, /работа «новые борти» — только починка: место «.+» исправно/);
  const b = rovno(startMarka("ледоход"));
  b.mesta.borti.zhdyot = { rabota: "novye_borti", kogda: { ...b.vremya }, s: 1 };
  stykRabot(b);
  assert.deepEqual([b.mesta.borti.stupen, b.mesta.borti.zhdyot], ["ispravno", undefined]);
});

test("крепкая пашня просит больше рук в сев и жатву: свободных меньше; занять людей — недосмотр", () => {
  const m = rovno(startMarka("ледоход"));
  vMesyats(m, 2);
  const bylo = rukiDerevni(m, "nizhnyaya").svobodnykh;
  m.mesta.pashnya.stupen = "krepko";
  assert.equal(rukiDerevni(m, "nizhnyaya").svobodnykh, Math.max(0, bylo - M.pashnyaKrepkoRuk));
  vMesyats(m, 3);
  assert.equal(rukiDerevni(m, "nizhnyaya").svobodnykh, rukiDerevni(rovno(startMarka("ледоход")), "nizhnyaya", { god: 1, mesyats: 3 }).svobodnykh, "в межень пашня рук не просит");
  // просьба больше, чем свободных рук, — пашня не получила своего
  vMesyats(m, 2); M.pashnyaKrepkoRuk = bylo + 1; M.vedushchiySam = 0; M.masterSam = 0; M.bedaShans = 0; M.nedosmotrVniz = 1;
  assert.equal(rukiDerevni(m, "nizhnyaya").nekhvatka, 1);
  const zapisi = mestaVKontse(m, new Rng("м")).map((n) => zapis(m, n).text);
  assert.ok(zapisi.some((t) => /пашня.*не получило, что просит, — руки в сев и жатву/.test(t!)), zapisi.join(" | "));
  assert.equal(m.mesta.pashnya.stupen, "ispravno", "сев — пора в один месяц: к её концу недосмотр опустил пашню");
});

test("очередь не стоит: первая работа места ждёт сезона — руки берёт следующая, что может идти; на месте одна работа разом", () => {
  const m = rovno(startMarka("ледоход")), kh = m.khozyaystvo;
  kh.serebro = 500; vMesyats(m, 1);
  // плотина — по малой воде: в ледоход не сезон; жернов идёт в любой месяц вне страды, был бы мельник
  assert.deepEqual(workDef("plotina").sezon, ["mezhen", "torg"]);
  postavitRabotu(m, "plotina", { velel: 1 }); postavitRabotu(m, "zhernov", { velel: 1 });
  const zapisi = stykRabot(m).map((n) => zapis(m, n).text);
  assert.deepEqual(zapisi.map((t) => t!.replace(/ — рук \d+$/, "")), ["работа стоит: плотина (мельница у залома) — не сезон", "работа начата: жернов (мельница у залома)"]);
  assert.deepEqual(byloRanshe(m, { metka: METKA_V_OBKHOD }).map((z) => z.metki), [["работа", "zhernov", METKA_V_OBKHOD]]);
  const [plotina, zhernov] = m.mesta.melnitsa.raboty;
  assert.deepEqual([plotina.stoit, plotina.sdelano, zhernov.stoit, zhernov.sdelano > 0, zhernov.ruk! > 0], ["не сезон", 0, undefined, true, true]);
  // причина та же — второй раз не пишется; обе могут идти — идёт первая, вторая ждёт без записи
  assert.equal(stykRabot(m).filter((n) => /стоит/.test(zapis(m, n).text!)).length, 0);
  const b = rovno(startMarka("ледоход"));
  b.khozyaystvo.serebro = 500; vMesyats(b, 7);
  postavitRabotu(b, "plotina", { velel: 1 }); postavitRabotu(b, "zhernov", { velel: 1 });
  stykRabot(b);
  assert.deepEqual(b.mesta.melnitsa.raboty.map((r) => [r.id, !!r.nachata, r.stoit]), [["plotina", true, undefined], ["zhernov", false, undefined]]);
});

test("работы в файле выборов: «работа:» на собрании, «осмотр D:» в деле «Осмотр работ» — и при пустой очереди, «руки:» — ответ на вопрос о руках", () => {
  const fayl = "месяц 1\nплан: - | Осмотр работ: мельница | -\nработа: тын у деревни = верхняя\nосмотр 2: плотина\nруки: новые борти = не дам\n";
  const v = razobratVybory(fayl), mes = v.mesyatsy[1];
  assert.deepEqual([v.oshibki, mes.ramka.map((x) => [x.klyuch, x.chto]), mes.osmotr![2].chto, mes.ruki!.map((x) => [x.epizod, x.variant])],
    [[], [["работа", "тын у деревни = верхняя"]], "плотина", [["новые борти", "не дам"]]]);
  const m = startMarka("ледоход"), bortnik = vedushchiy(m, "borti")!;
  m.ramka.prosyatRuk = [{ kto: bortnik, rabota: "novye_borti", pravo: "naryad" }]; m.mesta.borti.stupen = "zapushcheno";
  const ig = poFaylu(v, avtomat("ледоход")), k = provestiMesyats(m, ig);
  // собрание: отказ в руках и веление — своими записями; тын встал в очередь верхней деревни
  assert.deepEqual([k.sobranie.ruki!.map((x) => [x.v.rabota.id, x.otvet]), zapis(m, k.sobranie.raboty!).text], [[["novye_borti", "ne_dam"]], "Сенешаль велел на собрании: тын у деревни (верхняя деревня у опушки)"]);
  assert.ok(byloRanshe(m, { vid: VID_VOPROS_RUK }).length === 1 && m.ramka.otkazanoRuk!.length === 1);
  // «Осмотр работ» с названным местом ставится и при пустой очереди; на месте велена плотина
  const dek = k.dekady[1];
  assert.deepEqual([dek.plan.delo, dek.plan.mesto, zapis(m, dek.osmotr!).text, zapis(m, dek.osmotr!).gde], ["osmotr_rabot", "melnitsa", "Сенешаль велел на месте: плотина (мельница у залома)", "melnitsa"]);
  assert.ok([...m.mesta.melnitsa.raboty, ...byloRanshe(m, { metka: "plotina" })].length >= 1);
  const text = mesyatsTekstom(m, k, "igrok");
  for (const frag of ["Сенешаль: не дам", "Сенешаль велел на собрании: тын у деревни", "Сенешаль велел на месте: плотина"]) assert.ok(text.includes(frag), frag);
  assert.ok(mesyatsTekstom(m, k, "dizayner").includes("Сенешаль велел"));
  // работа не на месте дела — в заметки, не в очередь
  const m2 = startMarka("ледоход"), ig2 = poFaylu(razobratVybory("месяц 1\nплан: Осмотр работ: мельница\nосмотр 1: новые борти, нет такой\n"), avtomat("ледоход")), k2 = provestiMesyats(m2, ig2);
  assert.deepEqual([k2.dekady[0].osmotr, m2.mesta.borti.raboty], [undefined, []]);
  assert.ok(k2.zametki.some((t) => /не на месте дела/.test(t)) && k2.zametki.some((t) => /работы «нет такой» в списке работ нет/.test(t)), k2.zametki.join(" | "));
});

// ---------- запас по правде и по докладу ----------
test("доклад ключника: правда минус спрятанное, с пристрастием; «Книги и счёт» показывают закрома по книге — и пристрастие узнаётся", () => {
  const m = rovno(startMarka("ледоход")), kh = m.khozyaystvo, klyuchnik = seat(m, "klyuchnik")!.kto!;
  vMesyats(m, 1, 3);
  const golos = portretOf(m, klyuchnik).voice;
  // без пристрастия о запасах ключник называет запас как есть
  if (golos.bias !== "preumenshaet" && golos.bias !== "sgushchaet" && golos.bias !== "priukrashivaet" && golos.bias !== "pryachet" && !golos.poTeme.some((x) => x.tema === "zapasy")) {
    assert.equal(zapasPoKlyuchniku(m, "khleb"), poDokladu(m, "khleb"));
  }
  // «Копейка к копейке» — преуменьшает: запас в докладе меньше, чем есть
  datChertu(m, klyuchnik, "kopeyka_k_kopeyke");
  const bias = portretOf(m, klyuchnik).voice, sgushchaet = bias.poTeme.find((x) => x.tema === "zapasy")?.bias ?? bias.bias;
  assert.ok(sgushchaet === "preumenshaet" || sgushchaet === "sgushchaet", `ключник с «Копейкой к копейке» называет запас меньше: ${sgushchaet}`);
  kh.khleb = 200;
  assert.equal(zapasPoKlyuchniku(m, "khleb"), 200 * (1 - M.dokladZapasDolya));
  // спрятанное от Сенешаля в доклад не идёт
  kh.spryatano.push({ chto: "khleb", skolko: 40, kem: klyuchnik });
  assert.equal(zapasPoKlyuchniku(m, "khleb"), 160 * (1 - M.dokladZapasDolya));
  // запись месяца — и строка ключника в докладе: числом и словом, с искажением у следа
  M.korchmaMesyats = 0;
  const khr = khozyaystvoMesyatsa(m), stroka = dokladKlyuchnika(m)!;
  assert.equal(stroka.zapis, khr.zapis);
  assert.match(stroka.text, /^запасы: хлеба \d+ пуд\. — «(хватит|впритык|не хватит)»; сена \d+ воз\. — «(хватит|впритык|не хватит)»; серебра \d+ мон\./);
  assert.deepEqual(stroka.iskazhenie, { chto: "poteryal", detal: "запас назвал меньше, чем есть" });
  assert.match(stroka.pravda!, /назвал меньше, чем есть: хлеба \d+ пуд\., сена \d+ воз\.; в закромах по правде: хлеб \d+ пуд\./);
  // книга с докладом расходится — у писаря лёг след «ведомость»
  const sled = m.sledy.find((s) => s.text === "книга и доклад ключника о запасах расходятся")!;
  assert.deepEqual([sled.kanal, sled.zapis, sled.o, sled.nositel.kto, sled.istochnik], ["vedomost", khr.zapis, klyuchnik, seat(m, "pisar")!.kto, "khozyaystvo"]);
  // доклады конца месяца: строка ключника — сверх счёта пересказа
  const d = dolozhit(m).doklady.find((x) => x.kto === klyuchnik)!;
  assert.equal(d.stroki.at(-1)!.text, stroka.text);
  assert.deepEqual(vskrytPristrastiya(m).filter((x) => x.kto === klyuchnik), [], "одного доклада мало: сверять не с чем");
  // «Книги и счёт»: закрома по книге — ясный след о той же записи; доклад с ним расходится — пристрастие вскрыто
  const kniga = sveritZapasy(m)!;
  assert.deepEqual([kniga.zapis, kniga.yasnost, !!kniga.doshyol, kniga.iskazhenie], [khr.zapis, "yasno", true, undefined]);
  assert.match(kniga.text, /^закрома по книге: хлеба \d+ пуд\., сена \d+ воз\., серебра \d+ мон\.$/);
  assert.deepEqual(vskrytPristrastiya(m).filter((x) => x.kto === klyuchnik).map((x) => x.pristrastie), [sgushchaet]);
  // записи хозяйства ещё не было — сверять не с чем
  assert.equal(sveritZapasy(startMarka("лес")), null);
});

// ---------- новый слой в часах месяца ----------
test("часы месяца: погода и вести — в заставке; работы — на стыке декад; места и запись хозяйства — в конце месяца; с новым годом — жетоны календаря", () => {
  const m = startMarka("ледоход"), igrok = avtomat("ледоход"), khroniki = [];
  for (let i = 0; i < 12; i++) {
    const k = provestiMesyats(m, igrok);
    khroniki.push(k);
    assert.ok(k.khozyaystvo && zapis(m, k.khozyaystvo.zapis).kogda.mesyats === k.mesyats, `месяц ${k.mesyats}: записи хозяйства нет`);
    assert.ok(zapis(m, k.styk[0]).izmenilos.some((x) => x.stroka === 27 && x.text.startsWith("Погода: ")), `месяц ${k.mesyats}: погоды в заставке нет`);
  }
  // одна запись хозяйства на месяц; урожай к концу года решён; хлеб нови лёг в закрома
  assert.equal(byloRanshe(m, { vid: VID_KHOZYAYSTVO }).length, 12);
  assert.ok(khroniki[4].khozyaystvo!.prikhod.some((x) => x.id === "obrok_khleb") && khroniki[2].khozyaystvo!.prikhod.some((x) => x.id === "obrok_seno"));
  assert.ok(!khroniki[0].khozyaystvo!.prikhod.some((x) => x.id === "obrok_khleb"));
  // подать: срок вышел на торгу — закрыта или сорвана с остатком, а не лежит
  assert.ok(["zakryt", "sorvan"].includes(m.zhetony.find((z) => z.vid === "podat" && z.srok.god === 1)!.sostoyanie));
  // новый год: время — ледоход второго года, календарь положил жетоны года
  assert.deepEqual([m.vremya.god, m.vremya.mesyats], [2, 1]);
  const novye = m.zhetony.filter((z) => z.srok.god === 2 && z.polozhil === "kalendar");
  assert.deepEqual(novye.map((z) => z.vid).sort(), m.khozyaystvo.rost > 0 ? ["lyudi_k_smotru", "podat", "rost_zaimodavtsu"] : ["lyudi_k_smotru", "podat"]);
  assert.ok(novye.every(zhetonLezhit));
  assert.match(m.zhurnal.find((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === "novyy_god")!.text!, /^год 2: календарь кладёт жетоны года$/);
  // текст: игрок видит приход и расход и строку ключника; дизайнер — ещё и правду
  const igroku = mesyatsTekstom(m, khroniki[4], "igrok"), dizayneru = mesyatsTekstom(m, khroniki[4], "dizayner");
  assert.match(igroku, /\n {2}Погода: /);
  assert.match(igroku, /\n {2}Хозяйство за месяц: приход — оброк хлебом — \d+ пуд\./);
  assert.match(igroku, /\n {6}— запасы: хлеба \d+ пуд\. — «/);
  assert.ok(!igroku.includes("ХОЗЯЙСТВО И МЕСТА") && !/зап\. \d+/.test(igroku));
  assert.match(dizayneru, /\nХОЗЯЙСТВО И МЕСТА\n {2}по правде: хлеба — /);
  assert.match(dizayneru, /\[khozyaystvo\]/);
});

// ---------- ответы автора на вопросы И37г1 (И37г1а; srez.md, 29) ----------
test("малая недоимка подати — в книгу, а не срыв: долг с прибавкой переходит в урок следующего года; авторитет −1, расположение палаты вниз", () => {
  const novaya = (serebro: number): Marka => {
    const m = rovno(startMarka("ледоход")), kh = m.khozyaystvo;
    vMesyats(m, 7, 3);
    for (const z of m.zhetony) if (z.vid !== "podat") z.sostoyanie = "zakryt";
    kh.serebro = serebro; kh.myod = kh.vosk = kh.shkury = kh.lesnoe = 0;
    return m;
  };
  // не хватило сорока монет из пятисот — меньше десятой доли урока
  const a = novaya(460), podat = zheton(a, "podat"), avt = a.avtoritet, slava = a.slava.slovo, raspolozhenie = a.sily.svetlost.shkaly.raspolozhenie;
  const z = zapis(a, stykZhetonov(a, new Rng("т")).zapisi[0]), text = z.izmenilos.map((x) => x.text).join(" | "), dolg = Math.ceil(40 * (1 + M.nedoimkaPribavka));
  assert.equal(z.text, "срок вышел: жетон «подать» — недоимка в книгу");
  assert.match(text, /жетон «подать» — недоимка в книгу: отдано серебром 460 мон\.; не хватило 40 мон\./);
  assert.match(text, new RegExp(`в урок следующего года — ${dolg} мон\\.`));
  assert.deepEqual([podat.sostoyanie, podat.nedoimka, sostoyanieSlovo(podat), a.khozyaystvo.serebro, a.khozyaystvo.nedoimka], ["zakryt", 40, "недоимка в книгу", 0, dolg]);
  assert.deepEqual([a.avtoritet, a.slava.slovo, a.sily.svetlost.dolgi.at(-1)!.monet, z.metki.includes("удар по испытанию")], [avt - M.avtNedoimka, slava, dolg, false]);
  assert.notEqual(a.sily.svetlost.shkaly.raspolozhenie, raspolozhenie);
  // новый год: недоимка с прибавкой — в уроке подати
  for (let mes = 8; mes <= 12; mes++) { a.vremya = { god: 1, mesyats: mes, dekada: 1, otrezok: 1 }; provestiMesyats(a, avtomat("ледоход")); }
  const vtoraya = zheton(a, "podat");
  assert.deepEqual([a.vremya.god, vtoraya.srok.god, vtoraya.nado!.monet, vtoraya.dolgVKnige, a.khozyaystvo.nedoimka], [2, 2, 500 + dolg, dolg, undefined]);
  // вторая недоимка подряд — срыв, каким бы малым ни был остаток (ответ автора на вопрос И37г1а, 3)
  a.vremya = { god: 2, mesyats: 7, dekada: 3, otrezok: 3 };
  for (const x of a.zhetony) if (x !== vtoraya) x.sostoyanie = "zakryt";
  a.khozyaystvo.serebro = 500 + dolg - 5; a.khozyaystvo.myod = a.khozyaystvo.vosk = a.khozyaystvo.shkury = a.khozyaystvo.lesnoe = 0; a.kromka.dolgKazny = 0;
  delete a.khozyaystvo.podatVklad; delete a.khozyaystvo.podatZerno; delete vtoraya.poKartochke;
  const snova = zapis(a, stykZhetonov(a, new Rng("т")).zapisi[0]);
  assert.deepEqual([snova.text, vtoraya.sostoyanie, a.khozyaystvo.nedoimka], ["срок вышел: жетон «подать» сорван", "sorvan", undefined]);
  assert.match(snova.izmenilos.map((x) => x.text).join(" | "), /не хватило 5 мон\./);
  // больше десятой доли — настоящий срыв, как раньше
  const b = novaya(440), avtB = b.avtoritet;
  const sryv = zapis(b, stykZhetonov(b, new Rng("т")).zapisi[0]);
  assert.deepEqual([sryv.text, zheton(b, "podat").sostoyanie, b.avtoritet, b.khozyaystvo.nedoimka, sryv.metki.includes("удар по испытанию")],
    ["срок вышел: жетон «подать» сорван", "sorvan", avtB - M.avtSryvBolshoe, undefined, true]);
  // доля — ручка
  M.malayaNedoimka = 0.2;
  const c = novaya(440);
  assert.equal(zapis(c, stykZhetonov(c, new Rng("т")).zapisi[0]).text, "срок вышел: жетон «подать» — недоимка в книгу");
});

test("кошель Сенешаля — строка описи 32: сбережения на старте по происхождению, малая прибавка в месяц; автомат бережёт серебро, пока уплата не сходится", () => {
  const poProiskhozhdeniyu: Record<string, number> = { sluzhily_rod: M.koshelSluzhilyRod, vtoroy_syn: M.koshelVtoroySyn, khramovy_vyuchenik: M.koshelKhramovyVyuchenik, iz_vadely: M.koshelIzVadely };
  for (const semya of ["ледоход", "замок", "лес", "герцог"]) { const m = nachalo(semya); assert.equal(m.koshel, poProiskhozhdeniyu[chelovek(m, m.seneschal.kto).origin], semya); }
  const m = rovno(startMarka("ледоход")), bylo = m.koshel, serebro = m.khozyaystvo.serebro;
  vMesyats(m, 2, 3);
  const z = zapis(m, khozyaystvoMesyatsa(m).zapis);
  assert.equal(m.koshel, bylo + M.koshelMesyats);
  assert.ok(z.izmenilos.some((x) => x.stroka === 32 && x.text.startsWith("кошель Сенешаля: +")));
  // кошель пуст — «из своего» платить нечем: казна не тратится, вклада нет
  m.koshel = 0;
  const pusto = pole(m, { koshel: -2, podat: { chto: "svoyo" } });
  assert.deepEqual([pusto[0], m.khozyaystvo.serebro >= serebro, m.khozyaystvo.podatVklad], ["кошель Сенешаля пуст: платить из своего нечем", true, undefined]);
  // гиря «бережёт серебро»: пока жетон уплаты «впритык» или «под угрозой», вариант с тратой серебра автомату не по душе
  const a = startMarka("ледоход"), podat = zheton(a, "podat"), igrok = avtomat("ледоход"), shag = { nMesyatsa: 1, god: 1, mesyats: 1, dekada: 1, otrezok: 1 };
  const card = { ...cardById("kon_k_smotru"), variants: [
    { text: "Купить", words: [], likes: [], outcome: { text: "", serebro: -1 as const } }, { text: "Обойтись", words: [], likes: [], outcome: { text: "", faktura: true as const } },
  ] };
  const ev = { n: 1, card, roli: {}, reshayut: [], stol: true, neZhdyot: false, izZa: [], ves: { v: 1, pochemu: [] } };
  // купить ему чуть по душе; «обойтись» ничего не меняет — у автомата это гиря «дело идёт» против
  const POKUPKA = 0.3, otsenki = card.variants.map((variant, i) => ({ i, variant, tyaga: i === 0 ? POKUPKA : 0, bezSluchaya: i === 0 ? POKUPKA : 0, giri: [] }));
  M.avtomatSluchay = 0;
  podat.sostoyanie = "lezhit"; delete podat.vprityk;
  for (const x of a.zhetony) if (x !== podat) x.sostoyanie = "zakryt";
  assert.deepEqual([uplataNeSkhoditsya(a), igrok.variant(a, shag, ev, otsenki).i], [false, 0], "уплата сходится — тратит, как по душе");
  podat.vprityk = true;
  const berezhyot = igrok.variant(a, shag, ev, otsenki);
  assert.deepEqual([uplataNeSkhoditsya(a), berezhyot.i, berezhyot.gira], [true, 1, { chto: "бережёт серебро", v: M.avtomatBerezhyot - M.avtomatDeloIdyot }]);
  M.avtomatBerezhyot = 0;
  assert.equal(igrok.variant(a, shag, ev, otsenki).i, 0);
});

test("почерк ведущего читает желания: «место» — довод за, «покой» — против, «деньги» — за, когда место кормит его самого", () => {
  const m = startMarka("ледоход"), sNaturoy = Object.values(m.lyudi).filter((p) => p.natura && !p.net);
  const khochet = (chto: "mesto" | "pokoy" | "dengi") => sNaturoy.find((p) => strengthWord(portretOf(m, p.id).wants[chto]).includes("сильнее"));
  for (const [chto, slovo] of [["mesto", "хочет места"], ["pokoy", "хочет покоя"]] as const) {
    const p = khochet(chto);
    assert.ok(p, `в марке нет человека с сильным желанием «${chto}»`);
    assert.ok(pocherk(m, p.id, "pashnya").dovody.includes(slovo), slovo);
  }
  // «деньги» — довод только при месте, что кормит ведущего: мельница, перевоз, корчма, борти; у пашни и замка — нет
  const zhadnyy = khochet("dengi");
  assert.ok(zhadnyy);
  assert.deepEqual(["melnitsa", "korchma", "pashnya", "zamok"].map((mesto) => pocherk(m, zhadnyy.id, mesto as "melnitsa").dovody.includes("место кормит его самого")), [true, true, false, false]);
  assert.equal(pocherk(m, zhadnyy.id).dovody.includes("место кормит его самого"), false);
});

test("54 «Мёд по своей цене» — полями: скупщик, Вадела с обозом, заимодавцу в рост, с соседями", () => {
  const card = cardById("myod_po_svoey_tsene"), novaya = (): Marka => { const m = rovno(startMarka("ледоход")); vMesyats(m, 7); m.khozyaystvo.myod = 30; m.khozyaystvo.serebro = 100; return m; };
  assert.deepEqual(card.variants.map((v) => [v.outcome.myod, v.outcome.zhetonHod]), [["skupshchik", undefined], ["vadela", undefined], ["rost", undefined], ["sosedi", undefined], ["zhdyot", undefined]]);
  // 54.1: скупщик берёт дома по своей цене — серебро сразу
  const a = novaya();
  assert.match(pole(a, card.variants[0].outcome)[0], /^мёд — 30 пуд\. продан скупщику по его цене: 60,3 мон\.$/);
  assert.deepEqual([a.khozyaystvo.myod, a.khozyaystvo.serebro], [0, Math.round((100 + 90 * M.torgSkupshchik) * 10) / 10]);
  // 54.2: в Ваделу с обозом — полная цена, но серебро придёт по санному пути: к сроку подати ни мёда, ни серебра, прогноз сам ставит жетон под угрозу
  const b = novaya(), podat = zheton(b, "podat"), bylo = platyozh(b, podat, prognoz(b, { god: 1, mesyats: 7 }));
  const vadela = pole(b, card.variants[1].outcome);
  assert.match(vadela[0], /^мёд — 30 пуд\. придержан и уедет в Ваделу с обозом: 90 мон\. придут по санному пути, позже срока подати$/);
  assert.deepEqual([b.khozyaystvo.myod, b.khozyaystvo.serebro, b.khozyaystvo.vPuti!.map((x) => [x.monet, x.god, x.mesyats]), podat.poKartochke], [0, 100, [[90, 1, 8]], undefined]);
  assert.equal(platyozh(b, podat, prognoz(b, { god: 1, mesyats: 7 })), bylo - Math.floor(90 * M.podatDobromDolya));
  assert.ok(prognoz(b, { god: 1, mesyats: 9 }).serebro >= 190, "в прогнозе после санного пути выручка уже есть");
  vMesyats(b, 8, 3); M.korchmaMesyats = 0; M.koshelMesyats = 0;
  const serebro = b.khozyaystvo.serebro, z = zapis(b, khozyaystvoMesyatsa(b).zapis);
  assert.ok(z.izmenilos.some((x) => x.text === "приход: мёд в Ваделу с обозом — 30 пуд. — 90 мон."));
  assert.deepEqual([b.khozyaystvo.vPuti, b.khozyaystvo.serebro >= serebro + 90 - 5], [undefined, true]);
  // 54.3: заимодавцу в рост по его цене — вклад в жетон роста; к сроку жетон закрывается вкладом, серебро цело
  const c = novaya(), rost = zheton(c, "rost_zaimodavtsu"), egoTsena = tsena("myod") * M.torgSkupshchik, pudov = Math.ceil(M.rost / egoTsena);
  assert.match(pole(c, card.variants[2].outcome)[0], new RegExp(`^в счёт роста: мёд заимодавцу по его цене — ${pudov} пуд\\. на ${M.rost} мон\\.; остаток — 0 мон\\.$`));
  assert.deepEqual([c.khozyaystvo.myod, ostatokUplaty(c, rost), c.khozyaystvo.rostVklad!.map((x) => x.monet)], [30 - pudov, 0, [M.rost]]);
  c.vremya.dekada = 3;
  for (const x of c.zhetony) if (x !== rost) x.sostoyanie = "zakryt";
  assert.match(zapis(c, stykZhetonov(c, new Rng("т")).zapisi[0]).izmenilos[0].text, /жетон «рост заимодавцу» закрыт в срок: отдано в счёт — мёд заимодавцу по его цене — \d+ пуд\.: \d+ мон\./);
  assert.deepEqual([rost.sostoyanie, c.khozyaystvo.serebro, c.khozyaystvo.rostVklad], ["zakryt", 100, undefined]);
  // 54.4: с соседями — полная цена за вычетом их доли; серебро — через месяц, когда союз вернётся из Ваделы: позже срока подати, раньше своего обоза
  const d = novaya(), podatD = zheton(d, "podat"), byloD = platyozh(d, podatD, prognoz(d, { god: 1, mesyats: 7 })), dolya = 90 * (1 - M.myodSosedyamDolya);
  d.vremya.dekada = 2;
  assert.ok(pole(d, card.variants[3].outcome).some((t) => t === `мёд — 30 пуд. ушёл в Ваделу с соседями, доля — им: ${dolya} мон. придут через месяц, когда союз вернётся, — позже срока подати`));
  assert.deepEqual([d.khozyaystvo.myod, d.khozyaystvo.serebro, d.khozyaystvo.vPuti!.map((x) => [x.monet, x.god, x.mesyats, x.dekada])], [0, 100, [[dolya, 1, 8, 2]]]);
  assert.deepEqual([kogdaVernyotsya(d, "sosedi"), kogdaVernyotsya(d, "vadela")], [{ god: 1, mesyats: 8, dekada: 2 }, { god: 1, mesyats: 8 }]);
  // к сроку подати нет ни мёда, ни серебра; в прогнозе месяца, когда союз вернётся, выручка уже есть
  assert.equal(platyozh(d, podatD, prognoz(d, { god: 1, mesyats: 7 })), byloD - Math.floor(90 * M.podatDobromDolya));
  assert.ok(prognoz(d, { god: 1, mesyats: 8 }).serebro >= 100 + dolya - 5, "в прогнозе следующего месяца выручка уже есть");
  // серебро ложится на стыке той же декады следующего месяца — записью на виду, раньше записи хозяйства: запись конца месяца его не трогает
  vMesyats(d, 8, 1);
  assert.deepEqual(vyruchkaVernulas(d), []);
  d.vremya.dekada = 2;
  const prishlo = vyruchkaVernulas(d).map((n) => zapis(d, n));
  assert.deepEqual(prishlo.map((x) => [x.chto, x.text, x.vidimost, x.izmenilos.map((y) => y.text)]),
    [[{ rod: "bez_kartochki", vid: VID_VYRUCHKA }, `союз вернулся из Ваделы: серебро за мёд — ${dolya} мон.`, "na_vidu", [`приход: мёд в Ваделу с соседями — 30 пуд. — ${dolya} мон.`]]]);
  assert.deepEqual([d.khozyaystvo.serebro, d.khozyaystvo.vPuti, vyruchkaVernulas(d)], [100 + dolya, undefined, []]);
  // 54.5: отказать скупщику — мёд ждёт сборщицу: закрома и казна целы, выручки в пути нет; к сроку мёд уйдёт в подать по цене уплаты (ответ автора на вопрос И37г1в, 2)
  const e = novaya(), podatE = zheton(e, "podat"), byloE = platyozh(e, podatE, prognoz(e, { god: 1, mesyats: 7 }));
  assert.deepEqual([card.variants[4].text, card.variants[4].words], ["Отказать скупщику — мёд ждёт сборщицу", ["прямота"]]);
  assert.equal(pole(e, card.variants[4].outcome)[0], "мёд — 30 пуд. остаётся в закромах: к сроку уйдёт в подать по цене уплаты");
  assert.deepEqual([e.khozyaystvo.myod, e.khozyaystvo.serebro, e.khozyaystvo.vPuti, platyozh(e, podatE, prognoz(e, { god: 1, mesyats: 7 }))], [30, 100, undefined, byloE]);
  // мёда нет — продавать нечего
  d.khozyaystvo.myod = 0;
  assert.equal(pole(d, { myod: "skupshchik" })[0], "мёда к торгу нет: продавать нечего");
});

test("автомат не увозит мёд мимо подати: мера гири «бережёт серебро» — дыра в подати в долях малой недоимки", () => {
  const card = cardById("myod_po_svoey_tsene"), m = rovno(startMarka("ледоход")), kh = m.khozyaystvo, podat = zheton(m, "podat"), mera = M.urok * M.malayaNedoimka;
  const dyry = (): number[] => card.variants.map((v) => myodMimoPodati(m, v));
  vMesyats(m, 7); kh.myod = 40; kh.vosk = kh.shkury = kh.lesnoe = 0; kh.spryatano = []; m.kromka.dolgKazny = 0;
  // подать сходится только с мёдом: 40 пуд. в уплату — 90 мон. Скупщик даёт почти то же серебром — дыры нет; в рост уходит половина мёда; обоз и соседи увозят весь
  kh.serebro = M.urok - 80;
  const vUplatu = 40 * tsena("myod") * M.podatDobromDolya, vRost = Math.ceil(M.rost / (tsena("myod") * M.torgSkupshchik)) * tsena("myod") * M.podatDobromDolya;
  assert.equal(platyozh(m, podat, prognoz(m, { god: 1, mesyats: 7 })), M.urok - 80 + vUplatu);
  assert.deepEqual(dyry(), [0, 80 / mera, Math.round((vRost - (vUplatu - 80)) / mera * 100) / 100, 80 / mera, 0]);
  // подать сходится и без мёда — гири нет ни у одного пути
  kh.serebro = M.urok + 10;
  assert.deepEqual(dyry(), [0, 0, 0, 0, 0]);
  // не сходится и с мёдом: считается только то, на сколько вариант углубил дыру, — скупщик даёт меньше, чем мёд стоит в уплате
  kh.serebro = M.urok - 200;
  const skupshchik = Math.round((Math.floor(kh.serebro + vUplatu) - Math.floor(kh.serebro + 40 * tsena("myod") * M.torgSkupshchik)) / mera * 100) / 100;
  assert.ok(skupshchik > 0 && skupshchik < 0.5);
  // отказать скупщику — мёд остаётся к подати: дыры нет никогда
  assert.deepEqual(dyry(), [skupshchik, vUplatu / mera, Math.round(vRost / mera * 100) / 100, vUplatu / mera, 0]);
  // срок подати позже, чем вернётся выручка, — она успеет: дыры нет
  kh.serebro = M.urok - 80; podat.srok = { god: 1, pora: "sanny_put" };
  assert.deepEqual([dyry()[1], dyry()[3]], [0, 0]);
  // подати на дорожке нет — мерить нечем
  podat.sostoyanie = "zakryt";
  assert.deepEqual(dyry(), [0, 0, 0, 0, 0]);
});

test("сено (И37е, ошибка «л»): на старте — «впритык», но до травы хватает; стало меньше нужды — слой хозяйства кладёт дело «Сена до травы не хватит», раз в месяц и не поверх дела на столе", () => {
  const card = cardById(SENO_KARTOCHKA), schyot = { n: 0 }, rng = () => new Rng("сено");
  // сборщик карточку не тянет: её кладёт слой хозяйства; дело — о запасе, права выдачи, к концу месяца сено съедят — не ждёт
  assert.deepEqual([card.n, card.name, izKolody(card), card.tags, pravoKartochki(card), neZhdyot(card)], [178, "Сена до травы не хватит", false, ["zapasy"], "vydacha", "srok"]);
  for (const semya of SEMENA) {
    const m = startMarka(semya);
    assert.ok(poDokladu(m, "seno") >= nuzhda(m, "seno"), `${semya}: на старте сена до травы хватает`);
    assert.deepEqual(epizodSena(m, rng(), schyot), [], `${semya}: дела нет, пока хватает`);
  }
  // вдове отдали воз — до травы уже не дотянуть: ключник ведёт Сенешаля к сеновалу
  const m = startMarka("ледоход"), klyuchnik = seat(m, "klyuchnik")!.kto!;
  m.khozyaystvo.seno = nuzhda(m, "seno") - M.prosbaDvoraSeno;
  const [ev] = epizodSena(m, rng(), schyot);
  assert.deepEqual([ev.card.id, ev.roli["ключник"], ev.gde, ev.n], [SENO_KARTOCHKA, [klyuchnik], "zamok", 1]);
  // раз в месяц: дело учтено — второй раз не приходит; новый месяц — придёт снова
  uchest(m, ev);
  assert.deepEqual(epizodSena(m, rng(), schyot), []);
  // лежит на столе — второе поверх не кладётся
  const m2 = startMarka("ледоход");
  m2.khozyaystvo.seno = 0;
  const [ev2] = epizodSena(m2, rng(), schyot);
  naStol(m2, ev2, "okno", "легло на стол");
  assert.deepEqual(epizodSena(m2, rng(), schyot), []);
  // скот на траве — сена не надо: дела нет и при пустом сеновале
  const leto = startMarka("ледоход");
  leto.khozyaystvo.seno = 0; vMesyats(leto, MESYATS_NOVI);
  assert.deepEqual(epizodSena(leto, rng(), schyot), []);
  // четыре пути (И37ж): купить у соседей втридорога, занять у деревни до покоса, коней на выгон, солома и ветки
  const svezhaya = () => { const d = startMarka("ледоход"); d.khozyaystvo.seno = nuzhda(d, "seno") - 2; return d; };
  const [kupit, zanyat, vygon, soloma] = card.variants.map((v) => v.outcome), round1 = (x: number): number => Math.round(x * 10) / 10;
  assert.deepEqual(card.variants.map((v) => v.outcome.senoDelo), ["kupit", "zanyat", "vygon", "soloma"]);
  // купить: недостающее, не меньше marka.senoKupitMin возов, по цене воза × marka.senoVtridoroga
  const d1 = svezhaya(), bylo1 = { ...d1.khozyaystvo };
  pole(d1, kupit);
  assert.deepEqual([d1.khozyaystvo.seno - bylo1.seno, round1(bylo1.serebro - d1.khozyaystvo.serebro)], [Math.max(M.senoKupitMin, 2), round1(Math.max(M.senoKupitMin, 2) * tsena("seno") * M.senoVtridoroga)]);
  // занять: сена — сколько не хватает; жетон «долг деревне — с покоса» со сроком в межень и числом возов к возврату
  const d2 = svezhaya(), bylo2 = d2.khozyaystvo.seno;
  pole(d2, zanyat, "nizhnyaya");
  const dolg = d2.zhetony.find((z) => z.chto === "долг деревне — с покоса")!;
  assert.deepEqual([d2.khozyaystvo.seno - bylo2, dolg.vid, dolg.nado, dolg.srok.pora], [2, "dolg_derevne", { seno: 2 }, "mezhen"]);
  // выгон: кони сена до травы не едят — нужды меньше, слово о запасе спокойнее; солома: сена не прибавилось
  const d3 = svezhaya(), nuzhno = nuzhdaSeychas(d3, "seno");
  pole(d3, vygon);
  assert.ok(d3.khozyaystvo.skot?.vygon && nuzhdaSeychas(d3, "seno") < nuzhno && d3.khozyaystvo.seno === nuzhda(svezhaya(), "seno") - 2);
  const d4 = svezhaya();
  pole(d4, soloma);
  assert.deepEqual([d4.khozyaystvo.skot, d4.khozyaystvo.seno], [{ soloma: true }, nuzhda(svezhaya(), "seno") - 2]);
  // сена не хватило — скот к траве тощий; сена нет совсем — падёж; в сев тощий скот снимает со счёта урожая, и запись о скоте стирается
  const tosh = svezhaya();
  tosh.khozyaystvo.seno = 1;
  const kh1 = khozyaystvoMesyatsa(tosh);
  assert.ok(tosh.khozyaystvo.skot?.toshchiy === "toshchiy" && zapis(tosh, kh1.zapis).izmenilos.some((x) => /сена не хватило/.test(x.text)));
  const pad = svezhaya();
  pad.khozyaystvo.seno = 0;
  assert.ok(zapis(pad, khozyaystvoMesyatsa(pad).zapis).izmenilos.some((x) => /падёж/.test(x.text)) && pad.khozyaystvo.skot?.toshchiy === "padyozh");
  for (const [d, mera] of [[tosh, M.toshchiySkotUrozhay], [pad, M.padyozhUrozhay]] as const) {
    const bylo = d.mir.schyotUrozhaya ?? 0;
    vMesyats(d, GOD.indexOf("sev") + 1);
    khozyaystvoMesyatsa(d);
    assert.deepEqual([bylo - (d.mir.schyotUrozhaya ?? 0), d.khozyaystvo.skot], [mera, undefined]);
  }
  // расход месяца записан — нужда считается со следующего месяца: в последний стойловый месяц слово о сене уже не тревожит
  const posle = startMarka("ледоход");
  khozyaystvoMesyatsa(posle);
  assert.ok(nuzhdaSeychas(posle, "seno") < nuzhda(posle, "seno"));
  // месяц автомата: сено никому не отдано — скот до травы дотянул, дела о сене не было
  const a = startMarka("ледоход");
  provestiMesyats(a, avtomat("ледоход"));
  assert.ok(!a.zhurnal.some((z) => z.chto.rod === "kartochka" && z.chto.card === SENO_KARTOCHKA) && !a.zhurnal.some((z) => z.izmenilos?.some((x) => /сена не хватило/.test(x.text))));
});

test("сено (И37е): дело о сене кладётся мимо счёта главных ролей; сено отдали в последнем отрезке — дело приходит до расхода месяца, и ключник решает его сам", () => {
  // ключник уже был в главной роли, сколько можно за месяц, — дело о сене всё равно ложится
  const m = startMarka("герцог"), klyuchnik = seat(m, "klyuchnik")!.kto!;
  m.ritm.glavnye[klyuchnik] = M.glavnykhVMesyats;
  m.khozyaystvo.seno = nuzhda(m, "seno") - M.prosbaDvoraSeno;
  assert.deepEqual(epizodSena(m, new Rng("сено"), { n: 0 }).map((ev) => ev.roli["ключник"]), [[klyuchnik]]);
  // месяц по файлу: в последнем отрезке вдове отдают воз — до расхода ключник решает сам, и запись о деле в журнале есть
  const fayl = ["месяц 1", "план: Дома в замке | Дома в замке | Дома в замке", "1.1: -", "1.2: -", "1.3: -", "2.1: -", "2.2: -", "2.3: -", "3.1: -", "3.2: -", "3.3: -"].join("\n");
  const d = startMarka("ледоход"), igrok = poFaylu(razobratVybory(fayl), avtomat("ледоход"));
  const sam = { ...igrok, zametki: igrok.zametki, epizod: (...a: Parameters<typeof igrok.epizod>) => { const [mm, shag] = a; if (shag.dekada === 3 && shag.otrezok === 3) mm.khozyaystvo.seno = 0; return igrok.epizod(...a); } };
  provestiMesyats(d, sam);
  const dela = d.zhurnal.filter((z) => z.chto.rod === "kartochka" && z.chto.card === SENO_KARTOCHKA);
  assert.ok(dela.length >= 1 && dela.some((z) => z.reshal.kto === "chelovek" && !!z.vybor), "дело о сене решено без Сенешаля");
});
