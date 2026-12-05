// Жизнь марки, часть вторая, — «месяц текстом», пятый слой (задача И37г2; docs/design/svyazi.md, разделы 42–43; likho.md; naselenie.md; docs/design/srez.md, раздел 39):
// кромка — натиск по поре, приливу и защите, тын гниёт, набег по натиску против укрытия, книга головных и долг казны; лихо — чаши «растит — сбивает»,
// гнездо в корчме без присмотра, рука Сенешаля, кража и следы, слово десятника; дворы — причины ухода на весах главы, слово двора и нить «уйти»,
// уход целиком и частью, волна пришлых и «У околицы», рождения фоном, достаток от урожая и разлива; слава марки; нужда замка; новый слой в часах и в тексте.
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { BALANCE as B, KNOBS, resetBalance } from "../src/sim/balance";
import { DECK, cardById } from "../src/data/deck";
import { STATE_WORDS } from "../src/data/conditions";
import { GOD } from "../src/data/marka/calendar";
import { DEREVNI } from "../src/data/marka/people";
import { WORKS } from "../src/data/marka/places";
import { FAME } from "../src/data/marka/sides";
import { VOICE_REASONS } from "../src/data/marka/voices";
import {
  BEDA_DEREVNI, GNEZDO_MESTO, GOLOVA_KARTOCHKI, LIKHO_BYOT, LIKHO_RASTIT, LIKHO_SBIVAET, LIKHO_SLEDY, MESHOK_ZVEREY, NATISK_SEZON, PRICHINY_UKHODA, RUKA_SLOVA, SLAVA_POVODY,
  VOLNA_KARTOCHKA, VOLNA_ORIGINS, VOLNA_SLOT, VOLNY, ZASHCHITY, ZVERI, ZVER_BYOT,
} from "../src/data/marka/davleniya";
import { Rng } from "../src/sim/rng";
import { startMarka } from "../src/sim/marka/start";
import { chelovek, cherezMesyatsev, dvorById, seat, type Dvor, type Marka } from "../src/sim/marka/state";
import { byloRanshe, zapis, zapisat } from "../src/sim/marka/journal";
import { estZemlya, gdeStoit, pustyeIzby, rukiDerevni, slovoDerevni, zhilyeDvory } from "../src/sim/marka/derive";
import { ostatokUplaty, prikhodMesyatsa, raskhodMesyatsa } from "../src/sim/marka/dokhod";
import { sprosit } from "../src/sim/marka/ask";
import { u } from "../src/data/conditions";
import {
  METKA_SKOT, VID_GOLOVA, VID_NABEG, dozorEst, golova, golovaPoKartochke, golovZaGod, kromkaVKontse, nabegPomnyat, nabegi, shansNabega, stykKromki, tselNatiska, zashchity,
} from "../src/sim/marka/kromka";
import { VID_LIKHO, VID_RUKA, chashiLikha, dvinutLikho, slovoDesyatnika, smenitRuku, stykLikha, sudByl } from "../src/sim/marka/likho";
import {
  METKA_BEGLYE, VID_DVOR_CHASTYU, VID_DVOR_USHYOL, VID_VOLNA, dvoryVKontse, epizodyVolny, fonNaseleniya, posleOkolitsy, posledstviyaNuzhdy, prichinyDvora, privyazan, slovoPoTyage,
  tyagaUyti, volnaPrishla, zhdutOtveta, zhdutUOkolits,
} from "../src/sim/marka/dvory";
import { MESYATS_NOVI } from "../src/sim/marka/mir";
import { NEDOSTAYOT_ZHALOVANYE, RABOTA_TYN, postavitRabotu, rabotaSdelana, tynNuzhen } from "../src/sim/marka/mesta";
import { nelzyaVelet } from "../src/sim/marka/velit";
import { METKA_GOLOD, khozyaystvoMesyatsa } from "../src/sim/marka/khozyaystvo";
import { avtomat, rabotyAvtomata, sovetAvtomata } from "../src/sim/marka/player";
import { poFaylu, razobratVybory } from "../src/sim/marka/choices";
import { provestiMesyats } from "../src/sim/marka/month";
import { mesyatsTekstom } from "../src/sim/marka/text";
import { stolModel } from "../src/sim/marka/table";
import { khozyainPrava, naStol, pravoNichyo, sgnilo } from "../src/sim/marka/resolve";
import { dolozhit } from "../src/sim/marka/doklad";
import { nachalo } from "./_marka";

afterEach(() => resetBalance());
const M = B.marka;
const vMesyats = (m: Marka, mesyats: number, god = m.vremya.god): void => { m.vremya = { god, mesyats, dekada: 1, otrezok: 1 }; };
const mesyats = (pora: string, posledniy = false): number => (posledniy ? GOD.lastIndexOf(pora as never) : GOD.indexOf(pora as never)) + 1;
const zap = (m: Marka): number => zapisat(m, { chto: { rod: "bez_kartochki", vid: "test" }, reshal: { kto: "nikto" }, vidimost: "na_vidu" });
const NATISK = (slovo: string): number => STATE_WORDS.natisk.indexOf(slovo as never), LIKHO = (slovo: string): number => STATE_WORDS.likho.indexOf(slovo as never);
// Обычный двор верхней деревни: глава не в совете и не при месте.
const obychnyy = (m: Marka, derevnya: "nizhnyaya" | "verkhnyaya" = "verkhnyaya"): Dvor => zhilyeDvory(m, derevnya).find((d) => !privyazan(m, d) && !m.niti.some((n) => n.u === d.glava && n.nit === "uyti"))!;

test("данные давлений и дворов: пора натиска у каждого месяца, причины — из словаря голосов, ручки и карточки на месте", () => {
  // у каждого месяца года находится своя строка натиска
  for (const [i, pora] of GOD.entries()) assert.ok(NATISK_SEZON.some((s) => s.pora === pora && (!s.mesyats || (s.mesyats === "pervyy") === (GOD.indexOf(pora) === i) || GOD.lastIndexOf(pora) === i)), pora);
  assert.deepEqual(NATISK_SEZON.filter((s) => s.kak === "pik").map((s) => `${s.pora}/${s.mesyats}`), ["sanny_put/pervyy", "zima/posledniy"], "пик — по первому снегу и под весну");
  assert.deepEqual(ZASHCHITY.map((z) => z.id), ["yamy", "ogni", "dozor", "lovchiy", "golovy"]);
  for (const id of MESHOK_ZVEREY) assert.ok(ZVERI.some((z) => z.id === id), id);
  for (const z of ZVERI) assert.ok(KNOBS.some((q) => q.path === `marka.${z.ruchka}`), z.ruchka);
  assert.ok(M.golovaMedved > M.golovaVolk, "медведь дороже волка (kraya/polosa.md)");
  // причины ухода — те же, что называет советник на собрании; чаши — желания и удержки портрета
  assert.deepEqual(PRICHINY_UKHODA.map((p) => p.id).sort(), VOICE_REASONS.map((r) => r.id).sort());
  // лихо: что растит и сбивает — без повторов; следы — на ступенях выше «тихо»
  assert.equal(new Set([...LIKHO_RASTIT, ...LIKHO_SBIVAET].map((x) => x.id)).size, LIKHO_RASTIT.length + LIKHO_SBIVAET.length);
  assert.ok(LIKHO_SLEDY.every((x) => x.stupen >= 1 && x.stupen < STATE_WORDS.likho.length && x.gde.length > 0));
  for (const stupen of [1, 2, 3]) assert.ok(LIKHO_SLEDY.some((x) => x.stupen === stupen), `след на ступени ${stupen}`);
  assert.deepEqual(Object.keys(RUKA_SLOVA).sort(), ["strogost", "tikho", "tvyordaya", "volnitsa"]);
  // беда бьёт только по месту, которое есть чем поднять
  for (const x of [...ZVER_BYOT, ...LIKHO_BYOT]) assert.ok(WORKS.some((w) => w.mesto === x.mesto && (w.dayot.stupen || w.dayot.derzhit)), x.mesto);
  assert.ok(BEDA_DEREVNI.every((b) => DEREVNI.includes(b.derevnya)));
  // волны: весна и осень; карточка волны — 161 со слотом «пришлые» и поводом «волна» о нём
  assert.deepEqual(VOLNY.map((v) => [v.pora, v.mesyats, v.do]), [["ledokhod", "pervyy", "sev"], ["zhatva", "posledniy", "torg"]]);
  const okolitsa = cardById(VOLNA_KARTOCHKA);
  assert.ok(okolitsa.who.some((w) => w.slot === VOLNA_SLOT) && okolitsa.usl.some((x) => !("ili" in x) && x.rod === "dvor" && x.chto === "volna" && x.rol === VOLNA_SLOT));
  assert.deepEqual(VOLNA_ORIGINS.map((o) => o.origin), ["prishly_na_lgotu", "beglyy_s_zakata", "vtoroy_syn", "byvaly"]);
  for (const [id, x] of Object.entries(GOLOVA_KARTOCHKI)) assert.ok(x.varianty.every((i) => !!cardById(id).variants[i]), id);
  for (const p of Object.values(SLAVA_POVODY)) assert.ok(FAME.some((f) => f.id === p.storona));
});

