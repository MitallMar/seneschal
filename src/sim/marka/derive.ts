// Что выводится из описи, а не хранится (задача И36): слово деревни, хлеб и сено словом, руки, счёт смотра, вехи испытания, дорожка года, слава фразой.
// Примерка жетона к состоянию, доход мест и прогноз к сроку — в dokhod.ts (И37г1).
// Замысел — docs/design/svyazi.md: 3 (строка 5), 31–32, 35.3, 40.4, 42, 44.1. Пороги слов — ручки раздела marka; здесь только чтение состояния.
import type { C3Post } from "../../data/deck";
import { C3_POSTS, DOLZHNOSTI_PO_RODU } from "../../data/deck";
import { STATE_WORDS } from "../../data/conditions";
import { GOD, KALENDAR, NOV, STOYLO, STRADA, srokMesyats, type Pora } from "../../data/marka/calendar";
import type { Derevnya } from "../../data/marka/people";
import { FAME } from "../../data/marka/sides";
import { TOKEN_STATES } from "../../data/marka/tokens";
import { PLACE_STEPS } from "../../data/marka/places";
import { BALANCE as B } from "../balance";
import type { GdeDvor } from "../../data/marka/davleniya";
import { Rng } from "../rng";
import {
  DEKAD, MESYATSEV, OTREZKOV, chelovek, poraOf, schyotKogda, vozrast, zdes, zhiv, type Dvor, type Kogda, type Marka, type Person, type Seat, type Spryatano, type Zapas,
  type Zheton,
} from "./state";

// ---------- календарь ----------
export const poraSeychas = (m: Marka): Pora => poraOf(m.vremya);
const poraOt = (mesyats: number, i: number): Pora => GOD[(mesyats - 1 + i) % MESYATSEV];
// Сколько месяцев кормить запасом, считая нынешний: до нови — пока не придёт жатва; идёт жатва — до следующей. mesyats — считать от этого месяца года (прогноз).
export function mesyatsevDoNovi(m: Marka, mesyats = m.vremya.mesyats): number {
  let i = poraOt(mesyats, 0) === NOV ? 1 : 0;
  while (poraOt(mesyats, i) !== NOV) i++;
  return i;
}
// До травы: сколько стойловых месяцев осталось; скот на траве — вся будущая зима.
export function mesyatsevDoTravy(m: Marka, mesyats = m.vremya.mesyats): number {
  if (!STOYLO.includes(poraOt(mesyats, 0))) return GOD.filter((p) => STOYLO.includes(p)).length;
  let i = 0;
  while (STOYLO.includes(poraOt(mesyats, i)) && i < MESYATSEV) i++;
  return i;
}
// Год и месяц, в который выходит срок жетона, — по его слову: «к поре» — первый месяц поры, «до поры» — месяц перед ней, без предлога — последний (svyazi.md, 31).
export function srokZhetona(z: Zheton): { god: number; mesyats: number } {
  const s = srokMesyats(z.srok.pora, z.srok.kak);
  return { god: z.srok.god + s.god, mesyats: s.mesyats };
}
// Через сколько месяцев срок жетона: ноль — в этом месяце, меньше нуля — срок прошёл.
export const mesyatsevDoSroka = (m: Marka, z: Zheton): number => { const s = srokZhetona(z); return (s.god - m.vremya.god) * MESYATSEV + s.mesyats - m.vremya.mesyats; };
export const zhetonLezhit = (z: Zheton): boolean => z.sostoyanie === "lezhit" || z.sostoyanie === "ugroza" || z.sostoyanie === "sdvinut";
// Состояние жетона словом: лежащий с пометой «впритык» — так и зовётся; закрытый с малой недоимкой — «недоимка в книгу» (И37г1а).
export const sostoyanieSlovo = (z: Zheton): string => (z.nedoimka ? "недоимка в книгу" : z.vprityk && z.sostoyanie !== "ugroza" ? "впритык" : TOKEN_STATES[z.sostoyanie]);
// Срок близко: в этом месяце или в следующем, а жетон ещё лежит.
export const srokBlizko = (m: Marka, z: Zheton): boolean => zhetonLezhit(z) && mesyatsevDoSroka(m, z) <= 1;

