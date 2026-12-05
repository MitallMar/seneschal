// Итог сверки И37е (задача И37ж; docs/design/srez.md, раздел 44): текст игрока без вилок и правил, имена в падеже, обида от слова, «ждал», помета о пристрастии.
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { BALANCE as B, resetBalance } from "../src/sim/balance";
import { DECK, cardById } from "../src/data/deck";
import { ISKHOD_IGROKU } from "../src/data/marka/iskhody";
import { RAZMETKA, ZHDAL, slovoPriVsekh } from "../src/data/marka/razmetka";
import { VOICE_TOPICS } from "../src/data/marka/voices";
import { NAMES_BASE, NAMES_TINT } from "../src/data/names";
import { Rng } from "../src/sim/rng";
import { padezhPosle, sklonit } from "../src/sim/names";
import { startMarka } from "../src/sim/marka/start";
import { chelovek, seat, vseLyudi, zhiv, type Marka, type PersonId } from "../src/sim/marka/state";
import { zapis, zapisat } from "../src/sim/marka/journal";
import { postavit, slovaMesta } from "../src/sim/marka/cast";
import { avtomat } from "../src/sim/marka/player";
import { naStol, reshitDeloStola } from "../src/sim/marka/resolve";
import { imyaV, sSlovami, sTekstom, type Sobytie } from "../src/sim/marka/events";
import { obidaOtSlova, type Spor } from "../src/sim/marka/spor";
import { pristrastieZapasov, zapasyZastavki } from "../src/sim/marka/khozyaystvo";
import { replika } from "../src/sim/marka/sobranie";
import { provestiMesyats } from "../src/sim/marka/month";
import { mesyatsTekstom } from "../src/sim/marka/text";

afterEach(() => resetBalance());
const SEMENA = ["ледоход", "замок", "герцог"];
const sovetnik = (m: Marka, post: Parameters<typeof seat>[1], derevnya?: "nizhnyaya" | "verkhnyaya"): PersonId => seat(m, post, derevnya)!.kto!;

test("склонение имени (И37ж, «д»): «у Ладана», «к Орсии», «с Милошем»; имена на -о и женские на согласную не склоняются; падеж — по слову перед слотом", () => {
  assert.deepEqual((["r", "d", "v", "t", "p"] as const).map((p) => sklonit("Ладан", false, p)), ["Ладана", "Ладану", "Ладана", "Ладаном", "Ладане"]);
  assert.deepEqual((["r", "d", "v", "t", "p"] as const).map((p) => sklonit("Бриса", true, p)), ["Брисы", "Брисе", "Брису", "Брисой", "Брисе"]);
  assert.deepEqual((["r", "d", "v", "t", "p"] as const).map((p) => sklonit("Орсия", true, p)), ["Орсии", "Орсии", "Орсию", "Орсией", "Орсии"]);
  assert.deepEqual([sklonit("Милош", false, "t"), sklonit("Венда", true, "r"), sklonit("Ольга", true, "r"), sklonit("Ярема", false, "r"), sklonit("Беримир", false, "p")], ["Милошем", "Венды", "Ольги", "Яремы", "Беримире"]);
  assert.deepEqual([sklonit("Борко", false, "r"), sklonit("Вено", false, "d"), sklonit("Божен", true, "r"), sklonit("Любомил, Ладанов сын", false, "r")], ["Борко", "Вено", "Божен", "Любомила, Ладанов сын"]);
  // весь мешок имён склоняется без поломок: имя не теряет основу
  for (const bag of [NAMES_BASE, NAMES_TINT]) for (const [zh, names] of [[false, bag.m], [true, bag.f]] as const) {
    for (const n of names) for (const p of ["r", "d", "v", "t", "p"] as const) assert.ok(sklonit(n, zh, p).startsWith(n.slice(0, -1)), `${n}: ${p}`);
  }
  assert.deepEqual(["у", "У", "двор", "к", "с", "о", "при", "за", "на"].map(padezhPosle), ["r", "r", "r", "d", "t", "p", "p", undefined, undefined]);
  // в тексте карточки: «У {советник}» → «У Ладана»; слот без человека остаётся словом; имя без предлога — как есть
  const m = startMarka("ледоход"), muzh = vseLyudi(m).find((p) => !p.zh && /[нрлд]$/.test(p.imya))!;
  assert.equal(sTekstom(m, "У {советник} второе место пусто. {советник} просит. К {советник} пришли; у {гость} пусто.", { "советник": [muzh.id] }),
    `У ${muzh.imya}а второе место пусто. ${muzh.imya} просит. К ${muzh.imya}у пришли; у гость пусто.`);
  assert.equal(imyaV(m, muzh.id, "t"), `${muzh.imya}ом`);
});