test("натиск (43.1): ступень — по поре, приливу и защите кромки; на стыке месяцев идёт к ней на шаг", () => {
  const m = startMarka("ледоход");
  // старт: ловчий и дозор — две защиты из пяти: без поправки
  assert.deepEqual(zashchity(m).filter((z) => z.est).map((z) => z.id), ["dozor", "lovchiy"]);
  const tsel = (mes: number, god = 1): number => { vMesyats(m, mes, god); return tselNatiska(m).tsel; };
  assert.deepEqual([tsel(mesyats("ledokhod")), tsel(mesyats("mezhen")), tsel(mesyats("torg")), tsel(mesyats("sanny_put")), tsel(mesyats("sanny_put", true)), tsel(mesyats("zima", true))],
    [NATISK("зверь у кромки"), NATISK("тихо"), NATISK("зверь у кромки"), NATISK("зверь у сёл"), NATISK("зверь у кромки"), NATISK("зверь у сёл")]);
  // прилив: через marka.natiskPrilivLet лет — на ступень выше
  assert.equal(tsel(mesyats("sanny_put"), 1 + M.natiskPrilivLet), NATISK("стая по льду"));
  assert.ok(tselNatiska(m).rastit.includes("прилив растёт"));
  // защита: ямы и вышка — четыре из пяти: ступень ниже; ни ловчего, ни дозора — выше
  vMesyats(m, mesyats("sanny_put"), 1);
  m.mesta.kromka.novoe.push("ямы", "вышка");
  assert.equal(tselNatiska(m).tsel, NATISK("зверь у кромки"));
  assert.ok(tselNatiska(m).padaet.includes("ямы на тропах"));
  m.mesta.kromka.novoe = [];
  for (const p of Object.values(m.lyudi)) if (p.sluzhba === "служилый") p.slyogDo = cherezMesyatsev(m.vremya, 2);
  assert.equal(dozorEst(m), false);
  assert.equal(tselNatiska(m).tsel, NATISK("стая по льду"));
  assert.ok(tselNatiska(m).rastit.includes("дозора нет"));
  // стык месяцев: один шаг за месяц и строка заставки
  m.kromka.natisk = NATISK("тихо");
  const stroki = stykKromki(m, new Rng("кромка"), zap(m));
  assert.equal(m.kromka.natisk, NATISK("зверь у кромки"));
  assert.match(stroki[0].text, /^Кромка: натиск растёт — «зверь у кромки»: первый снег/);
  vMesyats(m, mesyats("mezhen"));
  for (const p of Object.values(m.lyudi)) delete p.slyogDo;
  assert.match(stykKromki(m, new Rng("кромка"), zap(m))[0].text, /натиск падает — «тихо»: лето: зверь сыт/);
  assert.match(stykKromki(m, new Rng("кромка"), zap(m))[0].text, /^Кромка: «тихо»\.$/);
});

test("тын гниёт (43.2): подгнивший без починки через год падает; работа «тын у деревни» чинит; стоящий тын второй раз не ставят", () => {
  const m = startMarka("ледоход");
  assert.deepEqual([tynNuzhen(m, "nizhnyaya"), tynNuzhen(m, "verkhnyaya")], [false, true]);
  assert.match(nelzyaVelet(m, { id: RABOTA_TYN, derevnya: "nizhnyaya" })!, /стоит и цел/);
  assert.equal(nelzyaVelet(m, { id: RABOTA_TYN, derevnya: "verkhnyaya" }), null);
  M.tynGniyotGod = 1; M.nedosmotrSOgonkom = 1;
  vMesyats(m, 1, 2);
  let s = stykKromki(m, new Rng("кромка"), zap(m));
  assert.deepEqual(m.kromka.tynGniyot, ["nizhnyaya"]);
  assert.ok(s.some((x) => /Тын у нижней деревни подгнил/.test(x.text)));
  assert.equal(tynNuzhen(m, "nizhnyaya"), true);
  assert.ok(m.sledy.some((x) => x.text === "тын подгнил" && x.kanal === "mesto"));
  // починили — подгнившим не числится
  const n = zap(m), r = postavitRabotu(m, RABOTA_TYN, { velel: n, derevnya: "nizhnyaya" });
  rabotaSdelana(m, r.mesto, r.r, n);
  assert.deepEqual([m.kromka.tynGniyot, m.kromka.ukrytie.nizhnyaya], [undefined, "tyn"]);
  // не починили — через год тын лёг: укрытия нет
  m.kromka.tynGniyot = ["nizhnyaya"];
  vMesyats(m, 1, 3);
  s = stykKromki(m, new Rng("кромка"), zap(m));
  assert.equal(m.kromka.ukrytie.nizhnyaya, "net");
  assert.ok(s.some((x) => /сгнил и лёг/.test(x.text)));
  // в другой месяц тын не гниёт
  m.kromka.ukrytie.nizhnyaya = "tyn"; delete m.kromka.tynGniyot;
  vMesyats(m, 2, 3);
  stykKromki(m, new Rng("кромка"), zap(m));
  assert.equal(m.kromka.tynGniyot, undefined);
});

test("набег (43.3): шанс — по натиску против укрытия; зверь в яме — голова в книгу; иначе скот порван у дворов на краю, без укрытия — тяжелее", () => {
  const m = startMarka("ледоход");
  m.kromka.natisk = NATISK("тихо");
  assert.deepEqual(DEREVNI.map((d) => shansNabega(m, d)), [0, 0], "тихо — набегов нет");
  m.kromka.natisk = NATISK("зверь у сёл");
  const verkh = shansNabega(m, "verkhnyaya");
  assert.ok(verkh > shansNabega(m, "nizhnyaya"), "верхняя — ближе к кромке и без тына");
  m.kromka.ukrytie.verkhnyaya = "tyn";
  const sTynom = shansNabega(m, "verkhnyaya");
  m.kromka.ukrytie.verkhnyaya = "tyn_i_yamy";
  assert.ok(verkh > sTynom && sTynom > shansNabega(m, "verkhnyaya"), "чем слабее укрытие, тем чаще");
  m.kromka.zver.push({ derevnya: "verkhnyaya", do: cherezMesyatsev(m.vremya, 1) });
  assert.ok(shansNabega(m, "verkhnyaya") > sTynom * M.nabegTynIYamy, "зверь сдвинут к деревне — чаще (43.3)");
  m.kromka.zver = [];
  m.kromka.natisk = NATISK("стая по льду");
  assert.ok(shansNabega(m, "verkhnyaya") > sTynom * M.nabegTynIYamy);
  // набег наверняка, ям нет, отбить некому: скот порван — без укрытия у двух дворов, сперва на краю
  M.nabegStaya = 1; M.nabegOtbili = 0; M.nabegChelovek = 0;
  m.kromka.ukrytie.verkhnyaya = "net";
  const slavaBylo = m.slava.ukryto, bednykh = zhilyeDvory(m, "verkhnyaya").filter((d) => d.dostatok === "bednyy").length;
  const [n] = nabegi(m, new Rng("набег"));
  const z = zapis(m, n), dvory = z.kto["двор"].map((id) => dvorById(m, chelovek(m, id).dvor!));
  assert.deepEqual([z.chto.rod === "bez_kartochki" && z.chto.vid, z.gde, z.vidimost, dvory.length], [VID_NABEG, "verkhnyaya", "na_vidu", M.nabegDvorovBezUkrytiya]);
  assert.ok(z.metki.includes(METKA_SKOT) && /зверь прошёл по дворам/.test(z.text!));
  const naKrayu = zhilyeDvory(m, "verkhnyaya").filter((d) => gdeStoit(m, d) === "na_krayu").length;
  assert.equal(dvory.filter((d) => gdeStoit(m, d) === "na_krayu").length, Math.min(naKrayu, M.nabegDvorovBezUkrytiya), "сперва — дворы на краю");
  assert.ok(zhilyeDvory(m, "verkhnyaya").filter((d) => d.dostatok === "bednyy").length >= bednykh);
  assert.equal(m.slava.ukryto, slavaBylo - 1);
  assert.ok(m.sledy.some((s) => s.zapis === n && s.kanal === "mesto" && s.yasnost === "gromko"));
  // двор помнит набег: причина «зверь» у него тяжёлая
  assert.equal(nabegPomnyat(m, dvory[0].glava!), true);
  assert.ok(prichinyDvora(m, dvory[0]).some((p) => p.id === "zver" && p.tyazhyolaya));
  // с тыном — один двор
  m.kromka.ukrytie.verkhnyaya = "tyn";
  assert.equal(zapis(m, nabegi(m, new Rng("набег-2"))[0]).kto["двор"].length, M.nabegDvorov);
  // ямы вырыты: зверь в яме — голова в книгу головных, беды нет, слава растёт
  M.nabegYama = 1; M.kaznaVDolg = 1;
  m.mesta.kromka.novoe.push("ямы");
  const slava2 = m.slava.ukryto, [yama, gol] = nabegi(m, new Rng("набег-3"));
  assert.match(zapis(m, yama).text!, /зверь в яме/);
  assert.deepEqual([zapis(m, gol).chto.rod === "bez_kartochki" && (zapis(m, gol).chto as { vid: string }).vid, zapis(m, gol).izZa], [VID_GOLOVA, [yama]]);
  assert.ok(m.kromka.dolgKazny > 0 && m.slava.ukryto === slava2 + 1);
  // без укрытия зверь добирается и до людей
  M.nabegYama = 0; M.nabegChelovek = 1; M.pogibIzredka = 0;
  m.kromka.ukrytie.verkhnyaya = "net";
  assert.ok(zapis(m, nabegi(m, new Rng("набег-4"))[0]).izmenilos.some((x) => x.stroka === 6 && /зверь порвал человека/.test(x.text)));
});