// ---------- дворы и деревни ----------
const vDome = (m: Marka, d: Dvor): Person[] => d.lyudi.map((id) => chelovek(m, id)).filter(zhiv);
export const rabotnik = (m: Marka, p: Person): boolean => vozrast(m, p) >= B.marka.rabotnikOt && vozrast(m, p) <= B.marka.rabotnikDo && p.zdorovye.state === "ok";
export const rtyDvora = (m: Marka, d: Dvor): number => vDome(m, d).length;
export const rukiDvora = (m: Marka, d: Dvor): number => vDome(m, d).filter((p) => rabotnik(m, p)).length;
export const zhiloy = (d: Dvor): boolean => !d.pust && d.slovo !== "ushyol";
export const zhilyeDvory = (m: Marka, derevnya?: Derevnya): Dvor[] => m.dvory.filter((d) => zhiloy(d) && (!derevnya || d.derevnya === derevnya));
export const naLgote = (m: Marka, d: Dvor): boolean => d.lgotaDo !== undefined && d.lgotaDo > m.vremya.god;
// Пустые избы (naselenie.md, 1.4): двор ушёл, изба осталась владетелю — пока её не занял новый двор.
export const pustyeIzby = (m: Marka, derevnya?: Derevnya): Dvor[] => m.dvory.filter((d) => (d.pust || d.slovo === "ushyol") && !d.zanyal && (!derevnya || d.derevnya === derevnya));
// Земля под новый двор (naselenie.md, 2.4): пока жилых дворов меньше, чем кормит земля двух деревень; дальше — выселок.
export const estZemlya = (m: Marka): boolean => zhilyeDvory(m).length < B.marka.dvoryZemli;
// Где двор стоит — у реки, на краю или в середине (И37г2): выводится из семени партии и двора, не хранится. У реки — только в нижней деревне, у брода.
export function gdeStoit(m: Marka, d: Dvor): GdeDvor {
  const r = new Rng(`${m.semya}/двор стоит/${d.id}`).next(), uReki = d.derevnya === "nizhnyaya" ? B.marka.dvorURekiDolya : 0;
  return r < uReki ? "u_reki" : r < uReki + B.marka.dvorNaKrayuDolya ? "na_krayu" : "v_seredine";
}
// Двор снялся недавно: меньше месяца назад.
const ushyolNedavno = (m: Marka, d: Dvor): boolean => !!d.ushyol && schyotKogda(m.vremya) - schyotKogda(d.ushyol) < DEKAD * OTREZKOV;
// Слово деревни — номер слова в STATE_WORDS.derevnya: сводка по её дворам (naselenie.md, 1.2). Уходят — хоть один двор ушёл за последний месяц.
export function slovoDerevni(m: Marka, derevnya: Derevnya): number {
  const svoi = m.dvory.filter((d) => d.derevnya === derevnya), vse = svoi.filter((d) => !d.pust), n = Math.max(1, vse.length);
  const dolya = (slova: Dvor["slovo"][]) => vse.filter((d) => slova.includes(d.slovo)).length / n;
  if (vse.some((d) => d.slovo === "ushyol") || svoi.some((d) => ushyolNedavno(m, d))) return 3;
  if (dolya(["sobiraetsya"]) >= B.marka.derevnyaSobirayutsya) return 2;
  return dolya(["vorchit", "sobiraetsya"]) >= B.marka.derevnyaVorchat ? 1 : 0;
}
export const slovoDerevniText = (m: Marka, derevnya: Derevnya): string => STATE_WORDS.derevnya[slovoDerevni(m, derevnya)];
// Руки, занятые до срока (поле исхода «руки») и на работах места: чьи — деревни, служилых или челяди. naMesyats — сколько из них ещё будет занято в том месяце.
export function rukiZanyato(m: Marka, chyi: Derevnya | "sluzhilye" | "chelyad", naMesyats?: { god: number; mesyats: number }): number {
  const kogda = naMesyats ? schyotKogda({ ...naMesyats, dekada: 1, otrezok: 1 }) : schyotKogda(m.vremya);
  const poIskhodam = (m.rukiZanyaty ?? []).filter((r) => r.chyi === chyi && schyotKogda(r.do) > kogda).reduce((a, r) => a + r.skolko, 0);
  // работы считаются только сейчас: вперёд очередь работ не загадывает
  // у работы в несколько рук — деревень и челяди — счёт свой у каждого (И37г1з)
  const ruk = (r: Marka["mesta"]["zamok"]["raboty"][number]): number => (r.rukPo ? (chyi === "sluzhilye" ? 0 : r.rukPo[chyi] ?? 0) : (r.derevnya ?? "chelyad") === chyi ? r.ruk ?? 0 : 0);
  const naRabotakh = naMesyats ? 0 : Object.values(m.mesta).flatMap((x) => x.raboty).reduce((a, r) => a + ruk(r), 0);
  return poIskhodam + naRabotakh;
}
// Руки деревни: работники её дворов за вычетом своих полей — в страду свободных почти нет (svyazi.md, 40.4). Слово — номер в STATE_WORDS.ruki.
// Из свободных вычитаются занятые — исходом карточки и работами (И37г1); nekhvatka — на сколько занятых больше, чем было свободных: эти руки сняты со своих полей.
// naMesyats — прогноз на месяц вперёд: доля свободных — по его поре, заняты — те, кого не отпустят к тому времени.
export function rukiDerevni(m: Marka, derevnya: Derevnya, naMesyats?: { god: number; mesyats: number }): { vsego: number; svobodnykh: number; slovo: number; nekhvatka: number } {
  const vsego = zhilyeDvory(m, derevnya).reduce((s, d) => s + rukiDvora(m, d), 0), pora = naMesyats ? GOD[naMesyats.mesyats - 1] : poraSeychas(m);
  // крепкая пашня просит больше рук в сев и жатву (И37г1ж): земли больше — больше пахать и жать; эти руки заняты своим полем
  const pashnya = m.mesta.pashnya.stupen === "krepko" && (pora === "sev" || pora === "zhatva") ? B.marka.pashnyaKrepkoRuk : 0;
  // твёрдая рука (likho.md, 7): руки деревни уходят в дозоры (И37г2)
  const dozory = m.likho.ruka === "tvyordaya" ? B.marka.rukaTvyordayaRuk : 0;
  const bylo = Math.round(vsego * (STRADA.includes(pora) ? B.marka.rukiVStradu : B.marka.rukiVneStrady)), zanyato = rukiZanyato(m, derevnya, naMesyats) + pashnya + dozory;
  const svobodnykh = Math.max(0, bylo - zanyato);
  return { vsego, svobodnykh, slovo: svobodnykh >= B.marka.rukiEst ? 0 : svobodnykh >= B.marka.rukiVprityk ? 1 : 2, nekhvatka: Math.max(0, zanyato - bylo) };
}
// Руки замка: челядь, свободная для работ владения, — доля работников замка без служилых и воспитанников (40.4).
export function rukiZamka(m: Marka): number {
  const chelyad = zdes(m).filter((p) => p.gde === "zamok" && rabotnik(m, p) && p.sluzhba !== "служилый" && p.sluzhba !== "воспитанник" && p.id !== m.seneschal.kto && !m.sovet.some((s) => s.kto === p.id));
  return Math.max(0, Math.round(chelyad.length * B.marka.rukiZamkaDolya) - rukiZanyato(m, "chelyad"));
}
export const rukiText = (m: Marka, derevnya: Derevnya): string => STATE_WORDS.ruki[rukiDerevni(m, derevnya).slovo];

