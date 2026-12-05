// Розыгрыш события (задача И37а; замысел — docs/design/svyazi.md, 4.3, 6.4 и 9): кто решает и что из этого выходит.
// Игрок решает эпизод, который выбрал в окне, и дела стола в конце месяца. Остальное разыгрывается само: личное и должностное — человек по своим весам;
// пересечение — участники между собой, а не сошлись — в очередь стола; дело стола, которое Сенешаль не взял, — советник сферы, если у него есть право в рамке,
// иначе ждёт Сенешаля. Каждое событие пишет запись журнала с «из-за чего», меняет состояние и кладёт отложенные исходы.
import type { DeckCard, DeckPlace } from "../../data/deck";
import { cardById } from "../../data/deck";
import { flatConds } from "../../data/conditions";
import type { C3Post } from "../../data/deck";
import { krupnoe, pravoDef, type PravoDef } from "../../data/marka/ramka";
import { RAZMETKA, ZHDAL, bezNego, pravoKartochki, samNaMeste } from "../../data/marka/razmetka";
import { KARTOCHKI_SLEDA } from "../../data/marka/znanie";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import { round1 } from "../util";
import { chelovek, cherezMesyatsev, helperOf, schyotKogda, seatOf, zhiv, type DeloStola, type Marka, type PersonId, type Ref, type Reshal, type Vidimost } from "./state";
import { zapis, zapisat } from "./journal";
import { razvernut } from "./people";
import { lyuboe } from "./ask";
import { dalshe, otlozhit, primenit, zapomnit, type IskhodCtx } from "./outcome";
import { glavnyeGiri, otsenit, podkhodItog, podkhodName, slovoVarianta, tyagotaZa, vybratPoVesam, type Gira, type Otsenka, type VesyCtx } from "./weigh";
import { sovetnikSfery } from "./cast";
import { dobraya, pozvat } from "./collect";
import { ktoSlovo, poRodu, sSlovami, sTekstom, type Razygrano, type Sobytie } from "./events";
import { peredat, sledCherty, sledyKartochki, vstrecha } from "./sledy";
import { snyatPometki, udar, vstretil } from "./znanie";
import { METKA_OSLUSHALSYA, koMne, oslushaetsya, pometitNarushenie, razresheno } from "./ramka";
import { doverie, SIDE_NAMES } from "./storony";
import type { Igrok, Shag } from "./player";
import { posleOkolitsy } from "./dvory";
import { poslePrositelya } from "./niti";
import { golovaPoKartochke } from "./kromka";
import { molvaOReshenii, posleKhoda } from "./sily";

const mestoOf = (ev: Sobytie): DeckPlace | undefined => (ev.gde && !["stavka", "sosed", "doroga"].includes(ev.gde) ? (ev.gde as DeckPlace) : undefined);
export const vesyCtx = (ev: Sobytie): VesyCtx => ({ mesto: mestoOf(ev), card: ev.card, roli: ev.roli });
const ryad = (m: Marka, ev: Sobytie, sloy: string) => new Rng(`${m.semya}/розыгрыш/${m.vremya.god}.${m.vremya.mesyats}.${m.vremya.dekada}.${m.vremya.otrezok}/${ev.card.id}/${ev.n}/${sloy}`);
const zov = (m: Marka) => (card: string, s: Ref, roli: Record<string, PersonId[]>) => pozvat(m, card, s, roli);