test("книга головных (43.4): голова — запись журнала, головные — тому, кто бил; долг казны зачитывается в подать; 162 даёт голову", () => {
  const m = startMarka("ледоход"), lovchiy = seat(m, "lovchiy")!.kto!;
  M.kaznaVDolg = 1;
  const podat = m.zhetony.find((z) => z.vid === "podat")!, bylo = ostatokUplaty(m, podat);
  const n = golova(m, lovchiy, "kromka", new Rng("голова"));
  const z = zapis(m, n);
  assert.deepEqual([z.vidimost, z.kto["бил"], z.metki[0]], ["na_vidu", [lovchiy], "голова"]);
  const monet = m.kromka.dolgKazny;
  assert.ok(monet === M.golovaVolk || monet === M.golovaMedved);
  assert.equal(ostatokUplaty(m, podat), bylo - monet, "долг казны — в счёт подати (svyazi.md, 43.4)");
  // казна платит — долга нет; служилые бьют — в общий котёл
  M.kaznaVDolg = 0;
  assert.match(zapis(m, golova(m, undefined, "verkhnyaya", new Rng("голова-2"))).text!, /служилые дозора — .*в общий котёл: казна отдала сеном и солью/);
  assert.equal(m.kromka.dolgKazny, monet);
  assert.equal(golovZaGod(m, 1), 2);
  // «Ночь оттепели»: «выйти на зверя» — голова; при вырытых ямах — при любом варианте
  const noch = cardById("noch_ottepeli");
  assert.ok(golovaPoKartochke(m, noch, 0, lovchiy, "verkhnyaya", n, new Rng("162")) !== null);
  assert.equal(golovaPoKartochke(m, noch, 3, lovchiy, "verkhnyaya", n, new Rng("162")), null);
  m.mesta.kromka.novoe.push("ямы");
  assert.ok(golovaPoKartochke(m, noch, 3, lovchiy, "verkhnyaya", n, new Rng("162")) !== null);
  assert.equal(golovaPoKartochke(m, cardById("kon_k_smotru"), 0, lovchiy, "zamok", n, new Rng("150")), null);
  // голова месяца: пока зверь не тих и кромку есть кому держать
  M.golovaMesyats = 1; M.golovaYamy = 1;
  const zaGod = golovZaGod(m, 1);
  kromkaVKontse(m, new Rng("кромка"));
  assert.equal(golovZaGod(m, 1), zaGod + 1);
  m.kromka.natisk = NATISK("тихо");
  kromkaVKontse(m, new Rng("кромка"));
  assert.equal(golovZaGod(m, 1), zaGod + 1, "зверь тих — бить некого");
  // зверь у сёл летом разоряет борти
  M.golovaMesyats = 0; M.ugrozaZver = 1;
  m.kromka.natisk = NATISK("зверь у сёл"); vMesyats(m, mesyats("mezhen"));
  const [beda] = kromkaVKontse(m, new Rng("кромка"));
  assert.deepEqual([m.mesta.borti.stupen, zapis(m, beda).metki.slice(0, 2)], ["zapushcheno", ["беда", "зверь"]]);
  vMesyats(m, mesyats("zima"));
  assert.deepEqual(kromkaVKontse(m, new Rng("кромка")), [], "зимой борти не разоряют");
});

test("лихо, чаши (likho.md, 3): что растит и что сбивает; счёт под ступенью двигают и месяц, и карточки; перевес мал — счёт стоит", () => {
  const m = startMarka("ледоход"), id = (x: { id: string }) => x.id;
  // старт: расти нечему, сбивает стража
  let ch = chashiLikha(m);
  assert.deepEqual([ch.rastit.map(id), ch.sbivaet.map(id)], [[], ["strazha"]]);
  assert.equal(ch.sbivaet[0].v, M.likhoZametno);
  // стража без жалованья — вполсилы, и сама растит
  m.mesta.zamok.nedostayot.push(NEDOSTAYOT_ZHALOVANYE);
  ch = chashiLikha(m);
  assert.deepEqual([ch.rastit.map(id), ch.sbivaet.find((x) => x.id === "strazha")!.v], [["bez_zhalovanya"], M.likhoSlegka]);
  m.mesta.zamok.nedostayot = [];
  // голод — сильно; пустые избы и осень — слегка; вольница — слегка
  m.khozyaystvo.khleb = 0; m.dvory[20].pust = true; m.likho.ruka = "volnitsa"; vMesyats(m, mesyats("torg"));
  ch = chashiLikha(m);
  // и суда давно не было: партии уже больше marka.likhoSudMesyatsev месяцев
  assert.deepEqual(ch.rastit.map((x) => [x.id, x.v]), [["golod", M.likhoSilno], ["suda_net", M.likhoZametno], ["pustye", M.likhoSlegka], ["torg", M.likhoSlegka], ["volnitsa", M.likhoSlegka]]);
  // суд сбивает, без острога — вполсилы; был недавно — «суда нет» снято
  assert.equal(sudByl(m, M.likhoSudMesyatsev), false);
  zapisat(m, { chto: { rod: "bez_kartochki", vid: "yadro_dela" }, reshal: { kto: "nikto" }, vidimost: "na_vidu", metki: ["sud_i_skhod"] });
  assert.equal(chashiLikha(m).sbivaet.find((x) => x.id === "sud")!.v, M.likhoSlegka);
  assert.ok(!chashiLikha(m).rastit.some((x) => x.id === "suda_net"));
  m.mesta.zamok.stupen = "krepko";
  assert.equal(chashiLikha(m).sbivaet.find((x) => x.id === "sud")!.v, M.likhoZametno, "острог — есть куда посадить");
  vMesyats(m, mesyats("torg"), 2);
  assert.ok(chashiLikha(m).rastit.some((x) => x.id === "suda_net"));
  // счёт: порог — ступень; исход карточки и месяц двигают один счёт
  const l = m.likho;
  l.ochki = 0; l.stupen = 0;
  assert.equal(dvinutLikho(m, M.likhoPorog - 1), null);
  assert.equal(dvinutLikho(m, 1), "шалят");
  assert.deepEqual([l.stupen, l.ochki], [1, 0]);
  // месяц: перевес чаши двигает счёт; большой — вдвое; малый — не двигает
  M.likhoRazryv = M.likhoSilno + M.likhoSlegka;
  const n = stykLikha(m, new Rng("лихо"));
  assert.deepEqual([zapis(m, n).vidimost, zapis(m, n).chto.rod === "bez_kartochki" && (zapis(m, n).chto as { vid: string }).vid], ["skryto", VID_LIKHO]);
  assert.equal(l.ochki, 2 * M.likhoMesyats, "голод, пустые избы, торг, вольница, суда нет — перевес велик");
  const m2 = startMarka("ледоход");
  stykLikha(m2, new Rng("лихо"));
  assert.deepEqual([m2.likho.stupen, m2.likho.ochki], [0, -M.likhoMesyats], "старт: стража перевешивает");
  M.likhoRovno = M.likhoZametno + 1;
  stykLikha(m2, new Rng("лихо"));
  assert.equal(m2.likho.ochki, -M.likhoMesyats, "перевес меньше порога — месяц счёт не двигает");
});

