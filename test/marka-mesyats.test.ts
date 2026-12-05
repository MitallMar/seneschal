// «Месяц текстом» — движок месяца нового ядра (задача И37а; docs/design/svyazi.md, разделы 4, 6, 8; docs/design/srez.md, разделы 6 и 13):
// часы, сборщик событий, окно дела, кто решает невыбранное, Сенешаль-автомат и файл выборов, вывод в два вида.
import { test, afterEach } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { BALANCE as B, resetBalance } from "../src/sim/balance";
import { DECK, cardById, cardDecider } from "../src/data/deck";
import { THREAD_DEFS } from "../src/data/threads";
import { Rng } from "../src/sim/rng";
import { startMarka } from "../src/sim/marka/start";
import { OPIS, chelovek, schyotKogda, seat, type Marka, type PersonId } from "../src/sim/marka/state";
import { zapis, zapisat } from "../src/sim/marka/journal";
import { postavit, povtorSChelovekom, slotyKartochki, sovetnikSfery } from "../src/sim/marka/cast";
import { dobraya, pozvat, sozrevaet, uTseli, type GdeSeneshal } from "../src/sim/marka/collect";
import { avtomat, delaMesyatsa, gdeDelo, ugodya, type Igrok } from "../src/sim/marka/player";
import { poFaylu, razobratVybory } from "../src/sim/marka/choices";
import { naStol, reshitBezSeneshalya, reshitIgrokom, reshitSamo } from "../src/sim/marka/resolve";
import { nomerMesyatsa, provestiMesyats, provestiMesyatsy } from "../src/sim/marka/month";
import { mesyatsTekstom } from "../src/sim/marka/text";
import { igroku, iskhodIgroku, ktoSlovo, type KhronikaMesyatsa, type Sobytie } from "../src/sim/marka/events";
import { digest, dump, nachalo } from "./_marka";

afterEach(() => resetBalance());

const DOMA: GdeSeneshal = { mesta: ["zamok"], vne: [], delo: "doma_v_zamke" };
const sovetnik = (m: Marka, post: Parameters<typeof seat>[1], derevnya?: "nizhnyaya" | "verkhnyaya"): PersonId => seat(m, post, derevnya)!.kto!;
const polozhit = (m: Marka, card: string, gde = {}): Sobytie => {
  const r = postavit(m, cardById(card), new Rng(`тест/${card}`), 1, gde);
  if ("net" in r) throw new Error(`${card} не легла: ${r.net}`);
  return r.ev;
};
const tekst = (m: Marka, khr: KhronikaMesyatsa[]): string => khr.map((k) => `${mesyatsTekstom(m, k, "igrok")}\n${mesyatsTekstom(m, k, "dizayner")}`).join("\n");
function partiya(semya: string, mesyatsev: number, igrok?: (sam: Igrok) => Igrok): { m: Marka; khr: KhronikaMesyatsa[]; text: string } {
  const m = startMarka(semya), sam = avtomat(semya), khr = provestiMesyatsy(m, igrok ? igrok(sam) : sam, mesyatsev);
  return { m, khr, text: tekst(m, khr) };
}

// ---------- часы месяца (раздел 4) ----------
test("часы месяца: стык месяцев → план → три декады по три отрезка → стык декад → конец месяца; время встаёт на первый отрезок следующего", () => {
  const { m, khr: [k] } = partiya("ледоход", 1);
  assert.deepEqual([k.god, k.mesyats, k.dekady.map((d) => d.otrezki.length)], [1, 1, [3, 3, 3]]);
  assert.deepEqual(m.vremya, { god: 1, mesyats: 2, dekada: 1, otrezok: 1 });
  for (const d of k.dekady) assert.deepEqual(d.otrezki.map((o) => [o.kogda.dekada, o.kogda.otrezok]), [[d.dekada, 1], [d.dekada, 2], [d.dekada, 3]]);
  // записи часов: стык месяцев, план, итог — на виду; старт — первая запись
  const vidy = m.zhurnal.filter((z) => z.chto.rod === "bez_kartochki").map((z) => (z.chto.rod === "bez_kartochki" ? z.chto.vid : ""));
  // после стыка — собрание: слово советников, споры, рамка; потом план (22.1)
  // вторая запись старта — зима до начала партии: колокол треснул в мороз (И37е)
  assert.deepEqual([vidy[0], vidy[1], vidy[2], vidy.at(-1)], ["start", "zimoy", "styk_mesyatsev", "itog_mesyatsa"]);
  // за стыком — скрытая запись лиха: давление пересчитало ступень (И37г2); силы выбрали ход месяца (И37г4): по ледоходу служилые в ставке; потом собрание
  assert.deepEqual(vidy.slice(3, 7), ["likho", "sluzhilye_v_stavke", "vybor_khoda", "vybor_khoda"]);
  assert.ok(vidy.indexOf("replika") === 7 && vidy.indexOf("plan") > vidy.lastIndexOf("replika", vidy.indexOf("plan")), "собрание — до плана");
  assert.equal(zapis(m, k.plan.zapis).reshal.kto, "igrok");
  // план автомата: три дела; смотр по ледоходу — в декаду жетона, со старшим воспитанником; за главного — ключница
  assert.equal(k.plan.dela.length, 3);
  assert.deepEqual(k.plan.dela[1].delo, "smotr_po_ledokhodu");
  assert.equal(chelovek(m, k.plan.dela[1].sNim![0]).sluzhba, "воспитанник");
  assert.equal(k.plan.zaGlavnogo, sovetnik(m, "klyuchnik"));
  assert.deepEqual(k.dekady[1].otrezki[0].gde, ["doroga", "stavka"]);
  // место дела освещено до конца месяца; Сенешаль к собранию дома
  assert.deepEqual(m.mesta.zamok.osveshchenoDo, { god: 1, mesyats: 1, dekada: 3, otrezok: 3 });
  assert.deepEqual([m.seneschal.gde, m.seneschal.mesta, m.seneschal.sNim], ["zamok", ["zamok"], []]);
  assert.equal(nomerMesyatsa(m.vremya), 2);
  // год идёт дальше: двенадцать месяцев — и время во втором году
  const god = partiya("замок", 12);
  assert.deepEqual(god.m.vremya, { god: 2, mesyats: 1, dekada: 1, otrezok: 1 });
  assert.deepEqual(god.khr.map((x) => x.mesyats), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]);
});