// ---------- хозяйство замка ----------
export const edokiZamka = (m: Marka): Person[] => zdes(m).filter((p) => p.gde === "zamok");
// Коней выгнали на выгон до срока (178, И37ж) — сено ест одна скотина.
export const golovZamka = (m: Marka): number =>
  B.marka.skotZamka + (m.khozyaystvo.skot?.vygon ? 0 : B.marka.koniZamka + zdes(m).filter((p) => p.gde === "zamok" && p.kon).length);
export const raskhod = (m: Marka, chto: "khleb" | "seno"): number => (chto === "khleb" ? edokiZamka(m).length * B.marka.khlebNaEdoka : golovZamka(m) * B.marka.senoNaGolovu);
// Сколько нужно до нови (хлеб) или до травы (сено): расход в месяц на число месяцев. mesyats — нужда, считая от этого месяца года (прогноз).
export const nuzhda = (m: Marka, chto: "khleb" | "seno", mesyats = m.vremya.mesyats): number =>
  raskhod(m, chto) * (chto === "khleb" ? mesyatsevDoNovi(m, mesyats) : mesyatsevDoTravy(m, mesyats));
// Нужда сейчас — до ближайшей травы и ближайшей нови (И37ж): расход этого месяца уже записан — считается со следующего; скот на траве — сена не нужно:
// в пору выгона слово о сене не тревожит. По ней говорят слово о запасе и ключник несёт дело о сене.
export function nuzhdaSeychas(m: Marka, chto: "khleb" | "seno"): number {
  const z = m.khozyaystvo.zapisano, zapisano = !!z && z.god === m.vremya.god && z.mesyats === m.vremya.mesyats, mesyats = ((m.vremya.mesyats - 1 + (zapisano ? 1 : 0)) % MESYATSEV) + 1;
  if (chto === "seno") return STOYLO.includes(GOD[mesyats - 1]) ? raskhod(m, chto) * mesyatsevDoTravy(m, mesyats) : 0;
  return raskhod(m, chto) * mesyatsevDoNovi(m, mesyats);
}
const spryatano = (m: Marka, chto: Zapas, kto: (s: Spryatano) => boolean): number => m.khozyaystvo.spryatano.filter((s) => s.chto === chto && kto(s)).reduce((a, s) => a + s.skolko, 0);
// Запас по докладу — правда минус то, что спрятали от Сенешаля; по книге — минус и то, о чём умолчал он сам.
export const poDokladu = (m: Marka, chto: Zapas): number => m.khozyaystvo[chto] - spryatano(m, chto, (s) => s.kem !== m.seneschal.kto);
export const poKnige = (m: Marka, chto: Zapas): number => m.khozyaystvo[chto] - spryatano(m, chto, () => true);
// Слово запаса считается вперёд: запас делится на нужду. Номер слова в STATE_WORDS.zapas: хватит, впритык, не хватит. dokladom — как видит игрок.
export function zapasSlovo(m: Marka, chto: "khleb" | "seno", dokladom = false): number {
  return slovoPoZapasu(m, chto, dokladom ? poDokladu(m, chto) : m.khozyaystvo[chto]);
}
// То же слово для названного запаса: каким его назвал ключник (И37г1).
export function slovoPoZapasu(m: Marka, chto: "khleb" | "seno", est: number): number {
  const nado = nuzhdaSeychas(m, chto), dolya = nado > 0 ? est / nado : Infinity;
  return dolya >= B.marka.slovoKhvatit ? 0 : dolya >= B.marka.slovoVprityk ? 1 : 2;
}
export const zapasText = (m: Marka, chto: "khleb" | "seno", dokladom = false): string => STATE_WORDS.zapas[zapasSlovo(m, chto, dokladom)];
// Цена единицы запаса в монетах — по ценам лора: пуд ржи и воска — середина «от» и «до»; сено — воз.
export const tsena = (chto: Zapas): number => {
  const M = B.marka;
  if (chto === "khleb") return (M.pudRzhiMedyakovOt + M.pudRzhiMedyakovDo) / 2 / M.medyakovVMonete;
  if (chto === "vosk") return (M.pudVoskaOt + M.pudVoskaDo) / 2;
  return chto === "myod" ? M.pudMyoda : chto === "shkury" ? M.shkura : chto === "lesnoe" ? M.vozLesnogo : chto === "seno" ? M.vozSena : 1;
};
// Добро к торгу в монетах — по ценам лора: мёд, воск, шкуры, лесное добро. zapas — считать не нынешний запас, а этот (прогноз).
export const DOBRO_K_TORGU: Zapas[] = ["myod", "vosk", "shkury", "lesnoe"];
export const dobroMonet = (m: Marka, zapas: Record<Zapas, number> = m.khozyaystvo): number => Math.round(DOBRO_K_TORGU.reduce((a, chto) => a + zapas[chto] * tsena(chto), 0));