test("гнездо и ставки лиха: корчма без присмотра — гнездо; «воруют» — кража из кладовых и беда у перевоза; «лихие люди» — купцы объезжают", () => {
  const m = startMarka("ледоход");
  // корчма без присмотра marka.likhoGnezdoMesyatsev месяцев — гнездо; Сенешаль побывал — гнездо ушло
  for (let i = 1; i <= M.likhoGnezdoMesyatsev; i++) { vMesyats(m, i + 1); stykLikha(m, new Rng(`лихо-${i}`)); }
  assert.deepEqual([m.likho.gnyozda, m.mesta[GNEZDO_MESTO].gnezdo, m.likho.bezPrismotra], [[GNEZDO_MESTO], true, M.likhoGnezdoMesyatsev]);
  assert.ok(chashiLikha(m).rastit.some((x) => x.id === "korchma" && x.v === M.likhoZametno));
  assert.equal(sprosit(m, u.likho("gnezdo")), true);
  m.zapisi.mesta[GNEZDO_MESTO] = { ...m.vremya };
  vMesyats(m, m.vremya.mesyats + 1);
  const n = stykLikha(m, new Rng("лихо"));
  assert.deepEqual([m.likho.gnyozda, m.mesta[GNEZDO_MESTO].gnezdo, m.likho.bezPrismotra], [[], undefined, undefined]);
  assert.ok(zapis(m, n).izmenilos.some((x) => /гнездо ушло из корчмы/.test(x.text)));
  // «воруют»: кража из кладовых — хлеба меньше, строка книг у писаря; беда у перевоза
  M.likhoKrazha = 1; M.ugrozaLikho = 1; M.likhoSledMesyats = 1;
  m.likho.stupen = LIKHO("воруют"); m.likho.ochki = 0;
  const khleb = m.khozyaystvo.khleb, sledov = m.sledy.length;
  const k = stykLikha(m, new Rng("лихо-кража"));
  assert.ok(m.khozyaystvo.khleb < khleb && zapis(m, k).metki.includes("кража"));
  const novye = m.sledy.slice(sledov);
  assert.ok(novye.some((s) => s.kanal === "vedomost" && /в кладовых недостача/.test(s.text) && s.istochnik === "davlenie"));
  assert.ok(novye.some((s) => LIKHO_SLEDY.some((x) => x.text === s.text)), "ступень оставила след");
  assert.equal(m.mesta.perevoz.stupen, "zapushcheno", "у перевоза обнесли возы");
  // «лихие люди»: мыто и сбор тощают
  vMesyats(m, mesyats("mezhen"));
  const myto = (): number => prikhodMesyatsa(m, m.vremya.mesyats).find((x) => x.id === "sbor_korchmy")!.v;
  m.likho.stupen = LIKHO("воруют");
  const bylo = myto();
  m.likho.stupen = LIKHO("лихие люди");
  assert.ok(myto() < bylo && prikhodMesyatsa(m, m.vremya.mesyats).find((x) => x.id === "sbor_korchmy")!.pochemu.includes("лихие люди: купцы объезжают"));
});

test("рука Сенешаля (likho.md, 7): строгость и твёрдая сбивают лихо и стоят жалованья и рук; ослабил твёрдую — скрытое всплывает", () => {
  const m = startMarka("ледоход"), zhal = (): number => raskhodMesyatsa(m, 1).find((x) => x.id === "zhalovanye")!.v, bylo = zhal(), ruk = rukiDerevni(m, "nizhnyaya").svobodnykh;
  assert.equal(smenitRuku(m, "tikho"), null, "та же рука — записи нет");
  const n = smenitRuku(m, "strogost")!;
  assert.deepEqual([m.likho.ruka, zapis(m, n).vidimost, zapis(m, n).reshal.kto, zapis(m, n).metki], ["strogost", "na_vidu", "igrok", ["рука", "strogost"]]);
  assert.ok(chashiLikha(m).sbivaet.some((x) => x.id === "strogost"));
  assert.ok(Math.abs(zhal() - bylo * M.rukaStrogostStrazha) < 0.11, "стража дороже");
  const d = obychnyy(m, "nizhnyaya");
  assert.ok(prichinyDvora(m, d).some((p) => p.id === "tyazhyolaya_sluzhba"), "служба тяжелее — причина дворам");
  // твёрдая: руки в дозоры; лихо копится скрыто
  smenitRuku(m, "tvyordaya");
  assert.equal(rukiDerevni(m, "nizhnyaya").svobodnykh, ruk - M.rukaTvyordayaRuk);
  assert.ok(Math.abs(zhal() - bylo * M.rukaTvyordayaStrazha) < 0.11);
  m.dvory[20].pust = true;
  stykLikha(m, new Rng("лихо")); stykLikha(m, new Rng("лихо-2"));
  assert.equal(m.likho.zapas, 2, "под твёрдой рукой лихо копится скрыто");
  m.likho.zapas = M.likhoPorog; m.likho.ochki = 0;
  const o = smenitRuku(m, "tikho")!;
  assert.deepEqual([m.likho.zapas, m.likho.stupen], [0, 1]);
  assert.ok(zapis(m, o).izmenilos.some((x) => /скрытое всплыло/.test(x.text)));
  assert.equal(byloRanshe(m, { vid: VID_RUKA }).length, 3);
});

test("слово десятника (likho.md, 6): ступень лиха — по докладу, с пристрастием; то же слово не повторяет; что Сенешаль видел сам — точно", () => {
  const m = startMarka("ледоход");
  m.likho.stupen = LIKHO("шалят");
  assert.equal(slovoDesyatnika(m, "preumenshaet"), null, "преуменьшает: «тихо» — то же, что и было");
  const s = slovoDesyatnika(m, "sgushchaet")!;
  assert.deepEqual([s.stupen, s.text, s.pravda, m.zapisi.likho.stupen], [LIKHO("воруют"), "о порядке: в марке «воруют»", "по правде — «шалят»", LIKHO("воруют")]);
  assert.equal(slovoDesyatnika(m, "sgushchaet"), null, "то же слово второй раз не говорит");
  // Сенешаль был в корчме — знает точно, и старое слово десятника этого не перебивает
  m.zapisi.mesta[GNEZDO_MESTO] = { ...m.vremya };
  m.likho.gnyozda.push(GNEZDO_MESTO);
  const sam = slovoDesyatnika(m, "sgushchaet")!;
  assert.deepEqual([sam.stupen, sam.pravda, m.zapisi.likho.stupen, m.zapisi.likho.gnyozda], [LIKHO("шалят"), undefined, LIKHO("шалят"), [GNEZDO_MESTO]]);
  delete m.zapisi.mesta[GNEZDO_MESTO];
  assert.equal(slovoDesyatnika(m, "sgushchaet"), null);
  assert.equal(m.zapisi.likho.stupen, LIKHO("шалят"));
  // в докладе — строкой десятника, сверх счёта пересказа; стол показывает лихо по записям
  m.likho.stupen = LIKHO("лихие люди"); m.zapisi.likho.doklad = 0;
  stykLikha(m, new Rng("лихо"));
  const d = dolozhit(m).doklady.find((x) => x.kto === seat(m, "desyatnik")!.kto);
  assert.ok(d?.stroki.some((x) => /^о порядке: в марке «/.test(x.text)));
  assert.equal(stolModel(m).likho.stupen, STATE_WORDS.likho[m.zapisi.likho.stupen]);
});

