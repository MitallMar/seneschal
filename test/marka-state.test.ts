// Опись состояния и журнал причин нового ядра (задача И36; docs/design/svyazi.md, разделы 3 и 5).
import { test } from "node:test";
import assert from "node:assert/strict";
import { DECK } from "../src/data/deck";
import { GOD } from "../src/data/marka/calendar";
import { OPIS, pustayaMarka, poraOf, schyotKogda, type Marka } from "../src/sim/marka/state";
import { bylo, byloRanshe, naVidu, obOdnom, poslednyaya, sledstviya, tsepochka, zaMesyats, zapisat, zapis } from "../src/sim/marka/journal";
import * as derive from "../src/sim/marka/derive";

test("опись: 31 строка, у каждой — поле хранилища или вывод из состояния", () => {
  const m = pustayaMarka("опись");
  assert.deepEqual(OPIS.map((r) => r.n), Array.from({ length: 31 }, (_, i) => i + 1));
  for (const r of OPIS) {
    assert.ok(r.pole.length || r.vyvoditsya, `строка ${r.n} «${r.name}»: негде лежать`);
    for (const pole of r.pole) assert.ok(pole in m, `строка ${r.n}: поля ${pole} в хранилище нет`);
    if (r.vyvoditsya) assert.equal(typeof (derive as Record<string, unknown>)[r.vyvoditsya], "function", `строка ${r.n}: нет вывода ${r.vyvoditsya}`);
  }
  // и обратно: всё, что лежит в хранилище, — строка описи (кроме счётчика выданных номеров)
  const named = new Set(OPIS.flatMap((r) => r.pole));
  assert.deepEqual(Object.keys(m).filter((k) => !named.has(k as keyof Marka)), ["schyot"]);
});

test("пустая опись — простые данные: переживает запись в JSON и обратно", () => {
  const m = pustayaMarka("опись");
  assert.deepEqual(JSON.parse(JSON.stringify(m)), m);
  assert.equal(Object.keys(m.mesta).length, 14);
  assert.equal(m.mesta.chasovnya.stupen, "zapushcheno");
  assert.equal(m.ramka.prava.priyom, "vsyo");
});

test("время: год из двенадцати месяцев, пора — по календарю; момент сравнивается одним числом", () => {
  assert.equal(GOD.length, 12);
  assert.equal(poraOf({ god: 1, mesyats: 1, dekada: 1, otrezok: 1 }), "ledokhod");
  assert.equal(poraOf({ god: 2, mesyats: 7, dekada: 3, otrezok: 2 }), "torg");
  const a = schyotKogda({ god: 1, mesyats: 1, dekada: 3, otrezok: 3 }), b = schyotKogda({ god: 1, mesyats: 2, dekada: 1, otrezok: 1 });
  assert.equal(b - a, 1);
  assert.equal(schyotKogda({ god: 2, mesyats: 1, dekada: 1, otrezok: 1 }), 12 * 9);
});

const card = (n: number): string => DECK.find((c) => c.n === n)!.id;
// Пример цепочки из svyazi.md, раздел 5: право «ряды — ко мне» и воспитанник в писарской → писарь согласился на сговор наполовину → ряд лёг на стол.
function tsep(): Marka {
  const m = pustayaMarka("журнал");
  zapisat(m, { chto: { rod: "bez_kartochki", vid: "start" }, reshal: { kto: "nikto" }, vidimost: "na_vidu" });
  zapisat(m, { chto: { rod: "bez_kartochki", vid: "sobranie" }, text: "право «ряды — ко мне»", reshal: { kto: "igrok" }, vidimost: "na_vidu", metki: ["право: ряды"], izZa: [1] });
  zapisat(m, { chto: { rod: "kartochka", card: card(69), n: 69 }, kto: { "писарь": ["ch5"] }, reshal: { kto: "igrok" }, vidimost: "na_vidu", vybor: { variant: "воспитанник", giri: [] }, izZa: [1] });
  m.vremya = { god: 1, mesyats: 1, dekada: 1, otrezok: 3 };
  zapisat(m, {
    chto: { rod: "kartochka", card: card(76), n: 76 }, kto: { "писарь": ["ch5"], "скупщик": ["ch90"] }, reshal: { kto: "chelovek", id: "ch5" }, vidimost: "skryto",
    vybor: { variant: "наполовину", giri: [{ chto: "деньги", v: 2 }, { chto: "страх от присмотра", v: -1 }, { chto: "слабая совесть", v: 1 }] }, izZa: [2, 3],
  });
  m.vremya = { god: 1, mesyats: 1, dekada: 3, otrezok: 3 };
  zapisat(m, { chto: { rod: "bez_kartochki", vid: "ryad_na_stol" }, text: "ряд «по 2,5» лёг на стол", reshal: { kto: "nikto" }, vidimost: "na_stole", izZa: [4] });
  m.vremya = { god: 1, mesyats: 2, dekada: 1, otrezok: 1 };
  zapisat(m, { chto: { rod: "bez_kartochki", vid: "rozhdenie" }, kto: { "мать": ["ch40"] }, reshal: { kto: "nikto" }, vidimost: "na_vidu", izZa: [1] });
  return m;
}

