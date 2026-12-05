// Собрание совета (задача И37в; замысел — docs/design/svyazi.md, 22–24; docs/design/golosa.md, раздел 1): сразу после стыка месяцев, бесплатно.
// Порядок: слово советников — каждый говорит о том, что созрело в его сфере; споры и вопросы права — до marka.sobranieSporovDo, в тихий месяц одно;
// рамка; план. Реплика — строка, а не решение, и анонс: о чём сказали, созреет в месяце. Она собирается из мешка голосов (src/data/marka/voices.ts):
// [зачин] + строка темы + [концовка]; позиция — по карточке-анонсу; голос — рамка одного из двух сильнейших полюсов или вставка пристрастия.
// Чего на собрании нет — скрытого: что советник прячет, он не выносит, а кто спрятал запас, успокаивает не по запасу.
import { C3_POSTS, cardById, cardDecider, type DeckCard } from "../../data/deck";
import type { Bias, PoleKey } from "../../data/types";
import type { Usl } from "../../data/conditions";
import { STATE_WORDS } from "../../data/conditions";
import { DEREVNI, type Derevnya } from "../../data/marka/people";
import { workDef } from "../../data/marka/places";
import { NAKAZY, PRAVA, krupnoe, pravoDef, type PravoDef } from "../../data/marka/ramka";
import { pravoKartochki, vtoroePravo } from "../../data/marka/razmetka";
import { tokenDef } from "../../data/marka/tokens";
import {
  VOICE_BEDY, VOICE_BIAS, VOICE_COUNTS, VOICE_COUNTS_DO, VOICE_DEREVNI, VOICE_KOMU, VOICE_FRAMES, VOICE_OMENS, VOICE_ORDER, VOICE_REASONS, VOICE_TOPICS, voiceSlots,
  type VoiceFrame, type VoiceLine, type VoicePos, type VoiceTopic,
} from "../../data/marka/voices";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import { MESYATSEV, chelovek, dvorById, zdes, zhiv, type Kogda, type Marka, type PersonId, type Ref, type Seat } from "./state";
import { zapisat } from "./journal";
import { portretOf, razvernut } from "./people";
import { isNotable, polesOf } from "../portrait";
import { sprosit } from "./ask";
import { postSlovo, smotr, srokBlizko, zhetonLezhit } from "./derive";
import { klyuchnikTrevozhitsya } from "./khozyaystvo";
import { otsenit, poNakazu, protivNakaza, type Otsenka } from "./weigh";
import { naMeste, nesyotNaStol, trataNaStol } from "./resolve";
import { pozvat } from "./collect";
import { sopernikOf } from "./doklad";
import { srokText } from "./zhetony";

// Реплика: кто говорит (govorit — помощник за советника, которого нет), о чём, с какой позиции и каким голосом. card и variant — карточка-анонс и вариант,
// который он выбрал бы сам; pravo — он просит, потому что вариант выходит за его право: это вопрос права (24.3). bezStrok — строк к теме нет: названа тема.
// povod — почему спрашивает (И37в2): вариант за его правом или крупная трата; дело задевает чужое право; характер — спрашивает о крупном и в своём праве.
export type PovodVoprosa = "za_pravom" | "chuzhoe" | "kharakter" | "pervoe";
export const POVODY_VOPROSA: Record<PovodVoprosa, string> = {
  za_pravom: "вариант за его правом", chuzhoe: "дело задевает чужое право", kharakter: "крупное — спрашивает и в своём праве", pervoe: "первое крупное дело своего рода",
};
export interface Replika {
  kto: PersonId; govorit: PersonId; tema: string; poz: VoicePos; text: string; zapis: Ref; card?: string; variant?: number; pravo?: PravoDef["id"]; povod?: PovodVoprosa;
  ramka?: { pole: PoleKey; gde: VoiceFrame["gde"]; priskazka?: true }; vstavka?: Bias; dveStroki?: true; bezStrok?: true;
}
const ryad = (m: Marka, sloy: string) => new Rng(`${m.semya}/собрание/${m.vremya.god}.${m.vremya.mesyats}/${sloy}`);
const vse = (m: Marka, usl: Usl[], ctx: Parameters<typeof sprosit>[2]): boolean => usl.every((x) => ("ili" in x ? x.ili.some((y) => sprosit(m, y, ctx)) : sprosit(m, x, ctx)));
const sBolshoy = (s: string): string => (s ? s[0].toUpperCase() + s.slice(1) : s);
const sMaloy = (s: string): string => (s ? s[0].toLowerCase() + s.slice(1) : s);
const poRoduGovoryashchego = (text: string, zh: boolean): string => text.replace(/\[([^\]|:]+)\|([^\]]+)\]/g, (_, muzh: string, zhen: string) => (zh ? zhen : muzh));

