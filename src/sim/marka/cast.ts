// Люди на роли карточки (задача И37а; замысел — docs/design/svyazi.md, 8.2–8.3): второе сито сборщика. На каждый слот — человек; нет человека — карточка не выпадает.
// Порядок поиска: кого назвал повод → должность или мастер при месте → ближние и видные с нужной чертой → строка двора (тут разворачивается ленивая натура)
// → приезжий: сборщик приводит его сам. Сборщик охотнее берёт людей, уже связанных с другими ролями карточки, и не даёт одному человеку главную роль чаще меры.
import type { CardRole, DeckCard, DeckPlace, Outside } from "../../data/deck";
import { cardDecider, godenPoPolu, roleWord } from "../../data/deck";
import { flatConds, type Cond, type Usl } from "../../data/conditions";
import { DEREVNI, type Derevnya } from "../../data/marka/people";
import { neZhdyot } from "../../data/marka/razmetka";
import type { Pora } from "../../data/marka/calendar";
import { BALANCE as B } from "../balance";
import type { Rng } from "../rng";
import { strengthWord } from "../portrait";
import { chelovek, nitiOf, paraKey, poraOf, schyotKogda, seatOf, helperOf, zhiv, type Marka, type Person, type PersonId, type Ref } from "./state";
import { byloRanshe, poslednyaya } from "./journal";
import { zapisPoNiti } from "./sledy";
import { estCherta, razvernut, rodstvo, vesy } from "./people";
import { naRoli, type RoleCtx } from "./roles";
import { povod, type AskCtx } from "./ask";
import { vybrat } from "./gen";
import { prezhniyVospitannik, privesti, privestiPrishlogo, privestiVernuvshegosya } from "./newcomers";
import type { Sobytie } from "./events";

// Где поставить карточку: mesta — места владения, куда событие может лечь (пусто — куда угодно); vne — Сенешаль за пределами марки и видит тамошнее.
// pozvana — карточку позвала строка «дальше»: люди её ролей уже названы. bezMesyatsev — условие «в эти месяцы» не читается: сезонную карточку позвали вне сезона.
// tolko — карточку-ступень в срок повтора тянет нить: о ком карточка — только один из хозяев нити.
// povtor — карточку кладёт слой знания (И37б): «Свои уши» и «По следу» срока повтора не знают — с тем же человеком они выпадают снова и снова.
// bezRitma — счёт главных ролей за месяц не читается: дело кладёт слой хозяйства, и ключник несёт его Сенешалю, сколько бы карточек о нём ни было (И37е).
export interface Postanovka { mesta?: DeckPlace[]; vne?: Outside[]; roli?: Record<string, PersonId[]>; pozvana?: Ref; bezMesyatsev?: boolean; tolko?: PersonId[]; povtor?: boolean; bezRitma?: boolean }

// Слоты карточки, на которые нужен человек: толпа, уточнение к роли и запасной слот «или…» людей не требуют.
const zapasnoy = (w: CardRole): boolean => !!w.text && /^или(\s|$)/.test(w.text.trim());
export const slotyKartochki = (card: DeckCard): CardRole[] => card.who.filter((w) => !!w.slot && !w.tolpa && !zapasnoy(w));
// Какие роли называет условие.
const roliUsloviya = (c: Cond): string[] => [c.rol, c.k].filter((x): x is string => !!x);
const roliStroki = (x: Usl): string[] => ("ili" in x ? x.ili : [x]).flatMap(roliUsloviya);
const bezMesyatsev = (usl: Usl[]): Usl[] => usl.filter((x) => "ili" in x || !(x.rod === "vremya" && x.chto === "mesyatsy"));

// Где событие случится: одно из мест карточки; «деревня» — одна из двух; «любое» и карточка без места — где живёт главная роль.
function mestaKartochki(m: Marka, card: DeckCard, gde: Postanovka): (DeckPlace | undefined)[] {
  const all = card.where.flatMap((w): (DeckPlace | undefined)[] => (w === "derevnya" ? DEREVNI : w === "lyuboe" ? [undefined] : [w]));
  const mesta = all.length ? all : [undefined];
  return gde.mesta ? mesta.filter((x) => x === undefined || gde.mesta!.includes(x)) : mesta;
}
const domChelovek = (p: Person): DeckPlace | undefined => (p.gde === "zamok" || p.gde === "nizhnyaya" || p.gde === "verkhnyaya" ? p.gde : undefined);