// Запись события: что, кто на ролях, где, кто решал, что выбрал и гири.
export function zapisatSobytie(m: Marka, ev: Sobytie, reshal: Reshal, vidimost: Vidimost, vybor?: { o: Otsenka; neozhidanno?: boolean; neSoshlis?: boolean; dop?: Gira }, text?: string, izZa: Ref[] = []): Ref {
  // гири выбора: две-три главные и то, что кроме натуры двинуло выбор автомата
  const giri = vybor ? [...glavnyeGiri(vybor.o).slice(0, vybor.dop ? 2 : 3), ...(vybor.dop ? [vybor.dop] : [])] : [];
  return zapisat(m, {
    chto: { rod: "kartochka", card: ev.card.id, n: ev.card.n }, kto: ev.roli, reshal, vidimost, izZa: [...new Set([...ev.izZa, ...izZa])].slice(0, 3),
    ...(ev.gde ? { gde: ev.gde } : {}), ...(text ? { text } : {}), ...(ev.slova ? { slova: ev.slova } : {}),
    ...(vybor ? {
      vybor: {
        variant: sTekstom(m, vybor.o.variant.text, ev.roli), i: vybor.o.i, giri,
        ...(vybor.neozhidanno ? { neozhidanno: true as const } : {}), ...(vybor.neSoshlis ? { neSoshlis: true as const } : {}),
      },
    } : {}),
  });
}
// Вариант выбран: перемены в состоянии, отложенные исходы, строки «дальше» — всё на запись n.
export function ispolnit(m: Marka, ev: Sobytie, variant: number, reshal: Reshal, n: Ref, rng: Rng, podkhod?: IskhodCtx["podkhod"]): void {
  const ctx: IskhodCtx = {
    card: ev.card, roli: ev.roli, ...(ev.gde ? { gde: ev.gde } : {}), ...(ev.derevnya ? { derevnya: ev.derevnya } : {}), reshal, ...(ev.glavnyy ? { glavnyy: ev.glavnyy } : {}), rng,
    ...(podkhod ? { podkhod } : {}), ...(ev.slova ? { slova: ev.slova } : {}),
  };
  const z = zapis(m, n), o = ev.card.variants[variant].outcome;
  z.izmenilos.push(...primenit(m, o, ctx, n), ...otlozhit(m, ev.card, variant, ctx, n));
  if (o.faktura && o.text) z.izmenilos.push({ stroka: 21, text: sTekstom(m, sSlovami(o.text, ev.slova), ev.roli) });
  dalshe(m, ev.card, ctx, n, zov(m));
  // давления и дворы (И37г2): семья у околицы — что с нею стало; карточка кромки — голова в книгу головных
  posleOkolitsy(m, ev, variant, n);
  // «Просит» (144): ответ Сенешаля двигает нить просителя (И37г3)
  poslePrositelya(m, ev, variant, n, rng.fork("просьба"));
  golovaPoKartochke(m, ev.card, variant, reshal.kto === "chelovek" ? reshal.id : undefined, mestoOf(ev), n, rng.fork("голова"));
  // ответ на открытый ход силы (И37г4): жетон указа, слово воеводы на смотре, что нашёл ревизор, пеня
  posleKhoda(m, ev, variant, reshal, n);
  // удар по испытанию или по Сенешалю — мета записи: по ней считается предвестие (19.1)
  const bit = udar(o);
  if (bit) z.metki.push(bit);
  // следы (13.6): дело, которое решил не Сенешаль, кладёт строки следов карточки и, с шансом, строку черты того, кто решал. Что Сенешаль решил сам, он знает и так.
  if (reshal.kto !== "igrok") {
    const kto = reshal.kto === "chelovek" ? reshal.id : undefined;
    sledyKartochki(m, ev, n, kto, variant);
    if (kto) { sledCherty(m, kto, n, ev.gde); pometitNarushenie(m, n, kto, ev.card.variants[variant], vesyCtx(ev)); }
  } else molvaOReshenii(m, ev, variant, n);
  // что Сенешаль решил сам, идёт молвой (И37г4; ответ автора на вопрос И37б, 3): её читают память деревни и силы
}
const vidno = (m: Marka, ev: Sobytie): void => { m.ritm.mesyats.vidimykh++; if (dobraya(ev.card)) m.ritm.mesyats.dobrykh++; };

