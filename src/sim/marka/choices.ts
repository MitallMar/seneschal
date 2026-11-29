// Файл выборов (задача И37а; замысел — docs/design/srez.md, раздел 6): автор задаёт решения по шагам — «на собрании — занять коня у соседа», «в декаде 1 — вдова».
// Так бумажный месяц можно провести через движок теми же выборами и сравнить. Где файл молчит — решает Сенешаль-автомат. Что из файла не сработало
// (эпизода в окне не оказалось, вариант не найден), ложится в заметки и печатается во взгляде дизайнера. Формат — строками, описан в srez.md, раздел 13.
import type { DealId, DeckPlace } from "../../data/deck";
import { DEALS, PREZHNIE_NAZVANIYA } from "../../data/deck";
import type { Approach } from "../../data/types";
import { APPROACHES } from "../../data/portrait";
import { seatOf, zdes, type Marka, type PersonId } from "./state";
import { VSE_PODKHODY, izvestnyePodkhody } from "./weigh";
import { postSlovo } from "./derive";
import { formyTeksta, type Sobytie } from "./events";
import type { Igrok, PlanOtvet } from "./player";

// Выбор на шаге: какой эпизод взять («-» — никакой), какой вариант (номер с единицы или начало текста), каким подходом. stroka — номер строки файла.
export interface VyborShaga { epizod?: string; variant?: string; podkhod?: string; stroka: number }
// proverit — кого пометить «проверить» в конце месяца: имена, службы или должности.
export interface VyboryMesyatsa {
  plan?: { text: string; stroka: number }; sNim: Record<number, string[]>; zaGlavnogo?: string; shagi: Record<string, VyborShaga[]>; stol: VyborShaga[];
  proverit?: { kto: string[]; stroka: number };
}
export interface Vybory { mesyatsy: Record<number, VyboryMesyatsa>; oshibki: string[] }

