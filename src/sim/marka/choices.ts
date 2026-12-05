// Файл выборов (задача И37а; замысел — docs/design/srez.md, раздел 6): автор задаёт решения по шагам — «на собрании — занять коня у соседа», «в декаде 1 — вдова».
// Так бумажный месяц можно провести через движок теми же выборами и сравнить. Где файл молчит — решает Сенешаль-автомат. Что из файла не сработало
// (эпизода в окне не оказалось, вариант не найден), ложится в заметки и печатается во взгляде дизайнера. Формат — строками, описан в srez.md, раздел 13.
import type { DealId, DeckPlace } from "../../data/deck";
import { DEALS, PREZHNIE_NAZVANIYA, cardById } from "../../data/deck";
import type { Approach } from "../../data/types";
import { APPROACHES } from "../../data/portrait";
import { seatOf, zdes, type DeloStola, type Marka, type PersonId, type Ruka } from "./state";
import { RUKA_SLOVA } from "../../data/marka/davleniya";
import { VSE_PODKHODY, izvestnyePodkhody } from "./weigh";
import { postSlovo } from "./derive";
import { formyTeksta, type Sobytie } from "./events";
import { sovetIgroka, type Igrok, type PlanOtvet, type SovetIgroka } from "./player";
import { NAKAZY, PRAVA, PRAVO_STEPS } from "../../data/marka/ramka";
import { OTVETY_PRAVA, type OtvetPrava } from "./sobranie";
import type { SporOtvet } from "./spor";
import type { RamkaOtvet } from "./ramka";
import { WORKS } from "../../data/marka/places";
import type { Veleno } from "./velit";

// Выбор на шаге: какой эпизод взять («-» — никакой), какой вариант (номер с единицы или начало текста), каким подходом. stroka — номер строки файла.
export interface VyborShaga { epizod?: string; variant?: string; podkhod?: string; stroka: number }
// proverit — кого пометить «проверить» в конце месяца: имена, службы или должности.
// soshlis — «сошлись: Карточка = согласен | вариант»: участники сошлись сами, Сенешаль соглашается или перерешает на названный вариант (И37в2).
// Собрание и рамка (И37в): spory — «спор: Карточка = за кого | третий: вариант | сами | отложить»; prava — «право: Карточка = делай | не делай | покажи | сам»;
// ramka — строки рамки: «наказ: кто = наказ» («-» — снять), «надзор: кто = за кем» («- = за кем» — снять), «к столу: кто», «от стола: кто»,
// «права: право = ступень», «сдвинуть: жетон»; dolzhnik — «должник: простить | взыскать»; oslushnik — «ослушник: простить | выговор | право»;
// obmen — «обмен D: сено | хлеб | жрец | -», после точки с запятой — «без встречного»; «жрец» — жрец союза, в деле «К соседям» (И37г1з).
// Работы по слову Сенешаля (И37г1д): в рамке — «работа: новые борти» (у работы деревни — «работа: тын у деревни = верхняя»; доплата из кошеля на веху — «работа: острог; из своего 20»); osmotr — «осмотр D: работа, работа»:
// что велеть на месте в деле «Осмотр работ»; ruki — «руки: работа = дай | не дам»: ответ на вопрос о руках.
export interface StrokaVybora { klyuch: string; chto: string; stroka: number }
export interface VyboryMesyatsa {
  plan?: { text: string; stroka: number }; sNim: Record<number, string[]>; zaGlavnogo?: string; shagi: Record<string, VyborShaga[]>; stol: VyborShaga[];
  proverit?: { kto: string[]; stroka: number };
  spory: VyborShaga[]; soshlis?: VyborShaga[]; prava: VyborShaga[]; ramka: StrokaVybora[]; dolzhnik?: StrokaVybora; oslushnik?: StrokaVybora; obmen: Record<number, StrokaVybora>;
  osmotr?: Record<number, StrokaVybora>; ruki?: VyborShaga[];
  // zovut — «зовут: Карточка = вариант»: приглашение, принесённое на собрание (159 «Посаженный отец»), — ответ Сенешаля при всех (И37е)
  zovut?: VyborShaga[];
}
export interface Vybory { mesyatsy: Record<number, VyboryMesyatsa>; oshibki: string[] }