// ---------- смотр и жетоны ----------
const SCHYOT = ["ни одного", "один", "двое", "трое", "четверо", "пятеро", "шестеро"], IZ = ["", "одного", "двух", "трёх", "четырёх", "пяти", "шести"];
export const skolko = (n: number): string => SCHYOT[n] ?? String(n);
export const iz = (n: number): string => IZ[n] ?? String(n);
// Смотр: человек с десяти дворов, конный с двадцати, считая льготных (svyazi.md, 36); есть — служилые десятка и те из них, кто с конём.
export function smotr(m: Marka): { nadoLyudey: number; nadoKonnykh: number; estLyudey: number; estKonnykh: number } {
  const dvorov = zhilyeDvory(m).length, sluzhilye = zdes(m).filter((p) => p.sluzhba === "служилый" && p.zdorovye.state === "ok");
  return {
    nadoLyudey: Math.floor(dvorov / B.marka.smotrDvorovNaCheloveka), nadoKonnykh: Math.floor(dvorov / B.marka.smotrDvorovNaKonnogo),
    // кони к смотру сверх своих — мерин, заёмный, зачёт воеводы; коня не стало — в минус (И37в2). Конных не больше, чем людей
    estLyudey: sluzhilye.length, estKonnykh: Math.max(0, Math.min(sluzhilye.length, sluzhilye.filter((p) => p.kon).length + (m.khozyaystvo.koniKSmotru ?? []).reduce((a, x) => a + x.v, 0))),
  };
}
// Конных к смотру словом: «двое из двух».
export const konnykhText = (m: Marka): string => { const s = smotr(m); return `конных ${skolko(s.estKonnykh)} из ${iz(s.nadoKonnykh)}`; };
// Дорожка года — двенадцать месяцев вперёд от нынешнего: календарь (в первый месяц поры) и жетоны, чей срок выходит в этом месяце (svyazi.md, 31).
export interface MesyatsDorozhki { god: number; mesyats: number; pora: Pora; kalendar: string[]; zhetony: Zheton[] }
export function dorozhka(m: Marka): MesyatsDorozhki[] {
  return Array.from({ length: MESYATSEV }, (_, i) => {
    const idx = m.vremya.mesyats - 1 + i, god = m.vremya.god + Math.floor(idx / MESYATSEV), mesyats = (idx % MESYATSEV) + 1, pora = GOD[mesyats - 1];
    const pervyy = mesyats === GOD.indexOf(pora) + 1;
    return { god, mesyats, pora, kalendar: pervyy ? KALENDAR[pora] : [], zhetony: m.zhetony.filter((z) => zhetonLezhit(z) && srokZhetona(z).god === god && srokZhetona(z).mesyats === mesyats) };
  });
}
export const kogdaText = (k: Kogda): string => `год ${k.god}, месяц ${k.mesyats}, декада ${k.dekada}, отрезок ${k.otrezok}`;