// ---------- решает игрок ----------
// Весы считаются и для Сенешаля: по ним у варианта слово — по душе, всё равно, против души, круто против, — и растёт или отпускает тягота (9.5).
export const otsenkiSeneshalya = (m: Marka, ev: Sobytie): Otsenka[] => otsenit(m, m.seneschal.kto, ev.card, vesyCtx(ev));
// nazvan — вариант назван заранее: Сенешаль рассудил спор на собрании — взял сторону или выбрал третий путь; text — что это было, словами.
export function reshitIgrokom(m: Marka, ev: Sobytie, igrok: Igrok, shag: Shag, vOkne: boolean, izZa: Ref[] = [], nazvan?: { i: number; text?: string }): Razygrano {
  const otsenki = otsenkiSeneshalya(m, ev), otvet = nazvan ?? igrok.variant(m, shag, ev, otsenki), o = otsenki[otvet.i] ?? otsenki[0], slovo = slovoVarianta(o.tyaga);
  const slot = o.variant.razgovor, sobesednik = slot ? ev.roli[slot]?.[0] : undefined;
  const dop = "gira" in otvet && otvet.gira ? { dop: otvet.gira } : {}, podkhodOtvet = "podkhod" in otvet ? otvet.podkhod : undefined;
  const podkhod = sobesednik && podkhodOtvet ? podkhodOtvet : undefined;
  const itog = podkhod && sobesednik ? podkhodItog(m, sobesednik, podkhod) : undefined;
  const n = zapisatSobytie(m, ev, { kto: "igrok" }, "na_vidu", { o, ...dop }, nazvan?.text, izZa), z = zapis(m, n);
  const tyagota = tyagotaZa(slovo, o.variant);
  const tyagotaBylo = m.seneschal.tyagota;
  m.seneschal.tyagota = round1(Math.max(0, tyagotaBylo + tyagota));
  if (m.seneschal.tyagota !== tyagotaBylo) z.izmenilos.push({ stroka: 25, text: `тягота ${tyagota > 0 ? "растёт" : "отпускает"}: ${m.seneschal.tyagota}` });
  if (podkhod && sobesednik && itog) {
    z.izmenilos.push({ stroka: 9, text: `${chelovek(m, sobesednik).imya} — подход «${podkhodName(podkhod)}»: ${itog === "rabotaet" ? "сработал" : itog === "ne_deystvuet" ? "не действует — обида" : "как обычно"}` });
    // удачный подход держит человека: удержки растут (9.4)
    if (itog === "rabotaet") m.popravki.push({ u: sobesednik, chto: "vernost", v: 1, prichina: `подход: ${ev.card.name}`, s: n, do: cherezMesyatsev(m.vremya, B.marka.podkhodMesyatsev) });
  }
  ispolnit(m, ev, o.i, { kto: "igrok" }, n, ryad(m, ev, "исход"), sobesednik && itog ? { kto: sobesednik, itog } : undefined);
  if (vOkne) m.ritm.mesyats.vybrano++;
  // встреча (13.1, 15.1): «вид» несёт сам человек — след доходит в эпизоде с ним; по делам с человеком растёт знакомство, разговор с верным подходом — вдвойне
  // слот текста — имя в письме, а не человек в деле: с ним Сенешаль не встречался
  const lyudi = Object.entries(ev.roli).filter(([slot]) => !ev.card.vstavki?.includes(slot)).flatMap(([, ids]) => ids);
  vstrecha(m, lyudi);
  for (const id of lyudi) vstretil(m, id, id === sobesednik && itog === "rabotaet" ? 2 : 1);
  // дело по следу сделано — пометка «проверить» снята; «Некогда» своему человеку — след остаётся у него и идёт дальше по его натуре (13.5)
  if (ev.card.id === KARTOCHKI_SLEDA.poSledu && ev.glavnyy) snyatPometki(m, ev.glavnyy);
  if (ev.card.id === KARTOCHKI_SLEDA.ushi && !o.variant.outcome.znanie && !o.variant.razgovor && ev.glavnyy) {
    const ushlo = peredat(m, ev.glavnyy);
    if (ushlo.length) z.izmenilos.push({ stroka: 22, text: `след ушёл к другому своему человеку: дойдёт пересказом, смутнее (${ushlo.length})` });
  }
  return { ev, itog: "igrok", zapis: n, vOkne, vybran: true, slova: otsenki.map((x) => ({ i: x.i, slovo: slovoVarianta(x.tyaga), tyaga: x.tyaga })), ...(podkhod ? { podkhod } : {}) };
}

