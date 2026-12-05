// Кто решает за игрока (задача И37а; замысел — docs/design/srez.md, раздел 6; docs/design/svyazi.md, 9.5): экрана нет — выбирать некому.
// Сенешаль-автомат выбирает по своим весам, «по душе», с малым случаем: так месяц показывает, как Сенешаль поступил бы сам. Файл выборов (choices.ts)
// задаёт решения по шагам, а где он молчит — решает автомат. Движок спрашивает игрока в трёх местах: план месяца, какой эпизод взять, какой вариант выбрать.
import type { CardVariant, DealId, DeckPlace } from "../../data/deck";
import { DECK } from "../../data/deck";
import type { Approach } from "../../data/types";
import { DEAL_DEFS, DELO_DOMA, dealDef, type DealDef } from "../../data/marka/deals";
import { GOD, type Pora } from "../../data/marka/calendar";
import { DEREVNI, type Derevnya } from "../../data/marka/people";
import { DECK_TOKENS, ZHETONY_ISPYTANIYA, type TokenId } from "../../data/marka/tokens";
import { MESTA_ISPYTANIYA, PLACE_STEPS, WORKS, workDef, type WorkDef } from "../../data/marka/places";
import { STRADA } from "../../data/marka/calendar";
import { BALANCE as B } from "../balance";
import { PROSIT_KARTOCHKA, PROSIT_VARIANTY } from "../../data/marka/niti";
import { Rng } from "../rng";
import { round2 } from "../util";
import { DEKAD, chelovek, cherezMesyatsev, seatOf, vozrast, zdes, zhiv, type Marka, type PersonId, type PlanDela } from "./state";
import { DOBRO_K_TORGU, poDokladu, poraSeychas, slovoDerevni, srokZhetona, tsena, zhetonLezhit } from "./derive";
import { izvestnyePodkhody, VSE_PODKHODY, type Gira, type Otsenka } from "./weigh";
import { reshaetStol, type Sobytie } from "./events";
import { NAKAZY, type NakazId } from "../../data/marka/ramka";
import { STATE_WORDS } from "../../data/conditions";
import { VOICE_NAKAZ } from "../../data/marka/voices";
import { isNotable } from "../portrait";
import { portretOf, razvernut } from "./people";
import { mesyatsevDoSroka, nuzhda, rukiDerevni, zapasSlovo } from "./derive";
import { ostatokUplaty, platyozh, pocherk, podatnyy, primerit, prognoz, vedushchiy } from "./dokhod";
import { NEDOSTAYOT_ZHALOVANYE, RABOTA_TYN, estMaster, smeta, tynNuzhen } from "./mesta";
import { DELO_SUDA, VID_RUKA, sudByl } from "./likho";
import { bylo } from "./journal";
import { nelzyaVelet, type OtvetRuk, type Veleno, type VoprosRuk } from "./velit";
import { myodPut } from "./khozyaystvo";
import { slovoVarianta } from "./weigh";
import type { DeloStola, Zheton } from "./state";
import type { SoshlisOtvet, Spor, SporOtvet } from "./spor";
import type { Oslushniku, RamkaOtvet, Vskrylos } from "./ramka";
import type { OtvetPrava, Replika, VoprosPrava } from "./sobranie";
import { obmenVopros, zhretsDerzhitsya, type ObmenOtvet, type ObmenVopros } from "./obmen";
import { GROUP_SIDES } from "../../data/marka/iskhody";
import { tokenDef } from "../../data/marka/tokens";
import { estZhrets } from "./derive";
import { otvetNaKhod } from "./sily";

// Шаг, на котором игрока спрашивают: nMesyatsa — какой по счёту месяц партии; stol — стол в конце месяца.
// sobranie — шаг на собрании совета: приглашение, на которое Сенешаль отвечает при всех (И37е)
export interface Shag { nMesyatsa: number; god: number; mesyats: number; dekada: number; otrezok: number; stol?: true; sobranie?: true }
// План месяца: три дела по декадам, кто едет и кто за главного. dolzhen — дела, которые Сенешаль взял на себя исходами карточек.
export interface PlanVopros { nMesyatsa: number; dolzhen: PlanDela[]; dekady: number[] }
export interface PlanOtvet { dela: { dekada: number; delo: DealId; mesto?: DeckPlace; sNim?: PersonId[] }[]; zaGlavnogo?: PersonId }
export interface Igrok {
  name: string;
  plan(m: Marka, v: PlanVopros): PlanOtvet;
  // какой эпизод окна взять: номер в списке или null — ни одного
  epizod(m: Marka, shag: Shag, epizody: { ev: Sobytie; otsenki: Otsenka[] }[]): number | null;
  // какой вариант выбрать; у варианта-разговора — каким подходом; gira — что кроме натуры двинуло выбор: идёт в журнал
  variant(m: Marka, shag: Shag, ev: Sobytie, otsenki: Otsenka[]): { i: number; podkhod?: Approach; gira?: Gira };
  // какие дела взять за стол и в каком порядке (И37е): из них решаются первые marka.stolDel; метода нет — старые первыми
  stol?(m: Marka, shag: Shag, dela: DeloStola[]): DeloStola[];
  // кого пометить «проверить» в конце месяца (svyazi.md, 14 и 16.3): люди из того, что лежит в записях, — о ком догадка или ясный след
  proverit(m: Marka, shag: Shag, mozhno: { o: PersonId; pochemu: string }[]): PersonId[];
  // что из заданного игроком не сработало — для взгляда дизайнера
  zametki: string[];
  // Собрание и рамка (И37в). Где игрок молчит — метода нет, — решает Сенешаль-автомат (sovetAvtomata).
  // спор на собрании: взять сторону, третий путь, отдать совету или отложить; otsenki — весы Сенешаля по вариантам карточки
  spor?(m: Marka, shag: Shag, s: Spor, otsenki: Otsenka[]): SporOtvet;
  // участники сошлись сами и объявили итог (И37в2): согласиться даром или перерешить — как «против совета», за авторитет
  soshlis?(m: Marka, shag: Shag, s: Spor, otsenki: Otsenka[]): SoshlisOtvet;
  // вопрос права: делай, не делай, покажи прежде, сам займусь
  voprosPrava?(m: Marka, shag: Shag, v: VoprosPrava): OtvetPrava;
  // рамка: наказы, надзор, милость, права и просьбы о сроке жетонов — после слова советников и споров
  ramka?(m: Marka, shag: Shag, v: RamkaVopros): RamkaOtvet;
  // вопрос о руках (И37г1д): ведущий просит людей на работу, а наряд стоит «всё ко мне» — дать или отказать
  voprosRuk?(m: Marka, shag: Shag, v: VoprosRuk): OtvetRuk;
  // дело «Осмотр работ»: какие работы велеть на месте
  osmotr?(m: Marka, shag: Shag, v: { mesta: DeckPlace[] }): Veleno[];
  // должник не вернул долг: простить или взыскать
  dolzhnik?(m: Marka, shag: Shag, z: Zheton): "prostit" | "vzyskat";
  // советник ослушался, и это вскрылось: что с ним делать
  oslushnik?(m: Marka, shag: Shag, v: Vskrylos): Oslushniku;
  // обмен в деле у стороны: о чём просить и брать ли без встречного; null — не просить
  obmen?(m: Marka, shag: Shag, v: ObmenVopros): ObmenOtvet | null;
}
// Что игрок видит, когда правит рамку: что сказали советники и о сроке каких жетонов можно просить.
export interface RamkaVopros { repliki: Replika[]; mozhnoSdvinut: Zheton[] }
export type SovetIgroka = Required<Pick<Igrok, "spor" | "soshlis" | "voprosPrava" | "ramka" | "dolzhnik" | "oslushnik" | "obmen" | "voprosRuk" | "osmotr">>;
// Решения собрания: что игрок назвал сам — его, где молчит — Сенешаль-автомат.
export const sovetIgroka = (igrok: Partial<SovetIgroka>): SovetIgroka => {
  const a = sovetAvtomata();
  return {
    spor: igrok.spor ?? a.spor, soshlis: igrok.soshlis ?? a.soshlis, voprosPrava: igrok.voprosPrava ?? a.voprosPrava, ramka: igrok.ramka ?? a.ramka,
    dolzhnik: igrok.dolzhnik ?? a.dolzhnik, oslushnik: igrok.oslushnik ?? a.oslushnik, obmen: igrok.obmen ?? a.obmen,
    voprosRuk: igrok.voprosRuk ?? a.voprosRuk, osmotr: igrok.osmotr ?? a.osmotr,
  };
};