const norm = (s: string): string => s.toLowerCase().replace(/ё/g, "е").replace(/[«»"“”.,!?…]/g, "").replace(/\s+/g, " ").trim();
// Похоже — для слов словаря: дело, работа, право, наказ, должность, подход. Там названий мало, и начало слова или его часть узнаётся без ошибки.
const pokhozhe = (a: string, b: string): boolean => { const x = norm(a), y = norm(b); return !!x && !!y && (x === y || x.startsWith(y) || y.startsWith(x) || x.includes(y)); };
// Карточка — только точным названием (И37е): «Смотр» не «Смотр по ледоходу» и не «Конь к смотру». Знаки и многоточие в конце не считаются.
const taKartochka = (name: string, slovo: string): boolean => !!norm(slovo) && norm(name) === norm(slovo);

// «рука: строгость» — рука против лиха (И37г2; likho.md, 7): вольница, тихо, строгость, твёрдая.
const RAMKA_KLYUCHI = ["наказ", "надзор", "к столу", "от стола", "права", "сдвинуть", "работа", "рука"];
// Разобрать файл. Строки собрания и рамки (И37в) — у VyboryMesyatsa. Остальные строки: «месяц N»; «план: дело | дело | дело» (у дела после двоеточия — место: «Объезд деревни: верхняя»); «с собой D: кто, кто»;
// «за главного: кто»; «D.O: Название карточки = вариант; подход: слово» или «D.O: -»; «стол: Название карточки = вариант»; «проверить: кто, кто» («-» — никого). # — заметка.
export function razobratVybory(text: string): Vybory {
  const out: Vybory = { mesyatsy: {}, oshibki: [] };
  let tek: VyboryMesyatsa | undefined;
  for (const [i, syraya] of text.split(/\r?\n/).entries()) {
    const stroka = i + 1, line = syraya.replace(/#.*$/, "").trim();
    if (!line) continue;
    const mes = /^месяц\s+(\d+)\s*:?$/i.exec(line);
    if (mes) { tek = out.mesyatsy[Number(mes[1])] ??= { sNim: {}, shagi: {}, stol: [], spory: [], prava: [], ramka: [], obmen: {} }; continue; }
    if (!tek) { out.oshibki.push(`строка ${stroka}: до первого «месяц N» решения не читаются`); continue; }
    const [klyuch, ...ost] = line.split(":"), chto = ost.join(":").trim(), k = norm(klyuch);
    const shag = (): VyborShaga => {
      const [glavnoe, ...dop] = chto.split(";").map((x) => x.trim()), [epizod, variant] = glavnoe.split("=").map((x) => x.trim());
      const podkhod = dop.map((x) => /^подход\s*:\s*(.+)$/i.exec(x)?.[1]).find((x) => !!x);
      return { ...(epizod ? { epizod } : {}), ...(variant ? { variant } : {}), ...(podkhod ? { podkhod } : {}), stroka };
    };
    const sSoboy = /^с собой\s+(\d)$/.exec(k), poShagu = /^(\d)\.(\d)$/.exec(klyuch.trim()), obmen = /^обмен\s+(\d)$/.exec(k), osmotr = /^осмотр\s+(\d)$/.exec(k);
    if (k === "план") tek.plan = { text: chto, stroka };
    else if (sSoboy) tek.sNim[Number(sSoboy[1])] = chto.split(",").map((x) => x.trim()).filter(Boolean);
    else if (k === "за главного") tek.zaGlavnogo = chto;
    else if (k === "проверить") tek.proverit = { kto: chto.split(",").map((x) => x.trim()).filter((x) => !!x && x !== "-"), stroka };
    else if (k === "стол") tek.stol.push(shag());
    else if (k === "спор") tek.spory.push(shag());
    else if (k === "сошлись") (tek.soshlis ??= []).push(shag());
    else if (k === "право") tek.prava.push(shag());
    else if (RAMKA_KLYUCHI.includes(k)) tek.ramka.push({ klyuch: k, chto, stroka });
    else if (k === "должник") tek.dolzhnik = { klyuch: k, chto, stroka };
    else if (k === "ослушник") tek.oslushnik = { klyuch: k, chto, stroka };
    else if (obmen) tek.obmen[Number(obmen[1])] = { klyuch: k, chto, stroka };
    else if (osmotr) (tek.osmotr ??= {})[Number(osmotr[1])] = { klyuch: k, chto, stroka };
    else if (k === "руки") (tek.ruki ??= []).push(shag());
    else if (k === "зовут") (tek.zovut ??= []).push(shag());
    else if (poShagu) (tek.shagi[`${poShagu[1]}.${poShagu[2]}`] ??= []).push(shag());
    else out.oshibki.push(`строка ${stroka}: не понял «${line}»`);
  }
  return out;
}

// Найти человека по слову: имя, служба или должность.
function ktoPoSlovu(m: Marka, slovo: string): PersonId | undefined {
  const lyudi = zdes(m).filter((p) => p.id !== m.seneschal.kto);
  const poDolzhnosti = lyudi.find((p) => { const s = seatOf(m, p.id); return !!s && pokhozhe(postSlovo(m, s), slovo); });
  return (poDolzhnosti ?? lyudi.find((p) => norm(p.imya) === norm(slovo) || norm(p.polnoe) === norm(slovo)) ?? lyudi.find((p) => !!p.sluzhba && pokhozhe(p.sluzhba, slovo)))?.id;
}
// Место дела словом: деревня объезда или схода — «верхняя», «нижняя».
const MESTA_SLOVA: Record<string, DeckPlace> = {
  "верхняя": "verkhnyaya", "нижняя": "nizhnyaya", "замок": "zamok", "кромка": "kromka", "покосы": "pokosy", "корчма": "korchma", "часовня": "chasovnya",
  "борти": "borti", "мельница": "melnitsa", "перевоз": "perevoz", "делянка": "delyanka", "пашня": "pashnya",
};
// Работа по слову файла: название из списка работ; после «=» — деревня работы деревни; после точки с запятой — «из своего N»: доплата из кошеля на веху.
function rabotaPoSlovu(stroka: string): Veleno | undefined {
  const [slovo, dop] = stroka.split(";").map((x) => x.trim()), svoyo = Number(/^из своего\s+(\d+)/i.exec(dop ?? "")?.[1] ?? 0);
  const [imya, gde] = slovo.split("=").map((x) => x.trim()), def = WORKS.find((w) => norm(w.name) === norm(imya)) ?? WORKS.find((w) => pokhozhe(w.name, imya));
  const derevnya = gde ? MESTA_SLOVA[norm(gde).split(" ")[0]] : undefined;
  return def ? { id: def.id, ...(derevnya === "nizhnyaya" || derevnya === "verkhnyaya" ? { derevnya } : {}), ...(svoyo > 0 ? { izSvoego: svoyo } : {}) } : undefined;
}

// Вариант по слову файла: номер или название. Название узнаётся в любой форме: слово должности бывает по роду человека на роли — «Велеть ключнице…» (И39в);
// прежнее название варианта, переписанного без рода, — тот же вариант (И39г). −1 — такого варианта у карточки нет.
// Название — целиком (И37е): «Дать» — это «Дать», а не «Дать с условием». Начало названия годится, только если так начинается один вариант карточки.
export function variantPoSlovu(m: Marka, ev: Pick<Sobytie, "card" | "roli">, slovo: string): number {
  const n = Number(slovo), w = norm(slovo);
  if (Number.isInteger(n) && n >= 1 && n <= ev.card.variants.length) return n - 1;
  if (!w) return -1;
  const formy = ev.card.variants.map((x) => formyTeksta(m, x.text, ev.roli).map(norm));
  const tochno = formy.findIndex((f) => f.includes(w));
  if (tochno >= 0) return tochno;
  const prezhnee = PREZHNIE_NAZVANIYA.find((x) => x.n === ev.card.n && norm(x.bylo) === w);
  if (prezhnee) return prezhnee.v - 1;
  const sNachala = formy.flatMap((f, i) => (f.some((t) => t.startsWith(w)) ? [i] : []));
  return sNachala.length === 1 ? sNachala[0] : -1;
}

// Игрок по файлу: что названо — из файла, остальное — автомат.
export function poFaylu(v: Vybory, avtomat: Igrok): Igrok {
  const zametki: string[] = [...v.oshibki.map((x) => `файл выборов, ${x}`)];
  const neSrabotalo = (stroka: number, pochemu: string) => zametki.push(`файл выборов, строка ${stroka}: ${pochemu} — решил автомат`);
  // строка не сработала, и за неё никто не решал: пометки «проверить» автомат вместо названной не ставит
  const pusto = (stroka: number, pochemu: string) => zametki.push(`файл выборов, строка ${stroka}: ${pochemu}`);
  const podkhodPoSlovu = (slovo?: string): Approach | undefined => (slovo ? APPROACHES.find((a) => pokhozhe(a.name, slovo))?.id : undefined);
  // решения собрания и рамки, о которых файл молчит, — от автомата
  const sovet: SovetIgroka = sovetIgroka(avtomat);
  return {
    name: "файл выборов",
    zametki,
    plan(m, vopros) {
      const mes = v.mesyatsy[vopros.nMesyatsa], svoy = avtomat.plan(m, vopros);
      if (!mes) return svoy;
      const out: PlanOtvet = { dela: [...svoy.dela], ...(svoy.zaGlavnogo ? { zaGlavnogo: svoy.zaGlavnogo } : {}) };
      if (mes.plan) {
        for (const [i, kusok] of mes.plan.text.split("|").map((x) => x.trim()).entries()) {
          const dekada = i + 1, [imya, mestoSlovo] = kusok.split(":").map((x) => x.trim());
          if (!imya || imya === "-" || !vopros.dekady.includes(dekada)) continue;
          const delo: DealId | undefined = DEALS.find((d) => pokhozhe(d.name, imya))?.id, mesto = mestoSlovo ? MESTA_SLOVA[norm(mestoSlovo).split(" ")[0]] : undefined;
          if (!delo) { neSrabotalo(mes.plan.stroka, `дела «${imya}» в списке дел нет`); continue; }
          const prezhnee = out.dela.findIndex((x) => x.dekada === dekada);
          const novoe = { dekada, delo, ...(mesto ? { mesto } : prezhnee >= 0 && out.dela[prezhnee].delo === delo && out.dela[prezhnee].mesto ? { mesto: out.dela[prezhnee].mesto } : {}) };
          if (prezhnee >= 0) out.dela[prezhnee] = novoe; else out.dela.push(novoe);
        }
      }
      for (const [d, slova] of Object.entries(mes.sNim)) {
        const delo = out.dela.find((x) => x.dekada === Number(d)), lyudi = slova.map((s) => ({ s, id: ktoPoSlovu(m, s) }));
        for (const x of lyudi.filter((y) => !y.id)) zametki.push(`файл выборов: «с собой ${d}» — человека «${x.s}» в марке нет`);
        if (delo) delo.sNim = lyudi.map((x) => x.id).filter((x): x is PersonId => !!x);
      }
      if (mes.zaGlavnogo) {
        const kto = ktoPoSlovu(m, mes.zaGlavnogo);
        if (kto) out.zaGlavnogo = kto; else zametki.push(`файл выборов: «за главного» — человека «${mes.zaGlavnogo}» в марке нет`);
      }
      return out;
    },
    // «проверить: …» — только названные; человека нет в записях — в заметки. Файл молчит — помечает автомат
    proverit(m, shag, mozhno) {
      const zadano = v.mesyatsy[shag.nMesyatsa]?.proverit;
      if (!zadano) return avtomat.proverit(m, shag, mozhno);
      return zadano.kto.flatMap((slovo) => {
        const kto = ktoPoSlovu(m, slovo);
        if (kto && mozhno.some((x) => x.o === kto)) return [kto];
        pusto(zadano.stroka, `пометить «проверить» некого: о «${slovo}» в записях нет ни догадки, ни ясного следа — пометки нет`);
        return [];
      });
    },
    // Строки шага читаются по порядку (И37е): «возьми А, а нет её в окне — Б». Берётся первая, чья карточка в окне; «-» на своём месте — «дальше ничего не брать».
    // Ни одной названной в окне нет — одна заметка, решает автомат.
    epizod(m, shag, epizody) {
      const stroki = (v.mesyatsy[shag.nMesyatsa]?.shagi[`${shag.dekada}.${shag.otrezok}`] ?? []).filter((x) => !!x.epizod);
      if (!stroki.length) return avtomat.epizod(m, shag, epizody);
      for (const x of stroki) {
        if (x.epizod === "-") return null;
        const i = epizody.findIndex((e) => taKartochka(e.ev.card.name, x.epizod!));
        if (i >= 0) return i;
      }
      const nazvano = stroki.map((x) => `«${x.epizod}»`).join(", "), vOkne = epizody.length ? ` (в окне: ${epizody.map((e) => `«${e.ev.card.name}»`).join(", ")})` : " — окно пустое";
      neSrabotalo(stroki[0].stroka, `${stroki.length > 1 ? `эпизодов ${nazvano}` : `эпизода ${nazvano}`} в окне нет${vOkne}`);
      return avtomat.epizod(m, shag, epizody);
    },
    // спор на собрании: «за кого» — участник по имени или должности; «третий: вариант»; «сами»; «отложить».
    // Просто вариант (И37е) — «этот вариант, кто бы его ни назвал»: назвал участник — Сенешаль рассудил за него, не назвал никто — третий путь.
    spor(m, shag, s, otsenki) {
      const zadano = v.mesyatsy[shag.nMesyatsa]?.spory.find((x) => !!x.epizod && taKartochka(s.ev.card.name, x.epizod)), svoy = () => sovet.spor(m, shag, s, otsenki), slovo = norm(zadano?.variant ?? "");
      if (!zadano || !slovo) return svoy();
      if (slovo.startsWith("сами")) return { kak: "sami" };
      if (slovo.startsWith("отлож")) return { kak: "otlozhit" };
      const poVariantu = (i: number): SporOtvet => { const ch = s.storony.find((x) => x.o.i === i); return ch ? { kak: "rassudit", za: ch.kto } : { kak: "tretiy", i }; };
      const tretiy = /^третий(?: путь)?\s*:?\s*(.+)$/i.exec(zadano.variant ?? ""), i = tretiy ? variantPoSlovu(m, s.ev, tretiy[1].trim()) : -1;
      if (tretiy && i >= 0) return poVariantu(i);
      const kto = tretiy ? undefined : ktoPoSlovu(m, slovo.replace(/^за /, "")), storona = s.storony.find((x) => x.kto === kto);
      if (storona) return { kak: "rassudit", za: storona.kto };
      const j = tretiy ? -1 : variantPoSlovu(m, s.ev, zadano.variant ?? "");
      if (j >= 0) return poVariantu(j);
      neSrabotalo(zadano.stroka, `в споре «${s.ev.card.name}» нет ответа «${zadano.variant}»`);
      return svoy();
    },
    // сошлись сами: «согласен» — или вариант, на который Сенешаль перерешает
    soshlis(m, shag, s, otsenki) {
      const zadano = v.mesyatsy[shag.nMesyatsa]?.soshlis?.find((x) => !!x.epizod && taKartochka(s.ev.card.name, x.epizod)), svoy = sovet.soshlis(m, shag, s, otsenki);
      if (!zadano?.variant) return svoy;
      if (norm(zadano.variant).startsWith("соглас")) return { kak: "soglasen" };
      const i = variantPoSlovu(m, s.ev, zadano.variant);
      if (i < 0) { neSrabotalo(zadano.stroka, `у «${s.ev.card.name}» нет варианта «${zadano.variant}»`); return svoy; }
      return i === s.storony[0].o.i ? { kak: "soglasen" } : { kak: "pereshit", i };
    },
    voprosPrava(m, shag, vopros) {
      const zadano = v.mesyatsy[shag.nMesyatsa]?.prava.find((x) => !!x.epizod && taKartochka(vopros.card.name, x.epizod)), slovo = norm(zadano?.variant ?? "");
      const otvet = (Object.entries(OTVETY_PRAVA) as [OtvetPrava, string][]).find(([, name]) => !!slovo && norm(name).startsWith(slovo))?.[0];
      if (zadano && !otvet) neSrabotalo(zadano.stroka, `на вопрос права нет ответа «${zadano.variant}»`);
      return otvet ?? sovet.voprosPrava(m, shag, vopros);
    },
    // Рамка (И37е): строка файла меняет только своё — право, наказ своему человеку, надзор за своим человеком; остальную рамку автомат ставит как обычно.
    // Списком идут работы, сдвиг срока и рука: названы в файле — берутся из файла, автомат своих к ним не добавляет. Файл о рамке молчит — правит автомат.
    ramka(m, shag, vopros) {
      const stroki = v.mesyatsy[shag.nMesyatsa]?.ramka ?? [], svoy = sovet.ramka(m, shag, vopros), out: RamkaOtvet = {};
      if (!stroki.length) return svoy;
      const kto = (slovo: string, stroka: number): PersonId | undefined => { const id = ktoPoSlovu(m, slovo); if (!id) neSrabotalo(stroka, `человека «${slovo}» в марке нет`); return id; };
      for (const x of stroki) {
        const [levo, pravo] = x.chto.split("=").map((y) => y.trim());
        if (x.klyuch === "наказ") {
          const komu = kto(levo, x.stroka), nakaz = pravo === "-" ? null : NAKAZY.find((n) => pokhozhe(n.name, pravo ?? ""))?.id;
          if (komu && nakaz !== undefined) (out.nakazy ??= []).push({ komu, nakaz }); else if (komu) neSrabotalo(x.stroka, `наказа «${pravo}» в словаре нет`);
        } else if (x.klyuch === "надзор") {
          const za = pravo ? kto(pravo, x.stroka) : undefined, nadziratel = levo && levo !== "-" ? kto(levo, x.stroka) : undefined;
          if (za && (nadziratel || levo === "-")) (out.nadzor ??= []).push({ za, ...(nadziratel ? { kto: nadziratel } : {}) });
        } else if (x.klyuch === "к столу" || x.klyuch === "от стола") {
          const lyudi = x.chto.split(",").map((y) => kto(y.trim(), x.stroka)).filter((y): y is PersonId => !!y);
          if (x.klyuch === "к столу") out.kStolu = [...(out.kStolu ?? []), ...lyudi]; else out.otStola = [...(out.otStola ?? []), ...lyudi];
        } else if (x.klyuch === "права") {
          const id = PRAVA.find((p) => pokhozhe(p.name, levo))?.id, stupen = PRAVO_STEPS.find((p) => pokhozhe(p.name, pravo ?? ""))?.id;
          if (id && stupen) out.prava = { ...out.prava, [id]: stupen }; else neSrabotalo(x.stroka, `права «${levo}» или ступени «${pravo}» в словаре нет`);
        } else if (x.klyuch === "работа") {
          const r = rabotaPoSlovu(x.chto);
          if (r) (out.raboty ??= []).push(r); else neSrabotalo(x.stroka, `работы «${x.chto}» в списке работ нет`);
        } else if (x.klyuch === "рука") {
          const ruka = (Object.entries(RUKA_SLOVA) as [Ruka, { name: string }][]).find(([, r]) => pokhozhe(r.name, x.chto))?.[0];
          if (ruka) out.ruka = ruka; else neSrabotalo(x.stroka, `руки «${x.chto}» нет: вольница, тихо, строгость, твёрдая`);
        } else {
          const zhetony = x.chto.split(",").map((y) => vopros.mozhnoSdvinut.find((z) => pokhozhe(z.chto, y.trim()))?.id).filter((y): y is number => y !== undefined);
          if (zhetony.length) out.sdvinut = [...(out.sdvinut ?? []), ...zhetony]; else neSrabotalo(x.stroka, `жетона «${x.chto}» среди тех, о сроке которых можно просить, нет`);
        }
      }
      const est = (klyuch: string): boolean => stroki.some((x) => x.klyuch === klyuch);
      const nakazy = [...(svoy.nakazy ?? []).filter((a) => !out.nakazy?.some((b) => b.komu === a.komu)), ...(out.nakazy ?? [])];
      const nadzor = [...(svoy.nadzor ?? []).filter((a) => !out.nadzor?.some((b) => b.za === a.za || (!!b.kto && b.kto === a.kto))), ...(out.nadzor ?? [])];
      const prava = { ...svoy.prava, ...out.prava }, raboty = est("работа") ? out.raboty : svoy.raboty, sdvinut = est("сдвинуть") ? out.sdvinut : svoy.sdvinut, ruka = est("рука") ? out.ruka : svoy.ruka;
      return {
        ...(nakazy.length ? { nakazy } : {}), ...(nadzor.length ? { nadzor } : {}), ...(out.kStolu ? { kStolu: out.kStolu } : {}), ...(out.otStola ? { otStola: out.otStola } : {}),
        ...(Object.keys(prava).length ? { prava } : {}), ...(sdvinut?.length ? { sdvinut } : {}), ...(raboty?.length ? { raboty } : {}), ...(ruka ? { ruka } : {}),
      };
    },
    // «руки: работа = дай | не дам»
    voprosRuk(m, shag, vopros) {
      const zadano = v.mesyatsy[shag.nMesyatsa]?.ruki?.find((x) => !!x.epizod && pokhozhe(vopros.rabota.name, x.epizod)), slovo = norm(zadano?.variant ?? "");
      const otvet = slovo.startsWith("не") ? "ne_dam" as const : slovo.startsWith("да") ? "day" as const : undefined;
      if (zadano && !otvet) neSrabotalo(zadano.stroka, `на вопрос о руках нет ответа «${zadano.variant}»`);
      return otvet ?? sovet.voprosRuk(m, shag, vopros);
    },
    // «осмотр D: работа, работа» — что велеть на месте; файл молчит — автомат
    osmotr(m, shag, vopros) {
      const zadano = v.mesyatsy[shag.nMesyatsa]?.osmotr?.[shag.dekada];
      if (!zadano) return sovet.osmotr(m, shag, vopros);
      return zadano.chto.split(",").map((x) => x.trim()).filter((x) => !!x && x !== "-").flatMap((x) => {
        const r = rabotaPoSlovu(x);
        if (!r) neSrabotalo(zadano.stroka, `работы «${x}» в списке работ нет`);
        return r ? [r] : [];
      });
    },
    dolzhnik(m, shag, z) {
      const zadano = v.mesyatsy[shag.nMesyatsa]?.dolzhnik, slovo = norm(zadano?.chto ?? "");
      return slovo.startsWith("прост") ? "prostit" : slovo.startsWith("взыск") ? "vzyskat" : sovet.dolzhnik(m, shag, z);
    },
    oslushnik(m, shag, x) {
      const zadano = v.mesyatsy[shag.nMesyatsa]?.oslushnik, slovo = norm(zadano?.chto ?? "");
      return slovo.startsWith("прост") ? "prostit" : slovo.startsWith("выговор") ? "vygovor" : slovo.startsWith("прав") ? "pravo" : sovet.oslushnik(m, shag, x);
    },
    obmen(m, shag, vopros) {
      const zadano = v.mesyatsy[shag.nMesyatsa]?.obmen[shag.dekada];
      if (!zadano) return sovet.obmen(m, shag, vopros);
      const [chto, dop] = zadano.chto.split(";").map((x) => norm(x));
      if (chto === "-" || !chto) return null;
      const dobro = chto.startsWith("сен") ? "seno" : chto.startsWith("хлеб") ? "khleb" : chto.startsWith("жре") ? "zhrets" : undefined;
      if (!dobro) { neSrabotalo(zadano.stroka, `просить можно сена, хлеба или жреца союза, а не «${chto}»`); return sovet.obmen(m, shag, vopros); }
      return { chto: dobro, ...(dop?.startsWith("без встречного") ? { bezVstrechnogo: true } : {}) };
    },
    // стол: дела, названные строками «стол:», — первыми и в порядке строк; остальные — за ними, старые первыми
    stol(_m, shag, dela) {
      const stroki = (v.mesyatsy[shag.nMesyatsa]?.stol ?? []).filter((x) => !!x.epizod);
      const mesto = (d: DeloStola): number => { const i = d.card ? stroki.findIndex((x) => taKartochka(cardById(d.card!).name, x.epizod!)) : -1; return i < 0 ? stroki.length : i; };
      return dela.map((d, i) => ({ d, i })).sort((a, b) => mesto(a.d) - mesto(b.d) || a.i - b.i).map((x) => x.d);
    },
    variant(m, shag, ev, otsenki) {
      const mes = v.mesyatsy[shag.nMesyatsa], spisok = shag.sobranie ? mes?.zovut : shag.stol ? mes?.stol : mes?.shagi[`${shag.dekada}.${shag.otrezok}`];
      const zadano = spisok?.find((x) => !!x.epizod && taKartochka(ev.card.name, x.epizod)), svoy = avtomat.variant(m, shag, ev, otsenki);
      if (!zadano?.variant) return svoy;
      const i = variantPoSlovu(m, ev, zadano.variant);
      if (i < 0) { neSrabotalo(zadano.stroka, `у «${ev.card.name}» нет варианта «${zadano.variant}»`); return svoy; }
      const podkhod = podkhodPoSlovu(zadano.podkhod);
      if (zadano.podkhod && !podkhod) neSrabotalo(zadano.stroka, `подхода «${zadano.podkhod}» в словаре нет`);
      const razgovor = !!ev.card.variants[i].razgovor && !!ev.roli[ev.card.variants[i].razgovor!]?.length;
      // подход не назван — как у автомата: из известных об этом человеке, а не знает — первый из общего списка, вслепую
      const sobesednik = razgovor ? ev.roli[ev.card.variants[i].razgovor!][0] : undefined;
      return { i, ...(sobesednik ? { podkhod: podkhod ?? (i === svoy.i ? svoy.podkhod : undefined) ?? izvestnyePodkhody(m, sobesednik)[0] ?? VSE_PODKHODY[0] } : {}) };
    },
  };
}