test("одно семя и один файл выборов — один текст; у другого семени месяц другой", () => {
  const a = partiya("ледоход", 2), b = partiya("ледоход", 2);
  assert.equal(a.text, b.text);
  assert.equal(dump(a.m), dump(b.m));
  assert.notEqual(a.text, partiya("лес", 2).text);
  const fayl = "месяц 1\nплан: Дома в замке | Смотр по ледоходу | Объезд деревни: верхняя\n1.1: Конь к смотру = Занять коня у соседа\n";
  const sFaylom = () => partiya("ледоход", 2, (sam) => poFaylu(razobratVybory(fayl), sam));
  assert.equal(sFaylom().text, sFaylom().text);
  assert.notEqual(sFaylom().text, a.text);
  // два вида одного месяца: игрок скрытого слоя не видит, дизайнер видит журнал с гирями
  const igrok = mesyatsTekstom(a.m, a.khr[0], "igrok"), dizayner = mesyatsTekstom(a.m, a.khr[0], "dizayner");
  assert.match(igrok, /как видит игрок/);
  // «раскрыто» — слово записей Сенешаля, а не скрытого слоя
  assert.equal(/(?<!ра)скрыто|гири|сборщик/.test(igrok), false, "скрытый слой игроку не печатается");
  assert.match(dizayner, /взгляд дизайнера[\s\S]*сборщик: по времени и повторам прошло[\s\S]*гири:[\s\S]*СЧЁТЧИК РИТМА/);
  for (const chast of ["ЗАСТАВКА", "СОБРАНИЕ СОВЕТА", "ДЕКАДА 1", "ДЕКАДА 2", "ДЕКАДА 3", "КОНЕЦ МЕСЯЦА", "Вехи испытания"]) { assert.ok(igrok.includes(chast), chast); assert.ok(dizayner.includes(chast), chast); }
});