test("причины ухода и весы главы (naselenie.md, 1.2): тяга уйти — причины по чашам против того, что держит; слово двора — по тяге", () => {
  const m = startMarka("ледоход");
  // старт: причины — те же, что видны в первый день
  for (const d of m.dvory) assert.deepEqual(prichinyDvora(m, d).map((p) => p.id), d.prichiny, d.id);
  const d = obychnyy(m);
  d.dostatok = "seredniy";
  const t0 = tyagaUyti(m, d);
  assert.deepEqual(t0.giri.slice(0, 3).map((g) => g.chto), ["негде спрятаться", "зверь", "двор держит"]);
  assert.equal(slovoPoTyage(m, d, t0.v), t0.v >= M.dvorVorchitPri ? "vorchit" : "derzhitsya");
  // бедный — голод; недород делает его тяжёлым
  d.dostatok = "bednyy";
  const golod = (): number => tyagaUyti(m, d).giri.find((g) => g.chto === "голод")!.v;
  const obychno = golod();
  m.mir.urozhay = "khudoy";
  assert.ok(Math.abs(golod() / obychno - M.dvorPrichinaTyazhyolaya / M.dvorPrichina) < 0.02);
  delete m.mir.urozhay;
  // крепкому есть что терять; деревня косится — отпускает; добро Сенешаля держит; ушли соседи — уйти легче
  d.dostatok = "krepkiy";
  assert.ok(tyagaUyti(m, d).giri.some((g) => g.chto === "есть что терять" && g.v === -M.dvorKrepkiy));
  m.storony.verkhnyaya = "kosyatsya";
  assert.ok(tyagaUyti(m, d).giri.some((g) => g.chto === "деревня косится" && g.v === M.dvorDoverie));
  m.pamyat.push({ u: d.glava!, kto: m.seneschal.kto, chto: "дал", znak: "dobro", ves: 1, s: 1, kogda: { ...m.vremya } });
  assert.ok(tyagaUyti(m, d).giri.some((g) => g.chto === "помнит добро" && g.v === -M.dvorDobro));
  m.pamyat.at(-1)!.znak = "obida";
  assert.ok(prichinyDvora(m, d).some((p) => p.id === "obida"));
  const sosed = zhilyeDvory(m, "verkhnyaya").find((x) => x !== d && !privyazan(m, x))!;
  sosed.ushyol = { ...m.vremya };
  assert.ok(tyagaUyti(m, d).giri.some((g) => g.chto === "ушли соседи" && g.v === M.dvorMolva));
  // тын поставлен — причина снята; лихо «воруют» без доброй славы суда — неправый суд; добрая слава её снимает
  m.kromka.ukrytie.verkhnyaya = "tyn";
  assert.ok(!prichinyDvora(m, d).some((p) => p.id === "negde_spryatatsya"));
  m.likho.stupen = LIKHO("воруют");
  assert.ok(prichinyDvora(m, d).some((p) => p.id === "nepravyy_sud"));
  m.slava.pravda = 1;
  assert.ok(!prichinyDvora(m, d).some((p) => p.id === "nepravyy_sud"));
  // двор сценария говорит об уходе с первого дня: гиря, пока его причина не снята
  const m2 = startMarka("ледоход"), stsenariy = m2.dvory.filter((x) => m2.niti.some((n) => n.u === x.glava && n.nit === "uyti" && n.otkuda.chto === "stsenariy"));
  assert.equal(stsenariy.length, 2);
  for (const x of stsenariy) {
    const t = tyagaUyti(m2, x);
    assert.ok(t.v >= M.dvorSobiraetsyaPri && (t.giri.some((g) => g.chto === "говорит об уходе с зимы") || t.v > M.dvorSobiraetsyaPri));
    assert.equal(slovoPoTyage(m2, x, t.v), "sobiraetsya", "сценарий: два двора собираются уйти");
  }
  // двор советника и мастера не уходит: слово — не дальше «ворчит»
  const starosta = m2.dvory.find((x) => x.glava === seat(m2, "starosta", "verkhnyaya")!.kto)!;
  assert.deepEqual([privyazan(m2, starosta), slovoPoTyage(m2, starosta, M.dvorSobiraetsyaPri + 5)], [true, "vorchit"]);
});

test("уход двора (naselenie.md, 1.3–1.4): собирается — просит — уходит; целиком или частью; зимой не уходят; не больше меры из деревни за месяц", () => {
  const m = startMarka("ледоход"), stsenariy = m.dvory.filter((x) => m.niti.some((n) => n.u === x.glava && n.nit === "uyti" && n.otkuda.chto === "stsenariy"));
  const nit = (d: Dvor) => m.niti.find((n) => n.u === d.glava && n.nit === "uyti")!;
  M.dvorChastyu = 0; M.dvorUkhodShans = 1;
  // двор собрался — глава идёт просить сам (И37е): на старте нить двора сценария уже на «Просит»
  for (const d of stsenariy) assert.deepEqual([d.slovo, nit(d).stupen, nit(d).idyot, privyazan(m, d)], ["sobiraetsya", 2, true, false]);
  // ручка marka.dvorPrositMesyatsev: с нею глава сперва ждёт — первый конец месяца: слова по весам, срок пошёл, нить главы — «Собирается»
  M.dvorPrositMesyatsev = 1;
  let k = dvoryVKontse(m, new Rng("дворы"));
  for (const d of stsenariy) assert.deepEqual([d.slovo, d.sobiraetsyaS, nit(d).stupen, nit(d).idyot], ["sobiraetsya", m.vremya, 1, true]);
  assert.deepEqual([k.naVidu, zapis(m, k.skryto!).vidimost], [[], "skryto"]);
  // через marka.dvorPrositMesyatsev месяцев — «Просит»: глава идёт к Сенешалю (144)
  vMesyats(m, 1 + M.dvorPrositMesyatsev);
  k = dvoryVKontse(m, new Rng("дворы"));
  for (const d of stsenariy) assert.equal(nit(d).stupen, 2);
  assert.deepEqual(k.naVidu, []);
  // срок вышел — уходят; из деревни за месяц — не больше меры
  M.dvorUkhodZaMesyats = 1;
  vMesyats(m, 1 + M.dvorUkhoditMesyatsev);
  k = dvoryVKontse(m, new Rng("дворы"));
  assert.equal(k.naVidu.length, 1);
  const z = zapis(m, k.naVidu[0]), ushyol = stsenariy.find((d) => d.pust)!, ostalsya = stsenariy.find((d) => !d.pust)!;
  assert.deepEqual([z.chto.rod === "bez_kartochki" && z.chto.vid, z.vidimost, z.kto["глава"], ushyol.slovo, ushyol.ushyol], [VID_DVOR_USHYOL, "na_vidu", [ushyol.glava], "ushyol", m.vremya]);
  assert.match(z.text!, /^двор ушёл: .* верхняя деревня — /);
  assert.ok(ushyol.lyudi.every((id) => chelovek(m, id).net?.chto === "ushyol"));
  assert.deepEqual([pustyeIzby(m).map((d) => d.id), slovoDerevni(m, "verkhnyaya")], [[ushyol.id], STATE_WORDS.derevnya.indexOf("уходят")]);
  assert.ok(m.sledy.some((s) => s.zapis === k.naVidu[0] && /пустой двор с заколоченной дверью/.test(s.text)));
  assert.equal(sprosit(m, u.dvor("pust")), true);
  // сосед ушёл — оставшемуся уйти легче; зимой не уходят
  assert.ok(tyagaUyti(m, ostalsya).giri.some((g) => g.chto === "ушли соседи"));
  vMesyats(m, mesyats("zima"));
  m.kromka.natisk = NATISK("зверь у кромки");
  assert.deepEqual(dvoryVKontse(m, new Rng("дворы")).naVidu, [], "зимой не уходят");
  // дал слово остаться — держит его, пока жетон лежит
  vMesyats(m, mesyats("sev"), 2);
  m.zhetony.push({ ...m.zhetony[0], id: 99, vid: "dolg_seneshalyu", slovo: "chuzhoe", dolzhnik: ostalsya.glava!, sostoyanie: "lezhit", srok: { god: 2, pora: "zhatva" } });
  assert.deepEqual(dvoryVKontse(m, new Rng("дворы")).naVidu, []);
  m.zhetony.pop();
  // уходит частью: взрослый сын, дочь или младший родич; двор слабеет, но стоит, срок начинается заново
  M.dvorChastyu = 1;
  const syn = ostalsya.lyudi.map((id) => chelovek(m, id)).find((p) => (p.dom === "ditya" || p.dom === "rodich") && !p.net && !p.sluzhba && m.vremya.god - p.rodilsya >= M.rabotnikOt && !p.suprug);
  k = dvoryVKontse(m, new Rng("дворы"));
  if (syn) {
    const chast = zapis(m, k.naVidu[0]);
    assert.deepEqual([chast.chto.rod === "bez_kartochki" && chast.chto.vid, ostalsya.pust, ostalsya.sobiraetsyaS], [VID_DVOR_CHASTYU, undefined, m.vremya]);
    assert.ok(chast.kto["ушёл"].every((id) => chelovek(m, id).net?.chto === "ushyol"));
  } else assert.equal(zapis(m, k.naVidu[0]).chto.rod === "bez_kartochki" && (zapis(m, k.naVidu[0]).chto as { vid: string }).vid, VID_DVOR_USHYOL, "уйти частью некому — уходит двор");
  // причина снята — двор успокоился, нить заснула
  const m2 = startMarka("ледоход"), d2 = m2.dvory.find((x) => m2.niti.some((n) => n.u === x.glava && n.nit === "uyti" && n.otkuda.chto === "stsenariy"))!;
  dvoryVKontse(m2, new Rng("дворы"));
  m2.kromka.ukrytie.verkhnyaya = "tyn"; m2.kromka.natisk = NATISK("тихо"); d2.dostatok = "krepkiy";
  dvoryVKontse(m2, new Rng("дворы"));
  assert.deepEqual([d2.slovo, d2.sobiraetsyaS, m2.niti.find((n) => n.u === d2.glava && n.nit === "uyti")!.idyot], ["derzhitsya", undefined, false]);
});