// ---------- манеры Сенешаля-автомата (И38; ответ автора на вопрос И37а, 8) ----------
// В прогонах автомат стоит на месте игрока в одной из трёх манер — как боты прототипа. «На испытание» — разумный игрок: к весам натуры — гири «дело идёт»,
// «узнать», «бережёт серебро», «ладит с соседями», кошель на вехи; так автомат решает и без названной манеры. «По натуре» — как поступил бы сам Сенешаль:
// одни весы натуры с малым случаем; своих людей слушает по натуре (ответ автора на вопрос И37б, 1), к соседям за жрецом не ездит, кошель на вехи не тратит —
// веха для него обычное устройство. «Случайно» — выбор жребием: план, эпизод, вариант, спор; рамку не правит и работ не велит — точка отсчёта, а не игрок.
export type Manera = "ispytanie" | "natura" | "sluchay";
export const MANERY: { id: Manera; name: string }[] = [{ id: "ispytanie", name: "на испытание" }, { id: "natura", name: "по натуре" }, { id: "sluchay", name: "случайно" }];
export const maneraName = (id: Manera): string => MANERY.find((x) => x.id === id)!.name;

// ---------- места дела ----------
// Угодья деревни: места, которые ведёт её староста или мастер, что в ней живёт (6.1: «одна деревня и её угодья»).
export function ugodya(m: Marka, d: Derevnya): DeckPlace[] {
  const out: DeckPlace[] = [d];
  for (const [id, mesto] of Object.entries(m.mesta) as [DeckPlace, Marka["mesta"][DeckPlace]][]) {
    if (id === "zamok" || DEREVNI.includes(id as Derevnya) || out.includes(id)) continue;
    if (mesto.vedut.some((kto) => { const p = chelovek(m, kto), s = seatOf(m, kto); return zhiv(p) && (s?.derevnya === d || (!s && p.gde === d)); })) out.push(id);
  }
  return out;
}
export const mestaRabot = (m: Marka): DeckPlace[] => (Object.keys(m.mesta) as DeckPlace[]).filter((id) => m.mesta[id].raboty.length > 0);
// Где Сенешаль в этом деле: места владения и что за пределами марки.
export function gdeDelo(m: Marka, p: Pick<PlanDela, "delo" | "mesto">): { mesta: DeckPlace[]; vne: DealDef["vne"] & object } {
  const def = dealDef(p.delo), derevnya = p.mesto === "nizhnyaya" || p.mesto === "verkhnyaya" ? p.mesto : undefined;
  let mesta = [...def.mesta];
  if (def.derevnya) mesta = ugodya(m, derevnya ?? "nizhnyaya");
  else if (def.iliDerevnya && derevnya) mesta = [derevnya];
  else if (def.raboty) mesta = p.mesto ? [p.mesto] : mestaRabot(m).slice(0, 1);
  return { mesta, vne: def.vne ?? [] };
}
// Какие дела можно поставить в план в этом месяце: календарное — только в свою пору; осмотр работ — когда есть что смотреть.
export const delaMesyatsa = (m: Marka): DealDef[] => DEAL_DEFS.filter((d) => (!d.pora || d.pora.includes(poraSeychas(m))) && (!d.raboty || mestaRabot(m).length > 0));

// ---------- Сенешаль-автомат ----------
// Сколько дел стола и споров колоды живёт в местах дела в эту пору: чем больше, тем вернее там есть что решать.
function stavkaDela(m: Marka, d: DealDef, mesto?: DeckPlace): number {
  const gde = gdeDelo(m, { delo: d.id, mesto }), pora = poraSeychas(m);
  return DECK.filter((c) => c.variants.length && (reshaetStol(c) || c.level === "peresechenie") && (c.when === "lyuboy" || c.when === pora)
    && (c.outside ? gde.vne.includes(c.outside) : c.where.some((w) => (w === "derevnya" ? gde.mesta.some((x) => DEREVNI.includes(x as Derevnya)) : w !== "lyuboe" && gde.mesta.includes(w))))
    && (c.kind !== "epizod" || c.delo === d.id)).length;
}
// Деревня объезда — та, где слово хуже: там нужнее.
const derevnyaObezda = (m: Marka): Derevnya => [...DEREVNI].sort((a, b) => slovoDerevni(m, b) - slovoDerevni(m, a))[0];
const starshiyVospitannik = (m: Marka): PersonId | undefined =>
  zdes(m).filter((p) => p.sluzhba === "воспитанник" && vozrast(m, p) >= B.marka.rabotnikOt).sort((a, b) => vozrast(m, b) - vozrast(m, a))[0]?.id;

