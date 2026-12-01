// Люди приходят и уходят по ходу партии (задача И37а; замысел — docs/design/svyazi.md, 8.3, пункт 5, и 10.1: «уходит или садится тот двор, что на роли»).
// Приезжий, которого привёл сборщик событий; двор, что сел на землю; человек или двор, что ушёл или погиб, — и что после этого делается с местом в совете и в доме.
// Заводится человек тем же способом, что на старте (gen.ts): у него есть зерно, имя, здоровье и номер; случайность — ряд от семени партии и его номера.
import type { DeckPlace, Outside } from "../../data/deck";
import { polSlota, roleWord } from "../../data/deck";
import { DVOR_LET, PREZHNIY_VOSPITANNIK, PRIEZZHIE, PRIEZZHIY_PO_UMOLCHANIYU, UMENIE_VERNUVSHEGOSYA, type Derevnya } from "../../data/marka/people";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import { newNameBook } from "../names";
import { chelovek, dvorById, vozrast, vseLyudi, zhiv, type Dvor, type Marka, type Person, type PersonId } from "./state";
import { novyy, type Gen, type NovyyChelovek } from "./gen";
import { MESTA_GOSTYA, datChertu, razvernut } from "./people";
import { sobratDvor } from "./start-dvory";

// Генератор посреди партии: книга имён помнит всех, кто уже есть, — тёзок в одном месте и поколении не прибавится.
// Возраст при заведении считается от первого года акта: novyy ставит год рождения так, будто идёт первый год.
export function genSeychas(m: Marka): Gen {
  const book = newNameBook();
  for (const p of vseLyudi(m)) {
    const key = `${p.gde}|${Math.floor((1 - p.rodilsya) / B.marka.pokolenieLet)}`;
    if (!book.has(key)) book.set(key, { names: new Set(), full: new Set() });
    book.get(key)!.names.add(p.imya); book.get(key)!.full.add(p.polnoe);
  }
  return { m, book, krug: [], r: (sloy) => new Rng(`${m.semya}/${sloy}`) };
}
// Завести человека сейчас: возраст — нынешний.
export const zavesti = (g: Gen, a: NovyyChelovek): Person => novyy(g, { ...a, vozrast: Math.max(0, a.vozrast - (g.m.vremya.god - 1)) });

// Приезжий под слот карточки: создаётся, остаётся в мире и может вернуться — прежний гонец или скупщик приезжает снова, нового сборщик заводит, когда прежнего нет.
// Натура разворачивается сразу — он на роли. novyy — человек заведён этим вызовом. Пол — по записи приезжего, а у слота с родом в имени — по слоту (И39б).
export function privesti(m: Marka, slot: string, gde: DeckPlace | Outside | undefined): { p: Person; novyy: boolean } {
  const def = PRIEZZHIE[slot] ?? PRIEZZHIY_PO_UMOLCHANIYU, mesto: DeckPlace = gde && gde in m.mesta ? (gde as DeckPlace) : "zamok";
  const gostit = (p: Person) => { m.gosti.push({ kto: p.id, rod: "proezzhiy", chego: slot, gde: mesto, s: { ...m.vremya }, slot }); return p; };
  const prezhniy = vseLyudi(m).find((p) => zhiv(p) && p.sluzhba === slot && !p.dvor && p.gde === def.gde && !m.gosti.some((x) => x.kto === p.id));
  if (prezhniy) return { p: gostit(prezhniy), novyy: false };
  const g = genSeychas(m), rng = g.r(`приезжий/${m.schyot.lyudi + 1}`);
  const p = zavesti(g, { vozrast: rng.int(B.marka.priezzhiyOt, Math.max(B.marka.priezzhiyOt, B.marka.priezzhiyDo)), gde: def.gde, origin: def.origin, krug: "vidnye", zh: def.zh ?? (polSlota(slot) === "zh" || undefined), sluzhba: slot });
  if (def.gde === "sosedi") p.storona = "sosedi";
  if (roleWord(slot).lesnye) p.storona = "lesnye";
  razvernut(m, p.id);
  return { p: gostit(p), novyy: true };
}
// Вернувшийся (168): сын двора марки, ушедший на заработки до начала партии. Сборщик приводит его сам и пишет родство с отцом; он моложе отца на поколение,
// пришёл с ремеслом — черта из мешка — и пока без двора: сядет своим двором или останется у отца, решит карточка. null — отец слишком молод для взрослого сына.
export function privestiVernuvshegosya(m: Marka, slot: string, otetsId: PersonId, gde: DeckPlace | Outside | undefined): Person | null {
  const otets = chelovek(m, otetsId), do_ = Math.min(B.marka.priezzhiyDo, vozrast(m, otets) - DVOR_LET.zhenaOt - 1);
  if (do_ < B.marka.rabotnikOt) return null;
  const g = genSeychas(m), rng = g.r(`вернувшийся/${m.schyot.lyudi + 1}`), mesto: DeckPlace = gde && gde in m.mesta ? (gde as DeckPlace) : "nizhnyaya";
  const p = zavesti(g, { vozrast: rng.int(Math.min(B.marka.priezzhiyOt, do_), do_), gde: otets.gde, origin: otets.origin, krug: "vidnye", otets: otets.id, ...(otets.suprug ? { mat: otets.suprug } : {}) });
  // гостем он становится до того, как развернётся: гость, что ждёт места, растёт по правилу редкости (people.ts, gotovyatVSovet)
  m.gosti.push({ kto: p.id, rod: "svoy", chego: MESTA_GOSTYA, gde: mesto, s: { ...m.vremya }, slot });
  datChertu(m, p.id, UMENIE_VERNUVSHEGOSYA);
  return p;
}
// Прежний воспитанник (175): его имя стоит в письме — слот текста {имя}. Сам он в Ваделе; заводится один раз.
export function prezhniyVospitannik(m: Marka): { p: Person; novyy: boolean } {
  const def = PREZHNIY_VOSPITANNIK, prezhniy = vseLyudi(m).find((p) => zhiv(p) && p.sluzhba === def.sluzhba);
  if (prezhniy) return { p: prezhniy, novyy: false };
  const g = genSeychas(m), rng = g.r(`прежний воспитанник/${m.schyot.lyudi + 1}`);
  return { p: zavesti(g, { vozrast: rng.int(B.marka.priezzhiyOt, Math.max(B.marka.priezzhiyOt, B.marka.priezzhiyDo)), gde: def.gde, origin: def.origin, sluzhba: def.sluzhba }), novyy: true };
}
// Пришлый у ворот под слот карточки: человек без двора, по происхождению слота; сядет на землю — станет главой нового двора.
export function privestiPrishlogo(m: Marka, slot: string, origin: string, gde: DeckPlace | Outside | undefined): Person {
  const g = genSeychas(m), rng = g.r(`пришлый/${m.schyot.lyudi + 1}`);
  const mesto: DeckPlace = gde && gde in m.mesta ? (gde as DeckPlace) : "nizhnyaya";
  const p = zavesti(g, { vozrast: rng.int(B.marka.priezzhiyOt, Math.max(B.marka.priezzhiyOt, B.marka.priezzhiyDo)), gde: "stavka", origin, krug: "vidnye" });
  razvernut(m, p.id);
  m.gosti.push({ kto: p.id, rod: "prishlyy", chego: "двора", gde: mesto, s: { ...m.vremya }, slot });
  return p;
}