// ---------- право на дело стола (25.1, 6.4; ответ автора на вопрос И37а, 1) ----------
// Право у карточки стола размечено по её предмету (src/data/marka/razmetka.ts). Без Сенешаля дело решает хозяин этого права — даже если он не на роли;
// человек на роли своим правом чужое дело не решает. Права нет ни у кого — дело ждёт стола.
// Чьё право: должность из словаря прав; у старосты — своей деревни: той, где событие, а без деревни — тот староста, что на роли. Двое хозяев (кромка — десятник и ловчий) —
// тот, кто на роли, иначе первый. Траты — каждый в своей сфере: советник сферы события. Приём — ничей, пока стоит «всё ко мне»; дан — старосте деревни.
export function khozyainPrava(m: Marka, ev: Sobytie): { pravo: PravoDef; kto: PersonId } | undefined {
  const id = pravoKartochki(ev.card);
  if (!id) return undefined;
  const pravo = pravoDef(id), naRoli = Object.values(ev.roli).flat();
  if (pravo.kazhdyy) { const kto = sovetnikSfery(m, ev); return kto ? { pravo, kto } : undefined; }
  const posty: C3Post[] = pravo.chyo.length ? pravo.chyo : m.ramka.prava[id] !== "vsyo" ? ["starosta"] : [];
  const mesta = m.sovet.filter((s) => !!s.kto && posty.includes(s.post) && (s.post !== "starosta" || (ev.derevnya ? s.derevnya === ev.derevnya : naRoli.includes(s.kto))));
  const kto = (mesta.find((s) => naRoli.includes(s.kto!)) ?? mesta[0])?.kto;
  return kto ? { pravo, kto } : undefined;
}
// Право ничьё: у карточки оно размечено, хозяев по должности у него нет, и в рамке стоит «всё ко мне» — приём пришлых, пока его не дали старосте.
export const pravoNichyo = (m: Marka, card: DeckCard): boolean => {
  const id = pravoKartochki(card), def = id ? pravoDef(id) : undefined;
  return !!id && !!def && !def.kazhdyy && !def.chyo.length && m.ramka.prava[id] === "vsyo";
};
// Крупная трата серебра по праву трат — на стол, какое бы дело ни было (25.1: траты — каждый в своей сфере, крупное — ко мне).
export const trataNaStol = (m: Marka, o: Otsenka): boolean => {
  const traty = m.ramka.prava.traty, serebro = o.variant.outcome.serebro ?? 0;
  return (serebro <= -2 && traty !== "sam") || (serebro < 0 && traty === "vsyo");
};
// Несёт ли советник свой выбор на стол: право «всё ко мне»; «крупное — ко мне» при крупном исходе или у дела, что крупно само по себе; траты серебра — по праву трат.
export function nesyotNaStol(m: Marka, pravo: PravoDef, o: Otsenka, card?: DeckCard): boolean {
  const stupen = m.ramka.prava[pravo.id];
  return stupen === "vsyo" || (stupen === "krupnoe" && (krupnoe(o.variant.outcome) || !!(card && RAZMETKA[card.id]?.krupnoe))) || trataNaStol(m, o);
}
// Кто ведёт дела советника, пока его нет: слёг, уехал с Сенешалем за пределы марки — его первый помощник (6.4: мелочь — помощник).
export function naMeste(m: Marka, id: PersonId): PersonId | undefined {
  const p = chelovek(m, id), vOtezde = m.seneschal.sNim.includes(id) && !(m.seneschal.gde in m.mesta);
  if (zhiv(p) && !p.slyogDo && !vOtezde) return id;
  const pom = seatOf(m, id)?.pomoshchniki.find((x) => x && zhiv(chelovek(m, x)));
  return pom ?? undefined;
}

// Положить дело в очередь стола (26): откуда поднялось, ждёт или нет, кто решит без Сенешаля.
// prinyos — кто принёс дело: пролежит дольше срока — он помнит «Сенешаль не принял» (26).
export function naStol(m: Marka, ev: Sobytie, otkuda: DeloStola["otkuda"], text: string, vybor?: { o: Otsenka; neSoshlis?: boolean }, izZa: Ref[] = [], prinyos?: PersonId): Ref {
  // не ждёт — на стыке декад решит хозяин права, а где права нет — советник сферы (6.4)
  // дело, что ждёт, а права на него нет ни у кого (приём пришлых при «всё ко мне»), без Сенешаля не решает никто: срок выйдет — уйдёт нерешённым (И37е)
  const nichyo = !ev.neZhdyot && pravoNichyo(m, ev.card);
  const n = zapisatSobytie(m, ev, { kto: "nikto" }, "na_stole", vybor, text, izZa), bezNego = khozyainPrava(m, ev)?.kto ?? (nichyo ? undefined : sovetnikSfery(m, ev));
  m.stol.push({
    id: ++m.schyot.dela, otkuda, card: ev.card.id, zapis: n, polozheno: { ...m.vremya }, zhdyot: !ev.neZhdyot, do: ev.srokDo ?? cherezMesyatsev(m.vremya, B.marka.stolSrokMesyatsev),
    ...(bezNego ? { reshitBezNego: bezNego } : {}), ...(prinyos ? { prinyos } : {}), ...(nichyo ? { nichyo: true as const } : {}),
    // спор участников и пересечение, что поднялось по строке «выше», — на собрание совета: там его решают при всех (22.2)
    ...(ev.card.level === "peresechenie" && (otkuda === "spor" || otkuda === "vyshe") ? { naSobranie: true as const } : {}),
  });
  m.ritm.mesyats.naStole++;
  return n;
}