// ---------- вехи испытания: пять условий словом и где они сейчас (svyazi.md, 31, слой 3) ----------
export type Vekha = (typeof STATE_WORDS.ispytanie)[number];
const stupenName = (id: string): string => PLACE_STEPS.find((s) => s.id === id)!.name;
function zhetonGoda(m: Marka, vid: Zheton["vid"]): Zheton | undefined {
  return m.zhetony.filter((z) => z.vid === vid && z.srok.god === m.vremya.god).at(-1);
}
function vekhaZhetona(m: Marka, vid: Zheton["vid"], name: string, kSroku: string): { text: string; vypolneno: boolean } {
  const z = zhetonGoda(m, vid);
  if (!z) return { text: `${name} — жетона нет`, vypolneno: false };
  if (z.sostoyanie === "zakryt") return { text: z.nedoimka ? `${name} — недоимка в книгу: ${z.nedoimka} мон.` : `${name} — закрыт`, vypolneno: true };
  if (z.sostoyanie === "sorvan") return { text: `${name} — сорван`, vypolneno: false };
  if (z.vprityk && z.sostoyanie !== "ugroza") return { text: `${name} впритык: ${z.prichina ?? "не хватает"}`, vypolneno: false };
  return { text: z.sostoyanie === "ugroza" ? `${name} под угрозой: ${z.prichina ?? "не хватает"}` : `${name} — ${kSroku}`, vypolneno: false };
}
// Жрец есть: свой — на должности, или жрец союза, пока ездит к нам (sily.md, 16; И37г1з); храм-сторона жива, пока жрец есть.
export const estZhrets = (m: Marka): boolean => !!m.sovet.find((s) => s.post === "zhrets")?.kto || !!m.sosedi.zhretsEzdit || m.storony.khram !== null;
export function vekhi(m: Marka): { id: Vekha; text: string; vypolneno: boolean }[] {
  const dvorov = zhilyeDvory(m).length, zamok = m.mesta.zamok.stupen, chasovnya = m.mesta.chasovnya.stupen, zhrets = estZhrets(m);
  return [
    { id: "дворы", text: `дворов ${dvorov} из ${B.marka.dvoryTsel}`, vypolneno: dvorov >= B.marka.dvoryTsel },
    { id: "острог", text: zamok === "krepko" ? "острог стоит" : `острога нет: замок — ${stupenName(zamok)}`, vypolneno: zamok === "krepko" },
    { id: "храм и жрец", text: `часовня — ${stupenName(chasovnya)}${zhrets ? (m.sosedi.zhretsEzdit ? ", ездит жрец союза" : "") : ", без жреца"}`, vypolneno: chasovnya === "krepko" && zhrets },
    { id: "смотр", ...vekhaZhetona(m, "lyudi_k_smotru", "смотр", "впереди") },
    { id: "подать", ...vekhaZhetona(m, "podat", "подать", "к торгу") },
  ];
}