test("тёзки (И37ж, «д»): у живых людей одного места имя не повторяется; в одном деле два человека с одним именем не сходятся", () => {
  for (const semya of SEMENA) {
    const m = startMarka(semya), zovut = new Map<string, number>();
    for (const p of vseLyudi(m).filter(zhiv)) { const k = `${p.gde}|${p.imya}`; zovut.set(k, (zovut.get(k) ?? 0) + 1); }
    assert.deepEqual([...zovut].filter(([, n]) => n > 1), [], semya);
  }
  // тёзка старосты из замка на роль рядом с ним не встаёт
  const m = startMarka("ледоход"), starosta = sovetnik(m, "starosta", "nizhnyaya"), desyatnik = sovetnik(m, "desyatnik");
  chelovek(m, desyatnik).imya = chelovek(m, sovetnik(m, "starosta", "verkhnyaya")).imya = chelovek(m, starosta).imya;
  const r = postavit(m, cardById("kon_k_smotru"), new Rng("тёзки"), 1);
  assert.ok("net" in r && /роли/.test(r.net));
});

test("вилки шаблона (И37ж, «в», «г», «ж»): слово завязки — одно, по месту и по поре; свидетель у «Просит» — староста деревни или никто", () => {
  const prosit = cardById("prosit"), lyudi = cardById("posidet_s_lyudmi"), seno = cardById("seno_za_golovy");
  assert.deepEqual([slovaMesta(prosit, "zamok", "ledokhod")!["где"], slovaMesta(prosit, "verkhnyaya", "ledokhod")!["где"], slovaMesta(prosit, "kromka", "ledokhod")!["где"]], ["у ворот", "у старосты", "на дороге"]);
  assert.deepEqual([slovaMesta(lyudi, "korchma", "sev")!["где"], slovaMesta(lyudi, "nizhnyaya", "sev")!["где"], slovaMesta(lyudi, "chasovnya", "sev")!["где"]], ["У бочки", "У огня", "У стола"]);
  assert.deepEqual([slovaMesta(seno, "zamok", "zima")!["до срока"], slovaMesta(seno, "zamok", "ledokhod")!["до срока"]], ["до ледохода", "до травы"]);
  assert.equal(slovaMesta(cardById("kon_k_smotru"), "zamok", "ledokhod"), undefined);
  // в замке строки о свидетеле нет; в деревне она есть
  const m = startMarka("ледоход"), kto = vseLyudi(m).find((p) => p.zh && p.gde === "verkhnyaya")!.id, starosta = sovetnik(m, "starosta", "verkhnyaya");
  const slova = { "просьба": "Просит тына.", ...slovaMesta(prosit, "zamok", "ledokhod") };
  assert.match(sTekstom(m, sSlovami(prosit.intro!, slova), { "проситель": [kto] }), /дождалась Сенешаля у ворот и не знает, куда деть руки\. Просит тына\.$/);
  const vDerevne = sTekstom(m, sSlovami(prosit.intro!, { "просьба": "Просит тына.", ...slovaMesta(prosit, "verkhnyaya", "ledokhod") }), { "проситель": [kto], "старший": [starosta] });
  assert.match(vDerevne, new RegExp(`у старосты и не знает.* ${chelovek(m, starosta).imya} стоит рядом и молчит: решать не (ему|ей)\\.$`));
  // во всей колоде вилки «— одно, другое, третье —» в завязке нет
  for (const c of DECK) assert.ok(!/ — [а-яё ]+, [а-яё ]+, [а-яё ]+ — /.test(c.intro ?? ""), `${c.n}: вилка в завязке`);
  // 69: племянник — мужчина; 132: «при людях»
  assert.ok(/^При людях обидчик/.test(cardById("kleymyonoy_nazvali").intro!) && !/на свадьбе/.test(JSON.stringify(cardById("kleymyonoy_nazvali"))));
});