test("журнал причин: запись хранит что, кто, кто решал, что выбрал и из-за чего; номер и время ставит журнал", () => {
  const m = tsep();
  assert.deepEqual(m.zhurnal.map((z) => z.n), [1, 2, 3, 4, 5, 6]);
  const z = zapis(m, 4);
  assert.deepEqual([z.kogda.otrezok, z.reshal, z.izZa, z.vidimost], [3, { kto: "chelovek", id: "ch5" }, [2, 3], "skryto"]);
  assert.equal(z.vybor!.giri.length, 3);
  assert.deepEqual([z.sledy, z.izmenilos, z.metki], [[], [], []]);
  assert.throws(() => zapisat(m, { chto: { rod: "bez_kartochki", vid: "x" }, reshal: { kto: "nikto" }, vidimost: "skryto", izZa: [99] }), /которой ещё нет/);
  assert.throws(() => zapis(m, 99), /нет записи/);
});

test("журнал причин: цепочка назад, следствия и «об одном» — на этом стоят раскрытие и догадка", () => {
  const m = tsep();
  assert.deepEqual(tsepochka(m, 5).map((x) => x.n), [5, 4, 3, 2, 1]);
  assert.deepEqual(sledstviya(m, 4).map((x) => x.n), [5]);
  assert.ok(obOdnom(m, 2, 5), "право на собрании и ряд на столе — одна цепочка");
  assert.ok(obOdnom(m, 2, 3) === false, "право и воспитанник — разные причины, пока их не свело следствие");
  assert.ok(obOdnom(m, 4, 4));
  assert.equal(obOdnom(m, 6, 5), false, "рождение к сговору не относится: общая у них только запись старта");
});

test("журнал причин: «было раньше» ищет по карточке, человеку, роли, решавшему, мете и времени", () => {
  const m = tsep();
  assert.ok(bylo(m, { card: card(76) }));
  assert.equal(bylo(m, { card: card(63) }), false);
  assert.deepEqual(byloRanshe(m, { kto: "ch5" }).map((x) => x.n), [3, 4]);
  assert.deepEqual(byloRanshe(m, { kto: "ch5", rol: "скупщик" }).map((x) => x.n), []);
  assert.deepEqual(byloRanshe(m, { reshal: "ch5" }).map((x) => x.n), [4]);
  assert.deepEqual(byloRanshe(m, { igrok: true }).map((x) => x.n), [2, 3]);
  assert.deepEqual(byloRanshe(m, { metka: "право: ряды" }).map((x) => x.n), [2]);
  assert.deepEqual(byloRanshe(m, { variant: "наполовину" }).map((x) => x.n), [4]);
  assert.deepEqual(byloRanshe(m, { vid: "rozhdenie", god: 1 }).map((x) => x.n), [6]);
  assert.deepEqual(byloRanshe(m, { posle: { god: 1, mesyats: 1, dekada: 3, otrezok: 1 } }).map((x) => x.n), [5, 6]);
  assert.equal(poslednyaya(m, { rod: "kartochka" })!.n, 4);
  assert.deepEqual(zaMesyats(m, 1, 2).map((x) => x.n), [6]);
  assert.deepEqual(naVidu(m).map((x) => x.n), [1, 2, 3, 6]);
});