// ---------- слава марки: видны одна-две самые сильные стороны, фразой (svyazi.md, 42) ----------
export const slavaVidno = (m: Marka): string[] =>
  FAME.filter((f) => m.slava[f.id] !== 0).sort((a, b) => Math.abs(m.slava[b.id]) - Math.abs(m.slava[a.id])).slice(0, 2).map((f) => (m.slava[f.id] > 0 ? f.dobrym : f.khudym));

// ---------- слова должности ----------
// Женское слово должности — из той же таблицы форм, что ставит слова в тексте карточек (DOLZHNOSTI_PO_RODU, И39в): слот должности → именительный падеж.
const zhenskoe = (slot: string): string | undefined => DOLZHNOSTI_PO_RODU.find((d) => d.slots[0] === slot)?.formy[0][1];
const POST_ZH: Partial<Record<C3Post, string | undefined>> = Object.fromEntries((Object.entries(C3_POSTS) as [C3Post, string][]).map(([post, slovo]) => [post, zhenskoe(slovo)]));
export const postSlovo = (m: Marka, s: Seat): string => {
  const zh = s.kto ? chelovek(m, s.kto).zh : false, name = (zh && POST_ZH[s.post]) || C3_POSTS[s.post];
  return s.derevnya ? `${name} ${s.derevnya === "nizhnyaya" ? "нижней" : "верхней"}` : name;
};