test("исход-правило (И37ж, «к»): игрок читает одну ветвь — ту, что вышла; куски ветвей стоят в строке колоды", () => {
  for (const [key, vetvi] of Object.entries(ISKHOD_IGROKU)) {
    const [id, n] = key.split("."), text = cardById(id).variants[Number(n) - 1].outcome.text.toLowerCase();
    for (const s of Object.values(vetvi) as string[]) for (const kusok of s.split("; ")) assert.ok(text.includes(kusok.toLowerCase()), `${key}: «${kusok}» — из строки колоды`);
    assert.ok(vetvi.vsegda ? !vetvi.da && !vetvi.net && !vetvi.obychno : !!(vetvi.da ?? vetvi.net ?? vetvi.obychno), `${key}: либо «всегда», либо ветви подхода`);
    if (!vetvi.vsegda) assert.ok(cardById(id).variants[Number(n) - 1].razgovor, `${key}: ветви подхода — у варианта-разговора`);
  }
  // месяц по автомату: у игрока правил нет, у дизайнера строка колоды как есть
  for (const semya of SEMENA) {
    const m = startMarka(semya), khr = provestiMesyats(m, avtomat(semya)), igrok = mesyatsTekstom(m, khr, "igrok");
    assert.ok(!/сдержит — |подход, который работает|если он был|не тот — /.test(igrok), semya);
  }
});

test("обида от слова (И37ж, 2): десятник при всех назвал взять мерина — староста помнит, чем бы спор ни кончился; сам согласился отдать — обиды нет", () => {
  const m = startMarka("ледоход"), r = postavit(m, cardById("kon_k_smotru"), new Rng("слово"), 1);
  assert.ok("ev" in r);
  const ev = r.ev, desyatnik = ev.roli["десятник"][0], starosta = ev.roli["староста"][0], card = ev.card;
  assert.deepEqual([slovoPriVsekh(card)?.govorit, slovoPriVsekh(card)?.chyo, card.variants[0].chuzhoe], ["десятник", "староста", "староста"]);
  const storona = (kto: PersonId, i: number) => ({ kto, o: { i, variant: card.variants[i] } }) as Spor["storony"][number];
  const resheno = (i: number) => zapisat(m, { chto: { rod: "kartochka", card: card.id, n: card.n }, kto: ev.roli, reshal: { kto: "igrok" }, vidimost: "na_vidu", vybor: { variant: card.variants[i].text, i, giri: [] } });
  const obidy = () => m.pamyat.filter((x) => x.u === starosta && x.kto === desyatnik && x.znak === "obida").length;
  // оба хотят «ехать с одним конным» — мерина назвала завязка: обида есть
  const n1 = resheno(2);
  obidaOtSlova(m, { ev, storony: [storona(desyatnik, 2), storona(starosta, 2)], golosa: [] }, n1);
  assert.equal(obidy(), 1);
  assert.match(zapis(m, n1).izmenilos.at(-1)!.text, /помнит обиду/);
  // староста сам назвал отдать мерина — обиды нет; мерина взяли — обиду кладёт исход, слово второй не кладёт
  obidaOtSlova(m, { ev, storony: [storona(desyatnik, 0), storona(starosta, 0)], golosa: [] }, resheno(2));
  obidaOtSlova(m, { ev, storony: [storona(desyatnik, 0), storona(starosta, 2)], golosa: [] }, resheno(0));
  assert.equal(obidy(), 1);
});

