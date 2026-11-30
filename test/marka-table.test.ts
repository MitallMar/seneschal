// Модель стола и сводка старта нового ядра (задача И36; docs/design/stol.md, docs/design/srez.md, 5.3).
import { test } from "node:test";
import assert from "node:assert/strict";
import { DECK_PLACES } from "../src/data/deck";
import { OPIS, chelovek, seat } from "../src/sim/marka/state";
import { startMarka } from "../src/sim/marka/start";
import { stolModel } from "../src/sim/marka/table";
import { dorozhka, mesyatsevDoSroka, srokBlizko } from "../src/sim/marka/derive";
import { tokenDef } from "../src/data/marka/tokens";
import { svodkaStarta, portretSlovami } from "../src/sim/marka/summary";
import { nachalo, SEMENA, dump } from "./_marka";

test("модель стола: четырнадцать мест со ступенью, гнёзда фишек, деревни словами", () => {
  const m = nachalo("ледоход"), stol = stolModel(m);
  assert.deepEqual(stol.mesta.map((x) => x.id), DECK_PLACES.map((p) => p.id));
  const mesto = (id: string) => stol.mesta.find((x) => x.id === id)!;
  assert.deepEqual([mesto("zamok").stupenSlovo, mesto("chasovnya").stupenSlovo, mesto("shakhta").stupenSlovo], ["исправно", "запущено", "брошено"]);
  // в замке стоят Сенешаль, ключница, десятник и трое своих людей; на мельнице — мельник; в брошенной шахте — никого
  const roli = mesto("zamok").gnyozda.map((f) => f.rol);
  assert.deepEqual(roli.filter((r) => r.startsWith("свой человек")).length, 3);
  assert.ok(roli.includes("Сенешаль") && roli.includes("ключница") && roli.includes("десятник"));
  assert.deepEqual(mesto("melnitsa").gnyozda.map((f) => f.rol), ["мельник"]);
  assert.deepEqual(mesto("shakhta").gnyozda, []);
  for (const x of stol.mesta) for (const f of x.gnyozda) assert.ok(m.lyudi[f.kto] && !m.lyudi[f.kto].net && f.imya === m.lyudi[f.kto].polnoe, `${x.id}: фишка ${f.kto}`);
  assert.deepEqual(mesto("nizhnyaya").derevnya, { stroka: 4, dvorov: 26, naLgote: 4, pustykh: 0, slovo: "держатся", ukrytie: "тын", ruki: "руки есть", doverie: "ладят" });
  assert.deepEqual(mesto("verkhnyaya").derevnya, { stroka: 4, dvorov: 18, naLgote: 8, pustykh: 0, slovo: "ворчат", ukrytie: "нет", ruki: "руки есть", doverie: "терпят" });
  assert.equal(mesto("pashnya").derevnya, undefined);
  assert.deepEqual(mesto("zamok").ugroza, ["огонь", "гнилой тын"]);
});

test("модель стола: дорожка года — двенадцать месяцев с календарём и жетонами; вехи испытания", () => {
  const stol = stolModel(nachalo("ледоход"));
  assert.equal(stol.dorozhka.length, 12);
  assert.deepEqual(stol.dorozhka.map((x) => x.mesyats), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]);
  assert.deepEqual(stol.dorozhka[0], {
    stroka: 18, god: 1, mesyats: 1, pora: "ledokhod", poraSlovo: "ледоход", kalendar: ["смотр"],
    zhetony: [{ stroka: 18, id: 1, chto: "люди к смотру", komu: "воеводе", slovo: "большое", sostoyanie: "под угрозой", prichina: "конных один из двух", dekada: 2 }],
  });
  // уплата примеряется по прогнозу к торгу (И37г1): подать у этого семени сходится, а на рост после неё уже не хватает — до срока далеко: «впритык» (И37г1а)
  assert.deepEqual(stol.dorozhka[6].zhetony.map((z) => [z.chto, z.sostoyanie]), [["подать", "лежит"], ["рост заимодавцу", "впритык"]]);
  assert.deepEqual(stol.dorozhka[3].kalendar, [], "календарь стоит в первом месяце поры");
  assert.deepEqual(stol.vekhi.map((v) => [v.id, v.vypolneno]), [["дворы", false], ["острог", false], ["храм и жрец", false], ["смотр", false], ["подать", false]]);
  assert.deepEqual([stol.vekhi[0].text, stol.vekhi[3].text, stol.vekhi[4].text], ["дворов 44 из 60", "смотр под угрозой: конных один из двух", "подать — к торгу"]);
  assert.deepEqual(stol.avtoritet, { stroka: 19, v: 10, potolok: 15 });
  assert.deepEqual([stol.khozyaystvo.khleb, stol.khozyaystvo.seno, stol.kromka.natisk, stol.likho.stupen, stol.seneschal.gde], ["впритык", "не хватит", "зверь у кромки", "тихо", "замок"]);
});