test("текст игрока (И37е): ссылки на документы, номера карточек и слова автора игроку не печатаются; у молвы есть содержание; запасы в заставке — слово ключника; в шапке спора — те, кто говорит", () => {
  // правило чистки: что уходит из строки для игрока и что остаётся
  assert.deepEqual([
    "гость скамейки (naselenie.md, 4), жетон «место гостю»", "на ней 160 «Чаша за союз», 148 «Посидеть с людьми»", "сруб у деревни на картинке", "на картинке видно запустение",
    "опрятно, видно на картинке", "без мыта, но по лору обозник так и утонул", "служилые нужны к смотру». По лору больше всего зверя по первому снегу", "новоселье, дым над новой избой (заставка, koncept-3.md, 4)", "умерли — Велена (80)", "жетон «долг вдовы — к торгу»",
  ].map(igroku), [
    "гость скамейки, жетон «место гостю»", "на ней «Чаша за союз», «Посидеть с людьми»", "сруб у деревни", "видно запустение",
    "опрятно", "без мыта, но обозник так и утонул", "служилые нужны к смотру». Больше всего зверя по первому снегу", "новоселье, дым над новой избой", "умерли — Велена (80)", "жетон «долг вдовы — к торгу»",
  ]);
  assert.deepEqual(["личная просьба (88)", "обмана нет (как у 100.2). В записях", "ищут обход по льду (карточка 29)"].map(iskhodIgroku), ["личная просьба", "обмана нет. В записях", "ищут обход по льду"]);
  // название варианта — кнопка игрока: ссылок в нём нет и в данных
  for (const c of DECK) for (const v of c.variants) assert.equal(iskhodIgroku(v.text), v.text, `${c.n}: «${v.text}»`);
  // у следа молвы есть содержание — о чём говорят: в колоде и в каталоге нитей
  for (const c of DECK) for (const t of c.traces) if (t.gde.includes("molva")) assert.ok(!/^молва( гром\S+)?$/.test(t.text), `${c.n}: молва без содержания`);
  for (const t of THREAD_DEFS) for (const s of t.steps) for (const x of s.traces) if (x.gde === "molva") assert.ok(x.text.split(/\s*\(/)[0].trim().length > 5, `${t.id}, «${s.name}»: молва без содержания`);
  // месяц по файлу выборов сверки на двух семенах: слов автора в виде игрока нет
  const fayl = readFileSync(fileURLToPath(new URL("../docs/design/sverka/vybory.txt", import.meta.url)), "utf8");
  for (const semya of ["ледоход", "герцог"]) {
    const { m, khr } = partiya(semya, 1, (sam) => poFaylu(razobratVybory(fayl), sam)), igrok = mesyatsTekstom(m, khr[0], "igrok"), k = khr[0];
    assert.equal(/\.md\b|на картинке|не получило:|по лору|\d «|— «молва»|\(И\d/.test(igrok), false, `${semya}: слова автора в виде игрока`);
    // запасы в заставке подписаны: это слово ключника; сказал «хватит» — на собрании о том же запасе не тревожится
    const klyuchnik = sovetnik(m, "klyuchnik");
    assert.match(igrok, new RegExp(`\\n  ${ktoSlovo(m, klyuchnik).replace(/^./, (x) => x.toUpperCase())} о запасах: хлеб — «(хватит|впритык|не хватит)», сено — «`), semya);
    if (/о запасах: хлеб — «хватит»/.test(igrok)) assert.ok(!k.sobranie.repliki.some((r) => r.kto === klyuchnik && r.tema === "khleb_vprityk"), `${semya}: ключник назвал «хватит» и молчит о хлебе`);
    // шапка спора: только стороны и голоса — сосед, что на роли без слова, в списке не стоит
    for (const x of k.sobranie.spory) {
      const shapka = igrok.split("\n").find((l) => l.includes(`«${x.spor.ev.card.name}» — `) && /^\s+\d+\. (Спор|Сошлись сами) /.test(l))!, govoryat = new Set([...x.spor.storony.map((st) => st.kto), ...x.spor.golosa.map((g) => g.kto)]);
      for (const id of Object.values(x.spor.ev.roli).flat()) assert.equal(shapka.includes(ktoSlovo(m, id)), govoryat.has(id), `${semya}: ${ktoSlovo(m, id)} в шапке спора`);
    }
  }
});

test("отпечаток месяца: ход партий нового ядра не меняется незаметно (намеренно — UPDATE_SNAPSHOT=1 npm test)", () => {
  const file = fileURLToPath(new URL("./marka-month.snapshot.json", import.meta.url));
  const now = Object.fromEntries(["ледоход", "герцог"].map((semya) => { const p = partiya(semya, 3); return [semya, { opis: digest(dump(p.m)), tekst: digest(p.text) }]; }));
  if (process.env.UPDATE_SNAPSHOT || !existsSync(file)) writeFileSync(file, `${JSON.stringify(now, null, 2)}\n`);
  assert.deepEqual(now, JSON.parse(readFileSync(file, "utf8")), "три месяца нового ядра изменились: если так задумано — UPDATE_SNAPSHOT=1 npm test и сказать об этом в коммите");
});

// ---------- файл выборов (srez.md, 6) ----------
test("файл выборов: план, спутник, за главного, эпизод и вариант по шагам; где файл молчит — автомат; что не сработало — в заметки", () => {
  const v = razobratVybory([
    "# бумажный месяц", "месяц 1", "план: Дома в замке | Смотр по ледоходу | Объезд деревни: верхняя", "с собой 2: ловчий", "за главного: писарь",
    "1.1: Конь к смотру = 2", "1.2: Нет такой карточки = 1", "1.3: -", "стол: Паёк челяди = Урезать", "ерунда какая-то", "месяц 2", "план: К луне | Дома в замке",
  ].join("\n"));
  assert.deepEqual(Object.keys(v.mesyatsy), ["1", "2"]);
  assert.deepEqual(v.oshibki, ["строка 10: не понял «ерунда какая-то»"]);
  assert.deepEqual(v.mesyatsy[1].shagi["1.1"], [{ epizod: "Конь к смотру", variant: "2", stroka: 6 }]);
  // писаря смотрим на старте: за два месяца он может и уйти из марки
  const pisar = sovetnik(nachalo("ледоход"), "pisar"), { m, khr } = partiya("ледоход", 2, (sam) => poFaylu(v, sam));
  const [k1, k2] = khr;
  assert.deepEqual(k1.plan.dela.map((p) => [p.delo, p.mesto]), [["doma_v_zamke", undefined], ["smotr_po_ledokhodu", undefined], ["obezd_derevni", "verkhnyaya"]]);
  assert.deepEqual([k1.plan.dela[1].sNim, k1.plan.zaGlavnogo], [[sovetnik(m, "lovchiy")], pisar]);
  // угодья деревни — как на старте: за два месяца её староста может уйти из марки
  assert.deepEqual(k1.dekady[2].otrezki[0].gde, ugodya(nachalo("ледоход"), "verkhnyaya"));
  // шаг 1.1: если «Конь к смотру» был в окне — взят он и вариант 2; иначе — заметка
  const pervyy = k1.dekady[0].otrezki[0], vzyat = pervyy.razygrano.find((r) => r.vybran);
  if (pervyy.razygrano.some((r) => r.vOkne && r.ev.card.id === "kon_k_smotru")) {
    assert.equal(vzyat!.ev.card.id, "kon_k_smotru");
    assert.equal(zapis(m, vzyat!.zapis).vybor!.variant, "Занять коня у соседа");
  } else assert.ok(k1.zametki.some((z) => z.includes("строка 6")));
  // шаг 1.3 «-»: Сенешаль не берёт ничего
  assert.equal(k1.dekady[0].otrezki[2].razygrano.some((r) => r.vybran), false);
  assert.ok(k1.zametki.some((z) => z.includes("строка 10: не понял")), "ошибка разбора — в заметках первого месяца");
  assert.ok(k1.dekady[0].otrezki[1].razygrano.every((r) => !r.vOkne) || k1.zametki.some((z) => z.includes("строка 7") && z.includes("решил автомат")));
  // месяц 2: дела «К луне» нет — заметка, декада по автомату; вторая — как в файле
  assert.ok(k2.zametki.some((z) => z.includes("дела «К луне» в списке дел нет")));
  assert.equal(k2.plan.dela[1].delo, "doma_v_zamke");
  assert.match(mesyatsTekstom(m, k1, "dizayner"), /ЗАМЕТКИ\n {2}файл выборов/);
});

// ---------- сборщик (раздел 8) ----------
test("сборщик, сито ролей (8.3): на каждый слот — человек; повод о роли читается у кандидата; нет человека — карточка не ложится", () => {
  const m = startMarka("ледоход");
  // «Конь к смотру»: жетон «люди к смотру» лежит — ложится в замке, десятник и староста на ролях, решают они
  const kon = polozhit(m, "kon_k_smotru");
  assert.deepEqual([kon.gde, kon.roli["десятник"], kon.reshayut.length, kon.stol], ["zamok", [sovetnik(m, "desyatnik")], 2, false]);
  assert.ok(kon.roli["староста"].every((id) => [sovetnik(m, "starosta", "nizhnyaya"), sovetnik(m, "starosta", "verkhnyaya")].includes(id)));
  // «Сена служилым не дам» (63): нужна обида старосты на десятника — на старте её нет
  const seno = postavit(m, cardById("sena_sluzhilym_ne_dam"), new Rng("а"), 1);
  assert.ok("net" in seno && /повод/.test(seno.net));
  // обида появилась, сена не хватает — карточка ложится; из-за чего — запись, где староста обижен
  const starosta = sovetnik(m, "starosta", "nizhnyaya"), desyatnik = sovetnik(m, "desyatnik");
  m.pamyat.push({ u: starosta, kto: desyatnik, chto: "мерин", znak: "obida", ves: 1, s: 1, kogda: { ...m.vremya } });
  m.zhurnal.push({ ...m.zhurnal[0], n: 2 });
  m.pamyat[0].s = 2;
  // обиды мало (И37ж): 63 выходит следом за делом о сене (178), когда служилым сена не досталось, — без такого дела карточке не лечь
  const rano = postavit(m, cardById("sena_sluzhilym_ne_dam"), new Rng("а"), 1, { mesta: ["nizhnyaya"] });
  assert.ok("net" in rano && /повод/.test(rano.net));
  // «Купить у соседей» служилых не обделяет — тоже мало; «Занять у деревни», «Коней на выгон», «солома» — повод
  const seno178 = cardById("seno_do_travy"), delo178 = (i: number) => zapisat(m, {
    chto: { rod: "kartochka", card: seno178.id, n: seno178.n }, kto: {}, reshal: { kto: "igrok" }, vidimost: "na_vidu", vybor: { variant: seno178.variants[i].text, i, giri: [] },
  });
  delo178(0);
  const kupili = postavit(m, cardById("sena_sluzhilym_ne_dam"), new Rng("а"), 1, { mesta: ["nizhnyaya"] });
  assert.ok("net" in kupili && /повод/.test(kupili.net));
  delo178(2);
  const ev = polozhit(m, "sena_sluzhilym_ne_dam", { mesta: ["nizhnyaya"] });
  assert.deepEqual([ev.roli["староста"], ev.roli["десятник"], ev.izZa.includes(2), ev.derevnya, ev.gde], [[starosta], [desyatnik], true, "nizhnyaya", "nizhnyaya"]);
  // жреца в марке нет — карточка с ролью «жрец» не ложится
  const zhrets = DECK.find((c) => slotyKartochki(c)[0]?.slot === "жрец" && c.kind === "sobytie" && !c.usl.length);
  if (zhrets) { const r = postavit(m, zhrets, new Rng("а"), 1); assert.ok("net" in r && r.net.includes("жрец")); }
  // приезжего сборщик приводит сам (8.2): скупщик создан, остаётся в мире гостем
  const lyudey = Object.keys(m.lyudi).length;
  const skupshchik = polozhit(m, "skupshchik_nochuet_u");
  const gost = chelovek(m, skupshchik.roli["скупщик"][0]);
  assert.deepEqual([Object.keys(m.lyudi).length, gost.sluzhba, !!gost.natura, m.gosti.some((g) => g.kto === gost.id)], [lyudey + 1, "скупщик", true, true]);
  // карточка не сошлась — приезжий в мире не остаётся
  const doProby = Object.keys(m.lyudi).length;
  for (const c of DECK.filter((x) => x.kind === "sobytie")) postavit(m, c, new Rng(`проба/${c.id}`), 1, { mesta: ["shakhta"] });
  assert.equal(Object.keys(m.lyudi).length, doProby);
  // человек, который решает, развёрнут и поднят в видные
  for (const id of [...kon.reshayut, ...ev.reshayut]) assert.ok(chelovek(m, id).natura && chelovek(m, id).krug !== "ostalnye");
});

test("сборщик, сито времени (8.6) и повторы (8.5): срок — только в свою пору; сезон — и вне её, если позвала «дальше» или нить; с теми же людьми — не второй раз", () => {
  const m = startMarka("ледоход"), schyot = { n: 0 };
  const lyogli = new Set<string>();
  for (let i = 0; i < 12; i++) for (const ev of sozrevaet(m, new Rng(`с/${i}`), DOMA, schyot, () => false).sobytiya) {
    const c = ev.card;
    assert.ok(["sobytie", "predanie", "vest"].includes(c.kind) || (c.kind === "epizod" && c.delo === DOMA.delo), `${c.n}: ход силы, опору и чужой эпизод сборщик не тянет`);
    assert.ok(!c.outside, `${c.n}: за пределами марки без Сенешаля не ложится`);
    const mes = c.usl.flatMap((x) => ("ili" in x ? [] : [x])).find((x) => x.rod === "vremya" && x.chto === "mesyatsy")?.mesyatsy;
    assert.ok(c.when === "lyuboy" || c.when === "ledokhod" || mes?.includes("ledokhod") || (c.kogda === "sezon" && !!c.thread), `${c.n}: не в свою пору`);
    // карточку-ступень нить зовёт к каждому, у кого она на этой ступени (8.5): вторая за месяц — только с другим человеком в главной роли
    const klyuch = c.thread ? `${c.id}/${ev.glavnyy}` : c.id;
    assert.equal(lyogli.has(klyuch), false, `${c.n}: вторая за месяц`);
    lyogli.add(klyuch);
    assert.deepEqual(m.ritm.vypadalo[c.id].at(-1), { kogda: m.vremya, ...(ev.glavnyy ? { kto: ev.glavnyy } : {}) });
  }
  assert.ok(lyogli.size >= 5, `на старте ложится хотя бы пять карточек, легло ${lyogli.size}`);
  // один человек в главной роли — не больше marka.glavnykhVMesyats событий в месяц
  for (const n of Object.values(m.ritm.glavnye)) assert.ok(n <= B.marka.glavnykhVMesyats);
  // повтор с тем же человеком: обычная карточка — никогда, карточка-ступень — после срока повтора
  const kon = cardById("kon_k_smotru"), glavnyy = m.ritm.vypadalo[kon.id]?.at(-1)?.kto ?? sovetnik(m, "desyatnik");
  m.ritm.vypadalo[kon.id] = [{ kogda: { ...m.vremya }, kto: glavnyy }];
  assert.equal(povtorSChelovekom(m, kon, glavnyy), true);
  assert.equal(povtorSChelovekom(m, kon, "ch999"), false);
  // строка «дальше» зовёт карточку: она ждёт своего повода; ход силы сборщик не ждёт
  pozvat(m, "sledy_na_ldu", 1, {});
  pozvat(m, "revizor", 1, {});
  assert.deepEqual(m.ritm.zhdut.map((z) => z.card).filter((c) => ["sledy_na_ldu", "revizor"].includes(c)), ["sledy_na_ldu"]);
  // знаки карточек: доброе — по разметке знака (razmetka.ts); рядом с целью — дворы, жетон, испытание
  assert.deepEqual(DECK.filter(dobraya).map((c) => c.n), [85, 88, 94, 102, 138, 148, 159, 160, 161, ...Array.from({ length: 14 }, (_, i) => 164 + i)]);
  assert.equal(uTseli(cardById("kon_k_smotru")), true);
});

test("сборщик, ритм (8.4): тихий месяц — бюджет вдвое меньше; ручки бюджета действуют сразу", () => {
  const sobytiy = (tikhiy: boolean, ot: number, do_: number): number => {
    B.marka.sobytiyOt = ot; B.marka.sobytiyDo = do_; B.marka.oknoOt = 0; B.marka.oknoDo = 0;
    const m = startMarka("герцог");
    if (tikhiy) m.ritm.tikhiy = true;
    return sozrevaet(m, new Rng("ритм"), DOMA, { n: 0 }, () => false).sobytiya.length;
  };
  assert.equal(sobytiy(false, 0, 0), 0);
  assert.equal(sobytiy(false, 4, 4), 4);
  assert.equal(sobytiy(true, 4, 4), 2);
});

// ---------- окно и невыбранное (раздел 6) ----------
test("окно (6.2–6.3): эпизод — дело стола или спор там, где Сенешаль; не больше трёх; игрок берёт один; скрытое эпизодом не становится", () => {
  for (const semya of ["ледоход", "замок", "лес"]) {
    const { m, khr } = partiya(semya, 1);
    for (const d of khr[0].dekady) for (const o of d.otrezki) {
      const okno = o.razygrano.filter((r) => r.vOkne);
      assert.ok(okno.length <= B.marka.oknoDo, `${semya}: в окне ${okno.length}`);
      assert.ok(okno.filter((r) => r.vybran).length <= 1);
      for (const r of okno) {
        assert.ok(o.gde.includes(r.ev.gde!), `${semya}: эпизод «${r.ev.card.name}» не там, где Сенешаль`);
        assert.ok(r.ev.stol || r.ev.card.level === "peresechenie");
        assert.ok(!r.ev.card.skryto);
      }
      // взятый эпизод решил игрок: запись на виду, у вариантов — слово «по душе … круто против»
      for (const r of o.razygrano.filter((x) => x.vybran)) {
        const z = zapis(m, r.zapis);
        assert.deepEqual([z.reshal.kto, z.vidimost, r.itog, r.slova!.length], ["igrok", "na_vidu", "igrok", r.ev.card.variants.length]);
      }
      // личное и должностное решают сами — запись скрыта
      for (const r of o.razygrano.filter((x) => !x.vOkne && x.itog === "sami")) assert.equal(zapis(m, r.zapis).vidimost, "skryto");
      assert.equal(o.tikho, !okno.length && !o.stroki.length && !o.doshlo.length);
    }
  }
});

test("невыбранное (6.4): личное — сам человек; спор — участники, а не сошлись — на стол; дело стола — советник с правом в рамке, без права ждёт Сенешаля", () => {
  const m = startMarka("ледоход"), klyuchnik = sovetnik(m, "klyuchnik");
  // должностное «Паёк челяди»: право «выдача из запаса» у ключницы — сам: решает она, запись скрыта
  const payok = polozhit(m, "payok_chelyadi"), r1 = reshitSamo(m, payok, false), z1 = zapis(m, r1.zapis);
  assert.deepEqual([r1.itog, z1.reshal, z1.vidimost], ["sami", { kto: "chelovek", id: klyuchnik }, "skryto"]);
  assert.ok(z1.vybor!.giri.length > 0 && payok.card.variants.some((v) => v.text === z1.vybor!.variant));
  // право забрано — «всё ко мне»: условие «выше» сходится до решения, дело идёт на стол
  const m2 = startMarka("ледоход");
  m2.ramka.prava.vydacha = "vsyo";
  const r2 = reshitSamo(m2, polozhit(m2, "payok_chelyadi"), false);
  assert.deepEqual([r2.itog, zapis(m2, r2.zapis).vidimost, m2.stol.map((d) => [d.card, d.otkuda, d.zhdyot])], ["na_stol", "na_stole", [["payok_chelyadi", "vyshe", true]]]);
  // спор «Конь к смотру»: карточка поднимается на стол — не сошлись: в очередь; сошлись — исход применён
  const kon = polozhit(m, "kon_k_smotru"), r3 = reshitSamo(m, kon, false), z3 = zapis(m, r3.zapis);
  if (r3.itog === "ne_soshlis") { assert.equal(z3.vybor!.neSoshlis, true); assert.equal(m.stol.at(-1)!.otkuda, "spor"); } else assert.equal(z3.text, "сошлись");
  // дело стола, которое Сенешаль не взял: советника на ролях нет — права нет, дело ждёт в очереди стола
  const brat = polozhit(m, "brat_s_pustoy_telegoy");
  assert.equal(cardDecider(brat.card).kto, "seneschal");
  const naRolyakh = Object.values(brat.roli).flat().some((id) => m.sovet.some((s) => s.kto === id));
  const r4 = reshitSamo(m, brat, true);
  if (!naRolyakh) assert.deepEqual([r4.itog, m.stol.at(-1)!.card, m.stol.at(-1)!.otkuda], ["na_stol", "brat_s_pustoy_telegoy", "okno"]);
  // крупная трата советника — по праву трат на стол
  const m3 = startMarka("ледоход");
  const ushastaya = polozhit(m3, "ushastaya_na_vyshku");
  const dorogoy = ushastaya.card.variants.findIndex((v) => v.outcome.serebro === -2), serebro = m3.khozyaystvo.serebro;
  B.marka.sluchayBaza = 0; B.marka.sluchayCherta = 0;
  const r5 = reshitSamo(m3, ushastaya, false);
  if (zapis(m3, r5.zapis).vybor?.variant === ushastaya.card.variants[dorogoy].text) { assert.equal(r5.itog, "na_stol"); assert.equal(m3.khozyaystvo.serebro, serebro); }
});

test("стол и «не ждёт» (6.4, 6.5): дело стола решает Сенешаль в конце месяца — до marka.stolDel; что не ждёт — советник сферы на стыке декад, в отлучке — кто за главного", () => {
  const m = startMarka("ледоход"), sam = avtomat("ледоход");
  const ev = polozhit(m, "brat_s_pustoy_telegoy");
  // решает игрок: запись на виду со ссылкой на причину, тягота по слову варианта
  const n = naStol(m, ev, "okno", "ждёт");
  const r = reshitIgrokom(m, { ...ev, izZa: [n] }, sam, { nMesyatsa: 1, ...m.vremya, stol: true }, false);
  assert.deepEqual([zapis(m, r.zapis).reshal.kto, zapis(m, r.zapis).izZa, r.vybran], ["igrok", [n], true]);
  // «не ждёт»: без Сенешаля решает советник сферы; Сенешаль в отъезде — оставленный за главного
  const m2 = startMarka("ледоход"), ev2 = polozhit(m2, "payok_chelyadi");
  naStol(m2, { ...ev2, neZhdyot: true }, "pravo", "беда");
  assert.equal(m2.stol[0].zhdyot, false);
  assert.equal(sovetnikSfery(m2, ev2), sovetnik(m2, "klyuchnik"));
  m2.seneschal.gde = "stavka"; m2.seneschal.mesta = [];
  m2.ramka.zaGlavnogo = sovetnik(m2, "pisar");
  const bez = reshitBezSeneshalya(m2, m2.stol[0])!;
  assert.deepEqual([zapis(m2, bez).reshal, m2.stol.length], [{ kto: "chelovek", id: sovetnik(m2, "pisar") }, 0]);
  assert.match(zapis(m2, bez).text!, /за главного/);
  // стол в конце месяца: не больше marka.stolDel дел, остальное ждёт
  B.marka.stolDel = 1;
  const m3 = startMarka("замок"), igrok3 = avtomat("замок");
  // два дела ждут стола с начала месяца: Сенешаль берёт одно — то, у которого срок ближе, а не старое (И37ж); без срока — старое первым
  const e3 = postavit(m3, cardById("kon_k_smotru"), new Rng("kon_k_smotru"), 1);
  assert.ok("ev" in e3);
  for (const n of [1, 2]) naStol(m3, { ...e3.ev, n, neZhdyot: false }, "okno", "ждёт");
  m3.stol[1].do = { god: 1, mesyats: 1, dekada: 3, otrezok: 3 };
  const zhdalo = m3.stol.length, sroChnoe = m3.stol[1].zapis, khr = provestiMesyats(m3, igrok3);
  assert.ok(zhdalo === 2 && khr.stol.length === 1 && khr.stol[0].ev.izZa.includes(sroChnoe));
  assert.equal(khr.zhdutStola, m3.stol.length);
});

test("долгая поездка (6.5): дело в Ваделу занимает шесть декад — два конца месяца проходят без Сенешаля, стола нет, дела ждут его", () => {
  const fayl = "месяц 1\nплан: В Ваделу | Дома в замке | Дома в замке\n";
  const { m, khr } = partiya("брод", 3, (sam) => poFaylu(razobratVybory(fayl), sam));
  assert.deepEqual(khr[0].plan.dela.map((p) => p.delo), ["v_vadelu", "v_vadelu", "v_vadelu"]);
  assert.deepEqual(khr[1].plan.dela.map((p) => p.delo), ["v_vadelu", "v_vadelu", "v_vadelu"]);
  assert.equal(zapis(m, khr[1].plan.zapis).reshal.kto, "nikto", "собрания нет: плана Сенешаль не ставил");
  assert.ok(khr[2].plan.dela.every((p) => p.delo !== "v_vadelu") && zapis(m, khr[2].plan.zapis).reshal.kto === "igrok");
  // в отъезде он видит только тамошнее; стола в конце месяца нет
  for (const k of khr.slice(0, 2)) {
    assert.deepEqual(k.stol, []);
    for (const d of k.dekady) for (const o of d.otrezki) { assert.deepEqual(o.gde, ["doroga"]); assert.ok(o.razygrano.filter((r) => r.vOkne).every((r) => r.ev.gde === "doroga")); }
  }
  // дела ждут его — кроме тех, что не ждут: их на стыке декад решил оставленный за главного
  const bezNego = m.zhurnal.filter((z) => z.kogda.god === 1 && z.kogda.mesyats === 1 && /^дело не ждало: (решил оставленный|решила оставленная) за главного/.test(z.text ?? "")).length;
  assert.equal(khr[0].zhdutStola + bezNego, m.zhurnal.filter((z) => z.vidimost === "na_stole" && z.kogda.god === 1 && z.kogda.mesyats === 1).length);
  assert.deepEqual([m.seneschal.poezdka, m.seneschal.gde], [undefined, "zamok"]);
});

// ---------- журнал причин и состояние ----------
test("журнал месяца: каждое событие — запись с «из-за чего» назад, людьми на ролях и переменами по строкам описи; марка остаётся целой", () => {
  for (const semya of ["ледоход", "герцог", "брод"]) {
    const { m, khr } = partiya(semya, 3);
    for (const z of m.zhurnal) {
      for (const r of z.izZa) assert.ok(r >= 1 && r < z.n, `${semya}: запись ${z.n} ссылается вперёд`);
      for (const id of Object.values(z.kto).flat()) assert.ok(m.lyudi[id], `${semya}: запись ${z.n} — человека ${id} нет`);
      for (const x of z.izmenilos) assert.ok(x.stroka >= 1 && x.stroka <= OPIS.length && x.text.length > 0, `${semya}: запись ${z.n} — строка описи ${x.stroka}`);
      if (z.chto.rod === "kartochka" && z.vybor && z.reshal.kto !== "nikto") {
        const card = cardById(z.chto.card);
        assert.ok(card.variants.length > 0 && z.vybor.giri.length <= 3, `${semya}: запись ${z.n}`);
      }
      if (z.reshal.kto === "chelovek") assert.ok(m.lyudi[z.reshal.id].natura, `${semya}: решал неразвёрнутый`);
    }
    // цепочки причин есть: хотя бы одна запись карточки стоит на прежней записи
    assert.ok(m.zhurnal.some((z) => z.izZa.length > 0), `${semya}: ни одной причины за три месяца`);
    // состояние цело: главы дворов живы или двор пуст; в совете живые; время записей не убывает; тягота и авторитет в границах
    for (const d of m.dvory) assert.ok(d.pust || (d.glava && !chelovek(m, d.glava).net), `${semya}: двор ${d.id} без главы`);
    for (const s of m.sovet) if (s.kto) assert.ok(!chelovek(m, s.kto).net);
    for (let i = 1; i < m.zhurnal.length; i++) assert.ok(schyotKogda(m.zhurnal[i].kogda) >= schyotKogda(m.zhurnal[i - 1].kogda));
    assert.ok(m.seneschal.tyagota >= 0 && m.avtoritet >= 0 && m.avtoritet <= B.marka.avtoritetPotolok && m.khozyaystvo.serebro >= 0);
    // счётчик ритма сходится с хроникой
    for (const k of khr) {
      const okno = k.dekady.flatMap((d) => d.otrezki.flatMap((o) => o.razygrano.filter((r) => r.vOkne)));
      assert.deepEqual([k.byudzhet.epizodov, k.byudzhet.vybrano], [okno.length, okno.filter((r) => r.vybran).length], `${semya}, месяц ${k.mesyats}`);
      assert.ok(k.byudzhet.vybrano <= 9);
    }
  }
});

test("дела и места (6.1): угодья деревни — что ведёт её староста или мастер; календарное дело — в свою пору; за пределами марки — мест владения нет", () => {
  const m = nachalo("ледоход");
  assert.deepEqual(ugodya(m, "verkhnyaya").sort(), ["borti", "chasovnya", "pashnya", "pokosy", "verkhnyaya", "vypas"]);
  assert.deepEqual(ugodya(m, "nizhnyaya").sort(), ["korchma", "melnitsa", "nizhnyaya", "pashnya", "perevoz", "pokosy", "vypas"]);
  assert.deepEqual(gdeDelo(m, { delo: "obezd_derevni", mesto: "verkhnyaya" }).mesta, ugodya(m, "verkhnyaya"));
  assert.deepEqual(gdeDelo(m, { delo: "smotr_po_ledokhodu" }), { mesta: [], vne: ["doroga", "stavka"] });
  assert.deepEqual(gdeDelo(m, { delo: "kromka" }).mesta, ["kromka", "verkhnyaya"]);
  assert.deepEqual(gdeDelo(m, { delo: "sud_i_skhod", mesto: "nizhnyaya" }).mesta, ["nizhnyaya"]);
  const dela = delaMesyatsa(m).map((d) => d.id);
  assert.ok(dela.includes("smotr_po_ledokhodu") && !dela.includes("osenniy_torg") && !dela.includes("vyezdnoy_sud") && !dela.includes("osmotr_rabot"));
});

// ---------- мерка: бюджет месяца (8.4) ----------
test("мерка: бюджет первого месяца на двадцати семенах печатается; под ориентиры 8.4 данные не подгоняются", (t) => {
  const semena = Array.from({ length: 20 }, (_, i) => `мерка-${i + 1}`), stroki = semena.map((s) => partiya(s, 1).khr[0].byudzhet);
  const ryad = (pole: keyof typeof stroki[number]) => { const xs = stroki.map((b) => b[pole]).sort((a, b) => a - b); return `${xs[0]}–${xs.at(-1)}, в среднем ${(xs.reduce((a, b) => a + b, 0) / xs.length).toFixed(1)}`; };
  t.diagnostic(`бюджет ледохода на 20 семенах: скрытых событий ${ryad("skrytykh")} (ориентир 10–25); эпизодов в окне ${ryad("epizodov")} (около 20); выбрано ${ryad("vybrano")} (9); дел легло на стол ${ryad("naStole")} (1–3); доброго среди видимого ${stroki.reduce((a, b) => a + b.dobrykh, 0)} из ${stroki.reduce((a, b) => a + b.vidimykh, 0)} (около трети)`);
  for (const b of stroki) {
    assert.ok(b.vybrano <= 9 && b.vybrano <= b.epizodov && b.epizodov <= 9 * B.marka.oknoDo);
    assert.ok(b.skrytykh >= 0 && b.naStole >= 0 && b.dobrykh <= b.vidimykh);
  }
  assert.ok(stroki.some((b) => b.epizodov > 0) && stroki.some((b) => b.skrytykh > 0), "месяц не пуст");
});