// Гиря «дело идёт» (ответ автора на вопрос И37а, 8): автомат стоит на месте игрока, а игрок обычно играет на испытание. К весам натуры прибавляется вторая гиря:
// за вариант, чей исход двигает веху испытания — двор садится, жетон испытания цел или закрыт, замок или часовня крепнут; против варианта, после которого веха падает
// или ничего не меняется, кроме чьей-то обиды («отказать», «отложить», «уйти спать»). Вариант, который дело решает, а вех не трогает, гири не получает. Вес гири — ручка marka.avtomatDeloIdyot.
// Ничего не меняется: исход пуст, в нём одна обида или одно «придёт снова» — отложенный исход без перемен: «отказать», «отложить», «уйти спать».
export function nichegoNeMenyaetsya(v: CardVariant): boolean {
  const o = v.outcome, polya = Object.keys(o).filter((k) => k !== "text" && k !== "faktura");
  const pustoe = (k: string): boolean => (k === "otnosheniya" && o.otnosheniya!.every((r) => r.v < 0)) || (k === "otlozhen" && o.otlozhen!.every((d) => !d.pole && !d.vetvi && !d.card));
  return polya.every(pustoe);
}
export function deloIdyot(v: CardVariant): 1 | 0 | -1 {
  const o = v.outcome;
  if (nichegoNeMenyaetsya(v)) return -1;
  const zheton = o.zhetonHod && ZHETONY_ISPYTANIYA.includes(DECK_TOKENS[o.zhetonHod.zheton] as TokenId) ? o.zhetonHod.chto : undefined;
  const mesto = (o.mesto && MESTA_ISPYTANIYA.includes(o.mesto.mesto) ? o.mesto.v : 0) + (o.ukrytie?.derevnya === "zamok" ? o.ukrytie.v : 0);
  // конь к смотру — недостающее жетону испытания: есть — веха вперёд, не стало — назад (И37в2)
  const kon = o.kon?.v ?? 0;
  // вклад в подать — тоже недостающее жетону испытания (И37г1)
  const vperyod = (o.dvory ?? 0) > 0 || zheton === "tsel" || zheton === "zakryt" || mesto > 0 || kon > 0 || !!o.podat, nazad = (o.dvory ?? 0) < 0 || zheton === "sorvan" || zheton === "ugroza" || mesto < 0 || kon < 0;
  return vperyod === nazad ? 0 : vperyod ? 1 : -1;
}
// Гиря «узнать» (И37б): игрок хочет знать — за вариант, после которого Сенешаль что-то узнаёт: выслушать своего человека, расспросить, проверить. Вес — ручка marka.avtomatUznat.
const giraUznat = (v: CardVariant): number => (v.outcome.znanie ? B.marka.avtomatUznat : 0);
// Гиря «бережёт серебро» (ответ автора на вопрос И37г1, 1): автомат — человек слова; пока жетон уплаты не сходится — «впритык» или «под угрозой», —
// вариант с тратой серебра из казны ему не по душе. Вклад в подать тратой не считается. Вес — ручка marka.avtomatBerezhyot.
export const uplataNeSkhoditsya = (m: Marka): boolean => m.zhetony.some((z) => zhetonLezhit(z) && z.zakryt.includes("uplata") && (z.sostoyanie === "ugroza" || !!z.vprityk));
// Мёд мимо подати (54; И37г1в): вариант уводит мёд от срока — выручка вернётся позже (54.2, 54.4), мёд уйдёт в рост раньше подати (54.3) или дешевле, чем его
// берут в уплату (54.1). Бережливому это та же трата. Мера — дыра в подати: на сколько монет после варианта к сроку не хватит больше, чем не хватало, —
// в долях малой недоимки (marka.malayaNedoimka урока): дыра с малую недоимку — полная гиря «бережёт серебро», глубже — тяжелее. Подать сходится и так — гири нет.
export function myodMimoPodati(m: Marka, v: CardVariant): number {
  const kak = v.outcome.myod, z = m.zhetony.find((x) => podatnyy(x) && zhetonLezhit(x));
  if (!z || !kak) return 0;
  const srok = srokZhetona(z), put = myodPut(m, kak), k = put.pozzhe, bylo = prognoz(m, srok), stalo = { ...bylo }, nado = ostatokUplaty(m, z);
  const uspeet = !!k && (k.god < srok.god || (k.god === srok.god && (k.mesyats < srok.mesyats || (k.mesyats === srok.mesyats && k.dekada !== undefined))));
  stalo.myod = Math.max(0, bylo.myod - put.pudov);
  stalo.serebro += put.srazu + (k && uspeet ? k.monet : 0);
  const dyra = Math.max(0, nado - platyozh(m, z, stalo)) - Math.max(0, nado - platyozh(m, z, bylo)), mera = (z.nado?.monet ?? 0) * B.marka.malayaNedoimka;
  return dyra <= 0 ? 0 : mera > 0 ? round2(dyra / mera) : 1;
}
const giraSerebra = (m: Marka, v: CardVariant): number =>
  -B.marka.avtomatBerezhyot * (((v.outcome.serebro ?? 0) < 0 && !v.outcome.podat && uplataNeSkhoditsya(m) ? 1 : 0) + myodMimoPodati(m, v));
// Гиря «ладит с соседями» (И38; ответ автора на вопрос И37г1и, 1): пока жреца нет, а соседи не «ладят», без их доверия нет вехи «храм и жрец» — жреца союза
// дают, когда соседи ладят. За вариант, что растит их доверие, и за жетон соседям, который по силам сдержать: закрытое слово растит доверие;
// против варианта, что доверие роняет, и против жетона, который не сдержать, — сорванное слово роняет его на два. Вес — ручка marka.avtomatSosedi.
export const laditSSosedyami = (m: Marka): boolean => !estZhrets(m) && !!m.storony.sosedi && !zhretsDerzhitsya(m);
const kSosedyam = (kto: string): boolean => { const g = GROUP_SIDES[kto]; return Array.isArray(g) && g.includes("sosedi"); };
// На сколько шагов вариант двигает доверие соседей: слово исхода «доверие» и отношение к соседям.
export const doverieSosedey = (v: CardVariant): number =>
  (v.outcome.doverie ?? 0) + (v.outcome.doverieDo ? 1 : 0) + (v.outcome.otnosheniya ?? []).filter((r) => kSosedyam(r.kto)).reduce((a, r) => a + r.v, 0);
// Жетон, что вариант кладёт соседям: вид из списка жетонов.
export function zhetonSosedyam(v: CardVariant): TokenId | undefined {
  const vid = v.outcome.zheton ? (DECK_TOKENS[v.outcome.zheton] as TokenId | undefined) : undefined;
  return vid && tokenDef(vid).komu.some((k) => "storona" in k && k.storona === "sosedi") ? vid : undefined;
}
// Свободные руки на покос — мера «встречное соседям по силам»: в межень у какой-то деревни найдутся руки на жетон.
const rukNaPokos = (m: Marka): number => {
  const pokos = { god: GOD.lastIndexOf("mezhen") + 1 >= m.vremya.mesyats ? m.vremya.god : m.vremya.god + 1, mesyats: GOD.indexOf("mezhen") + 1 };
  return Math.max(...DEREVNI.map((d) => rukiDerevni(m, d, pokos).svobodnykh));
};
// По силам ли сдержать жетон соседям: руки — свободные руки на покос будут; уплата — подать сходится; воздержание и обычай — всегда.
export function zhetonPoSilam(m: Marka, vid: TokenId): boolean {
  const zakryt = tokenDef(vid).zakryt;
  return zakryt.includes("ruki") ? rukNaPokos(m) >= B.marka.zhetonRuk : !zakryt.includes("uplata") || !uplataNeSkhoditsya(m);
}
export function giraSosedey(m: Marka, v: CardVariant): number {
  if (!laditSSosedyami(m)) return 0;
  const zheton = zhetonSosedyam(v);
  if (zheton && !zhetonPoSilam(m, zheton)) return -B.marka.avtomatSosedi;
  return B.marka.avtomatSosedi * Math.sign(doverieSosedey(v) + (zheton ? 1 : 0));
}
const giraDela = (m: Marka, v: CardVariant): number => B.marka.avtomatDeloIdyot * deloIdyot(v) + giraUznat(v) + giraSerebra(m, v) + giraSosedey(m, v);
// Гири манеры: «на испытание» — все; «по натуре» — ни одной: одни весы натуры.
const giriManery = (manera: Manera) => ({
  dela: (m: Marka, v: CardVariant): number => (manera === "ispytanie" ? giraDela(m, v) : 0),
  khoda: (m: Marka, ev: Sobytie, i: number): number => (manera === "ispytanie" ? giraKhoda(m, ev, i) : 0),
});
// Ответ на ход силы (И37г4): та же гиря «дело идёт» — за вариант, что закрывает жетон указа или с которым воевода примет смотр, против того, что жетон срывает.
const giraKhoda = (m: Marka, ev: Sobytie, i: number): number => (ev.card.kind === "khod" ? B.marka.avtomatDeloIdyot * otvetNaKhod(m, ev.card, i) : 0);
// Вариант губит жетон испытания: сорван или под угрозой — сразу, отложенным исходом или одной из его ветвей; коня к смотру не стало.
export function gubitZheton(v: CardVariant): boolean {
  const gubit = (o: Omit<CardVariant["outcome"], "text"> | null | undefined): boolean =>
    !!o && ((!!o.zhetonHod && ZHETONY_ISPYTANIYA.includes(DECK_TOKENS[o.zhetonHod.zheton] as TokenId) && (o.zhetonHod.chto === "sorvan" || o.zhetonHod.chto === "ugroza")) || (o.kon?.v ?? 0) < 0);
  return gubit(v.outcome) || (v.outcome.otlozhen ?? []).some((d) => gubit(d.pole) || (d.vetvi ?? []).some((b) => gubit(b.pole)));
}