// «Выше» до решения: условие подъёма уже сходится с состоянием — о праве в рамке, о недостаче. Условие «участники не сошлись» здесь не читается: спора ещё не было.
const podnyalosDoResheniya = (m: Marka, ev: Sobytie): boolean => {
  const usl = (ev.card.vysheUsl ?? []).filter((x) => !(x.rod === "bylo" && x.chto === "ne_soshlis"));
  return usl.length > 0 && lyuboe(m, usl, { card: ev.card.id, roli: ev.roli, mesto: mestoOf(ev), ...(ev.derevnya ? { derevnya: ev.derevnya } : {}), ...(ev.glavnyy ? { kto: ev.glavnyy } : {}) });
};

// ---------- разыгрывается само ----------
// vOkne — событие было эпизодом окна, но игрок взял другое: Сенешаль его видел.
export function reshitSamo(m: Marka, ev: Sobytie, vOkne: boolean): Razygrano {
  const c = vesyCtx(ev), net = { vOkne, vybran: false };
  if (vOkne) vidno(m, ev);
  // эпизод-след, который Сенешаль не взял (6.4; 13.5): свой человек остаётся со своим следом — общительный перескажет другому; дело по следу ждёт стола
  if (ev.card.id === KARTOCHKI_SLEDA.ushi) {
    // в окно не попал — и не подходил: след лежит как лежал
    const ushlo = vOkne && ev.glavnyy ? peredat(m, ev.glavnyy) : [];
    const text = !vOkne ? "свой человек не подошёл: Сенешаль занят другим" : `Сенешаль не выслушал — след ${ushlo.length ? "ушёл к другому своему человеку" : "остался у своего человека"}`;
    return { ev, itog: "mimo", zapis: zapisatSobytie(m, ev, { kto: "nikto" }, vOkne ? "na_vidu" : "skryto", undefined, text), ...net };
  }
  if (ev.card.id === KARTOCHKI_SLEDA.poSledu) return { ev, itog: "na_stol", zapis: naStol(m, ev, "sled", "помечено «проверить»: дело по следу ждёт Сенешаля"), ...net };
  // карточка, где Сенешаль сам слушает или сидит с людьми (И37е): не взял — прошло мимо, на стол она не ложится. Что вышло без него, называет разметка:
  // чашу за союз поднял староста — вариант случается сам, от его имени
  if (samNaMeste(ev.card)) {
    const b = bezNego(ev.card), kto = b ? ev.roli[b.rol]?.[0] : undefined, delaet = kto ? naMeste(m, kto) : undefined;
    if (!b || !delaet) return { ev, itog: "mimo", zapis: zapisatSobytie(m, ev, { kto: "nikto" }, vOkne ? "na_vidu" : "skryto", undefined, "Сенешаль не взял — прошло мимо"), ...net };
    const reshal: Reshal = { kto: "chelovek", id: delaet }, o = otsenit(m, delaet, ev.card, c)[b.variant - 1];
    const n = zapisatSobytie(m, ev, reshal, "na_vidu", { o }, `${vOkne ? "Сенешаль не взял" : "Сенешаль занят другим"}: ${sTekstom(m, b.text, ev.roli)}`);
    ispolnit(m, ev, o.i, reshal, n, ryad(m, ev, "исход"));
    return { ev, itog: "sami", zapis: n, ...net };
  }
  // за пределами марки невзятое проходит мимо: обозники уехали, встреча не случилась — в очередь стола оно не ложится (6.4: ход чужого человека идёт своим чередом)
  if (ev.stol && ev.card.outside) {
    return { ev, itog: "mimo", zapis: zapisatSobytie(m, ev, { kto: "nikto" }, "na_vidu", undefined, "Сенешаль не взял — прошло мимо"), ...net };
  }
  // «сам займусь» — ответ на вопрос права: дело идёт к Сенешалю, что бы ни стояло в рамке
  if (koMne(m, ev.card)) return { ev, itog: "na_stol", zapis: naStol(m, ev, "pravo", "Сенешаль взял это дело на себя"), ...net };
  // дело стола без Сенешаля: хозяин права на такое дело — по ступени права в рамке
  if (ev.stol) {
    const kh = khozyainPrava(m, ev), reshaet = kh ? naMeste(m, kh.kto) : undefined;
    if (!kh) return { ev, itog: "na_stol", zapis: naStol(m, ev, vOkne ? "okno" : "pravo", "дело ждёт Сенешаля: права на такое дело нет ни у кого"), ...net };
    const pravo = kh.pravo;
    if (!reshaet) return { ev, itog: "na_stol", zapis: naStol(m, ev, vOkne ? "okno" : "pravo", `дело ждёт Сенешаля: хозяина права «${pravo.name}» нет на месте`), ...net };
    razvernut(m, reshaet);
    const r = vybratPoVesam(m, reshaet, ev.card, ryad(m, ev, "советник"), c);
    // «делай» — разрешение на это дело; без него — по ступени права: несёт на стол, а если желание перевесило «правило» — делает сам и прячет (25.1)
    const pozvoleno = razresheno(m, reshaet, ev.card), naStolPoPravu = !pozvoleno && nesyotNaStol(m, pravo, r.vybor, ev.card), oslushalsya = naStolPoPravu && oslushaetsya(m, reshaet, r.vybor, c);
    if (naStolPoPravu && !oslushalsya) {
      return { ev, itog: "na_stol", zapis: naStol(m, ev, "pravo", `${ktoSlovo(m, reshaet)} несёт на стол: по праву «${pravo.name}» это решает Сенешаль`, { o: r.vybor }, [], reshaet), ...net };
    }
    const kak = oslushalsya ? `${poRodu(m, reshaet, "решил сам", "решила сама")} — мимо стола: по праву «${pravo.name}» это решает Сенешаль`
      : `${poRodu(m, reshaet, "решил", "решила")} ${pozvoleno ? "с позволения Сенешаля" : `по праву «${pravo.name}»`}`;
    const reshal: Reshal = { kto: "chelovek", id: reshaet }, n = zapisatSobytie(m, ev, reshal, "skryto", { o: r.vybor, neozhidanno: r.neozhidanno }, kak);
    if (oslushalsya) zapis(m, n).metki.push(METKA_OSLUSHALSYA);
    ispolnit(m, ev, r.vybor.i, reshal, n, ryad(m, ev, "исход"));
    m.ritm.mesyats.skrytykh++;
    return { ev, itog: "sami", zapis: n, ...net };
  }
  const reshayut = ev.reshayut.map((id) => naMeste(m, id)).filter((x): x is PersonId => !!x);
  if (!reshayut.length) return { ev, itog: "na_stol", zapis: naStol(m, ev, "okno", "решать некому — дело ждёт Сенешаля"), ...net };
  // «выше» сошлось ещё до решения — дело идёт на стол, участники не решают (10.3)
  if (podnyalosDoResheniya(m, ev)) return { ev, itog: "na_stol", zapis: naStol(m, ev, "vyshe", `поднялось на стол: ${sTekstom(m, ev.card.vyshe ?? "условие «выше»", ev.roli)}`), ...net };
  // личное и должностное — сам человек; пересечение — участники между собой
  const vybory = reshayut.map((id, i) => ({ id, r: vybratPoVesam(m, id, ev.card, ryad(m, ev, `участник/${i}`), c) }));
  const pervyy = vybory[0], vseZaOdno = vybory.every((x) => x.r.vybor.i === pervyy.r.vybor.i);
  let pobedil = pervyy, text: string | undefined;
  if (!vseZaOdno) {
    const poSile = [...vybory].sort((a, b) => b.r.vybor.tyaga - a.r.vybor.tyaga), pereves = poSile[0].r.vybor.tyaga - poSile[1].r.vybor.tyaga;
    const kStolu = ev.card.rises === "stol" || !!ev.card.vysheUsl?.some((x) => x.rod === "bylo" && x.chto === "ne_soshlis");
    const khotyat = vybory.map((x) => `${ktoSlovo(m, x.id)} — «${sTekstom(m, x.r.vybor.variant.text, ev.roli)}»`).join("; ");
    if (kStolu || pereves < B.marka.sporPereves) {
      return { ev, itog: "ne_soshlis", zapis: naStol(m, ev, "spor", `не сошлись: ${khotyat}`, { o: poSile[0].r.vybor, neSoshlis: true }), ...net };
    }
    pobedil = poSile[0]; text = `не сошлись: ${khotyat}; ${poRodu(m, pobedil.id, "продавил", "продавила")} ${ktoSlovo(m, pobedil.id)}`;
  } else if (vybory.length > 1) text = "сошлись";
  // советник в своём деле тратит казну по праву трат: крупное — на стол
  // крупная трата — на стол, если Сенешаль не позволил это дело ответом «делай»
  const kStolu = !!seatOf(m, pobedil.id) && trataNaStol(m, pobedil.r.vybor) && !razresheno(m, pobedil.id, ev.card), mimoStola = kStolu && oslushaetsya(m, pobedil.id, pobedil.r.vybor, c);
  if (kStolu && !mimoStola) {
    return { ev, itog: "na_stol", zapis: naStol(m, ev, "pravo", `${ktoSlovo(m, pobedil.id)} несёт на стол: крупная трата — по праву трат это решает Сенешаль`, { o: pobedil.r.vybor }, [], pobedil.id), ...net };
  }
  if (mimoStola) text = `${text ? `${text}; ` : ""}крупная трата — мимо стола: по праву трат это решает Сенешаль`;
  const reshal: Reshal = { kto: "chelovek", id: pobedil.id }, skryto = ev.card.level !== "peresechenie" || !!ev.card.skryto || !vOkne;
  const n = zapisatSobytie(m, ev, reshal, skryto || mimoStola ? "skryto" : "na_vidu", { o: pobedil.r.vybor, neozhidanno: pobedil.r.neozhidanno }, text);
  if (mimoStola) zapis(m, n).metki.push(METKA_OSLUSHALSYA);
  ispolnit(m, ev, pobedil.r.vybor.i, reshal, n, ryad(m, ev, "исход"));
  m.ritm.mesyats.skrytykh++;
  return { ev, itog: "sami", zapis: n, ...net };
}