// Двор садится на землю: новый двор на льготе в деревне; глава — человек на роли, если он без двора, иначе глава из генератора. Достаток — середний или бедный.
export function poselitDvor(m: Marka, derevnya: Derevnya, glava?: Person): Dvor {
  const g = genSeychas(m), svoy = glava && !glava.dvor && zhiv(glava) ? glava : undefined;
  if (svoy) { svoy.gde = derevnya; m.gosti = m.gosti.filter((x) => x.kto !== svoy.id); }
  const d = sobratDvor(g, { derevnya, lgota: true, ...(svoy ? { glava: svoy } : {}) });
  d.lgotaDo = m.vremya.god + B.marka.lgotaLet;
  d.dostatok = g.r(`достаток/${d.id}`).chance(B.marka.novyyDvorBednyy) ? "bednyy" : "seredniy";
  razvernut(m, d.glava!);
  return d;
}

// Убыль: человек умер или ушёл. Место в совете берёт первый помощник, место помощника пустеет; двор без главы ведёт старший взрослый, а без взрослых — пустеет;
// свой человек Сенешаля перестаёт быть его ушами; нити его засыпают.
export function ubyl(m: Marka, id: PersonId, chto: "umer" | "ushyol"): void {
  const p = chelovek(m, id);
  if (p.net) return;
  p.net = { chto, kogda: { ...m.vremya } };
  if (chto === "umer") p.zdorovye.state = "dead";
  for (const s of m.sovet) {
    if (s.kto === id) { s.kto = s.pomoshchniki[0] ?? undefined; s.pomoshchniki = [s.pomoshchniki[1], null]; s.s = { ...m.vremya }; }
    s.pomoshchniki = s.pomoshchniki.map((x) => (x === id ? null : x)) as [PersonId | null, PersonId | null];
  }
  if (m.ramka.zaGlavnogo === id) delete m.ramka.zaGlavnogo;
  m.ramka.uStola = m.ramka.uStola.filter((x) => x !== id);
  m.ramka.nakazy = m.ramka.nakazy.filter((x) => x.komu !== id);
  m.ramka.nadzor = m.ramka.nadzor.filter((x) => x.kto !== id && x.za !== id);
  m.ushi = m.ushi.filter((u) => u.kto !== id);
  m.gosti = m.gosti.filter((x) => x.kto !== id);
  m.seneschal.sNim = m.seneschal.sNim.filter((x) => x !== id);
  for (const mesto of Object.values(m.mesta)) mesto.vedut = mesto.vedut.filter((x) => x !== id);
  for (const n of m.niti) if (n.u === id) n.idyot = false;
  if (p.suprug) delete chelovek(m, p.suprug).suprug;
  if (p.dvor) {
    const d = dvorById(m, p.dvor), doma = d.lyudi.map((x) => chelovek(m, x)).filter(zhiv);
    // двор снимается целиком (dvorUkhodit) — нового главу не ищут
    if (d.glava === id && !d.pust) {
      const starshiy = doma.filter((x) => vozrast(m, x) >= B.marka.rabotnikOt).sort((a, b) => vozrast(m, b) - vozrast(m, a))[0];
      if (starshiy) { d.glava = starshiy.id; starshiy.dom = "glava"; if (starshiy.krug === "ostalnye") starshiy.krug = "vidnye"; } else { d.pust = true; d.slovo = "ushyol"; delete d.sobiraetsyaS; }
    }
  }
}
// Двор уходит целиком: все его люди уходят, изба стоит пустой. ushyol — когда снялся: месяц после этого деревня зовётся «уходят», а соседям уйти легче (И37г2).
export function dvorUkhodit(m: Marka, d: Dvor): void {
  d.slovo = "ushyol"; d.pust = true; d.ushyol = { ...m.vremya }; delete d.sobiraetsyaS;
  for (const id of d.lyudi) if (!chelovek(m, id).net) ubyl(m, id, "ushyol");
}