test("дорожка года ставит жетон по его слову: «к поре» — в первый месяц поры, «до поры» — в месяц перед ней, без предлога — в последний", () => {
  const m = startMarka("ледоход");
  const polozhit = (vid: "zhrets_k_pokosu" | "podmoga_sosedu" | "dolg_seneshalyu", pora: "mezhen" | "sanny_put", kak?: "k" | "do") => {
    const def = tokenDef(vid);
    m.zhetony.push({
      id: ++m.schyot.zhetony, vid, chto: def.name, komu: def.komu[0], polozhil: "igrok", slovo: def.slovo, srok: { god: 1, pora, ...(kak ? { kak } : {}) }, zakryt: def.zakryt,
      sryv: def.sryv, sostoyanie: "lezhit", otkuda: 1,
    });
  };
  polozhit("zhrets_k_pokosu", "mezhen", tokenDef("zhrets_k_pokosu").srokKak as "k");
  polozhit("podmoga_sosedu", "mezhen");
  polozhit("dolg_seneshalyu", "sanny_put", "do");
  const poMesyatsam = Object.fromEntries(dorozhka(m).filter((x) => x.zhetony.length).map((x) => [x.mesyats, x.zhetony.map((z) => z.vid)]));
  assert.deepEqual(poMesyatsam, { 1: ["lyudi_k_smotru"], 3: ["zhrets_k_pokosu"], 4: ["podmoga_sosedu"], 7: ["podat", "rost_zaimodavtsu", "dolg_seneshalyu"] });
  assert.deepEqual(m.zhetony.map((z) => mesyatsevDoSroka(m, z)), [0, 6, 6, 2, 3, 6]);
  // срок близко — в этом месяце или в следующем
  m.vremya.mesyats = 2;
  assert.deepEqual(m.zhetony.filter((z) => srokBlizko(m, z)).map((z) => z.vid), ["lyudi_k_smotru", "zhrets_k_pokosu"]);
  assert.deepEqual(stolModel(m).dorozhka[1].zhetony.map((z) => z.chto), ["жрец к покосу"]);
});

test("нет картинки без источника: у каждого блока стола — строка описи; модель опись не меняет", () => {
  const strok = OPIS.length;
  for (const semya of SEMENA.slice(0, 4)) {
    const m = nachalo(semya), bylo = dump(m), stol = stolModel(m);
    const obkhod = (x: unknown, put: string): void => {
      if (Array.isArray(x)) return x.forEach((y, i) => obkhod(y, `${put}[${i}]`));
      if (!x || typeof x !== "object") return;
      const o = x as Record<string, unknown>;
      if ("stroka" in o) assert.ok(Number.isInteger(o.stroka) && (o.stroka as number) >= 1 && (o.stroka as number) <= strok, `${put}: строка ${String(o.stroka)}`);
      for (const [k, v] of Object.entries(o)) obkhod(v, `${put}.${k}`);
    };
    obkhod(stol, "стол");
    for (const [k, v] of Object.entries(stol)) {
      const blok = Array.isArray(v) ? v : [v];
      assert.ok(blok.every((y) => typeof y === "object" && "stroka" in y), `${semya}: блок ${k} без строки описи`);
    }
    assert.equal(dump(m), bylo, `${semya}: модель стола — только чтение`);
    assert.deepEqual(stolModel(m), stol);
  }
});

