// Вопрос к состоянию (задача И36; замысел — docs/design/svyazi.md, 11.1): условие словаря поводов (src/data/conditions.ts) спрашивает опись — да или нет.
// На каждый вопрос каждого из девятнадцати родов есть ответ: таблица ниже не соберётся, если вопрос словаря пропущен.
// Условие читается по ссылкам на словари. Слова карточки (text) — ключ: запись журнала находится по ним, только если несёт те же слова метой (metki);
// событие мира или дело соседей с теми же словами находит именно их, а факт без слов подходит любому условию своего рода.
// Что состояние знает само (хлеб, ступень, жетон), слов не читает.
// «По случаю» и «по натуре» состояние не решает: случай даёт сборщик (ctx.sluchay), натура — выбор по весам (И37а).
import type { C3Post, DeckPlace } from "../../data/deck";
import { C3_POSTS, cardById, roleWord } from "../../data/deck";
import { STATE_WORDS, type Cond, type CondArgs, type CondChto, type CondRod, type Usl } from "../../data/conditions";
import { threadDef } from "../../data/threads";
import { STRADA } from "../../data/marka/calendar";
import { DEREVNI, type Derevnya } from "../../data/marka/people";
import { EAR_POSTS, PRAVA } from "../../data/marka/ramka";
import { NA_SVADBE, SVADBA_MEZHDU } from "../../data/marka/niti";
import { DECK_TOKENS } from "../../data/marka/tokens";
import { BALANCE as B } from "../balance";
import { isNotable, strengthWord } from "../portrait";
import {
  chelovek, dvorById, helperOf, nitiOf, otnoshenie, schyotKogda, seatOf, vozrast, zdes, type Dvor, type Fakt, type Marka, type Nit, type Person, type PersonId, type Ref,
  type Zapis,
} from "./state";
import { bylo, byloRanshe, zapis, type Bylo } from "./journal";
import { estCherta, polyus, portretOf, rodnya, rodstvo } from "./people";
import { estZemlya, estZhrets, naLgote, poraSeychas, pustyeIzby, rukiDerevni, slovoDerevni, smotr, srokBlizko, vekhi, zapasSlovo, zhetonLezhit } from "./derive";
import { podatnyy, primerit } from "./dokhod";
import { derevnyaOf, naRoli, type RoleCtx } from "./roles";
import { molvaNa } from "./sledy";

// О чём спрашивают: kto — человек, о котором условие, если роль в нём не названа (хозяин нити, главная роль карточки); card — карточка, чей это повод;
// zapis — запись журнала, от которой идёт вопрос («участники этой карточки не сошлись»); sluchay — что выпало по случаю.
export interface AskCtx extends RoleCtx { kto?: PersonId; card?: string; zapis?: Ref; sluchay?: boolean }
type A = Cond & CondArgs;
type Otvet = (m: Marka, a: A, c: AskCtx) => boolean;