// Условие самой роли (карточка: «советник с нитью», «с желанием»): проверяется у тех, чья натура уже развёрнута, — ради проверки людей не разворачивают.
function godenPoRoli(m: Marka, p: Person, w: CardRole): boolean {
  if (w.trait && !estCherta(p, w.trait)) return false;
  if (w.want && !(p.natura && strengthWord(vesy(m, p.id).wants[w.want]).includes("сильнее"))) return false;
  if (w.thread && !nitiOf(m, p.id).some((n) => n.nit === w.thread!.nit && (!w.thread!.spit || !n.idyot))) return false;
  return true;
}
// Связан ли человек с уже поставленными: родня, один двор или память поступка между ними (8.3: так истории сцепляются).
function svyazan(m: Marka, p: Person, postavleny: PersonId[]): boolean {
  return postavleny.some((id) => {
    const q = chelovek(m, id);
    return (!!p.dvor && p.dvor === q.dvor) || !!rodstvo(m, p.id, id) || m.pamyat.some((x) => (x.u === p.id && x.kto === id) || (x.u === id && x.kto === p.id))
      || Math.abs(m.otnosheniya[paraKey(p.id, id)] ?? 0) >= B.marka.vrazhda;
  });
}
const mesyatsevS = (m: Marka, k?: { god: number; mesyats: number; dekada: number; otrezok: number }): number =>
  (k ? Math.floor((schyotKogda(m.vremya) - schyotKogda(k)) / 9) : B.marka.vesDavnoMesyatsev);