test("волна пришлых (naselenie.md, 2.1): весной и осенью семьи у околиц; сколько — от славы и вестей; каждая семья — эпизод «У околицы»", () => {
  const m = startMarka("ледоход");
  M.volnaOt = 3; M.volnaDo = 3;
  const s = volnaPrishla(m, new Rng("волна"));
  assert.match(s[0].text, /^У околиц — весенняя волна: семей 3 \(.*\); ждут до конца сева\.$/);
  const zhdut = zhdutUOkolits(m);
  assert.equal(zhdut.length, 3);
  for (const g of zhdut) {
    const p = chelovek(m, g.kto);
    assert.deepEqual([g.rod, g.do, g.slot, p.dvor, p.gde], ["volna", { god: 1, mesyats: mesyats("sev", true), dekada: 3, otrezok: 3 }, VOLNA_SLOT, undefined, "stavka"]);
    assert.ok(VOLNA_ORIGINS.some((o) => o.origin === p.origin) && DEREVNI.includes(g.gde as never));
  }
  assert.equal(sprosit(m, u.dvor("volna")), true);
  assert.equal(sprosit(m, u.dvor("volna", { rol: VOLNA_SLOT }), { roli: { [VOLNA_SLOT]: [seat(m, "pisar")!.kto!] } }), false, "роль названа — она из волны");
  assert.equal(sprosit(m, u.dvor("volna", { rol: VOLNA_SLOT }), { roli: { [VOLNA_SLOT]: [zhdut[0].kto] } }), true);
  assert.equal(stolModel(m).mesta.filter((x) => x.derevnya).reduce((a, x) => a + x.derevnya!.uOkolitsy, 0), 3);
  // не в свой месяц волны нет; осенью — в последний месяц жатвы, до конца торга
  const m2 = startMarka("ледоход");
  vMesyats(m2, mesyats("mezhen"));
  assert.deepEqual(volnaPrishla(m2, new Rng("волна")), []);
  vMesyats(m2, mesyats("zhatva", true));
  // слава «здесь принимают» и голод за рекой прибавляют семей; при «лихих людях» пришлые не идут
  M.volnaSlava = 2; M.volnaGolod = 2;
  m2.slava.prinimayut = 1; m2.mir.vesti.push({ text: VOLNA_ORIGINS.find((o) => o.vest)!.vest!, kogda: { ...m2.vremya } });
  assert.match(volnaPrishla(m2, new Rng("волна"))[0].text, /осенняя волна: семей 7 .*ждут до конца торга/);
  assert.deepEqual(zhdutUOkolits(m2)[0].do, { god: 1, mesyats: mesyats("torg", true), dekada: 3, otrezok: 3 });
  const m3 = startMarka("ледоход");
  m3.likho.stupen = LIKHO("лихие люди"); M.volnaLikhie = 0;
  assert.match(volnaPrishla(m3, new Rng("волна"))[0].text, /никто не пришёл/);
  // эпизод (И37ж): одно дело «У околицы» на волну и деревню — в marka.volnaZaDekadu отрезков декады; на роли — первая семья деревни
  const gde = { mesta: ["zamok" as const], vne: [], delo: "doma_v_zamke" }, schyot = { n: 0 }, legli = [];
  for (let o = 1; o <= 3; o++) { m.vremya.otrezok = o; legli.push(...epizodyVolny(m, new Rng(`эпизод-${o}`), gde, schyot)); }
  assert.equal(legli.length, new Set(zhdut.map((g) => g.gde)).size);
  const ev = legli[0], pervaya = zhdut.find((g) => g.gde === ev.gde)!;
  assert.deepEqual([ev.card.id, ev.roli[VOLNA_SLOT], ev.glavnyy, ev.stol, ev.srokDo], [VOLNA_KARTOCHKA, [pervaya.kto], pervaya.kto, true, pervaya.do]);
  assert.ok(chelovek(m, pervaya.kto).natura, "семья на роли — глава развёрнут");
  // остальные семьи той же деревни ждут ответа внутри того же дела; дело лежит на столе — второго на ту же деревню нет
  assert.deepEqual(zhdutOtveta(m, ev.gde as never).map((g) => g.kto), zhdut.filter((g) => g.gde === ev.gde).map((g) => g.kto));
  naStol(m, ev, "okno", "ждёт");
  m.vremya.dekada = 2;
  const snova = [1, 2, 3].flatMap((o) => { m.vremya.otrezok = o; return epizodyVolny(m, new Rng(`снова-${o}`), gde, schyot); });
  assert.ok(snova.every((x) => x.gde !== ev.gde));
  m.vremya.dekada = 1;
  // сборщик сам 161 не тянет: её кладёт слой дворов
  assert.ok(DECK.some((c) => c.id === VOLNA_KARTOCHKA));
  // земли нет и пустых изб нет — принимать некуда: эпизод не ложится
  M.dvoryZemli = 44;
  assert.equal(estZemlya(m), false);
  m.vremya.dekada = 2;
  const pusto = [1, 2, 3].flatMap((o) => { m.vremya.otrezok = o; return epizodyVolny(m, new Rng(`эпизод-2-${o}`), gde, schyot); });
  assert.deepEqual(pusto, []);
});