// ---------- Сенешаль-автомат велит работу (И37г1д, И37г1е) ----------
// Сойдётся ли уплата без стольких монет: серебро в казне есть, и все жетоны уплаты по прогнозу сходятся без него.
function skhoditsyaBez(m: Marka, monet: number): boolean {
  const kh = m.khozyaystvo, bylo = kh.serebro;
  if (poDokladu(m, "serebro") < monet) return false;
  kh.serebro = bylo - monet;
  const da = m.zhetony.filter((z) => zhetonLezhit(z) && z.zakryt.includes("uplata") && !z.poKartochke).every((z) => primerit(m, z)?.khvatit !== false);
  kh.serebro = bylo;
  return da;
}
// «Уплата сходится и с этой тратой» — по смете работы (И37г1ж): работа серебра не просит — сходится.
export const uplataSTratoy = (m: Marka, trata: number): boolean => trata <= 0 || skhoditsyaBez(m, trata);
// Сколько из сметы вехи может дать казна, чтобы уплата ещё сходилась: остальное Сенешаль доплатит из своего.
export function kaznaNaVekhu(m: Marka, trata: number): number {
  let da = -1, net = Math.floor(trata) + 1;
  while (net - da > 1) { const k = Math.floor((da + net) / 2); if (skhoditsyaBez(m, k)) da = k; else net = k; }
  return Math.max(0, da);
}
// Подать этого года уплачена сполна: жетон закрыт без недоимки в книгу.
const podatUplachena = (m: Marka): boolean => m.zhetony.some((z) => podatnyy(z) && z.srok.god === m.vremya.god && z.sostoyanie === "zakryt" && !z.nedoimka);
// Излишек (ответ автора на вопрос И37г1е, 2): серебра хватит и на трату, и на подать будущего года — как если бы её жетон уже лежал. Прогноз — к торгу
// следующего года; надо — урок с недоимкой в книге и рост заимодавцу; добро идёт в счёт по цене уплаты.
export function izlishek(m: Marka, trata: number): boolean {
  const kh = m.khozyaystvo, srok = { god: m.vremya.god + 1, mesyats: GOD.lastIndexOf("torg") + 1 }, pr = prognoz(m, srok);
  const dobro = DOBRO_K_TORGU.reduce((a, chto) => a + pr[chto] * tsena(chto) * B.marka.podatDobromDolya, 0);
  return poDokladu(m, "serebro") >= trata && Math.floor(pr.serebro - trata + dobro) >= kh.urok + (kh.nedoimka ?? 0) + kh.rost;
}
// Руки страды под крепкую пашню: у каждой деревни в сев останется свободная рука и сверх новой просьбы — иначе первая же занятая рука роняет пашню недосмотром.
export function rukKhvatitNaPashnyu(m: Marka): boolean {
  const sev = { god: m.vremya.god + 1, mesyats: GOD.indexOf("sev") + 1 };
  return m.mesta.pashnya.stupen === "krepko" || DEREVNI.every((d) => rukiDerevni(m, d, sev).svobodnykh > B.marka.pashnyaKrepkoRuk);
}
// Работа, что поднимет место: первая из списка, которую можно велеть. Она ждёт того, что должно стоять на месте прежде (стена острога — леса), —
// велят ту работу, что это даёт: веха идёт в две работы (И37г1з).
function rabotaMesta(m: Marka, id: DeckPlace, nizhe: boolean): WorkDef | undefined {
  for (const w of WORKS.filter((x) => x.mesto === id && (x.dayot.stupen || (nizhe && x.dayot.derzhit)))) {
    if (!nelzyaVelet(m, { id: w.id })) return w;
    const prezhde = w.nuzhno && !m.mesta[id].novoe.includes(w.nuzhno) ? WORKS.find((x) => x.mesto === id && x.dayot.novoe === w.nuzhno) : undefined;
    if (prezhde && !nelzyaVelet(m, { id: prezhde.id })) return prezhde;
  }
  return undefined;
}
// Срок вех — приговор по санному пути последнего года испытания (sily.md, 14.8; ответ автора на вопрос И37г1з, 3): веха должна встать до первого месяца
// санного пути; что встало позже, в испытание не идёт.
export const MESYATS_PRIGOVORA = GOD.indexOf("sanny_put") + 1;
// Успеет ли работа к приговору, если начать её с этого месяца последнего года: декад её сезона до приговора хватит на то, что осталось сделать, —
// при полных руках (marka.rabotaRukDo). Сезон — названные поры работы; без них — месяцы вне страды. ostalos — человеко-декад; не названо — по верху размера работы.
const RUKI_DO = { malo: "rukiMaloDo", sredne: "rukiSredneDo", mnogo: "rukiMnogoDo" } as const;
export function uspeetKPrigovoru(def: WorkDef, sMesyatsa: number, ostalos = B.marka[RUKI_DO[def.tsena.ruki]]): boolean {
  const vSezone = (p: Pora): boolean => (def.sezon.length ? (def.sezon as string[]).includes(p) : !STRADA.includes(p));
  const mesyatsev = GOD.filter((p, i) => i + 1 >= sMesyatsa && i + 1 < MESYATS_PRIGOVORA && vSezone(p)).length;
  return mesyatsev * DEKAD * B.marka.rabotaRukDo >= ostalos;
}
// Кошель — последний резерв (ответ автора на вопрос И37г1ж, 2): автомат бережёт его к подати. На веху из своего — только в последний год испытания
// (marka.ispytanieLet) и с последнего срока, с которого работа ещё успевает к приговору: сейчас успеет, а со следующего месяца — уже нет.
// Не успевает и сейчас — кошель на неё не тратит. ostalos — сколько работе осталось, если она уже в очереди.
export function vekhaNeZhdyot(m: Marka, def: WorkDef, ostalos?: number): boolean {
  const mes = m.vremya.mesyats;
  return m.vremya.god === B.marka.ispytanieLet && uspeetKPrigovoru(def, mes, ostalos) && !uspeetKPrigovoru(def, mes + 1, ostalos);
}
// Веха, что к приговору уже не успеет (ответ автора на вопрос И37г1и, 3): испытание кончилось или с этого месяца работе не хватит сезона — она теряет
// первенство вехи и идёт обычным устройством, по правилу излишка. ostalos — сколько работе осталось, если она уже в очереди.
export const vekhaOpozdala = (m: Marka, def: WorkDef, ostalos?: number): boolean =>
  m.vremya.god > B.marka.ispytanieLet || (m.vremya.god === B.marka.ispytanieLet && !uspeetKPrigovoru(def, m.vremya.mesyats, ostalos));