// ---------- о ком и где ----------
// Люди условия: названная роль, иначе человек из контекста; null — условие ни о ком отдельно: «есть ли такой в марке».
function oKom(m: Marka, a: A, c: AskCtx, rol = a.rol): Person[] | null {
  if (rol) return naRoli(m, rol, c).map((id) => chelovek(m, id));
  return c.kto ? [chelovek(m, c.kto)] : null;
}
const khotOdin = (m: Marka, a: A, c: AskCtx, da: (p: Person) => boolean, sredi: () => Person[] = () => zdes(m)): boolean => (oKom(m, a, c) ?? sredi()).some(da);
// Развёрнутые: вопрос о натуре не разворачивает всю марку — у кого натуры ещё нет, тот под условие «у кого-то в марке» не попадает.
const sNaturoy = (m: Marka) => zdes(m).filter((p) => p.natura);
const derevniOf = (a: A, c: AskCtx): Derevnya[] => {
  const d = a.mesto === "nizhnyaya" || a.mesto === "verkhnyaya" ? a.mesto : derevnyaOf(c);
  return d ? [d] : DEREVNI;
};
const mestoOf = (m: Marka, a: A, c: AskCtx): DeckPlace | undefined => (a.mesto && a.mesto !== "derevnya" && a.mesto !== "lyuboe" ? a.mesto : c.mesto);
const dvoryOf = (m: Marka, a: A, c: AskCtx): Dvor[] => {
  const lyudi = oKom(m, a, c);
  if (lyudi) return lyudi.flatMap((p) => (p.dvor ? [dvorById(m, p.dvor)] : []));
  const d = derevnyaOf(c);
  return m.dvory.filter((x) => !d || x.derevnya === d);
};
// Факт подходит условию: слова совпали — или у факта либо у условия слов нет.
const fakt = (list: Fakt[], a: A): boolean => list.some((f) => !a.text || !f.text || f.text === a.text);
const slovo = (words: readonly string[], seychas: number, a: A, bezSlova: number): boolean => {
  const i = a.slovo ? words.indexOf(a.slovo) : bezSlova;
  return i >= 0 && (a.ot ? seychas >= i : seychas === i);
};
// Записи журнала под условие: о людях условия, если они названы; слова условия — мета записи, без неё запись не подходит.
const zapisi = (m: Marka, a: A, c: AskCtx, q: Bylo, poSlovam = true): Zapis[] => {
  const lyudi = oKom(m, a, c);
  return byloRanshe(m, { ...q, ...(poSlovam && a.text ? { metka: a.text } : {}) }).filter((z) => !lyudi || lyudi.some((p) => Object.values(z.kto).flat().includes(p.id)));
};
const postPoSlovam = (a: A): C3Post | undefined => {
  const posts = Object.entries(C3_POSTS) as [C3Post, string][];
  const poSlovu = a.slovo ? posts.find(([, name]) => name === a.slovo)?.[0] : undefined;
  return poSlovu ?? (a.rol ? roleWord(a.rol).post : undefined) ?? (a.slovo ? undefined : posts.find(([, name]) => a.text?.includes(name.slice(0, 4)))?.[0]);
};
const nitPodkhodit = (n: Nit, a: A): boolean => {
  if (a.nit && n.nit !== a.nit) return false;
  if (a.vetv && n.vetv !== a.vetv) return false;
  if (!a.step) return true;
  const i = threadDef(n.nit).steps.findIndex((s) => s.name.toLowerCase() === a.step!.toLowerCase());
  return i >= 0 && (a.ot ? n.stupen >= i : n.stupen === i);
};
const nuzhdaDvora = (d: Dvor | undefined): boolean => !!d && (d.dostatok === "bednyy" || d.dolgi.length > 0 || !!d.ssuda);
const pamyat = (m: Marka, a: A, c: AskCtx, znak: "dobro" | "obida"): boolean => {
  const k = a.k ? naRoli(m, a.k, c) : null;
  return khotOdin(m, a, c, (p) => m.pamyat.some((x) => x.u === p.id && x.znak === znak && (!k || k.includes(x.kto))));
};
// Жетоны условия: по имени из колоды; место «деревня» или деревня — жетон перед деревней.
const zhetonPoImeni = (m: Marka, a: A) => m.zhetony.filter((z) => {
  const storona = "storona" in z.komu ? z.komu.storona : undefined;
  const kDerevne = !a.mesto || (a.mesto === "derevnya" ? DEREVNI.includes(storona as Derevnya) : storona === a.mesto);
  return kDerevne && (!a.zheton || z.vid === DECK_TOKENS[a.zheton] || z.chto === a.zheton);
});
export const prismotr = (m: Marka, mesto: DeckPlace): boolean => {
  const osv = m.mesta[mesto].osveshchenoDo;
  return (!!osv && schyotKogda(osv) >= schyotKogda(m.vremya)) || m.ushi.some((u) => EAR_POSTS.find((e) => e.id === u.gde)?.mesto === mesto);
};
const sluzhit = (m: Marka, p: Person): DeckPlace | undefined => p.pri ?? (seatOf(m, p.id) || helperOf(m, p.id) ? "zamok" : undefined);