const norm = (s: string): string => s.toLowerCase().replace(/ё/g, "е").replace(/[«»"“”.,!?]/g, "").replace(/\s+/g, " ").trim();
const pokhozhe = (a: string, b: string): boolean => { const x = norm(a), y = norm(b); return !!x && !!y && (x === y || x.startsWith(y) || y.startsWith(x) || x.includes(y)); };

// Разобрать файл. Строки: «месяц N»; «план: дело | дело | дело» (у дела после двоеточия — место: «Объезд деревни: верхняя»); «с собой D: кто, кто»;
// «за главного: кто»; «D.O: Название карточки = вариант; подход: слово» или «D.O: -»; «стол: Название карточки = вариант»; «проверить: кто, кто» («-» — никого). # — заметка.
export function razobratVybory(text: string): Vybory {
  const out: Vybory = { mesyatsy: {}, oshibki: [] };
  let tek: VyboryMesyatsa | undefined;
  for (const [i, syraya] of text.split(/\r?\n/).entries()) {
    const stroka = i + 1, line = syraya.replace(/#.*$/, "").trim();
    if (!line) continue;
    const mes = /^месяц\s+(\d+)\s*:?$/i.exec(line);
    if (mes) { tek = out.mesyatsy[Number(mes[1])] ??= { sNim: {}, shagi: {}, stol: [] }; continue; }
    if (!tek) { out.oshibki.push(`строка ${stroka}: до первого «месяц N» решения не читаются`); continue; }
    const [klyuch, ...ost] = line.split(":"), chto = ost.join(":").trim(), k = norm(klyuch);
    const shag = (): VyborShaga => {
      const [glavnoe, ...dop] = chto.split(";").map((x) => x.trim()), [epizod, variant] = glavnoe.split("=").map((x) => x.trim());
      const podkhod = dop.map((x) => /^подход\s*:\s*(.+)$/i.exec(x)?.[1]).find((x) => !!x);
      return { ...(epizod ? { epizod } : {}), ...(variant ? { variant } : {}), ...(podkhod ? { podkhod } : {}), stroka };
    };
    const sSoboy = /^с собой\s+(\d)$/.exec(k), poShagu = /^(\d)\.(\d)$/.exec(klyuch.trim());
    if (k === "план") tek.plan = { text: chto, stroka };
    else if (sSoboy) tek.sNim[Number(sSoboy[1])] = chto.split(",").map((x) => x.trim()).filter(Boolean);
    else if (k === "за главного") tek.zaGlavnogo = chto;
    else if (k === "проверить") tek.proverit = { kto: chto.split(",").map((x) => x.trim()).filter((x) => !!x && x !== "-"), stroka };
    else if (k === "стол") tek.stol.push(shag());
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
const MESTA_SLOVA: Record<string, DeckPlace> = { "верхняя": "verkhnyaya", "нижняя": "nizhnyaya", "замок": "zamok", "кромка": "kromka", "покосы": "pokosy", "корчма": "korchma", "часовня": "chasovnya" };

// Вариант по слову файла: номер или название. Название узнаётся в любой форме: слово должности бывает по роду человека на роли — «Велеть ключнице…» (И39в);
// прежнее название варианта, переписанного без рода, — тот же вариант (И39г). −1 — такого варианта у карточки нет.
export function variantPoSlovu(m: Marka, ev: Pick<Sobytie, "card" | "roli">, slovo: string): number {
  const n = Number(slovo);
  if (Number.isInteger(n) && n >= 1 && n <= ev.card.variants.length) return n - 1;
  const poNazvaniyu = ev.card.variants.findIndex((x) => formyTeksta(m, x.text, ev.roli).some((t) => pokhozhe(t, slovo)));
  const prezhnee = PREZHNIE_NAZVANIYA.find((x) => x.n === ev.card.n && pokhozhe(x.bylo, slovo));
  return poNazvaniyu >= 0 ? poNazvaniyu : prezhnee ? prezhnee.v - 1 : -1;
}

// Игрок по файлу: что названо — из файла, остальное — автомат.
export function poFaylu(v: Vybory, avtomat: Igrok): Igrok {
  const zametki: string[] = [...v.oshibki.map((x) => `файл выборов, ${x}`)];
  const neSrabotalo = (stroka: number, pochemu: string) => zametki.push(`файл выборов, строка ${stroka}: ${pochemu} — решил автомат`);
  const podkhodPoSlovu = (slovo?: string): Approach | undefined => (slovo ? APPROACHES.find((a) => pokhozhe(a.name, slovo))?.id : undefined);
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
        neSrabotalo(zadano.stroka, `пометить «проверить» некого: о «${slovo}» в записях нет ни догадки, ни ясного следа`);
        return [];
      });
    },
    epizod(m, shag, epizody) {
      const zadano = v.mesyatsy[shag.nMesyatsa]?.shagi[`${shag.dekada}.${shag.otrezok}`]?.[0];
      if (!zadano?.epizod) return avtomat.epizod(m, shag, epizody);
      if (zadano.epizod === "-") return null;
      const i = epizody.findIndex((e) => pokhozhe(e.ev.card.name, zadano.epizod!));
      if (i >= 0) return i;
      neSrabotalo(zadano.stroka, `эпизода «${zadano.epizod}» в окне нет${epizody.length ? ` (в окне: ${epizody.map((e) => `«${e.ev.card.name}»`).join(", ")})` : " — окно пустое"}`);
      return avtomat.epizod(m, shag, epizody);
    },
    variant(m, shag, ev, otsenki) {
      const mes = v.mesyatsy[shag.nMesyatsa], spisok = shag.stol ? mes?.stol : mes?.shagi[`${shag.dekada}.${shag.otrezok}`];
      const zadano = spisok?.find((x) => !!x.epizod && pokhozhe(ev.card.name, x.epizod)), svoy = avtomat.variant(m, shag, ev, otsenki);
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