// ---------- кто сидит и кто говорит (22.1; golosa.md, 1.2) ----------
// Сидят набольшие; за советника, которого нет — слёг, уехал, — говорит его помощник.
export const sidyat = (m: Marka): { s: Seat; govorit: PersonId }[] =>
  m.sovet.filter((s) => !!s.kto && zhiv(chelovek(m, s.kto))).map((s) => ({ s, govorit: naMeste(m, s.kto!) })).filter((x): x is { s: Seat; govorit: PersonId } => !!x.govorit);
// Тема созрела для этого советника: порог сошёлся — у старосты в его деревне.
// Тему запаса ключник поднимает по своему слову — тому же, что назвал в заставке (И37е): назвал «хватит» — о хлебе молчит, и заставка с его репликой не спорят.
const TEMY_ZAPASA: Record<string, "khleb" | "seno"> = { khleb_vprityk: "khleb", seno_konchaetsya: "seno" };
const sozrela = (m: Marka, t: VoiceTopic, s: Seat): boolean =>
  (s.post === "klyuchnik" && TEMY_ZAPASA[t.id] ? klyuchnikTrevozhitsya(m, TEMY_ZAPASA[t.id]) : vse(m, t.porog, { kto: s.kto!, ...(s.derevnya ? { derevnya: s.derevnya } : {}) }));
// Кому о чём говорить: темы — от тяжёлой к лёгкой; говорит первый по сфере, кто сидит и ещё не сказал. У советника — одна реплика.
export function ktoOChyom(m: Marka): { t: VoiceTopic; s: Seat; govorit: PersonId }[] {
  const poTyazhesti = (id: string): number => { const i = VOICE_ORDER.indexOf(id); return i < 0 ? VOICE_ORDER.length : i; };
  const out: { t: VoiceTopic; s: Seat; govorit: PersonId }[] = [], sideli = sidyat(m);
  for (const t of [...VOICE_TOPICS].sort((a, b) => poTyazhesti(a.id) - poTyazhesti(b.id))) {
    const khozyain = t.sfera.flatMap((post) => sideli.filter((x) => x.s.post === post)).find((x) => !out.some((y) => y.s === x.s) && sozrela(m, t, x.s));
    if (khozyain) out.push({ t, s: khozyain.s, govorit: khozyain.govorit });
  }
  return out;
}