test("приём у околицы: с ссудой — двор на льготе, ссуда, слава; отказ — семья уходит; на пробу — до конца торга; беглых сверх права — ссора с соседями", () => {
  const m = startMarka("ледоход"), card = cardById(VOLNA_KARTOCHKA);
  M.volnaOt = 4; M.volnaDo = 4; M.beglykhVGod = 0;
  volnaPrishla(m, new Rng("волна"));
  const [a, b, c, d] = zhdutUOkolits(m).map((g) => g.kto), dvorov = zhilyeDvory(m).length;
  const reshit = (kto: string, variant: number): number => {
    const n = zap(m), ev = { card, roli: { [VOLNA_SLOT]: [kto] }, derevnya: "verkhnyaya" as const }, p = chelovek(m, kto);
    // исход карточки: «двор +1» сажает главу семьи на землю — как primenit
    if ((card.variants[variant].outcome.dvory ?? 0) > 0) { const g = m.gosti.find((x) => x.kto === kto)!; m.gosti = m.gosti.filter((x) => x !== g); poselit(m, p.id); }
    posleOkolitsy(m, ev, variant, n);
    return n;
  };
  // пустая изба в деревне — новый двор её занимает
  m.dvory.find((x) => x.derevnya === "verkhnyaya" && !privyazan(m, x))!.pust = true;
  const pustykh = pustyeIzby(m, "verkhnyaya").length;
  chelovek(m, a).origin = "beglyy_s_zakata";
  const slava = m.slava.prinimayut, sosedi = m.doverieSchyot.sosedi ?? 0, n1 = reshit(a, 0), dvorA = dvorById(m, chelovek(m, a).dvor!);
  assert.deepEqual([dvorA.ssuda?.length, dvorA.lgotaDo, m.slava.prinimayut, pustyeIzby(m, "verkhnyaya").length], [3, m.vremya.god + M.lgotaLet, slava + 1, pustykh - 1]);
  assert.ok(zapis(m, n1).metki.includes(METKA_BEGLYE) && (m.doverieSchyot.sosedi ?? 0) < sosedi || m.storony.sosedi === "kosyatsya", "беглых больше, чем позволяет право, — соседи в обиде");
  // каждый приём с ссудой растит славу, как каждый отказ её роняет; без ссуды — не двигает
  reshit(b, 0);
  assert.equal(m.slava.prinimayut, slava + 2);
  assert.equal(zhilyeDvory(m).length, dvorov + 1, "первый занял пустую избу — счёт жилых: плюс один за второго и плюс один за первого, минус пустая");
  // отказ: семья уходит дальше
  reshit(c, 3);
  assert.deepEqual([m.gosti.some((g) => g.kto === c), chelovek(m, c).net?.chto], [false, "ushyol"]);
  // на пробу: живут в деревне без двора до конца торга; к концу торга — садятся двором без ссуды
  reshit(d, 1);
  const g = m.gosti.find((x) => x.kto === d)!;
  assert.deepEqual([g.rod, g.do, chelovek(m, d).dvor], ["prishlyy", { god: 1, mesyats: mesyats("torg", true), dekada: 3, otrezok: 3 }, undefined]);
  M.probaPrizhilsya = 1;
  m.vremya = { ...g.do! };
  const k = dvoryVKontse(m, new Rng("дворы"));
  const prizhilsya = k.naVidu.map((n) => zapis(m, n)).find((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === VID_VOLNA)!;
  assert.match(prizhilsya.text!, /прижился: сел двором без ссуды/);
  assert.deepEqual([dvorById(m, chelovek(m, d).dvor!).dostatok, dvorById(m, chelovek(m, d).dvor!).ssuda, m.gosti.some((x) => x.kto === d)], ["bednyy", undefined, false]);
  // волна, чей срок вышел, уходит дальше
  const m2 = startMarka("ледоход");
  volnaPrishla(m2, new Rng("волна"));
  m2.vremya = { god: 1, mesyats: mesyats("sev", true), dekada: 3, otrezok: 3 };
  const k2 = dvoryVKontse(m2, new Rng("дворы"));
  assert.ok(k2.naVidu.some((n) => /волна схлынула: семей не дождалось ответа и ушло дальше — 4/.test(zapis(m2, n).text!)));
  assert.equal(zhdutUOkolits(m2).length, 0);
});

test("пришлые ждут срок (И37е, ошибка «г»): дело о приёме не срочное и ничьё — ждёт стола до конца волны, без Сенешаля его не решает никто; срок вышел — дело ушло нерешённым, семья — с волной", () => {
  const m = startMarka("ледоход");
  M.volnaOt = 2; M.volnaDo = 2; M.beglykhVGod = 0;
  volnaPrishla(m, new Rng("волна"));
  const [g] = zhdutUOkolits(m), gde = { mesta: ["zamok" as const], vne: [], delo: "doma_v_zamke" };
  const [ev] = epizodyVolny(m, new Rng("эпизод"), gde, { n: 0 });
  // у эпизода срок волны; «не ждёт» у него нет, права «приём пришлых» нет ни у кого
  assert.deepEqual([ev.srokDo, ev.neZhdyot, pravoNichyo(m, ev.card), khozyainPrava(m, ev)], [g.do, false, true, undefined]);
  m.ramka.zaGlavnogo = seat(m, "klyuchnik")!.kto!;
  naStol(m, ev, "okno", "ждёт стола");
  const d = m.stol.at(-1)!;
  assert.deepEqual([d.zhdyot, d.do, d.nichyo, d.reshitBezNego], [true, g.do, true, undefined]);
  // срок не вышел — лежит; вышел — никто за Сенешаля не решил: запись без решавшего, доверие деревни вниз
  const pomnit = (): string => "";
  assert.deepEqual(sgnilo(m, pomnit), []);
  m.vremya = { ...g.do! };
  const [n] = sgnilo(m, pomnit), z = zapis(m, n);
  assert.deepEqual([z.reshal.kto, z.vybor, z.metki.includes("Сенешаль не принял"), m.stol.includes(d)], ["nikto", undefined, true, false]);
  assert.match(z.text!, /срок вышел, а Сенешаль не решил/);
  // семья не дождалась и ушла с волной
  const k = dvoryVKontse(m, new Rng("дворы"));
  assert.ok(k.naVidu.some((x) => /волна схлынула: семей не дождалось ответа и ушло дальше — 2/.test(zapis(m, x).text!)));
  assert.deepEqual([zhdutUOkolits(m).length, chelovek(m, g.kto).net?.chto], [0, "ushyol"]);
  // право дано старосте — дело уже не ничьё: решит хозяин права
  const m2 = startMarka("ледоход");
  volnaPrishla(m2, new Rng("волна"));
  const [ev2] = epizodyVolny(m2, new Rng("эпизод"), gde, { n: 0 });
  m2.ramka.prava.priyom = "krupnoe";
  naStol(m2, ev2, "okno", "ждёт стола");
  assert.deepEqual([pravoNichyo(m2, ev2.card), m2.stol.at(-1)!.nichyo, m2.stol.at(-1)!.reshitBezNego], [false, undefined, khozyainPrava(m2, ev2)!.kto]);
});
// Посадить главу семьи двором — тем же путём, что исход «двор +1».
import { poselitDvor } from "../src/sim/marka/newcomers";
const poselit = (m: Marka, kto: string): void => { poselitDvor(m, "verkhnyaya", chelovek(m, kto)); };

test("фон и достаток: рождения и смерти у строк дворов — раз в четверть года; урожай двигает достаток; разлив бьёт дворы у реки", () => {
  const m = startMarka("ледоход"), lyudey = Object.keys(m.lyudi).length;
  M.rozhdenieKvartal = 1;
  vMesyats(m, 2);
  assert.deepEqual(fonNaseleniya(m, new Rng("фон")), [], "не в свой месяц фона нет");
  vMesyats(m, 4);
  const [s] = fonNaseleniya(m, new Rng("фон"));
  assert.match(s.text, /^В деревнях: родились — у /);
  const deti = Object.values(m.lyudi).slice(lyudey);
  assert.ok(deti.length > 5);
  for (const p of deti) {
    const d = dvorById(m, p.dvor!);
    assert.deepEqual([p.rodilsya, p.dom, d.lyudi.includes(p.id), chelovek(m, p.mat!).suprug, p.krug], [m.vremya.god, "ditya", true, p.otets, "ostalnye"]);
  }
  // достаток от урожая — в месяц нови
  const m2 = startMarka("ледоход"), bednykh = (): number => zhilyeDvory(m2).filter((d) => d.dostatok === "bednyy").length, krepkikh = (): number => zhilyeDvory(m2).filter((d) => d.dostatok === "krepkiy").length;
  M.dostatokUrozhay = 0.5; M.dvorUkhodShans = 0;
  vMesyats(m2, MESYATS_NOVI);
  m2.mir.urozhay = "khudoy";
  const b0 = bednykh(), k0 = krepkikh();
  let k = dvoryVKontse(m2, new Rng("дворы"));
  assert.ok(k.naVidu.some((n) => /недород: дворов обеднело/.test(zapis(m2, n).text!)) && bednykh() > b0 && krepkikh() < k0);
  m2.mir.urozhay = "dobryy";
  const b1 = bednykh();
  k = dvoryVKontse(m2, new Rng("дворы-2"));
  assert.ok(k.naVidu.some((n) => /добрый урожай: дворов поднялось/.test(zapis(m2, n).text!)) && bednykh() < b1);
  // разлив: дворы у реки в нижней деревне беднеют; ступени деревня не теряет
  const m3 = startMarka("ледоход");
  M.bedaShans = 1; M.dvorURekiDolya = 1;
  m3.mir.pogoda = [{ text: "половодье: брода нет, перевоз один", kogda: { ...m3.vremya } }];
  const beda = dvoryVKontse(m3, new Rng("дворы")).naVidu.map((n) => zapis(m3, n)).find((z) => /разлив: вода в избах у реки/.test(z.text!))!;
  assert.deepEqual([beda.gde, beda.kto["двор"].length, m3.mesta.nizhnyaya.stupen], ["nizhnyaya", M.bedaDvorov, "ispravno"]);
});

test("нужда замка (srez.md, 29, «Чего нет»): замок недоедает — верность вниз у тех, кого он кормит; жалованье не выплачено — у служилых, и доверие их вниз", () => {
  const m = startMarka("ледоход"), kh = m.khozyaystvo;
  const sluzhilyy = Object.values(m.lyudi).find((p) => p.sluzhba === "служилый" && p.vernost !== undefined)!, povar = Object.values(m.lyudi).find((p) => p.sluzhba === "повар")!;
  const vS = sluzhilyy.vernost!, vP = povar.vernost!;
  kh.khleb = 1000; kh.serebro = 1000;
  assert.equal(posledstviyaNuzhdy(m, khozyaystvoMesyatsa(m)), null, "всего хватило — записи нет");
  // сбор с корчмы жалованья не покроет
  kh.khleb = 0; kh.serebro = 0; M.zhalovanyeMesyats = 3;
  const khr = khozyaystvoMesyatsa(m);
  assert.ok(zapis(m, khr.zapis).metki.includes(METKA_GOLOD) && m.mesta.zamok.nedostayot.includes(NEDOSTAYOT_ZHALOVANYE));
  const n = posledstviyaNuzhdy(m, khr)!, z = zapis(m, n);
  assert.deepEqual([z.vidimost, z.izZa, z.gde], ["na_vidu", [khr.zapis], "zamok"]);
  assert.match(z.text!, /замок недоедает.*служилые без жалованья/);
  assert.ok(Math.abs(sluzhilyy.vernost! - (vS - M.golodVernost - M.bezZhalovanyaVernost)) < 0.11 && Math.abs(povar.vernost! - (vP - M.golodVernost)) < 0.11);
  assert.ok((m.doverieSchyot.sluzhilye ?? 0) < 0 || m.storony.sluzhilye === "kosyatsya");
  // и это читают чаши лиха и причины дворов
  assert.ok(chashiLikha(m).rastit.some((x) => x.id === "golod") && chashiLikha(m).rastit.some((x) => x.id === "bez_zhalovanya"));
  const bednyy = zhilyeDvory(m).find((d) => d.dostatok === "bednyy")!;
  assert.ok(prichinyDvora(m, bednyy).some((p) => p.id === "golod" && p.tyazhyolaya), "замок сам недоедает — бедному двору помочь нечем");
});

test("Сенешаль-автомат: велит тын деревне без укрытия; суд — когда лихо не тихо; руку по натуре — и не дёргает её", () => {
  const m = startMarka("ледоход"), kh = m.khozyaystvo;
  m.mesta.chasovnya.stupen = "krepko"; m.mesta.zamok.stupen = "krepko"; kh.spryatano = [];
  // тын — сразу за вехами: когда уплата сходится и с его сметой
  kh.serebro = 0;
  assert.deepEqual(rabotyAvtomata(m), []);
  kh.serebro = 5000;
  assert.deepEqual(rabotyAvtomata(m), [{ id: RABOTA_TYN, derevnya: "verkhnyaya" }]);
  m.kromka.ukrytie.verkhnyaya = "tyn";
  assert.ok(!rabotyAvtomata(m).some((x) => x.id === RABOTA_TYN));
  m.kromka.tynGniyot = ["nizhnyaya"];
  assert.deepEqual(rabotyAvtomata(m), [{ id: RABOTA_TYN, derevnya: "nizhnyaya" }], "подгнивший тын — чинить");
  // суд: лихо по записям не тихо, а суда давно не было — «Суд и сход» в плане
  const a = avtomat("ледоход"), plan = (): string[] => a.plan(m, { nMesyatsa: 2, dolzhen: [], dekady: [1, 2, 3] }).dela.map((x) => x.delo);
  vMesyats(m, 2);
  assert.ok(!plan().includes("sud_i_skhod") || m.zapisi.likho.stupen > 0);
  m.zapisi.likho.stupen = 1;
  assert.ok(plan().includes("sud_i_skhod"));
  // рука: жёсткий ставит строгость, когда лихо по записям «воруют» и стражу есть чем платить; недавно менял — не трогает
  const sv = sovetAvtomata(), shag = { nMesyatsa: 2, god: 1, mesyats: 2, dekada: 1, otrezok: 1 }, ramka = () => sv.ramka(m, shag, { repliki: [], mozhnoSdvinut: [] });
  const zhyostok = ramka().ruka === undefined ? (() => { m.zapisi.likho.stupen = M.avtomatStrogostPri; return ramka().ruka === "strogost"; })() : true;
  if (zhyostok) {
    m.mesta.zamok.nedostayot.push(NEDOSTAYOT_ZHALOVANYE);
    assert.equal(ramka().ruka, undefined, "стражу нечем платить — строгость не ставит");
    m.mesta.zamok.nedostayot = [];
    smenitRuku(m, "strogost");
    m.zapisi.likho.stupen = 0;
    assert.equal(ramka().ruka, undefined, "недавно менял — руку не дёргает");
    vMesyats(m, 2 + M.avtomatRukaMesyatsev + 1);
    assert.equal(ramka().ruka, "tikho", "лихо стихло — отпускает");
  }
});

test("файл выборов: «рука: строгость» в рамке — Сенешаль меняет руку на собрании", () => {
  const m = startMarka("ледоход"), v = razobratVybory("месяц 1\nрука: строгость\n");
  assert.deepEqual(v.oshibki, []);
  const k = provestiMesyats(m, poFaylu(v, avtomat("ледоход")));
  assert.equal(m.likho.ruka, "strogost");
  assert.ok(k.sobranie.ruka && zapis(m, k.sobranie.ruka).reshal.kto === "igrok");
  assert.match(mesyatsTekstom(m, k, "igrok"), /Рука Сенешаля — строгость \(была — тихо\)/);
  const plokho = razobratVybory("месяц 1\nрука: железная\n"), m2 = startMarka("ледоход"), k2 = provestiMesyats(m2, poFaylu(plokho, avtomat("ледоход")));
  assert.ok(k2.zametki.some((x) => /руки «железная» нет/.test(x)) && m2.likho.ruka === "tikho");
});

test("давления и дворы в месяце: слой стоит в часах, лихо скрыто от игрока, опись цела; одно семя — один текст", () => {
  for (const semya of ["ледоход", "брод"]) {
    const m = startMarka(semya), igrok = avtomat(semya), teksty: string[] = [];
    for (let i = 0; i < 12; i++) {
      const k = provestiMesyats(m, igrok), tI = mesyatsTekstom(m, k, "igrok"), tD = mesyatsTekstom(m, k, "dizayner");
      teksty.push(tI);
      // стык: кромка — в заставке; лихо — скрытой записью, игроку — только по докладам
      assert.match(tI, /\n {2}Кромка: /, `${semya}, месяц ${k.mesyats}`);
      assert.equal(k.davleniya.length, 1);
      assert.equal(zapis(m, k.davleniya[0]).vidimost, "skryto");
      assert.equal(/растит: |сбивает: |тяга [+−]/.test(tI), false, `${semya}, месяц ${k.mesyats}: игрок видит чаши лиха или весы дворов`);
      assert.match(tD, /\nДАВЛЕНИЯ И ДВОРЫ\n/);
      assert.match(tD, /\n {2}лихо: «/);
      assert.ok(k.dvory?.skryto && zapis(m, k.dvory.skryto).vidimost === "skryto");
      // опись: ступени в границах, слова дворов и срок сходятся, волна — только в свои месяцы, пустая изба занята не больше раза
      assert.ok(m.kromka.natisk >= 0 && m.kromka.natisk <= 3 && m.likho.stupen >= 0 && m.likho.stupen <= 3 && m.kromka.dolgKazny >= 0);
      for (const d of m.dvory) {
        assert.equal(!!d.sobiraetsyaS, d.slovo === "sobiraetsya" && !d.pust, `${semya}: срок «собирается» у двора ${d.id}`);
        if (d.pust) assert.ok(d.lyudi.every((id) => chelovek(m, id).net), `${semya}: в пустом дворе ${d.id} живут`);
        if (d.zanyal) assert.ok(d.pust && dvorById(m, d.zanyal));
      }
      assert.equal(new Set(m.dvory.filter((d) => d.zanyal).map((d) => d.zanyal)).size, m.dvory.filter((d) => d.zanyal).length);
      const volnaMozhet = [mesyats("ledokhod"), mesyats("zhatva", true)].includes(k.mesyats);
      if (!volnaMozhet) assert.equal(zhdutUOkolits(m).length, 0, `${semya}, месяц ${k.mesyats}: волна ждёт не в свой месяц`);
      for (const p of Object.values(m.slava)) assert.ok(p >= -2 && p <= 2);
    }
    // за год что-то случилось: волны были, головы или набеги — в журнале
    assert.ok(m.zhurnal.some((z) => z.chto.rod === "kartochka" && z.chto.card === VOLNA_KARTOCHKA), `${semya}: за год ни одной семьи у околицы`);
    // одно семя — один текст
    const m2 = startMarka(semya), igrok2 = avtomat(semya);
    assert.equal(mesyatsTekstom(m2, provestiMesyats(m2, igrok2), "igrok"), teksty[0]);
  }
});

test("чтение не меняет опись: чаши лиха, цель натиска, тяга двора и сводка для дизайнера", () => {
  const m = nachalo("лес"), bylo = JSON.stringify([m.likho, m.kromka, m.dvory.map((d) => [d.slovo, d.prichiny]), m.zhurnal.length, Object.values(m.lyudi).filter((p) => p.natura).length]);
  chashiLikha(m); tselNatiska(m); zashchity(m);
  for (const d of m.dvory) { prichinyDvora(m, d); tyagaUyti(m, d); gdeStoit(m, d); }
  for (const d of DEREVNI) shansNabega(m, d);
  stolModel(m);
  assert.equal(JSON.stringify([m.likho, m.kromka, m.dvory.map((d) => [d.slovo, d.prichiny]), m.zhurnal.length, Object.values(m.lyudi).filter((p) => p.natura).length]), bylo);
  // где стоит двор — от семени и двора: одно и то же при каждом вопросе; у реки — только в нижней
  assert.ok(m.dvory.every((d) => gdeStoit(m, d) === gdeStoit(m, d) && (d.derevnya === "nizhnyaya" || gdeStoit(m, d) !== "u_reki")));
  assert.ok(m.dvory.some((d) => gdeStoit(m, d) === "u_reki") && m.dvory.some((d) => gdeStoit(m, d) === "na_krayu"));
});