// Кошель на две вехи (ответ автора на вопрос И37г1и, 2): первым беречь острог — он зависит только от рук и серебра. Сколько острогу ещё нужно из кошеля,
// пока стена не встала: сметы его работ, что ещё не оплачены, — тех, что в очереди, и тех, что ещё не велены, — за вычетом того, что может дать казна.
const MESTO_OSTROGA: DeckPlace = "zamok";
export function koshelOstrogu(m: Marka): number {
  const st = m.mesta[MESTO_OSTROGA];
  if (st.stupen === "krepko") return 0;
  const vOcheredi = st.raboty.filter((r) => !r.oplacheno && (r.smeta ?? 0) > (r.izSvoego ?? 0)).reduce((a, r) => a + r.smeta! - (r.izSvoego ?? 0), 0);
  const neVeleny = WORKS.filter((w) => w.mesto === MESTO_OSTROGA && (w.dayot.stupen || (w.dayot.novoe && WORKS.some((x) => x.mesto === MESTO_OSTROGA && x.nuzhno === w.dayot.novoe)))
    && !st.raboty.some((r) => r.id === w.id) && !(w.dayot.novoe && st.novoe.includes(w.dayot.novoe))).reduce((a, w) => a + smeta(m, w.id), 0);
  const nado = vOcheredi + neVeleny;
  return Math.max(0, nado - kaznaNaVekhu(m, nado));
}
// Три рода работ, по старшинству. Вехи испытания — острог (лес, потом стена) и храм: по смете, из казны, пока уплата сходится и с этой тратой; чего казне
// не хватает, Сенешаль доплачивает из кошеля — только когда веха больше не ждёт (vekhaNeZhdyot); не хватает и кошеля — веха ждёт; храм — при жреце. Починка — место ниже «исправно», а ведущий работу не поставит: его нет, он без огонька, или работа
// просит серебра или мастера; велит, если уплата сходится и с её сметой. Устройство — прочие места «исправно → крепко»: когда подать за год уплачена и есть
// излишек сверх урока будущего года; расчистку пашни — ещё и когда рук страды хватит. Мастера нет — не велит. Одна работа за раз. mesta — «Осмотр работ».
// Манеры (И38). «На испытание»: храм из кошеля — только если после него кошеля хватит острогу; веха, что к приговору не успеет, — обычное устройство.
// «По натуре»: кошель на вехи не тратит, веха — обычное устройство с первого дня.
export function rabotyAvtomata(m: Marka, mesta?: DeckPlace[], manera: Manera = "ispytanie"): Veleno[] {
  // из кошеля на эту веху: по натуре — нет; храму — когда после него хватит острогу
  const izKoshelya = (id: DeckPlace, svoyo: number): boolean =>
    manera === "ispytanie" && svoyo <= m.koshel && (id === MESTO_OSTROGA || m.koshel - svoyo >= koshelOstrogu(m));
  const stupen = (id: DeckPlace): number => PLACE_STEPS.findIndex((s) => s.id === m.mesta[id].stupen), ISPRAVNO = PLACE_STEPS.findIndex((s) => s.id === "ispravno");
  const out: (Veleno & { ves: number })[] = [], uplachena = podatUplachena(m);
  for (const id of (Object.keys(m.mesta) as DeckPlace[]).filter((x) => !mesta || mesta.includes(x))) {
    const nizhe = stupen(id) < ISPRAVNO, vekha = MESTA_ISPYTANIYA.includes(id), kto = vedushchiy(m, id);
    // выше «исправно» место поднимает только работа на ступень; починка годится и та, что держит место
    // веха уже велена, а казна её смету не тянет: когда ждать больше нельзя, Сенешаль доплачивает из своего работе в очереди (И37г1з)
    const zhdyot = vekha ? m.mesta[id].raboty.find((r) => !r.oplacheno && (r.smeta ?? 0) > (r.izSvoego ?? 0)) : undefined;
    if (zhdyot) {
      const ostatok = zhdyot.smeta! - (zhdyot.izSvoego ?? 0), svoyo = ostatok - kaznaNaVekhu(m, ostatok);
      if (svoyo > 0 && izKoshelya(id, svoyo) && vekhaNeZhdyot(m, workDef(zhdyot.id), zhdyot.nado - zhdyot.sdelano)) out.push({ id: zhdyot.id, ves: 3, izSvoego: svoyo });
      continue;
    }
    const def = rabotaMesta(m, id, nizhe);
    // веха в первенстве — пока успевает к приговору и пока автомат играет на испытание; иначе она — обычное устройство
    const pervenstvo = vekha && manera === "ispytanie" && !!def && !vekhaOpozdala(m, def);
    if (!def || stupen(id) >= PLACE_STEPS.length - 1 || (!nizhe && !pervenstvo && !uplachena)) continue;
    if (def.tsena.master && !estMaster(m, def.tsena.master)) continue;
    const tsena_ = smeta(m, def.id);
    if (pervenstvo) {
      const svoyo = tsena_ - kaznaNaVekhu(m, tsena_);
      if (svoyo <= 0) out.push({ id: def.id, ves: 3 });
      else if (vekhaNeZhdyot(m, def) && izKoshelya(id, svoyo)) out.push({ id: def.id, ves: 3, izSvoego: svoyo });
      continue;
    }
    if (nizhe) {
      const sam = !!kto && !def.tsena.serebro && !def.tsena.master && pocherk(m, kto, id).kak !== "bez_ogonka";
      if (!sam && uplataSTratoy(m, tsena_)) out.push({ id: def.id, ves: 1 });
      continue;
    }
    if (izlishek(m, tsena_) && (id !== "pashnya" || rukKhvatitNaPashnyu(m))) out.push({ id: def.id, ves: 0 });
  }
  // укрытие деревни (43.2; И37г2): тын — деревне без укрытия или с подгнившим тыном; сразу за вехами, когда уплата сходится и с этой тратой.
  // Ближняя к кромке деревня — первой.
  for (const d of [...DEREVNI].reverse()) {
    const x = { id: RABOTA_TYN, derevnya: d };
    if ((!mesta || mesta.includes(d)) && tynNuzhen(m, d) && !nelzyaVelet(m, x) && uplataSTratoy(m, smeta(m, RABOTA_TYN))) { out.push({ ...x, ves: 2 }); break; }
  }
  return out.sort((a, b) => b.ves - a.ves).slice(0, 1).map(({ ves: _ves, ...x }) => x);
}

// Что стоит между маркой и вехой «храм и жрец» сегодня — мерка прогона (И38а): то же, на что смотрит rabotyAvtomata у часовни, словом. Движок её не читает.
export const KHRAM_VSTAL = "веха стоит", KHRAM_NE_USPET = "к приговору уже не успеть";
const MESTO_KHRAMA: DeckPlace = "chasovnya", STOIT_SLOVA: Record<string, string> = { "нет серебра": "работа велена: казне не хватило серебра", "нет рук": "работа велена: не хватило рук", "не сезон": "работа велена: не сезон" };
export function prepyatstvieKhrama(m: Marka): string {
  const st = m.mesta[MESTO_KHRAMA], krepko = st.stupen === PLACE_STEPS.at(-1)!.id;
  if (krepko && estZhrets(m)) return KHRAM_VSTAL;
  if (!estZhrets(m)) return "нет жреца";
  const r = st.raboty[0];
  if (r) return r.stoit ? (STOIT_SLOVA[r.stoit] ?? `работа велена: ${r.stoit}`) : r.nachata ? "работа идёт" : "работа велена: стоит в очереди";
  const def = rabotaMesta(m, MESTO_KHRAMA, PLACE_STEPS.findIndex((s) => s.id === st.stupen) < PLACE_STEPS.findIndex((s) => s.id === "ispravno"));
  if (!def) return "велеть нечего";
  if (vekhaOpozdala(m, def)) return KHRAM_NE_USPET;
  const svoyo = smeta(m, def.id) - kaznaNaVekhu(m, smeta(m, def.id));
  if (svoyo <= 0) return "казна тянет — велена другая работа";
  if (!vekhaNeZhdyot(m, def)) return "казна смету не тянет: кошель ждёт последнего срока";
  if (svoyo > m.koshel) return "не хватило серебра: ни казны, ни кошеля";
  return m.koshel - svoyo < koshelOstrogu(m) ? "не хватило серебра: кошель — острогу" : "кошель тянет — велена другая работа";
}