// ---------- очередь стола ----------
// Событие по записи очереди: карточка, люди и место — из записи журнала, где дело легло на стол.
export function sobytieIzOcheredi(m: Marka, d: DeloStola): Sobytie {
  const z = zapis(m, d.zapis), card: DeckCard = cardById(d.card!), khozyain = flatConds(card.usl).find((c) => c.rod === "nit" && c.rol && z.kto[c.rol])?.rol;
  const glavnyy = (khozyain ? z.kto[khozyain][0] : undefined) ?? Object.values(z.kto)[0]?.[0];
  const derevnya = z.gde === "nizhnyaya" || z.gde === "verkhnyaya" ? z.gde : Object.values(z.kto).flat().map((id) => seatOf(m, id)?.derevnya ?? helperOf(m, id)?.derevnya).find((x) => !!x);
  return {
    n: d.id, card, ...(z.gde ? { gde: z.gde } : {}), ...(derevnya ? { derevnya } : {}), roli: z.kto, ...(glavnyy ? { glavnyy } : {}), reshayut: [], stol: true, neZhdyot: !d.zhdyot,
    izZa: [d.zapis], ves: { v: 1, pochemu: [] }, delo: d.id, ...(z.slova ? { slova: z.slova } : {}),
  };
}
// Дело стола решает Сенешаль — в конце месяца.
export function reshitDeloStola(m: Marka, d: DeloStola, igrok: Igrok, shag: Shag): Razygrano {
  const ev = sobytieIzOcheredi(m, d);
  m.stol = m.stol.filter((x) => x !== d);
  vidno(m, ev);
  const r = reshitIgrokom(m, ev, igrok, shag, false);
  // человек ждал Сенешаля со своим разговором (147, И37ж): дело дождалось его на столе — малая память «ждал»
  const zhdal = RAZMETKA[ev.card.id]?.zhdal, kto = zhdal ? ev.roli[zhdal]?.[0] : undefined;
  if (kto && B.marka.pamyatZhdal > 0) zapis(m, r.zapis).izmenilos.push({ stroka: 10, text: `${zapomnit(m, kto, m.seneschal.kto, "obida", ZHDAL, r.zapis, B.marka.pamyatZhdal)}: ${poRodu(m, kto, "ждал", "ждала")} разговора` });
  return r;
}
// Дело, которое не ждёт (6.4), на стыке декад решает советник сферы, а в отлучке Сенешаля — кто за главного: по своим весам.
export function reshitBezSeneshalya(m: Marka, d: DeloStola): Ref | null {
  const ev = sobytieIzOcheredi(m, d), vOtezde = !(m.seneschal.gde in m.mesta);
  const kto = (vOtezde ? m.ramka.zaGlavnogo : undefined) ?? d.reshitBezNego ?? m.ramka.zaGlavnogo, naMesteKto = kto ? naMeste(m, kto) : undefined;
  if (!naMesteKto) return null;
  m.stol = m.stol.filter((x) => x !== d);
  razvernut(m, naMesteKto);
  const r = vybratPoVesam(m, naMesteKto, ev.card, ryad(m, ev, "без Сенешаля"), vesyCtx(ev)), reshal: Reshal = { kto: "chelovek", id: naMesteKto };
  const n = zapisatSobytie(m, ev, reshal, "skryto", { o: r.vybor, neozhidanno: r.neozhidanno }, `дело не ждало: ${vOtezde ? poRodu(m, naMesteKto, "решил оставленный", "решила оставленная") + " за главного"
    : khozyainPrava(m, ev)?.kto === kto ? poRodu(m, naMesteKto, "решил хозяин", "решила хозяйка") + " права" : poRodu(m, naMesteKto, "решил советник", "решила советница") + " сферы"}`);
  ispolnit(m, ev, r.vybor.i, reshal, n, ryad(m, ev, "исход"));
  m.ritm.mesyats.skrytykh++;
  return n;
}