const ASK: { [R in CondRod]: Record<CondChto<R>, Otvet> } = {
  vremya: {
    // «выпадает и в эти месяцы» расширяет «когда» карточки (8.6): в свою пору карточка выпадает и без списка
    mesyatsy: (m, a, c) => !!a.mesyatsy?.some((x) => x === "lyuboy" || x === poraSeychas(m)) || (!a.net && !!c.card && cardById(c.card).when === poraSeychas(m)),
    god: (m, a) => (a.ot ? m.vremya.god >= (a.n ?? 1) : m.vremya.god === (a.n ?? 1)),
    // как часто: «раз в акт» — карточка ещё не выпадала; «каждый год» и «раз в год» — не выпадала в этом году
    chasto: (m, a, c) => !c.card || !bylo(m, { card: c.card, ...(a.slovo === "раз в акт" ? {} : { god: m.vremya.god }) }),
    strada: (m) => STRADA.includes(poraSeychas(m)),
    // праздник, свадьба, поминки этого месяца (И37г3). Слова условия — ключ: «свадьба между деревнями марки» находит только такую свадьбу; условие, что называет
    // свадьбу или поминки, — только их; «праздник», «выпили» и условие без слов — любой день, когда люди в сборе
    // день, назначенный на декаду (свадьба сценария — в третью), идёт только в неё: до того люди ещё не в сборе (И37е)
    prazdnik: (m, a) => m.mir.dni.some((d) => {
      const t = a.text ?? "", svadba = t.includes("свадьб"), pominki = t.includes("поминк");
      if (d.chto === "skhod" || d.kogda.mesyats !== m.vremya.mesyats || d.kogda.god !== m.vremya.god || (!!d.dekada && d.dekada !== m.vremya.dekada)) return false;
      if (t === SVADBA_MEZHDU) return d.chto === "svadba" && d.text === SVADBA_MEZHDU;
      return (!svadba && !pominki) || (svadba && d.chto === "svadba") || (pominki && d.chto === "pominki");
    }),
  },
  mesto: {
    est: (m, a, c) => { const x = mestoOf(m, a, c); return !!x && m.mesta[x].stupen !== "brosheno"; },
    // ступень словом; без слова — место не в порядке: ниже «исправно» или не получило, что просит
    stupen: (m, a, c) => {
      const x = mestoOf(m, a, c), mesta = x ? [m.mesta[x]] : Object.values(m.mesta);
      const i = (s: string) => STATE_WORDS.mesto.indexOf(PLACE_WORD[s]);
      return mesta.some((p) => (a.slovo ? slovo(STATE_WORDS.mesto, i(p.stupen), a, -1) : i(p.stupen) < i("ispravno") || p.nedostayot.length > 0));
    },
    prismotr: (m, a, c) => {
      const x = mestoOf(m, a, c) ?? (c.kto ? sluzhit(m, chelovek(m, c.kto)) : undefined);
      return !!x && prismotr(m, x);
    },
    rabota: (m, a, c) => { const x = mestoOf(m, a, c); return (x ? [m.mesta[x]] : Object.values(m.mesta)).some((p) => p.raboty.length > 0); },
    master: (m, a, c) => { const x = mestoOf(m, a, c); return (x ? [m.mesta[x]] : Object.values(m.mesta)).some((p) => p.vedut.some((id) => !chelovek(m, id).net)); },
    // молва лежит там, куда уже дошла (13.5); место не названо — там, где Сенешаль
    molva: (m, a, c) => { const x = mestoOf(m, a, c); return (x ? [x] : m.seneschal.mesta).some((mesto) => molvaNa(m, mesto).length > 0); },
  },
  dolzhnost: {
    zanyata: (m, a) => { const post = postPoSlovam(a); return post === "zhrets" ? estZhrets(m) : !!post && m.sovet.some((s) => s.post === post && !!s.kto); },
    pomoshchnik: (m, a, c) => {
      const lyudi = oKom(m, a, c);
      return m.sovet.some((s) => (!lyudi || lyudi.some((p) => p.id === s.kto)) && s.pomoshchniki.includes(null));
    },
    novyy: (m, a, c) => khotOdin(m, a, c, (p) => {
      const s = seatOf(m, p.id);
      return !!s?.s && schyotKogda(m.vremya) - schyotKogda(s.s) < B.marka.novyyMesyatsev * 9;
    }, () => m.sovet.flatMap((s) => (s.kto ? [chelovek(m, s.kto)] : []))),
    dostup: (m, a, c) => khotOdin(m, a, c, (p) => !!seatOf(m, p.id) || !!helperOf(m, p.id) || !!p.pri),
    mesto_svobodno: (m) => m.sovet.some((s) => !s.kto || chelovek(m, s.kto).zdorovye.off > 0 || chelovek(m, s.kto).zdorovye.state !== "ok"),
  },
  chelovek: {
    cherta: (m, a, c) => khotOdin(m, a, c, (p) => !!a.trait && estCherta(p, a.trait), () => sNaturoy(m)),
    proiskhozhdenie: (m, a, c) => khotOdin(m, a, c, (p) => p.origin === a.origin || p.natura?.origin === a.origin),
    zhelanie: (m, a, c) => khotOdin(m, a, c, (p) => !!a.want && !!p.natura && strengthWord(portretOf(m, p.id).wants[a.want]).includes("сильнее"), () => sNaturoy(m)),
    // полюс признака у роли; без полюса — развилка «по натуре»: у роли есть натура, а что она выберет, решают весы
    priznak: (m, a, c) => khotOdin(m, a, c, (p) => !!p.natura && (!a.pole || isNotable(Math.max(0, polyus(p.natura.signs, a.pole)))), () => sNaturoy(m)),
    pristrastie: (m, a, c) => khotOdin(m, a, c, (p) => !!p.natura && portretOf(m, p.id).voice.bias === a.bias, () => sNaturoy(m)),
    // возраст роли: пятая или десятая зима — прилив метит детей в эти годы; n — ровно столько лет
    // слово «в годах» — не моложе ручки marka.vGodakh
    vozrast: (m, a, c) => khotOdin(m, a, c, (p) => (a.slovo === "в годах" ? vozrast(m, p) >= B.marka.vGodakh : a.n !== undefined ? vozrast(m, p) === a.n : vozrast(m, p) === 5 || vozrast(m, p) === 10)),
    zdorovye: (m, a, c) => khotOdin(m, a, c, (p) => p.zdorovye.off > 0 || p.zdorovye.state !== "ok" || p.zdorovye.log.some((e) => e.kind === "wound")),
    semya: (m, a, c) => khotOdin(m, a, c, (p) => !!p.suprug && !chelovek(m, p.suprug).net),
    metka: (m, a, c) => khotOdin(m, a, c, (p) => !!p.metka),
    // достаток: у роли и её двора нет нужды; с «нет» — нужда: двор бедный, в долгу или на ссуде
    dostatok: (m, a, c) => khotOdin(m, a, c, (p) => !nuzhdaDvora(p.dvor ? dvorById(m, p.dvor) : undefined), () => zdes(m).filter((p) => m.dvory.some((d) => d.glava === p.id))),
    umenie: (m, a, c) => khotOdin(m, a, c, (p) => !!p.natura?.traits.some((t) => t.kind === "perk"), () => sNaturoy(m)),
  },
  nit: {
    na_stupeni: (m, a, c) => (oKom(m, a, c)?.flatMap((p) => nitiOf(m, p.id)) ?? m.niti).some((n) => nitPodkhodit(n, a)),
    idyot: (m, a, c) => (oKom(m, a, c)?.flatMap((p) => nitiOf(m, p.id)) ?? m.niti).some((n) => n.idyot && (!a.nit || n.nit === a.nit)),
    derzhatel: (m, a, c) => (oKom(m, a, c)?.flatMap((p) => nitiOf(m, p.id)) ?? m.niti).some((n) => (!a.nit || n.nit === a.nit) && (!!n.derzhit || n.znayut.length > 0)),
  },
  otnosheniya: {
    obida: (m, a, c) => pamyat(m, a, c, "obida"),
    dobro: (m, a, c) => pamyat(m, a, c, "dobro"),
    rodstvo: (m, a, c) => {
      const k = a.k ? naRoli(m, a.k, c) : null;
      return khotOdin(m, a, c, (p) => (k ? k.some((id) => !!rodstvo(m, p.id, id)) : rodnya(m, p.id).some((x) => !chelovek(m, x.kto).net)), () => (c.kto ? [chelovek(m, c.kto)] : []));
    },
    vrazhda: (m, a, c) => {
      const vragi = (p: Person) => Object.entries(m.otnosheniya).some(([key, v]) => v <= -B.marka.vrazhda && key.split("|").includes(p.id));
      return khotOdin(m, a, c, vragi, () => zdes(m).filter(vragi));
    },
    vernost: (m, a, c) => khotOdin(m, a, c, (p) => (p.vernost ?? B.marka.vernostStart) >= B.marka.vernostKrepka, () => (c.kto ? [chelovek(m, c.kto)] : [])),
    blizost: (m, a, c) => {
      const k = a.k ? naRoli(m, a.k, c) : null;
      const blizok = (p: Person) => (k ? k.some((id) => otnoshenie(m, p.id, id) >= B.marka.blizostBlizko) : (p.blizost ?? 0) >= B.marka.blizostBlizko);
      return khotOdin(m, a, c, blizok, () => (c.kto ? [chelovek(m, c.kto)] : []));
    },
  },
  bylo: {
    // выпадала карточка: её имя — ключ, слова условия не читаются; n — не меньше стольких раз
    // varianty — только записи, где выбран один из названных вариантов: «скупщик побывал, и писарь согласился наполовину»
    kartochka: (m, a, c) => !!(a.card ?? c.card) && zapisi(m, a, a.rol ? c : { ...c, kto: undefined }, { card: a.card ?? c.card }, false)
      .filter((z) => !a.varianty || (z.vybor?.i !== undefined && a.varianty.includes(z.vybor.i + 1))).length >= (a.n ?? 1),
    // поступок роли: запись, где она решала; роль не названа — запись с теми же словами, где решал человек
    postupok: (m, a, c) => {
      const lyudi = oKom(m, a, c);
      return zapisi(m, a, c, {}).some((z) => z.reshal.kto === "chelovek" && (lyudi ? lyudi.some((p) => z.reshal.kto === "chelovek" && p.id === z.reshal.id) : !!a.text));
    },
    // событие без карточки: беда, похороны, рождение, работа на месте; дело Сенешаля — запись с метой его имени
    // запись без людей — событие всей марки (колокол треснул в мороз): годится, о ком бы ни спрашивали (И37е)
    sobytie: (m, a, c) => {
      if (a.delo) return bylo(m, { metka: a.delo });
      const obshchie = a.text ? byloRanshe(m, { rod: "bez_kartochki", metka: a.text }).filter((z) => !Object.values(z.kto).flat().length) : [];
      return [...zapisi(m, a, c, { rod: "bez_kartochki" }), ...obshchie].some((z) => z.chto.rod === "bez_kartochki" && z.chto.vid !== "start");
    },
    ne_soshlis: (m, a, c) => (c.zapis ? !!zapis(m, c.zapis).vybor?.neSoshlis : !!c.card && bylo(m, { card: c.card, neSoshlis: true })),
    nakazan: (m, a, c) => zapisi(m, a, c, { metka: "наказан" }, false).length > 0,
    // о деле роли узнали: след о ней дошёл до Сенешаля, лежит молвой или жалобой — или запись с метой «узнали»
    uznali: (m, a, c) => {
      const lyudi = oKom(m, a, c), vidno = (id?: PersonId) => m.sledy.some((s) => !s.pogas && s.istochnik !== "reshenie" && (!id || s.o === id) && (!!s.doshyol || s.kanal === "molva" || s.kanal === "zhaloba"));
      return (lyudi ? lyudi.some((p) => vidno(p.id)) : vidno()) || zapisi(m, a, c, { metka: "узнали" }, false).length > 0;
    },
  },
  schyot: {
    // сколько раз за срок выпадала карточка повода; «за год» — в этом году
    raz: (m, a, c) => !!c.card && byloRanshe(m, { card: c.card, ...(a.slovo === "за год" ? { god: m.vremya.god } : {}) }).length >= (a.n ?? 2) - 1,
    dolgo: (m, a, c) => (oKom(m, a, c)?.flatMap((p) => nitiOf(m, p.id)) ?? m.niti).some((n) => (!c.nit || n.nit === c.nit) && n.dekad >= B.marka.nitDolgoDekad),
  },
  dvor: {
    sobiraetsya_uyti: (m, a, c) => dvoryOf(m, a, c).some((d) => d.slovo === "sobiraetsya"),
    pust: (m, a) => pustyeIzby(m).length >= (a.n ?? 1),
    zemlya: (m) => estZemlya(m),
    na_lgote: (m, a, c) => dvoryOf(m, a, c).some((d) => naLgote(m, d)),
    ushyol: (m, a, c) => dvoryOf(m, a, c).some((d) => d.slovo === "ushyol") || (oKom(m, a, c) ?? []).some((p) => p.net?.chto === "ushyol"),
    dolg: (m, a, c) => dvoryOf(m, a, c).some((d) => d.dolgi.length > 0 || !!d.ssuda),
    nuzhda: (m, a, c) => dvoryOf(m, a, c).some((d) => d.nuzhdy.length > 0),
    // у ворот стоят семьи; роль названа — она из волны: человек на роли ждёт у околицы (И37г2)
    volna: (m, a, c) => { const lyudi = a.rol && c.roli?.[a.rol] ? c.roli[a.rol] : null; return m.gosti.some((g) => g.rod === "volna" && (!lyudi || lyudi.includes(g.kto))); },
  },
  derevnya: {
    slovo: (m, a, c) => derevniOf(a, c).some((d) => slovo(STATE_WORDS.derevnya, slovoDerevni(m, d), a, 1)),
    skhod: (m, a, c) => fakt(m.mir.dni.filter((d) => d.chto === "skhod" && d.kogda.mesyats === m.vremya.mesyats && d.kogda.god === m.vremya.god && (!derevnyaOf(c) || !d.gde || d.gde === derevnyaOf(c))), a),
  },
  khozyaystvo: {
    khleb: (m, a) => slovo(STATE_WORDS.zapas, zapasSlovo(m, "khleb", true), a, 1),
    seno: (m, a) => slovo(STATE_WORDS.zapas, zapasSlovo(m, "seno", true), a, 1),
    // нужда перед податью: срок подати близко, а серебра с добром в счёт урока не хватает — по той же примерке, что у жетона (И37г1)
    nuzhda_pered_podatyu: (m) => m.zhetony.some((z) => podatnyy(z) && srokBlizko(m, z) && primerit(m, z)?.khvatit === false),
    nedostacha: (m) => m.khozyaystvo.spryatano.some((s) => s.khudoe),
    dobro: (m) => m.khozyaystvo.myod + m.khozyaystvo.vosk + m.khozyaystvo.shkury + m.khozyaystvo.lesnoe > 0,
    // рук хватает: у деревни слово «руки есть»; «конные» — конных к смотру не меньше нужного
    ruki: (m, a, c) => (a.slovo === "конные" ? smotr(m).estKonnykh >= smotr(m).nadoKonnykh : derevniOf(a, c).every((d) => rukiDerevni(m, d).slovo === 0)),
    dolgi: (m) => m.dvory.some((d) => d.dolgi.length > 0),
    urozhay: (m, a) => (a.slovo === "добрый" ? m.mir.urozhay === "dobryy" : m.mir.urozhay === "khudoy"),
  },
  zheton: {
    lezhit: (m, a) => zhetonPoImeni(m, a).some(zhetonLezhit),
    srok_blizko: (m, a) => zhetonPoImeni(m, a).some((z) => srokBlizko(m, z)),
    sorvan: (m, a) => zhetonPoImeni(m, a).some((z) => z.sostoyanie === "sorvan"),
  },
  kromka: {
    // натиск словом; без слова — зверь уже у сёл
    natisk: (m, a) => slovo(STATE_WORDS.natisk, m.kromka.natisk, a.slovo ? a : { ...a, ot: true }, 2),
    ukrytie: (m, a, c) => derevniOf(a, c).every((d) => m.kromka.ukrytie[d] !== "net"),
    zver: (m, a, c) => m.kromka.natisk >= 2 || m.kromka.zver.some((z) => derevniOf(a, c).includes(z.derevnya) && schyotKogda(z.do) >= schyotKogda(m.vremya)),
  },
  likho: {
    stupen: (m, a) => slovo(STATE_WORDS.likho, m.likho.stupen, a, 1),
    gnezdo: (m) => m.likho.gnyozda.length > 0,
    // лицо лиха: человек на роли «кто держит», когда лихо доросло до лиц, — не ниже «шалят»
    litso: (m, a) => m.likho.stupen >= 1 && m.likho.litsa.some((l) => !a.rol || l.rol === roleWord(a.rol).holder),
  },
  sila: {
    stupen: (m, a) => !!a.sila && !!a.scale && !!a.steps?.includes(m.sily[a.sila].shkaly[a.scale]),
    // сведение в пути сила ещё не знает (18)
    svedenie: (m, a) => !!a.sila && m.sily[a.sila].svedeniya.some((s) => !!s.s && !s.vPuti),
    vskrylos: (m, a) => !!a.sila && m.sily[a.sila].vskrylos.length > 0,
    na_roli: (m, a, c) => (oKom(m, a, c, a.rol ?? "сосед") ?? []).some((p) => p.sila === a.sila),
    khod: (m, a) => !!a.sila && m.sily[a.sila].khody.some((x) => a.hod === undefined || x.n === a.hod),
    dolg: (m, a) => !!a.sila && (m.sily[a.sila].dolgi.length > 0 || (a.sila === "svetlost" && m.kromka.dolgKazny > 0)),
  },
  sosed: {
    beda: (m, a) => fakt(delaSosedey(m, "beda"), a),
    pustye_khutora: (m) => delaSosedey(m, "pustye_khutora").length > 0,
    sezd: (m, a) => fakt(delaSosedey(m, "sezd"), a),
    spor: (m, a) => fakt(delaSosedey(m, "spor"), a),
    prosba: (m, a) => fakt(delaSosedey(m, "prosba"), a),
  },
  seneschal: {
    // где Сенешаль: дело; место — одно из мест его дела в эту декаду («деревня» — любая из двух); слово «в марке» и «на людях»; без всего — он в отъезде
    gde: (m, a) => {
      const s = m.seneschal, vMarke = s.gde in m.mesta, vDerevne = (x: DeckPlace) => x === "nizhnyaya" || x === "verkhnyaya";
      if (a.delo) return s.delo === a.delo;
      if (a.mesto) return a.mesto === "lyuboe" ? vMarke : a.mesto === "derevnya" ? s.mesta.some(vDerevne) : s.mesta.includes(a.mesto);
      if (a.slovo === "в марке") return vMarke;
      // «на свадьбе»: день свадьбы идёт, и Сенешаль в деревне, где её играют; у свадьбы без места — в любой деревне
      if (a.slovo === NA_SVADBE) {
        return m.mir.dni.some((d) => d.chto === "svadba" && d.kogda.mesyats === m.vremya.mesyats && d.kogda.god === m.vremya.god && (!d.dekada || d.dekada === m.vremya.dekada)
          && (d.gde ? s.mesta.includes(d.gde) : s.mesta.some(vDerevne)));
      }
      return a.slovo === "на людях" ? s.mesta.some((x) => vDerevne(x) || x === "korchma") : !vMarke;
    },
    za_glavnogo: (m, a, c) => !(m.seneschal.gde in m.mesta) && khotOdin(m, a, c, (p) => m.ramka.zaGlavnogo === p.id, () => []),
    tayna: (m) => m.tayny.length > 0,
    // слово Сенешаля дано: его жетон лежит на дорожке
    slovo: (m) => m.zhetony.some((z) => z.slovo !== "chuzhoe" && z.polozhil !== "kalendar" && zhetonLezhit(z)),
    milost: (m, a, c) => khotOdin(m, a, c, (p) => m.ramka.uStola.includes(p.id), () => m.ramka.uStola.map((id) => chelovek(m, id))) || zapisi(m, a, c, { metka: "милость" }, false).length > 0,
    // решение Сенешаля о роли: наказ ей или запись, где решал игрок, — со словами условия метой
    // право в рамке — тоже решение Сенешаля: если карточку называет право (PRAVA) и оно не «всё ко мне», роли это дело дано
    reshenie: (m, a, c) => (oKom(m, a, c) ?? []).some((p) => m.ramka.nakazy.some((n) => n.komu === p.id)) || zapisi(m, a, c, { igrok: true }).length > 0
      || (!!c.card && PRAVA.some((p) => p.kartochki?.includes(c.card!) && m.ramka.prava[p.id] !== "vsyo")),
    // в записях есть догадка или ясный след о роли с пометой «проверить»
    zapis: (m, a, c) => {
      const o = (id?: PersonId) => (oKom(m, a, c) ?? []).some((p) => p.id === id) || !oKom(m, a, c);
      return m.zapisi.dogadki.some((d) => d.proverit && o(d.o)) || m.zapisi.sledy.some((x) => x.proverit && o(m.sledy.find((s) => s.id === x.sled)?.o));
    },
    ushi: (m, a, c) => {
      const svoi = oKom(m, a, c)?.map((p) => p.id) ?? m.ushi.map((u) => u.kto);
      return m.sledy.some((s) => !s.pogas && !s.doshyol && !!s.nositel.kto && svoi.includes(s.nositel.kto) && m.ushi.some((u) => u.kto === s.nositel.kto));
    },
    // в записях о роли — навет: молва сменила лицо, и вина висит на ней (13.5; 145, «Открыть при людях»)
    navet: (m, a, c) => {
      const lyudi = oKom(m, a, c)?.map((p) => p.id);
      return m.zapisi.sledy.some((x) => { const s = m.sledy.find((y) => y.id === x.sled); return s?.iskazhenie?.chto === "smenil_litso" && !s.raskryt && (!lyudi || (!!s.o && lyudi.includes(s.o))); });
    },
  },
  ispytanie: {
    uslovie: (m, a) => !!vekhi(m).find((v) => v.id === a.slovo)?.vypolneno,
  },
  mir: {
    beda: (m, a) => fakt(m.mir.bedy, a),
    vest: (m, a) => fakt(m.mir.vesti, a),
    proezzhiy: (m, a, c) => (a.rol ? naRoli(m, a.rol, c).length > 0 : m.gosti.some((g) => g.rod === "proezzhiy") || fakt(m.mir.proezzhie, a)),
    pogoda: (m, a) => fakt(m.mir.pogoda, a),
    ukaz: (m, a) => fakt(m.mir.ukazy, a),
    sluchay: (m, a, c) => !!c.sluchay,
  },
};
const PLACE_WORD: Record<string, (typeof STATE_WORDS.mesto)[number]> = { brosheno: "брошено", zapushcheno: "запущено", ispravno: "исправно", krepko: "крепко" };
const delaSosedey = (m: Marka, chto: Marka["sosedi"]["dela"][number]["chto"]): Fakt[] =>
  m.sosedi.dela.filter((d) => d.chto === chto && (!d.do || schyotKogda(d.do) >= schyotKogda(m.vremya))).map((d) => ({ text: d.text, kogda: m.vremya }));

// Спросить состояние: условие словаря поводов → да или нет; «нет» в условии переворачивает ответ.
export function sprosit(m: Marka, cond: Cond, ctx: AskCtx = {}): boolean {
  const otvet = (ASK[cond.rod] as Record<string, Otvet>)[cond.chto](m, cond as A, ctx);
  return cond.net ? !otvet : otvet;
}
// Повод: условия идут подряд и нужны все; группа «или» — хватает любого. Пустой список — «время, место и роли».
export const povod = (m: Marka, usl: Usl[], ctx: AskCtx = {}): boolean => usl.every((x) => ("ili" in x ? x.ili.some((y) => sprosit(m, y, ctx)) : sprosit(m, x, ctx)));
// «Выше» и строки ступени нити — хватает любого условия.
export const lyuboe = (m: Marka, usl: Cond[], ctx: AskCtx = {}): boolean => usl.some((x) => sprosit(m, x, ctx));