test("скрытого на столе нет: лихо и шкалы сил — по записям Сенешаля, запас — по докладу", () => {
  const m = startMarka("ледоход");
  m.likho.stupen = 2;
  m.likho.gnyozda.push("korchma");
  m.sily.svetlost.shkaly.podozrenie = "шлёт ревизора";
  m.khozyaystvo.khleb *= 3;
  m.khozyaystvo.spryatano.push({ chto: "khleb", skolko: m.khozyaystvo.khleb - 20, kem: seat(m, "klyuchnik")!.kto! });
  const stol = stolModel(m);
  assert.deepEqual([stol.likho.stupen, stol.likho.gnyozda, stol.mesta.find((x) => x.id === "korchma")!.gnezdoLikha], ["тихо", [], false]);
  assert.equal(stol.sily[0].shkaly.find((s) => s.name === "подозрение")!.stupen, "присматривается");
  assert.equal(stol.khozyaystvo.khleb, "не хватит", "ключница спрятала зерно: по докладу хлеба мало, хотя по правде — с запасом");
  // умолчанный излишек Сенешаль знает сам: в его серебре он есть
  assert.equal(stol.khozyaystvo.serebro, m.khozyaystvo.serebro);
  // след на месте и освещённое место — видны
  m.sledy.push({ id: 1, zapis: 1, kanal: "mesto", yasnost: "yasno", istochnik: "mesto", text: "ямы начаты", nositel: { mesto: "kromka" }, kogda: { ...m.vremya }, do: { god: 1, mesyats: 4, dekada: 1, otrezok: 1 } });
  m.sledy.push({ id: 2, zapis: 1, kanal: "ushi", yasnost: "smutno", istochnik: "nit", text: "к нему ночью заходил скупщик", nositel: { kto: m.ushi[0].kto, mesto: "zamok" }, kogda: { ...m.vremya }, do: { god: 1, mesyats: 2, dekada: 1, otrezok: 1 } });
  m.mesta.kromka.osveshchenoDo = { god: 1, mesyats: 1, dekada: 3, otrezok: 3 };
  const posle = stolModel(m), kromka = posle.mesta.find((x) => x.id === "kromka")!;
  assert.deepEqual([kromka.sledy.map((s) => s.text), kromka.osveshcheno], [["ямы начаты"], true]);
  assert.deepEqual(posle.mesta.find((x) => x.id === "zamok")!.sledy, [], "след своих ушей на столе не лежит: он ждёт у носителя");
});

test("сводка старта текстом: места, дворы и слова деревень, совет словами портрета, свои уши, дорожка, стороны, хозяйство", () => {
  const m = nachalo("ледоход"), text = svodkaStarta(m);
  for (const title of ["МЕСТА И СТУПЕНИ", "ДВОРЫ И СЛОВА ДЕРЕВЕНЬ", "СЕНЕШАЛЬ", "СОВЕТ", "РАМКА", "ЗАМОК", "СВОИ УШИ", "ДОРОЖКА ГОДА", "СТОРОНЫ", "СИЛЫ", "КРОМКА И ЛИХО", "ХОЗЯЙСТВО", "ЛЮДИ", "СКРЫТЫЙ СЛОЙ"]) {
    assert.ok(text.includes(`\n${title}`), `в сводке нет раздела «${title}»`);
  }
  for (const s of m.sovet) assert.ok(text.includes(chelovek(m, s.kto!).polnoe) && text.includes(chelovek(m, s.kto!).yadro!.slovo), `совет: ${s.post}`);
  for (const frag of ["часовня — запущено (колокол треснул)", "слово — «ворчат»", "хлеб — «впритык» до нови", "сено — «не хватит» до травы", "под угрозой: конных один из двух",
    "дворов 44 из 60", "писарская: книги, ряды, гонцы палаты", "нижняя деревня — «ладят»", "расположение — «ждёт»", "натиск — «зверь у кромки»", "Конных меньше нужного"]) {
    assert.ok(text.includes(frag), `в сводке нет «${frag}»`);
  }
  assert.equal(svodkaStarta(m), text, "одна опись — одна сводка");
  assert.notEqual(svodkaStarta(nachalo("замок")), text);
  // подробная сводка называет все дворы
  const podrobno = svodkaStarta(m, true).split("\n").filter((l) => /: руки \d, рты \d;/.test(l));
  assert.equal(podrobno.length, 44);
  // портрет словами: натура, черты, весы; у свёрнутого человека — «не развёрнута»
  const pisar = portretSlovami(m, seat(m, "pisar")!.kto!);
  assert.ok(pisar[0].startsWith("натура — ") && pisar[0].includes("лукавство") && pisar[1].startsWith("черты: "));
  const stroka = Object.values(m.lyudi).find((p) => !p.natura)!;
  assert.deepEqual(portretSlovami(m, stroka.id), ["натура ещё не развёрнута"]);
});