// ---------- дело пролежало дольше срока (26) ----------
// Стол — узкое горло: дело, что ждало Сенешаля дольше marka.stolSrokMesyatsev, решается само и хуже. Решает тот, кто решил бы без него, — по своим весам;
// тот, кто дело принёс, помнит «Сенешаль не принял»; дело деревни — её доверие на шаг вниз. Решать некому — дело уходит нерешённым.
export function sgnilo(m: Marka, pomnit: (u: PersonId, znak: "dobro" | "obida", chto: string, s: Ref) => string): Ref[] {
  const out: Ref[] = [], seychas = schyotKogda(m.vremya);
  for (const d of m.stol.filter((x) => !!x.do && schyotKogda(x.do) <= seychas)) {
    const ev = sobytieIzOcheredi(m, d), kto = d.reshitBezNego ?? (d.nichyo ? undefined : m.ramka.zaGlavnogo), reshaet = kto && d.otkuda !== "sled" ? naMeste(m, kto) : undefined;
    m.stol = m.stol.filter((x) => x !== d);
    let n: Ref;
    if (reshaet) {
      razvernut(m, reshaet);
      const r = vybratPoVesam(m, reshaet, ev.card, ryad(m, ev, "сгнило"), vesyCtx(ev)), reshal: Reshal = { kto: "chelovek", id: reshaet };
      n = zapisatSobytie(m, ev, reshal, "na_vidu", { o: r.vybor, neozhidanno: r.neozhidanno }, `дело пролежало на столе дольше срока: ${poRodu(m, reshaet, "решил", "решила")} ${ktoSlovo(m, reshaet)} — как вышло`);
      ispolnit(m, ev, r.vybor.i, reshal, n, ryad(m, ev, "исход"));
    } else n = zapisatSobytie(m, ev, { kto: "nikto" }, "na_vidu", undefined, d.nichyo ? "срок вышел, а Сенешаль не решил: дело ушло нерешённым" : "дело пролежало на столе дольше срока и ушло нерешённым");
    const z = zapis(m, n);
    z.metki.push("Сенешаль не принял");
    if (d.prinyos && zhiv(chelovek(m, d.prinyos))) z.izmenilos.push({ stroka: 10, text: pomnit(d.prinyos, "obida", "Сенешаль не принял", n) });
    if (ev.derevnya) { const t = doverie(m, ev.derevnya, -1); if (t) z.izmenilos.push({ stroka: 14, text: `${SIDE_NAMES[ev.derevnya]}: ${t}` }); }
    out.push(n);
  }
  return out;
}