// ---------- позиция — по карточке-анонсу (golosa.md, 1.3) ----------
// Решает ли советник карточку сам: он на её ролях среди решающих; у дела стола — хозяин права на такое дело.
function reshaetSam(s: Seat, card: DeckCard): { da: boolean; pravo?: PravoDef } {
  const d = cardDecider(card), slot = C3_POSTS[s.post], id = pravoKartochki(card), pravo = id ? pravoDef(id) : undefined;
  if (d.kto === "roli") return { da: d.slots.includes(slot) };
  return { da: !!pravo && (pravo.kazhdyy ? card.who.some((w) => w.slot === slot) : pravo.chyo.includes(s.post)), ...(pravo ? { pravo } : {}) };
}
const luchshiy = (list: Otsenka[]): Otsenka => list.reduce((a, b) => (b.tyaga > a.tyaga ? b : a));
const norm = (s: string): string => s.toLowerCase().replace(/ё/g, "е").replace(/[«»"“”.,!?—-]/g, " ").replace(/\s+/g, " ").trim();
// Строка «предлагает» к варианту карточки: слова голосов называют вариант коротко — «урезать челяди», «занять у соседа».
const strokaVarianta = (stroki: VoiceLine[], card: DeckCard, o: Otsenka): VoiceLine | undefined => {
  const svoi = stroki.filter((l) => l.card === card.id), variant = norm(o.variant.text);
  return svoi.find((l) => !!l.variant && norm(l.variant).split(" ").every((w) => variant.includes(w.slice(0, Math.max(3, w.length - 2))))) ?? svoi.find((l) => !l.variant);
};
const CHERTA_SPRASHIVAET = "privyk_podchinyatsya", CHERTA_NE_SPRASHIVAET = "shapku_ne_lomaet";
interface Pozitsiya { poz: VoicePos; card?: DeckCard; o?: Otsenka; stroka?: VoiceLine; pravo?: PravoDef; povod?: PovodVoprosa }
// Чужое право (И37в2): вариант трогает то, что по рамке за другим советником — или ни за кем: тогда это решает Сенешаль. О своём праве хозяин не спрашивает.
function chuzhoePravo(s: Seat, card: DeckCard, i: number): PravoDef | undefined {
  const id = vtoroePravo(card, i), pravo = id ? pravoDef(id) : undefined;
  return pravo && !pravo.kazhdyy && !pravo.chyo.includes(s.post) ? pravo : undefined;
}
// Право должности — первое в словаре прав, что за ней: о нём спрашивает тот, кто по характеру несёт крупное Сенешалю, когда у карточки своего права нет.
const pravoDolzhnosti = (s: Seat): PravoDef => PRAVA.find((p) => p.chyo.includes(s.post)) ?? pravoDef("traty");
// О том же деле советник не спрашивает снова, пока ответ свеж: marka.voprosPravaPovtor месяцев.
function uzheSprashival(m: Marka, kto: PersonId, card: DeckCard): boolean {
  const nomerMesyatsa = (k: Kogda): number => k.god * MESYATSEV + k.mesyats, seychas = nomerMesyatsa(m.vremya);
  return m.zhurnal.some((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === "vopros_prava" && z.metki.includes(card.id) && !!z.kto["советник"]?.includes(kto)
    && seychas - nomerMesyatsa(z.kogda) < B.marka.voprosPravaPovtor);
}
// Рамка уже ответила этому советнику по роду дел (И37в4): ответом на вопрос права, правкой права — или наказом, который говорит об этом варианте: за него или против.
function ramkaOtvetila(m: Marka, kto: PersonId, pravo: PravoDef, o: Otsenka, card: DeckCard): boolean {
  if (m.ramka.otvetila?.some((x) => x.pravo === pravo.id && (!x.kto || x.kto === kto))) return true;
  const nakaz = m.ramka.nakazy.find((x) => x.komu === kto), def = nakaz ? NAKAZY.find((x) => x.id === nakaz.nakaz) : undefined;
  return !!def && (protivNakaza(def, o.variant, { card }) || poNakazu(def, o.variant));
}
function pozitsiya(m: Marka, t: VoiceTopic, s: Seat, kto: PersonId): Pozitsiya {
  const por = portretOf(m, kto), bias = por.voice.bias, signs = razvernut(m, kto).signs;
  for (const id of t.anons) {
    const card = cardById(id), r = reshaetSam(s, card);
    if (!r.da || !card.variants.length) continue;
    const o = luchshiy(otsenit(m, kto, card, { card }));
    // его вариант выходит за его право или стоит крупной траты — просит; иначе говорит, что сделает сам
    // право, за которое вариант выходит: право на такое дело — или право трат, когда трата крупная
    const poPravu = !!r.pravo && nesyotNaStol(m, r.pravo, o, card), zaPravom = poPravu || trataNaStol(m, o), stroka = strokaVarianta(t.stroki.predlagaet, card, o);
    if (!uzheSprashival(m, s.kto!, card)) {
      if (zaPravom) return { poz: "prosit", card, o, pravo: poPravu ? r.pravo! : pravoDef("traty"), povod: "za_pravom" };
      // дело задевает чужое право: его вариант трогает то, что по рамке за другим советником (И37в2)
      const chuzhoe = chuzhoePravo(s, card, o.i);
      if (chuzhoe) return { poz: "prosit", card, o, pravo: chuzhoe, povod: "chuzhoe" };
      // характер: кто привык подчиняться или осторожен, спрашивает о крупном и в своём праве; смелый и вольный — нет
      // спрашивает тот, у кого черта «Привык подчиняться», и заметно несмелый; один полюс порядка — не повод; «Шапку не ломает» не спрашивает никогда (И37в3)
      const cherty = razvernut(m, kto).traits.map((x) => x.id), poslushen = cherty.includes(CHERTA_SPRASHIVAET) || isNotable(Math.max(0, -signs.smelost));
      const volen = cherty.includes(CHERTA_NE_SPRASHIVAET) || isNotable(Math.max(0, signs.smelost)) || isNotable(Math.max(0, -signs.poryadok));
      if (krupnoe(o.variant.outcome) && poslushen && !volen) return { poz: "prosit", card, o, pravo: r.pravo ?? pravoDolzhnosti(s), povod: "kharakter" };
      // первое крупное дело своего рода (И37в4): совет новый — пока рамка по этому роду ему не ответила, советник спрашивает, как Сенешаль на такое смотрит
      const rod = r.pravo ?? pravoDolzhnosti(s);
      if (krupnoe(o.variant.outcome) && !cherty.includes(CHERTA_NE_SPRASHIVAET) && !ramkaOtvetila(m, s.kto!, rod, o, card)) return { poz: "prosit", card, o, pravo: rod, povod: "pervoe" };
    }
    if (stroka) return { poz: "predlagaet", card, o, stroka };
  }
  // своей карточки нет: успокаивает смелый, вольный, тот, кто преуменьшает, приукрашивает — и тот, кто знает больше, чем говорит: прячет или спрятал запас
  const pryachet = bias === "pryachet" || m.khozyaystvo.spryatano.some((x) => x.kem === kto);
  const spokoen = pryachet || bias === "preumenshaet" || bias === "priukrashivaet" || (bias !== "sgushchaet" && (isNotable(Math.max(0, signs.smelost)) || isNotable(Math.max(0, -signs.poryadok))));
  return { poz: spokoen ? "uspokaivaet" : "trevozhitsya" };
}

// ---------- слоты (golosa.md, 1.6) ----------
// Что подставить в слот; undefined — подставить нечего: строка с таким слотом не годится.
function sloty(m: Marka, t: VoiceTopic, s: Seat, kto: PersonId, sdvig: number): Record<string, string | undefined> {
  const derevnya: Derevnya = s.derevnya ?? [...DEREVNI].sort((a, b) => Number(m.kromka.ukrytie[a] !== "net") - Number(m.kromka.ukrytie[b] !== "net"))[0], d = VOICE_DEREVNI[derevnya];
  const ukhodit = m.niti.find((n) => n.nit === "uyti" && n.idyot && chelovek(m, n.u).gde === derevnya && zhiv(chelovek(m, n.u)));
  const dvor = ukhodit ? chelovek(m, ukhodit.u) : undefined, lgota = dvor?.dvor ? dvorById(m, dvor.dvor).lgotaDo : undefined;
  const prichina = m.kromka.natisk >= STATE_WORDS.natisk.indexOf("зверь у сёл") ? "zver" : m.kromka.ukrytie[derevnya] === "net" ? "negde" : lgota !== undefined && lgota <= m.vremya.god ? "lgota" : "slukh";
  const PRICHINY: Record<string, string> = { zver: "зверь", negde: "негде спрятаться", lgota: "льгота вышла", slukh: "слух о земле" };
  const skolko = (n: number): string => { const i = VOICE_COUNTS.findIndex((_, j) => n <= VOICE_COUNTS_DO[j]); return VOICE_COUNTS[Math.max(0, Math.min(VOICE_COUNTS.length - 1, (i < 0 ? VOICE_COUNTS.length - 1 : i) + sdvig))]; };
  const zheton = m.zhetony.filter((z) => zhetonLezhit(z) && srokBlizko(m, z)).sort((a, b) => Number(b.sostoyanie === "ugroza") - Number(a.sostoyanie === "ugroza"))[0];
  const skupshchik = zdes(m).find((p) => p.sluzhba === "скупщик"), starosta = m.sovet.find((x) => x.post === "starosta" && x.kto && x.kto !== kto)?.kto, sopernik = sopernikOf(m, kto);
  const vygorazhivaet = portretOf(m, kto).voice.bias === "vygorazhivaet";
  return {
    "деревня": d.im, "деревни": d.rod, "двор": dvor ? (vygorazhivaet ? "один двор" : dvor.imya) : undefined,
    "причина": VOICE_REASONS.find((r) => r.prichina === PRICHINY[prichina])?.fraza,
    "сколько": skolko(t.id === "konnykh_menshe" ? smotr(m).nadoKonnykh : VOICE_COUNTS_DO[3]),
    "работа": Object.values(m.mesta).flatMap((x) => x.raboty).map((x) => workDef(x.id).name)[0], "жетон": zheton?.chto, "срок": zheton ? srokText(m, zheton) : undefined, "обещание": zheton?.chto,
    "сторона": zheton ? VOICE_KOMU[tokenDef(zheton.vid).komuText] : undefined,
    "скупщик": skupshchik?.imya, "староста": starosta ? chelovek(m, starosta).imya : undefined, "соперник": sopernik ? chelovek(m, sopernik).imya : undefined,
    "товар": "мёд", "примета": VOICE_OMENS.find((x) => !x.pozzhe)?.fraza,
  };
}
// Подставить слоты; null — в строке есть слот, который подставить нечем. Слот в начале предложения — с большой буквы.
function podstavit(text: string, znacheniya: Record<string, string | undefined>): string | null {
  if (voiceSlots(text).some((x) => znacheniya[x] === undefined)) return null;
  return text.replace(/\{([^}]+)\}/g, (_, slot: string, gde: number) => (gde === 0 || /[.!?]\s+$/.test(text.slice(0, gde)) ? sBolshoy(znacheniya[slot]!) : znacheniya[slot]!));
}

// ---------- голос (golosa.md, 1.4–1.5) ----------
const POLE_ID = (p: ReturnType<typeof polesOf>[number]): PoleKey => `${p.rule.sign}${p.rule.plus ? "+" : "-"}` as PoleKey;
const godna = (r: VoiceFrame, poz: VoicePos): boolean => (!r.k || r.k.includes(poz)) && !r.krome?.includes(poz);
const ramkiPolyusa = (pole: PoleKey): VoiceFrame[] => VOICE_FRAMES.find((x) => x.pole === pole)?.ramki ?? [];
// Любимая присказка — одна рамка сильнейшего полюса: выбирается по зерну человека, один раз; сменился сильнейший полюс — меняется и она.
export function priskazkaOf(m: Marka, id: PersonId): { pole: PoleKey; text: string } | undefined {
  const p = chelovek(m, id), silneyshiy = polesOf(razvernut(m, id).signs)[0], pole = silneyshiy ? POLE_ID(silneyshiy) : undefined, ramki = pole ? ramkiPolyusa(pole) : [];
  if (!pole || !ramki.length) { delete p.priskazka; return undefined; }
  if (p.priskazka?.pole !== pole) p.priskazka = { pole, text: new Rng(`${p.zerno}/присказка/${pole}`).pick(ramki).text };
  return p.priskazka;
}
// Пристрастие тронуло тему: есть что сгустить, преуменьшить, приукрасить, спрятать, свалить на соперника или объяснить приметой.
function tronulo(bias: Bias, t: VoiceTopic, poz: VoicePos, znacheniya: Record<string, string | undefined>): boolean {
  const beda = VOICE_BEDY.includes(t.id);
  if (bias === "sgushchaet" || bias === "znameniya") return beda && poz !== "uspokaivaet";
  if (bias === "preumenshaet" || bias === "pryachet") return poz === "uspokaivaet";
  if (bias === "priukrashivaet") return poz === "predlagaet";
  if (bias === "chernit") return beda && !!znacheniya["соперник"];
  return bias === "vygorazhivaet" && beda && poz !== "predlagaet";
}

// ---------- собрать реплику (golosa.md, 1.1) ----------
export function replika(m: Marka, t: VoiceTopic, s: Seat, govorit: PersonId): Omit<Replika, "zapis"> {
  const kto = s.kto!, rng = ryad(m, `реплика/${kto}/${t.id}`), por = portretOf(m, govorit), bias = por.voice.bias, signs = razvernut(m, govorit).signs, zh = !!chelovek(m, govorit).zh;
  const p = pozitsiya(m, t, s, govorit), znacheniya = sloty(m, t, s, govorit, bias === "sgushchaet" ? 1 : bias === "preumenshaet" ? -1 : 0);
  const stroka = (poz: VoicePos, tolko?: VoiceLine): string | undefined => {
    // строку «вели старосте» староста о себе не говорит (neSam): названная строка не его — берётся другая той же позиции
    const svoya = (l: VoiceLine): boolean => !l.neSam?.includes(s.post);
    const godnye = (tolko && svoya(tolko) ? [tolko] : t.stroki[poz].filter(svoya)).map((l) => podstavit(l.text, znacheniya)).filter((x): x is string => x !== null);
    return godnye.length ? rng.pick(godnye) : undefined;
  };
  const glavnaya = stroka(p.poz, p.stroka);
  const obshchee = { kto, govorit, tema: t.id, poz: p.poz, ...(p.card ? { card: p.card.id } : {}), ...(p.o ? { variant: p.o.i } : {}), ...(p.poz === "prosit" && p.pravo ? { pravo: p.pravo.id, povod: p.povod ?? "za_pravom" } : {}) };
  // строк к теме нет — название темы
  if (!glavnaya) return { ...obshchee, text: t.name, bezStrok: true };
  // две строки — у прямых и общительных: сначала что случилось, потом что делать
  const mnogoslovny = isNotable(Math.max(0, signs.chestnost)) || isNotable(Math.max(0, signs.obshchitelnost));
  const pervaya = mnogoslovny && (p.poz === "predlagaet" || p.poz === "prosit") ? stroka("trevozhitsya") : undefined;
  let text = poRoduGovoryashchego([pervaya, glavnaya].filter(Boolean).join(". "), zh), zachin = "", kontsovka = "";
  const out: Omit<Replika, "zapis"> = { ...obshchee, text, ...(pervaya ? { dveStroki: true as const } : {}) };
  if (rng.chance(B.marka.golosRamka)) {
    const vstavki = bias !== "bez" && tronulo(bias, t, p.poz, znacheniya) ? VOICE_BIAS.find((x) => x.bias === bias)?.vstavki.map((x) => podstavit(x, znacheniya)).filter((x): x is string => x !== null) ?? [] : [];
    if (vstavki.length) { kontsovka = rng.pick(vstavki); out.vstavka = bias; } else {
      // рамка — по манере одного из двух сильнейших полюсов: тот, что посильнее и у которого есть рамка к этой позиции; ту же рамку два собрания подряд не говорят
      const proshlaya = m.ritm.ramki?.[govorit], lyubimaya = priskazkaOf(m, govorit);
      for (const pole of polesOf(signs).slice(0, 2).map(POLE_ID)) {
        const ramki = ramkiPolyusa(pole).filter((r) => godna(r, p.poz) && r.text !== proshlaya);
        if (!ramki.length) continue;
        const svoya = lyubimaya?.pole === pole && rng.chance(B.marka.golosPriskazka) ? ramki.find((r) => r.text === lyubimaya.text) : undefined, r = svoya ?? rng.pick(ramki);
        if (r.gde === "zachin") zachin = r.text; else kontsovka = r.text;
        out.ramka = { pole, gde: r.gde, ...(svoya ? { priskazka: true as const } : {}) };
        (m.ritm.ramki ??= {})[govorit] = r.text;
        // зачин и концовка разом — редко
        const vtoraya = rng.chance(B.marka.golosObe) ? ramkiPolyusa(pole).find((x) => godna(x, p.poz) && x.gde !== r.gde) : undefined;
        if (vtoraya) { if (vtoraya.gde === "zachin") zachin = vtoraya.text; else kontsovka = vtoraya.text; }
        break;
      }
    }
  } else if (m.ritm.ramki?.[govorit]) delete m.ritm.ramki[govorit];
  // после зачина с двоеточием строка идёт с малой буквы — кроме строки, что начинается с имени из слота
  const sImeni = Object.values(znacheniya).some((x) => !!x && text.startsWith(sBolshoy(x)) && x !== sMaloy(x));
  if (zachin) text = `${poRoduGovoryashchego(zachin, zh)} ${zachin.trimEnd().endsWith(":") && !sImeni ? sMaloy(text) : text}`;
  if (kontsovka) text = `${text.replace(/[.…]+$/, "")}. ${poRoduGovoryashchego(kontsovka, zh).replace(/^…\s*/, "")}`;
  out.text = /[.!?»]$/.test(text) ? text : `${text}.`;
  return out;
}

// ---------- слово советников ----------
// Каждый, кому есть что сказать, говорит одну реплику; она ложится в журнал «на виду» и зовёт карточки-анонсы: о чём сказали, созреет в месяце.
export function slovoSovetnikov(m: Marka): Replika[] {
  return ktoOChyom(m).map(({ t, s, govorit }) => {
    const r = replika(m, t, s, govorit), kto = s.kto!;
    const zapis = zapisat(m, {
      chto: { rod: "bez_kartochki", vid: "replika" }, text: `${postSlovo(m, s)} ${chelovek(m, kto).imya}${govorit !== kto ? ` — за ${chelovek(m, kto).zh ? "неё" : "него"} ${chelovek(m, govorit).imya}` : ""}: «${r.text}»`,
      kto: { "говорит": [govorit] }, reshal: { kto: "nikto" }, vidimost: "na_vidu", gde: "zamok", metki: ["собрание", t.id],
    });
    for (const card of t.anons) pozvat(m, card, zapis, {});
    m.ritm.temy[t.id] = { ...m.vremya };
    return { ...r, zapis };
  });
}
// Вопросы права (24.3): советник просит, потому что его вариант выходит за его право, — дело, которое по рамке не целиком его.
export const voprosyPrava = (repliki: Replika[]): Replika[] => repliki.filter((r) => r.poz === "prosit" && !!r.pravo && !!r.card && r.variant !== undefined);

// ---------- вопрос права (24.3) ----------
// Советник приходит с делом, которое по рамке не целиком его. Ответов четыре: делай — разрешение на это дело; не делай — запрет: сделать против держит «правило»;
// покажи прежде — право по этому роду дел становится «крупное — ко мне»; сам займусь — дело пойдёт к Сенешалю, когда созреет.
export type OtvetPrava = "delay" | "ne_delay" | "pokazhi" | "sam";
export const OTVETY_PRAVA: Record<OtvetPrava, string> = { delay: "делай", ne_delay: "не делай", pokazhi: "покажи прежде, чем сделаешь", sam: "сам займусь" };
export interface VoprosPrava { kto: PersonId; card: DeckCard; variant: number; pravo: PravoDef; otsenki: Otsenka[]; povod?: PovodVoprosa }
export interface OtvetNaVopros { v: VoprosPrava; otvet: OtvetPrava; zapis: Ref }
// Почему спрашивает — словами для строки собрания: чужое право названо, характер — «о крупном».
const povodText = (v: VoprosPrava): string =>
  v.povod === "chuzhoe" ? ` — задевает право «${v.pravo.name}» (${v.pravo.chyo.length ? v.pravo.chyoText : "ничьё"})` : v.povod === "kharakter" ? " — дело крупное, без слова Сенешаля не берётся"
    : v.povod === "pervoe" ? ` — первое такое дело: как Сенешаль смотрит на «${v.pravo.name}»` : "";
export function otvetitNaVopros(m: Marka, v: VoprosPrava, otvet: OtvetPrava): OtvetNaVopros {
  const variant = v.card.variants[v.variant].text, kto = v.kto, stroki: { stroka: number; text: string }[] = [];
  const zapis = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: "vopros_prava" }, kto: { "советник": [kto] }, reshal: { kto: "igrok" }, vidimost: "na_vidu", gde: "zamok",
    metki: ["вопрос права", v.card.id, ...(v.povod ? [POVODY_VOPROSA[v.povod]] : [])],
    text: `вопрос права: ${chelovek(m, kto).imya} — «${v.card.name}», хочет «${variant}»${povodText(v)}. Сенешаль: ${OTVETY_PRAVA[otvet]}`,
  });
  if (otvet === "delay") { (m.ramka.razresheno ??= []).push({ kto, card: v.card.id, s: zapis }); stroki.push({ stroka: 12, text: "Сенешаль позволил: это дело советник решит сам; пойдёт плохо — вина пополам" }); }
  if (otvet === "ne_delay") { (m.ramka.zaprety ??= []).push({ kto, card: v.card.id, variant: v.variant, s: zapis }); stroki.push({ stroka: 12, text: `запрет: «${variant}» держит правило` }); }
  if (otvet === "pokazhi" && m.ramka.prava[v.pravo.id] === "sam") { m.ramka.prava[v.pravo.id] = "krupnoe"; stroki.push({ stroka: 12, text: `право «${v.pravo.name}» — «крупное — ко мне»` }); }
  if (otvet === "sam") {
    (m.ramka.koMne ??= []).push({ card: v.card.id, s: zapis });
    stroki.push({ stroka: 12, text: "Сенешаль взял дело на себя: созреет — ляжет к нему" });
    if (v.card.kind === "epizod" && v.card.delo) { m.seneschal.plan.push({ dekada: 0, delo: v.card.delo, iz: zapis }); stroki.push({ stroka: 25, text: "дело встанет в план" }); }
  }
  // любой ответ — ответ рамки по этому роду дел этому советнику: о первом крупном деле рода он больше не спросит (И37в4)
  (m.ramka.otvetila ??= []).push({ pravo: v.pravo.id, kto, s: zapis });
  m.zhurnal.at(-1)!.izmenilos.push(...stroki);
  return { v, otvet, zapis };
}