// ---------- Сенешаль-автомат на собрании (И37в) ----------
// Спор: берёт сторону того, чей вариант ему больше по душе, — с той же гирей «дело идёт»; третий путь — если он заметно лучше обоих; если спорящие
// для него равны — отдаёт спор совету. Вопрос права: по душе — «делай», против души — «не делай», всё равно — «покажи прежде». Рамка: один наказ в месяц
// советнику, что сказал о беде, пока авторитета хватает; надзор — за тем, чьё «прячет» вскрылось; просит о сроке малого слова, что под угрозой в этом месяце.
// Должника прощает или взыскивает по натуре; ослушника — тоже. В обмене просит то, чего не хватает, и встречное принимает: авторитет дороже.
// Жреца союза просит у соседей, когда жреца нет (И37г1з): ставит «К соседям» в план и просит обменом, встречное принимает.
const dolgStorone = (m: Marka, storona: string): boolean =>
  m.zhetony.some((z) => zhetonLezhit(z) && "storona" in z.komu && z.komu.storona === storona && (z.vid === "dolg_derevne" || z.vid === "podmoga_sosedu"));
export const poedetZaZhretsom = (m: Marka): boolean => !!obmenVopros(m, "sosedi")?.zhrets && !dolgStorone(m, "sosedi");
// Ладить с соседями — зачем ехать (И38): у соседей в эту пору есть что решать, или у них можно взять в долг под встречное, которое по силам сдержать.
export const poedetLadit = (m: Marka): boolean =>
  laditSSosedyami(m) && (stavkaDela(m, dealDef("k_sosedyam")) > 0 || (!!obmenVopros(m, "sosedi") && !dolgStorone(m, "sosedi") && rukNaPokos(m) >= B.marka.zhetonRuk));
export function sovetAvtomata(manera: Manera = "ispytanie"): SovetIgroka {
  const G = giriManery(manera), ispytanie = manera === "ispytanie";
  const zhyostok = (m: Marka): boolean => { const s = razvernut(m, m.seneschal.kto).signs; return isNotable(Math.max(0, s.zhestkost)) || isNotable(Math.max(0, s.poryadok)); };
  return {
    spor(m, _shag, s, otsenki) {
      const tsena = (i: number): number => otsenki[i].tyaga + G.dela(m, otsenki[i].variant), storony = s.storony.map((x) => ({ x, v: tsena(x.o.i) })).sort((a, b) => b.v - a.v);
      const drugie = otsenki.map((o) => o.i).filter((i) => !s.storony.some((x) => x.o.i === i)).map((i) => ({ i, v: tsena(i) })).sort((a, b) => b.v - a.v)[0];
      if (drugie && drugie.v - storony[0].v >= B.marka.avtomatTretiyPut) return { kak: "tretiy", i: drugie.i };
      if (storony[0].v - storony.at(-1)!.v < B.marka.avtomatSporVsyoRavno) return { kak: "sami" };
      return { kak: "rassudit", za: storony[0].x.kto };
    },
    // сошлись сами: перерешает, если решение заметно против его души или губит жетон испытания, — когда есть чем платить и есть вариант лучше
    soshlis(m, _shag, s, otsenki) {
      // жетон испытания бережёт тот, кто играет на испытание; по натуре перерешает только то, что против души
      const i0 = s.storony[0].o.i, tsena = (i: number): number => otsenki[i].tyaga + G.dela(m, otsenki[i].variant), gubit = ispytanie && gubitZheton(otsenki[i0].variant);
      const drugie = otsenki.filter((o) => o.i !== i0 && !(ispytanie && gubitZheton(o.variant))).map((o) => ({ i: o.i, v: tsena(o.i), poDushe: o.tyaga })).sort((a, b) => b.v - a.v)[0];
      const protivDushi = slovoVarianta(otsenki[i0].tyaga) !== "po_dushe" && !!drugie && drugie.poDushe - otsenki[i0].tyaga >= B.marka.avtomatPereshit;
      return drugie && m.avtoritet >= B.marka.avtProtivSoveta && (gubit || protivDushi) ? { kak: "pereshit", i: drugie.i } : { kak: "soglasen" };
    },
    voprosPrava(m, _shag, v) {
      const slovo = slovoVarianta(v.otsenki[v.variant].tyaga + G.dela(m, v.card.variants[v.variant]));
      return slovo === "po_dushe" ? "delay" : slovo === "vsyo_ravno" ? "pokazhi" : "ne_delay";
    },
    ramka(m, _shag, v) {
      const out: RamkaOtvet = {};
      const oBede = v.repliki.find((r) => !!VOICE_NAKAZ[r.tema] && NAKAZY.some((n) => n.id === VOICE_NAKAZ[r.tema]) && !m.ramka.nakazy.some((n) => n.komu === r.kto));
      if (oBede && m.avtoritet >= B.marka.avtomatNakazPri) out.nakazy = [{ komu: oBede.kto, nakaz: VOICE_NAKAZ[oBede.tema] as NakazId }];
      const pryachet = m.sovet.map((x) => x.kto).find((id) => !!id && !!m.zapisi.lyudi[id]?.pristrastie && portretOf(m, id).voice.bias === "pryachet" && !m.ramka.nadzor.some((n) => n.za === id));
      const smotrit = pryachet ? m.sovet.find((x) => !!x.kto && x.kto !== pryachet && (x.post === "pisar" || x.post === "klyuchnik"))?.kto : undefined;
      if (pryachet && smotrit && m.ramka.nadzor.length < B.marka.nadzorDo) out.nadzor = [{ kto: smotrit, za: pryachet }];
      const sdvinut = v.mozhnoSdvinut.filter((z) => z.sostoyanie === "ugroza" && z.slovo === "maloe" && mesyatsevDoSroka(m, z) === 0).map((z) => z.id);
      if (sdvinut.length) out.sdvinut = sdvinut;
      const raboty = rabotyAvtomata(m, undefined, manera);
      if (raboty.length) out.raboty = raboty;
      // рука (likho.md, 7; И37г2): жёсткий по натуре ставит строгость, когда лихо по его записям доросло; стихло — отпускает. Мягкий руки не меняет
      // строгость стоит жалованья: стражу нечем платить — не ставит и отпускает
      // и не дёргает руку: меняет её не чаще раза в marka.avtomatRukaMesyatsev месяцев
      const likho = m.zapisi.likho.stupen, platit = !m.mesta.zamok.nedostayot.includes(NEDOSTAYOT_ZHALOVANYE);
      const nedavno = bylo(m, { vid: VID_RUKA, posle: cherezMesyatsev({ ...m.vremya, dekada: 1, otrezok: 1 }, -B.marka.avtomatRukaMesyatsev) });
      if (nedavno) return out;
      if (zhyostok(m) && m.likho.ruka === "tikho" && likho >= B.marka.avtomatStrogostPri && platit) out.ruka = "strogost";
      else if (m.likho.ruka === "strogost" && (likho === 0 || !platit)) out.ruka = "tikho";
      return out;
    },
    // людей даёт, если уплата сходится и с тратой на эту работу
    voprosRuk: (m, _shag, v) => (uplataSTratoy(m, smeta(m, v.rabota.id)) ? "day" : "ne_dam"),
    osmotr: (m, _shag, v) => rabotyAvtomata(m, v.mesta, manera),
    dolzhnik: (m) => (zhyostok(m) ? "vzyskat" : "prostit"),
    oslushnik: (m, _shag, v) => (m.zhurnal.some((z) => z.metki.includes("наказан") && Object.values(z.kto).flat().includes(v.kto)) ? "pravo" : zhyostok(m) || v.priLyudyakh ? "vygovor" : "prostit"),
    obmen(m, _shag, v) {
      // пока прежний долг этой стороне лежит на дорожке, второй раз не просит
      if (dolgStorone(m, v.storona)) return null;
      // жреца союза просит тот, кто играет на испытание: по натуре за ним не ездят
      if (v.zhrets && ispytanie) return { chto: "zhrets" };
      const nuzhno = (["seno", "khleb"] as const).map((chto) => ({ chto, slovo: zapasSlovo(m, chto, true) })).sort((a, b) => b.slovo - a.slovo)[0];
      // «не хватит» — просит у любой стороны, что даёт; «впритык» — только там, где встречное не больше взятого
      // ладит с соседями (И38): берёт у них в долг и без нужды — под встречное, которое по силам сдержать: закрытое слово растит доверие
      const radiDoveriya = ispytanie && v.storona === "sosedi" && laditSSosedyami(m) && rukNaPokos(m) >= B.marka.zhetonRuk;
      if (!radiDoveriya && !(nuzhno.slovo >= STATE_WORDS.zapas.indexOf("не хватит") || (nuzhno.slovo > 0 && v.doverie !== "terpyat"))) return null;
      // «заодно» — без встречного, когда встречное не по силам (И37в3). Считается по прогнозу к сроку встречного жетона (И37г1; srez.md, 27, ответ 2):
      // деревне — к торгу: запаса с взятым и за вычетом возврата не хватит на зиму; соседям — к покосу в межень: свободных рук на жетон не будет
      const srok = (pora: Pora) => ({ god: GOD.lastIndexOf(pora) + 1 >= m.vremya.mesyats ? m.vremya.god : m.vremya.god + 1, mesyats: GOD.indexOf(pora) + 1 });
      const pokos = srok("mezhen"), torg = srok("torg"), ruk = Math.max(...DEREVNI.map((d) => rukiDerevni(m, d, pokos).svobodnykh));
      const nechem = v.storona === "sosedi" ? ruk < B.marka.zhetonRuk : prognoz(m, torg)[nuzhno.chto] + v.skolko - v.vstrechnoe < nuzhda(m, nuzhno.chto, torg.mesyats);
      const nePoSilam = v.doverie === "zaodno" && v.bezVstrechnogo <= 0 && nechem;
      return { chto: nuzhno.chto, ...(nePoSilam ? { bezVstrechnogo: true } : {}) };
    },
  };
}