test("«Вечером после совета» на столе (И37ж, «е»): своя завязка — «так и ждёт разговора»; ожидание стоит малой памяти «ждал»", () => {
  const card = cardById("vecherom_posle_soveta");
  assert.deepEqual([RAZMETKA[card.id].zhdal, /так и ждёт разговора с того совета/.test(card.introStol!), B.marka.pamyatZhdal > 0 && B.marka.pamyatZhdal < 1], ["советник", true, true]);
  const m = startMarka("ледоход"), desyatnik = sovetnik(m, "desyatnik"), igrok = avtomat("ледоход"), shag = { nMesyatsa: 1, ...m.vremya, stol: true as const };
  const ev: Sobytie = { n: 1, card, gde: "zamok", roli: { "советник": [desyatnik] }, glavnyy: desyatnik, reshayut: [], stol: true, neZhdyot: false, izZa: [], ves: { v: 1, pochemu: [] } };
  naStol(m, ev, "okno", "ждёт");
  const vernost = chelovek(m, desyatnik).vernost, r = reshitDeloStola(m, m.stol[0], igrok, shag);
  const pam = m.pamyat.find((x) => x.u === desyatnik && x.chto === ZHDAL)!;
  assert.deepEqual([pam.znak, pam.ves, pam.kto, r.vOkne], ["obida", B.marka.pamyatZhdal, m.seneschal.kto, false]);
  assert.ok(zapis(m, r.zapis).izmenilos.some((x) => /ждал[а]? разговора/.test(x.text)));
  assert.ok(vernost === undefined || chelovek(m, desyatnik).vernost !== undefined);
  // ручка в ноль — памяти нет
  const m2 = startMarka("ледоход");
  B.marka.pamyatZhdal = 0;
  naStol(m2, { ...ev, roli: { "советник": [sovetnik(m2, "desyatnik")] } }, "okno", "ждёт");
  reshitDeloStola(m2, m2.stol[0], avtomat("ледоход"), shag);
  assert.ok(!m2.pamyat.some((x) => x.chto === ZHDAL));
});

test("помета о пристрастии в заставке (И37ж, 5): пристрастие ключника по запасам раскрыто в записях — у его слова помета; не раскрыто или его нет — пометы нет", () => {
  let sPristrastiem = 0;
  for (const semya of [...SEMENA, "лес", "брод", "острог", "мёд"]) {
    const m = startMarka(semya), kto = sovetnik(m, "klyuchnik"), pz = pristrastieZapasov(m);
    assert.ok(!/с пристрастием/.test(zapasyZastavki(m)), `${semya}: в записях ничего — пометы нет`);
    m.zapisi.lyudi[kto] = { ...m.zapisi.lyudi[kto], pristrastie: true, poTeme: ["zapasy"] } as never;
    assert.equal(/о запасах \(по записям — с пристрастием\): хлеб/.test(zapasyZastavki(m)), pz.bias !== "bez", `${semya}: ${pz.bias}`);
    if (pz.bias !== "bez") sPristrastiem++;
  }
  assert.ok(sPristrastiem > 0, "среди семян есть ключник с пристрастием");
});

test("чьё слово (И37ж, «л»): строку «вели старосте» староста о себе не говорит", () => {
  const oStaroste = VOICE_TOPICS.flatMap((t) => Object.values(t.stroki).flat()).filter((l) => /(Вели|Скажи) старосте|У старосты мерин/.test(l.text));
  assert.ok(oStaroste.length >= 4 && oStaroste.every((l) => l.neSam?.includes("starosta")));
  for (const semya of SEMENA) {
    const m = startMarka(semya);
    for (const t of VOICE_TOPICS) for (const s of m.sovet.filter((x) => x.post === "starosta" && x.kto)) {
      assert.ok(!/(Вели|Скажи) старосте|У старосты мерин/i.test(replika(m, t, s, s.kto!).text), `${semya}, ${t.id}`);
    }
  }
});