// Из-за чего событие (svyazi.md, 5): записи, без которых повод бы не сошёлся, — память обиды или добра между ролями, прежняя карточка, запись, где открыта нить.
// Запись заставки месяца и слово, которым в ней назван рост натиска кромки (kromka.ts): по ним событие находит причину своего повода.
export const VID_STYK = "styk_mesyatsev", NATISK_RASTYOT = "натиск растёт";
// Глава двора, где живёт человек: о нём след «собирается уйти».
const glavaDvora = (m: Marka, id: PersonId): PersonId | undefined => { const d = chelovek(m, id).dvor; return d ? m.dvory.find((x) => x.id === d)?.glava : undefined; };
function prichiny(m: Marka, card: DeckCard, roli: Record<string, PersonId[]>, pozvana?: Ref): Ref[] {
  const out: Ref[] = pozvana ? [pozvana] : [];
  for (const c of flatConds(card.usl)) {
    const lyudi = c.rol ? roli[c.rol] ?? [] : [];
    if (c.rod === "otnosheniya" && (c.chto === "obida" || c.chto === "dobro")) {
      const k = c.k ? roli[c.k] ?? [] : null;
      const pam = m.pamyat.filter((x) => lyudi.includes(x.u) && x.znak === c.chto && (!k || k.includes(x.kto))).at(-1);
      if (pam) out.push(pam.s);
    }
    if (c.rod === "bylo" && c.chto === "kartochka" && c.card) { const z = poslednyaya(m, { card: c.card }); if (z) out.push(z.n); }
    if (c.rod === "nit") for (const n of m.niti) if (lyudi.includes(n.u) && (!c.nit || n.nit === c.nit) && n.otkuda.s) out.push(n.otkuda.s);
    // повод с записью в журнале — причина дела (И38а): двор собирается уйти — запись, с которой он заговорил об уходе; погода — заставка месяца;
    // натиск кромки — заставка, где он вырос, и запись свежих следов у села; «после худого лета» — запись недорода
    if (c.rod === "dvor" && c.chto === "sobiraetsya_uyti") for (const id of lyudi) { const g = glavaDvora(m, id), n = g ? zapisPoNiti(m, g, "uyti") : undefined; if (n) out.push(n); }
    if (c.rod === "mir" && c.chto === "pogoda") { const z = poslednyaya(m, { vid: VID_STYK }); if (z) out.push(z.n); }
    if (c.rod === "kromka" && !c.net) {
      const vyros = m.zhurnal.filter((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === VID_STYK && z.izmenilos.some((x) => x.text.includes(NATISK_RASTYOT))).at(-1);
      out.push(...m.kromka.zver.map((x) => x.s).filter((x): x is Ref => !!x), ...(vyros ? [vyros.n] : []));
    }
    if (c.rod === "khozyaystvo" && c.chto === "urozhay" && c.slovo === "худой") { const n = byloRanshe(m, { vid: "dostatok", metka: "недород" }).at(-1)?.n; if (n) out.push(n); }
  }
  return [...new Set(out)].filter((r) => r > 1).slice(0, 3);
}

// Поставить карточку: место, люди на ролях, повод. null — не сошлось: нет человека на слот или повод не сходится с состоянием.
// rng — ряд сборщика; n — номер события в месяце. Человека, который решает или назван в завязке, поставленная карточка разворачивает (8.3).
export function postavit(m: Marka, card: DeckCard, rng: Rng, n: number, gde: Postanovka = {}): { ev: Sobytie } | { net: string } {
  const sloty = slotyKartochki(card), usl = gde.bezMesyatsev ? bezMesyatsev(card.usl) : card.usl;
  if (card.outside && !gde.vne?.includes(card.outside)) return { net: "Сенешаль не там" };
  const mesta = card.outside ? [undefined] : rng.shuffle(mestaKartochki(m, card, gde));
  if (!mesta.length) return { net: "место не то" };
  let prichina = "нет людей на роли";
  for (const mesto of mesta.slice(0, 2)) {
    const roli: Record<string, PersonId[]> = {}, postavleny: PersonId[] = [];
    const privedeny: Priveden[] = [];
    let derevnya: Derevnya | undefined = mesto === "nizhnyaya" || mesto === "verkhnyaya" ? mesto : undefined, ok = true, glavnyy: PersonId | undefined;
    // «по случаю» — случай даёт сам сборщик: карточка вытянута жребием по весу
    const ctx = (kto?: PersonId): AskCtx => ({ mesto, derevnya, card: card.id, nit: card.thread?.nit, roli, post: postKartochki(m, roli), kto, sluchay: true });
    for (const [i, w] of sloty.entries()) {
      const slot = w.slot!, word = roleWord(slot), glavnaya = i === 0;
      // человек из другой деревни, чем событие: карточка называет, из какой (iz)
      const role: RoleCtx = { mesto, derevnya: w.iz ?? derevnya, nit: card.thread?.nit, post: postKartochki(m, roli), roli };
      const proverit = usl.filter((x) => { const r = roliStroki(x); return (r.includes(slot) || (glavnaya && !r.length)) && r.every((s) => s === slot || !!roli[s]); });
      const goden = (p: Person): boolean => {
        if (!zhiv(p) || postavleny.includes(p.id) || p.id === m.seneschal.kto || !godenPoPolu(slot, p.zh) || (w.pol && (w.pol === "zh") !== !!p.zh) || !godenPoRoli(m, p, w)) return false;
        // тёзки в одном деле не сходятся (И37ж): два Баласа в одной завязке игрок не различит; званого по имени правило не трогает
        if (!gde.roli?.[slot]?.includes(p.id) && postavleny.some((id) => chelovek(m, id).imya === p.imya)) return false;
        if (glavnaya && !gde.bezRitma && (m.ritm.glavnye[p.id] ?? 0) >= B.marka.glavnykhVMesyats) return false;
        if (glavnaya && !gde.povtor && povtorSChelovekom(m, card, p.id)) return false;
        roli[slot] = [p.id];
        const da = povod(m, proverit, ctx(glavnaya ? p.id : glavnyy));
        delete roli[slot];
        return da;
      };
      let pick: Person | undefined;
      // кого назвала строка «дальше» — тот и идёт на слот, если годится; иначе обычный поиск
      // роль называет деревню (iz) — званый из другой деревни не годится: староста нижней не встаёт старостой верхней (И39б)
      const izTam = (p: Person) => !w.iz || (seatOf(m, p.id)?.derevnya ?? p.gde) === w.iz;
      const zvany = (gde.roli?.[slot]?.map((id) => chelovek(m, id)) ?? []).filter((p) => izTam(p) && goden(p));
      const kandidaty = zvany.length ? zvany : naRoli(m, slot, role).map((id) => chelovek(m, id)).filter(goden);
      if (word.vernulsya) {
        // вернувшийся сын: сборщик приводит его сам и пишет родство с человеком на слоте отца
        const otets = roli[word.vernulsya]?.[0], syn = otets ? privestiVernuvshegosya(m, slot, otets, mesto) : null;
        if (syn) {
          pick = syn; privedeny.push({ id: syn.id, novyy: true });
          roli[slot] = [syn.id];
          if (!povod(m, proverit, ctx(glavnyy))) { delete roli[slot]; pick = undefined; }
        }
      } else if (kandidaty.length) {
        pick = vybrat(rng, kandidaty, (p) => (p.krug === "ostalnye" ? 1 : B.marka.vesVidnye) * (svyazan(m, p, postavleny) ? B.marka.vesSvoi : 1)
          * (glavnaya ? 1 + B.marka.vesDavno * Math.min(B.marka.vesDavnoMesyatsev, mesyatsevS(m, m.ritm.shagal[p.id])) : 1));
      } else if (word.rod === "sila" && (word.priezzhiy || (word.storona && !naRoli(m, slot, role).length))) {
        // приезжего и человека соседей сборщик приводит сам (8.2)
        const gost = privesti(m, slot, mesto ?? card.outside);
        pick = gost.p;
        privedeny.push({ id: pick.id, novyy: gost.novyy });
        roli[slot] = [pick.id];
        if (postavleny.includes(pick.id) || !povod(m, proverit, ctx(glavnaya ? pick.id : glavnyy))) { delete roli[slot]; pick = undefined; }
      } else if (word.rod === "prishlye" && word.origin?.length && card.variants.some((v) => (v.outcome.dvory ?? 0) > 0)) {
        // пришлый у ворот: карточка сажает двор на землю — значит, человек ещё без двора
        pick = privestiPrishlogo(m, slot, word.origin[0], mesto);
        privedeny.push({ id: pick.id, novyy: true });
        roli[slot] = [pick.id];
        if (!povod(m, proverit, ctx(glavnaya ? pick.id : glavnyy))) { delete roli[slot]; pick = undefined; }
      }
      // «нет такого — роль пуста»: свидетель и говорун карточке не обязательны
      if (!pick && word.pusto) continue;
      if (!pick) {
        ok = false; otozvat(m, privedeny);
        prichina = naRoli(m, slot, role).length ? `о роли «${slot}» повод не сошёлся: ни один из годных не подходит` : `нет человека на роль «${slot}»`;
        break;
      }
      // «все годные» (кандидаты на место): на слот встают все, кого нашёл поиск; первый — кого вытянул жребий
      const vse = word.vse && !zvany.length ? [pick.id, ...kandidaty.filter((p) => p.id !== pick!.id).map((p) => p.id)] : [pick.id];
      roli[slot] = vse; postavleny.push(...vse);
      if (glavnaya) glavnyy = pick.id;
      // деревня события — деревня старосты или двора на роли, если место её не назвало
      if (!derevnya) { const s = seatOf(m, pick.id); derevnya = s?.derevnya ?? (pick.dvor && (pick.gde === "nizhnyaya" || pick.gde === "verkhnyaya") ? pick.gde : undefined); }
    }
    if (!ok) continue;
    // слот текста {имя} (175): имя прежнего воспитанника из письма — человек в мире есть, на роли карточки его нет
    if (card.vstavki?.includes("имя")) { const x = prezhniyVospitannik(m); roli["имя"] = [x.p.id]; if (x.novyy) privedeny.push({ id: x.p.id, novyy: true }); }
    // хозяин нити — главная роль карточки-ступени, если повод называет его роль
    const khozyain = flatConds(usl).find((c) => c.rod === "nit" && c.rol && roli[c.rol])?.rol;
    const oKom = (khozyain ? roli[khozyain][0] : undefined) ?? glavnyy;
    if (!povod(m, usl, ctx(oKom))) { prichina = "повод не сошёлся с состоянием"; otozvat(m, privedeny); continue; }
    if (gde.tolko && !(oKom && gde.tolko.includes(oKom))) { prichina = "срок повтора: карточку тянет нить, а её хозяин на роль не встал"; otozvat(m, privedeny); continue; }
    // ритм (8.3): одного человека в главной роли — не больше меры в месяц; хозяин нити — тоже главная роль
    if (oKom && !gde.bezRitma && (m.ritm.glavnye[oKom] ?? 0) >= B.marka.glavnykhVMesyats) { prichina = "ритм: человек уже был в главной роли в этом месяце сколько можно"; otozvat(m, privedeny); continue; }
    const d = cardDecider(card), reshayut = d.kto === "roli" ? d.slots.flatMap((s) => roli[s] ?? []) : d.kto === "doshlo" ? postavleny.slice(0, 1) : d.kto === "za_glavnogo" ? zaGlavnogo(m) : [];
    if (d.kto !== "seneschal" && !reshayut.length) { prichina = "некому решать"; otozvat(m, privedeny); continue; }
    // разворачивается тот, кто решает или назван в завязке по имени; строка двора поднимается в видные
    const nazvany = sloty.filter((w) => card.intro?.includes(`{${w.slot}}`)).flatMap((w) => roli[w.slot!] ?? []);
    for (const id of new Set([...reshayut, ...nazvany, ...(oKom ? [oKom] : [])])) {
      const p = chelovek(m, id);
      razvernut(m, id);
      if (p.krug === "ostalnye") p.krug = "vidnye";
    }
    // «любое место»: дело стола приходит туда, где Сенешаль, если он в марке (6.2: проситель идёт к нему); остальное случается там, где живёт тот, о ком карточка
    const kSeneshalyu = d.kto === "seneschal" && m.seneschal.gde in m.mesta && (!gde.mesta || gde.mesta.includes(m.seneschal.gde as DeckPlace)) ? (m.seneschal.gde as DeckPlace) : undefined;
    const gdeSobytie = card.outside ?? mesto ?? kSeneshalyu ?? (oKom ? domChelovek(chelovek(m, oKom)) : undefined);
    const slova = slovaMesta(card, gdeSobytie, poraOf(m.vremya));
    return {
      ev: {
        n, card, ...(gdeSobytie ? { gde: gdeSobytie } : {}), ...(derevnya ? { derevnya } : {}), roli, ...(oKom ? { glavnyy: oKom } : {}), reshayut, ...(slova ? { slova } : {}),
        stol: d.kto === "seneschal", neZhdyot: !!neZhdyot(card), izZa: prichiny(m, card, roli, gde.pozvana), ves: { v: 1, pochemu: [] },
        ...(gde.pozvana ? { pozvana: gde.pozvana } : {}),
      },
    };
  }
  return { net: prichina };
}
// Слово завязки по месту события (И37ж): вилку «у ворот, на дороге, у старосты» игрок не видит — движок берёт одно, по месту, где Сенешаля застало дело.
// Так же слово о сроке — по поре года: «до ледохода» зимой, «до травы» в ледоход.
export function slovaMesta(card: DeckCard, gde: string | undefined, pora: Pora): Record<string, string> | undefined {
  if (!card.poMestu?.length && !card.poPore?.length) return undefined;
  const derevnya = gde === "nizhnyaya" || gde === "verkhnyaya";
  return Object.fromEntries([
    ...(card.poMestu ?? []).map((x) => [x.slot, (gde === "zamok" ? x.zamok : derevnya ? x.derevnya : gde === "korchma" ? x.korchma : undefined) ?? x.inache]),
    ...(card.poPore ?? []).map((x) => [x.slot, x.pory[pora] ?? x.inache]),
  ]);
}
// Должность, о которой карточка: первая из поставленных ролей, что сидит в совете, — по ней ищется «помощник».
function postKartochki(m: Marka, roli: Record<string, PersonId[]>) {
  for (const ids of Object.values(roli)) for (const id of ids) { const s = seatOf(m, id); if (s) return s.post; }
  return undefined;
}
const zaGlavnogo = (m: Marka): PersonId[] => (m.ramka.zaGlavnogo && zhiv(chelovek(m, m.ramka.zaGlavnogo)) ? [m.ramka.zaGlavnogo] : []);
// Приезжий, приведённый под карточку, которая не сошлась: нового в мире не остаётся — его не было; прежний просто не приехал.
interface Priveden { id: PersonId; novyy: boolean }
function otozvat(m: Marka, privedeny: Priveden[]): void {
  for (const x of [...privedeny].reverse()) {
    m.gosti = m.gosti.filter((g) => g.kto !== x.id);
    if (x.novyy) { delete m.lyudi[x.id]; m.schyot.lyudi--; }
  }
}
// Повтор (8.5): с теми же людьми карточка второй раз не выпадает; карточка-ступень нити — не раньше срока повтора.
export function povtorSChelovekom(m: Marka, card: DeckCard, id: PersonId): boolean {
  const byli = (m.ritm.vypadalo[card.id] ?? []).filter((x) => x.kto === id);
  if (!byli.length) return false;
  return !card.thread || mesyatsevS(m, byli.at(-1)!.kogda) < B.marka.povtorMesyatsev;
}
// Советник сферы события (6.4): первый из людей на ролях, кто сидит в совете; нет такого — помощник советника; нет и его — тот из совета, кто ведёт место.
export function sovetnikSfery(m: Marka, ev: Sobytie): PersonId | undefined {
  const lyudi = Object.values(ev.roli).flat();
  const vSovete = lyudi.find((id) => !!seatOf(m, id));
  if (vSovete) return vSovete;
  const chey = lyudi.map((id) => helperOf(m, id)?.kto).find((x) => !!x);
  if (chey) return chey;
  const mesto = ev.gde && ev.gde in m.mesta ? m.mesta[ev.gde as DeckPlace] : undefined;
  return mesto?.vedut.find((id) => !!seatOf(m, id) && zhiv(chelovek(m, id)));
}