// manera — как автомат решает (И38): «на испытание» — без названной манеры; «случайно» — свой игрок, sluchaynyy.
export function avtomat(semya: string, manera: Manera = "ispytanie"): Igrok {
  if (manera === "sluchay") return sluchaynyy(semya);
  const ryad = (shag: Shag, sloy: string) => new Rng(`${semya}/автомат/${shag.nMesyatsa}.${shag.dekada}.${shag.otrezok}/${sloy}`);
  const G = giriManery(manera), ispytanie = manera === "ispytanie";
  return {
    name: ispytanie ? "Сенешаль-автомат" : `Сенешаль-автомат, ${maneraName(manera)}`,
    zametki: [],
    ...sovetAvtomata(manera),
    plan(m, v) {
      const rng = new Rng(`${semya}/автомат/план/${v.nMesyatsa}`), dostupny = delaMesyatsa(m), dela: PlanOtvet["dela"] = [], svobodny = [...v.dekady];
      const postavit = (dekada: number, delo: DealId, mesto?: DeckPlace) => {
        const def = dealDef(delo), sputnik = def.vne?.length ? starshiyVospitannik(m) : undefined;
        dela.push({ dekada, delo, ...(mesto ? { mesto } : def.derevnya ? { mesto: derevnyaObezda(m) } : {}), ...(sputnik ? { sNim: [sputnik] } : {}) });
        svobodny.splice(svobodny.indexOf(dekada), 1);
      };
      // календарное дело — в свою декаду: срок жетона этого месяца называет её, иначе середина месяца
      for (const d of dostupny.filter((x) => x.rod === "kalendarnoe" && GOD[m.vremya.mesyats - 1] === x.pora?.[0] && GOD.indexOf(x.pora[0]) + 1 === m.vremya.mesyats)) {
        const zheton = m.zhetony.find((z) => zhetonLezhit(z) && z.srok.dekada && srokZhetona(z).god === m.vremya.god && srokZhetona(z).mesyats === m.vremya.mesyats);
        const dekada = svobodny.includes(zheton?.srok.dekada ?? 2) ? zheton?.srok.dekada ?? 2 : svobodny[0];
        if (dekada) postavit(dekada, d.id);
      }
      // что Сенешаль взял на себя исходами карточек — в ближайшую свободную декаду
      // дело, что ждут к своей декаде (зван на свадьбу в третью), — в неё, если она свободна
      for (const x of v.dolzhen) if (svobodny.length && dostupny.some((d) => d.id === x.delo)) postavit(x.kDekade && svobodny.includes(x.kDekade) ? x.kDekade : svobodny[0], x.delo, x.mesto);
      // лихо, по его записям, не тихо, а суда давно не было — «Суд и сход»: суд сбивает лихо (likho.md, 3; И37г2)
      if (svobodny.length && m.zapisi.likho.stupen > 0 && !sudByl(m, B.marka.likhoSudMesyatsev) && dostupny.some((d) => d.id === DELO_SUDA)) postavit(svobodny[0], DELO_SUDA);
      // жреца нет — к соседям: просить, чтобы жрец союза ездил к нам (И37г1з)
      // пока жреца нет и соседи не «ладят» — ладить с соседями (И38): ехать, когда у них есть что решать или можно взять жетон по силам
      const kSosedyam_ = ispytanie && (poedetZaZhretsom(m) || poedetLadit(m));
      if (svobodny.length && kSosedyam_ && !dela.some((x) => x.delo === "k_sosedyam") && dostupny.some((d) => d.id === "k_sosedyam")) postavit(svobodny[0], "k_sosedyam");
      // остальное — туда, где есть что решать; одно дело дважды в месяц не берётся, кроме «дома в замке»; туда, где он в этом месяце уже будет, едет неохотно
      const tamUzheBudet = (d: DealDef): boolean => {
        const mesta = gdeDelo(m, { delo: d.id, ...(d.derevnya ? { mesto: derevnyaObezda(m) } : {}) }).mesta;
        return dela.some((x) => gdeDelo(m, x).mesta.some((y) => mesta.includes(y)));
      };
      while (svobodny.length) {
        const vybor = dostupny.filter((d) => d.polno && d.rod !== "kalendarnoe" && !d.dekad && (d.id === DELO_DOMA ? !dela.some((x) => x.delo === d.id) || dela.length >= 2 : !dela.some((x) => x.delo === d.id)))
          .map((d) => ({ d, v: stavkaDela(m, d, d.derevnya ? derevnyaObezda(m) : undefined) * (1 + rng.next() * B.marka.avtomatSluchay) * (tamUzheBudet(d) ? B.marka.avtomatTamUzhe : 1) * (d.id === DELO_DOMA ? B.marka.avtomatDoma : 1) }))
          .sort((a, b) => b.v - a.v)[0];
        postavit(svobodny[0], vybor?.d.id ?? DELO_DOMA);
      }
      return { dela: dela.sort((a, b) => a.dekada - b.dekada), ...(m.ramka.zaGlavnogo ? { zaGlavnogo: m.ramka.zaGlavnogo } : {}) };
    },
    // помечает догадку — одну в месяц, первую: догадка — повод проверить, а не улика; ясный след без догадки оставляет лежать
    proverit: (_m, _shag, mozhno) => mozhno.filter((x) => x.pochemu.startsWith("догадка")).slice(0, 1).map((x) => x.o),
    // берёт то, где ему есть чего хотеть: эпизод, у которого лучший вариант ему больше всего по душе; беда не ждёт — она тяжелее
    epizod(m, shag, epizody) {
      if (!epizody.length) return null;
      const rng = ryad(shag, "эпизод");
      // ход силы в окне он берёт охотнее: человек силы уедет с тем ответом, какой ему дадут без Сенешаля
      const vesa = epizody.map((e) => Math.max(...e.otsenki.map((o) => o.tyaga + G.dela(m, o.variant) + G.khoda(m, e.ev, o.i))) + (e.ev.neZhdyot || e.ev.card.kind === "khod" ? 1 : 0)
        + rng.gauss() * B.marka.avtomatSluchay);
      return vesa.indexOf(Math.max(...vesa));
    },
    variant(m, shag, ev, otsenki) {
      const rng = ryad(shag, `вариант/${ev.card.id}`);
      // просителя, которого уже расспросил, второй раз не расспрашивает — отвечает (И37г3): иначе просьба истекает безразличием
      const prositel = ev.card.id === PROSIT_KARTOCHKA ? ev.roli["проситель"]?.[0] : undefined, sprosit = PROSIT_VARIANTY.indexOf("sprosit");
      const uzheSprosil = !!prositel && m.zhurnal.some((z) => z.chto.rod === "kartochka" && z.chto.card === PROSIT_KARTOCHKA && z.vybor?.i === sprosit && !!z.kto["проситель"]?.includes(prositel));
      const vesa = otsenki.filter((o) => !(uzheSprosil && o.i === sprosit)).map((o) => ({ o, poNature: o.tyaga + rng.gauss() * B.marka.avtomatSluchay }))
        .map((x) => ({ ...x, v: x.poNature + G.dela(m, x.o.variant) + G.khoda(m, ev, x.o.i) }));
      const luchshiy = vesa.reduce((a, b) => (b.v > a.v ? b : a)).o, poNature = vesa.reduce((a, b) => (b.poNature > a.poNature ? b : a)).o;
      // в журнал — на сколько гиря «дело идёт» перевесила то, что он выбрал бы по одной натуре
      const vsyaGira = (o: Otsenka): number => G.dela(m, o.variant) + G.khoda(m, ev, o.i);
      const slot = luchshiy.variant.razgovor, sobesednik = slot ? ev.roli[slot]?.[0] : undefined, delo = vsyaGira(luchshiy) - (poNature === luchshiy ? 0 : vsyaGira(poNature));
      // гиря зовётся по тому, что в ней тяжелее: «узнать» или «дело идёт»
      const raznitsa = (g: (o: Otsenka) => number): number => (ispytanie ? g(luchshiy) - (poNature === luchshiy ? 0 : g(poNature)) : 0);
      const uznat = raznitsa((o) => giraUznat(o.variant)), serebro = raznitsa((o) => giraSerebra(m, o.variant)), sosedi = raznitsa((o) => giraSosedey(m, o.variant));
      const idyot = delo - uznat - serebro - sosedi, drugie = Math.max(Math.abs(uznat), Math.abs(idyot));
      const imya = Math.abs(sosedi) > Math.max(drugie, Math.abs(serebro)) ? "ладит с соседями"
        : Math.abs(serebro) > drugie ? "бережёт серебро" : Math.abs(uznat) > Math.abs(idyot) ? "узнать" : "дело идёт";
      const gira = delo ? { gira: { chto: imya, v: delo } } : {};
      if (!sobesednik) return { i: luchshiy.i, ...gira };
      // подход — из тех, что он знает об этом человеке; не знает — вслепую из общего списка
      const izvestny = izvestnyePodkhody(m, sobesednik);
      return { i: luchshiy.i, podkhod: izvestny.length ? izvestny[0] : rng.pick(VSE_PODKHODY), ...gira };
    },
  };
}

// ---------- манера «случайно» (И38) ----------
// Выбор жребием от семени: план — из дел месяца, эпизод окна — любой, вариант — любой, подход — любой; на собрании — сторона спора, третий путь или «сами»;
// на вопрос права — любой из четырёх ответов. Рамку не правит, работ не велит, у сторон не просит: точка отсчёта для мерок, а не игрок.
export function sluchaynyy(semya: string): Igrok {
  const ryad = (shag: Shag, sloy: string) => new Rng(`${semya}/случайно/${shag.nMesyatsa}.${shag.dekada}.${shag.otrezok}${shag.stol ? ".стол" : ""}${shag.sobranie ? ".собрание" : ""}/${sloy}`);
  return {
    name: "Сенешаль-автомат, случайно",
    zametki: [],
    plan(m, v) {
      const rng = new Rng(`${semya}/случайно/план/${v.nMesyatsa}`), dostupny = delaMesyatsa(m).filter((d) => d.polno && !d.dekad && (!d.raboty || mestaRabot(m).length > 0));
      return { dela: v.dekady.map((dekada) => { const d = rng.pick(dostupny); return { dekada, delo: d.id, ...(d.derevnya || d.iliDerevnya ? { mesto: rng.pick([...DEREVNI]) } : {}) }; }) };
    },
    epizod: (_m, shag, epizody) => (epizody.length ? ryad(shag, "эпизод").int(0, epizody.length - 1) : null),
    variant(_m, shag, ev, otsenki) {
      const rng = ryad(shag, `вариант/${ev.card.id}/${ev.n}`), o = rng.pick(otsenki);
      return { i: o.i, ...(o.variant.razgovor && ev.roli[o.variant.razgovor]?.length ? { podkhod: rng.pick(VSE_PODKHODY) } : {}) };
    },
    proverit: (_m, shag, mozhno) => (mozhno.length && ryad(shag, "проверить").chance(1 / 2) ? [ryad(shag, "проверить/кого").pick(mozhno).o] : []),
    spor(_m, shag, s, otsenki) {
      const rng = ryad(shag, `спор/${s.ev.card.id}`), tretiy = otsenki.map((o) => o.i).filter((i) => !s.storony.some((x) => x.o.i === i));
      const kak = rng.pick(["rassudit", "rassudit", ...(tretiy.length ? ["tretiy"] : []), "sami"]);
      return kak === "tretiy" ? { kak, i: rng.pick(tretiy) } : kak === "sami" ? { kak } : { kak: "rassudit", za: rng.pick(s.storony).kto };
    },
    soshlis: () => ({ kak: "soglasen" }),
    voprosPrava: (_m, shag, v) => ryad(shag, `вопрос/${v.card.id}`).pick(["delay", "ne_delay", "pokazhi", "sam"] as const),
    ramka: () => ({}),
    voprosRuk: (_m, shag, v) => (ryad(shag, `руки/${v.rabota.id}`).chance(1 / 2) ? "day" : "ne_dam"),
    osmotr: () => [],
    dolzhnik: (_m, shag, z) => (ryad(shag, `должник/${z.id}`).chance(1 / 2) ? "vzyskat" : "prostit"),
    oslushnik: (_m, shag, v) => ryad(shag, `ослушник/${v.kto}`).pick(["prostit", "vygovor", "pravo"] as const),
    obmen: () => null,
  };
}
