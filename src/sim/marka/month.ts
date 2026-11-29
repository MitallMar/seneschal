// Часы месяца (задача И37а; замысел — docs/design/svyazi.md, раздел 4): стык месяцев → собрание (пока только план) → три декады по три отрезка → стык декад → конец месяца.
// На каждом отрезке четыре шага: созревает (сборщик) → окно (что созрело там, где Сенешаль) → игрок выбирает один эпизод и решает его → остальное разыгрывается само.
// Игрок ходит раньше скрытого слоя: его решение действует на скрытое того же отрезка. Слой знания (И37б; svyazi.md, 13–19 и 27) стоит в часах так: на собрании —
// «вид» советников; в начале декады — осмотр мест дела и ядро дела (книги, суд); на отрезке — эпизоды из следов, молва и жалобы там, где Сенешаль; на стыке декад —
// нити кладут следы, молва шагает, невзятое гаснет, тайны утекают; в конце месяца — доклады, записи, пометки «проверить». Чего ещё нет — реплики, споры собрания
// и жетоны (И37в), нити, силы, кромка, хозяйство месяца и дворы (И37г) — в часах стоит местом, куда оно встанет.
import type { DealId, DeckPlace, Outside } from "../../data/deck";
import { DEALS, cardById } from "../../data/deck";
import { DELO_DOMA, dealDef } from "../../data/marka/deals";
import { ZA_GLAVNOGO_PO_UMOLCHANIYU } from "../../data/marka/ramka";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import { round1 } from "../util";
import {
  DEKAD, MESYATSEV, OTREZKOV, chelovek, cherezMesyatsev, schyotKogda, seat, zhiv, type Kogda, type Marka, type PlanDela, type Ref,
} from "./state";
import { zapisat } from "./journal";
import { portretOf } from "./people";
import { dorozhka, poraSeychas, slovoDerevniText, zapasText } from "./derive";
import { podnyalos, poraSlovo, proveritOtlozhennoe } from "./outcome";
import { pozvat, sozrevaet, uchest, uTseli, type GdeSeneshal } from "./collect";
import { delaMesyatsa, gdeDelo, type Igrok, type Shag } from "./player";
import { naStol, otsenkiSeneshalya, reshitBezSeneshalya, reshitDeloStola, reshitIgrokom, reshitSamo, sobytieIzOcheredi } from "./resolve";
import { ktoSlovo, mestoName, type KhronikaDekady, type KhronikaMesyatsa, type KhronikaOtrezka, type KhronikaZnaniya, type Sobytie } from "./events";
import { izSledov } from "../../data/marka/znanie";
import { ZNAKOMSTVA } from "./state";
import { dostavit, gromkoe, osmotr, prinyatZhaloby, stykSledov, ukhoNaSluzhbe, uslyshat, uUkha, vedomostTochno, vstrecha } from "./sledy";
import { dogadatsya, epizodyZnaniya, mozhnoProverit, pometit, poSledu, predvestie, vstretil, zhdutProverki } from "./znanie";
import { biasName, dolozhit, vskrytPristrastiya } from "./doklad";
import { stykUtechek } from "./utechki";

const deloName = (id: DealId): string => DEALS.find((d) => d.id === id)!.name;
// Какой по счёту месяц партии: первый — месяц старта.
export const nomerMesyatsa = (k: Kogda): number => (k.god - 1) * MESYATSEV + k.mesyats;
const ryad = (m: Marka, sloy: string) => new Rng(`${m.semya}/месяц/${m.vremya.god}.${m.vremya.mesyats}.${m.vremya.dekada}.${m.vremya.otrezok}/${sloy}`);
const konetsMesyatsa = (k: Kogda): Kogda => ({ god: k.god, mesyats: k.mesyats, dekada: DEKAD, otrezok: OTREZKOV });

// ---------- стык месяцев (4.1) ----------
// Календарь: новый месяц и что в нём стоит на дорожке года. Счётчик ритма начинает месяц; тихий месяц — жребием. Приезжие прошлого месяца разъезжаются.
// Мир, хозяйство месяца, население, давления и ходы сил придут с И37г; слово советников к собранию — с И37в.
function stykMesyatsev(m: Marka): Ref[] {
  const rng = ryad(m, "стык"), r = m.ritm;
  r.mesyats = { skrytykh: 0, epizodov: 0, vybrano: 0, doshlo: 0, naStole: 0, vidimykh: 0, dobrykh: 0 };
  r.glavnye = {};
  if (rng.chance(B.marka.tikhiyMesyats)) { r.tikhiy = true; r.tikhikh++; } else delete r.tikhiy;
  m.gosti = m.gosti.filter((g) => g.rod !== "proezzhiy" || schyotKogda(m.vremya) - schyotKogda(g.s) < DEKAD * OTREZKOV);
  const d = dorozhka(m)[0], naDorozhke = [...d.kalendar, ...d.zhetony.map((z) => `жетон «${z.chto}»${z.sostoyanie === "ugroza" ? ` — под угрозой: ${z.prichina ?? "не хватает"}` : ""}`)];
  const text = `${poraSlovo(poraSeychas(m))}, год ${m.vremya.god}, месяц ${m.vremya.mesyats}: на дорожке — ${naDorozhke.length ? naDorozhke.join("; ") : "ничего"}`;
  const stroki = [
    { stroka: 1, text: `На дорожке года: ${naDorozhke.length ? naDorozhke.join("; ") : "в этом месяце ничего"}.` },
    { stroka: 5, text: `Деревни: нижняя — «${slovoDerevniText(m, "nizhnyaya")}», верхняя — «${slovoDerevniText(m, "verkhnyaya")}».` },
    { stroka: 26, text: `Запасы: хлеб — «${zapasText(m, "khleb", true)}», сено — «${zapasText(m, "seno", true)}».` },
  ];
  return [zapisat(m, { chto: { rod: "bez_kartochki", vid: "styk_mesyatsev" }, text, reshal: { kto: "nikto" }, vidimost: "na_vidu", izmenilos: stroki })];
}

// ---------- собрание: пока только план (4.2; 22.1, пункт 4) ----------
// Три дела по декадам, кто едет с Сенешалем, кто за главного. Сенешаль в долгой поездке — собрания нет: план — её декады.
function sobranie(m: Marka, igrok: Igrok): KhronikaMesyatsa["plan"] {
  const s = m.seneschal, dolzhen = s.plan.filter((p) => p.dekada === 0), dostupny = delaMesyatsa(m).map((d) => d.id), dela: PlanDela[] = [];
  const vPoezdke = s.poezdka ? Math.min(DEKAD, s.poezdka.ostalos) : 0;
  for (let d = 1; d <= vPoezdke; d++) dela.push({ dekada: d, delo: s.poezdka!.delo, sNim: [...s.sNim] });
  const dekady = Array.from({ length: DEKAD - vPoezdke }, (_, i) => vPoezdke + i + 1);
  if (dekady.length) {
    const otvet = igrok.plan(m, { nMesyatsa: nomerMesyatsa(m.vremya), dolzhen, dekady });
    for (const d of dekady) {
      const x = otvet.dela.find((y) => y.dekada === d), delo = x && dostupny.includes(x.delo) ? x.delo : DELO_DOMA;
      if (x && delo !== x.delo) igrok.zametki.push(`план, декада ${d}: дело «${deloName(x.delo)}» в этом месяце не ставится — Сенешаль дома`);
      dela.push({ dekada: d, delo, ...(x?.mesto && delo === x.delo ? { mesto: x.mesto } : {}), ...(x?.sNim?.length ? { sNim: x.sNim.filter((id) => zhiv(chelovek(m, id)) && id !== s.kto) } : {}) });
    }
    const zaGlavnogo = otvet.zaGlavnogo && zhiv(chelovek(m, otvet.zaGlavnogo)) ? otvet.zaGlavnogo : m.ramka.zaGlavnogo ?? seat(m, ZA_GLAVNOGO_PO_UMOLCHANIYU)?.kto;
    if (zaGlavnogo) m.ramka.zaGlavnogo = zaGlavnogo;
  }
  // дело дольше декады (в Ваделу — шесть) занимает и следующие декады месяца: что стояло в плане после него, не состоится
  const dolgoe = dela.find((p) => (dealDef(p.delo).dekad ?? 1) > 1 && !s.poezdka);
  if (dolgoe) for (const p of dela) if (p.dekada > dolgoe.dekada && p.dekada < dolgoe.dekada + dealDef(dolgoe.delo).dekad!) Object.assign(p, { ...dolgoe, dekada: p.dekada });
  // дела, взятые на себя исходами карточек, из долга уходят, когда встали в план
  const vzyaty = new Set<PlanDela>();
  for (const p of dela) { const dolg = dolzhen.find((x) => x.delo === p.delo && !vzyaty.has(x)); if (dolg) { vzyaty.add(dolg); if (dolg.iz) p.iz = dolg.iz; } }
  s.plan = [...dolzhen.filter((x) => !vzyaty.has(x)), ...dela];
  const text = dela.map((p) => `декада ${p.dekada} — «${deloName(p.delo)}»${p.mesto ? ` (${mestoName(p.mesto)})` : ""}${p.sNim?.length ? `, с ним ${p.sNim.map((id) => chelovek(m, id).imya).join(", ")}` : ""}`).join("; ");
  const zaGl = m.ramka.zaGlavnogo;
  const n = zapisat(m, {
    chto: { rod: "bez_kartochki", vid: "plan" }, text: `план месяца: ${text}${zaGl ? `; за главного — ${ktoSlovo(m, zaGl)}` : ""}`, reshal: vPoezdke === DEKAD ? { kto: "nikto" } : { kto: "igrok" },
    vidimost: "na_vidu", izZa: dela.map((p) => p.iz).filter((x): x is Ref => !!x).slice(0, 3), izmenilos: [{ stroka: 25, text: `план: ${text}` }],
  });
  return { zapis: n, dela, ...(zaGl ? { zaGlavnogo: zaGl } : {}) };
}
// Что замечено на собрании (13.1): «вид» несёт сам человек — совет сидит перед Сенешалем; громкое, что накопилось в отлучке, доходит по возвращении.
function zamechenoNaSobranii(m: Marka): number[] {
  const bylo = m.zapisi.sledy.length;
  if (!m.seneschal.poezdka) { gromkoe(m); vstrecha(m, m.sovet.map((x) => x.kto).filter((x): x is string => !!x)); }
  return m.zapisi.sledy.slice(bylo).map((x) => x.sled);
}

// ---------- декада: Сенешаль едет на дело ----------
// Где он, кто с ним; место освещено до конца месяца (6.6); спутник видит, как решает Сенешаль, — близость (6.7).
function nachatDekadu(m: Marka, p: PlanDela): GdeSeneshal {
  const s = m.seneschal, def = dealDef(p.delo), gde = gdeDelo(m, p);
  s.delo = p.delo; s.sNim = p.sNim ?? [];
  s.gde = gde.mesta[0] ?? gde.vne.at(-1) ?? "zamok"; s.mesta = [...gde.mesta];
  if ((def.dekad ?? 1) > 1 && !s.poezdka) s.poezdka = { delo: p.delo, ostalos: def.dekad! };
  if (s.poezdka) s.poezdka.ostalos--;
  for (const x of gde.mesta) { m.mesta[x].osveshchenoDo = konetsMesyatsa(m.vremya); m.zapisi.mesta[x] = { ...m.vremya }; }
  for (const id of s.sNim) { const sp = chelovek(m, id); if (sp.blizost !== undefined) sp.blizost = round1(Math.min(10, sp.blizost + B.marka.blizostSNim)); vstretil(m, id, 2); }
  // осмотр: след «место» при деле на месте доходит ясным (13.1). Ядро дела (6.2, пункт 7): книги — точная ведомость; суд — разбор жалоб
  osmotr(m, gde.mesta);
  if (p.delo === "knigi_i_schyot") vedomostTochno(m);
  if (def.yadro && p.delo !== "knigi_i_schyot") prinyatZhaloby(m, ryad(m, "суд"), gde.mesta, true);
  return { mesta: gde.mesta, vne: gde.vne, delo: p.delo };
}

// ---------- окно (раздел 6) ----------
// Что считается созревшим на месте (6.2): дело уровня стола с этим местом; спор — пересечение, которое случилось здесь: его можно рассудить на месте.
// Личное и должностное, которое человек прячет, эпизодом не становится — только следом. Проситель, след и человек силы придут с И37б и И37г.
const zdes = (ev: Sobytie, gde: GdeSeneshal): boolean => !!ev.gde && ((gde.mesta as (DeckPlace | Outside)[]).includes(ev.gde) || (gde.vne as (DeckPlace | Outside)[]).includes(ev.gde));
const vOkno = (ev: Sobytie, gde: GdeSeneshal): boolean => zdes(ev, gde) && !ev.card.skryto && (ev.stol || ev.card.level === "peresechenie");
// Ставка эпизода: что не ждёт и что рядом с целью — выше; при равной — что тяжелее у сборщика.
// Эпизод из следа — свой человек ждёт, помеченное «проверить» — в окно идёт вперёд обычного: его позвал сам Сенешаль.
const stavka = (ev: Sobytie): number => (ev.neZhdyot ? 2 : 0) + (uTseli(ev.card) ? 1 : 0) + (izSledov(ev.card.id) ? 1 : 0);
// Отклик (6.2, пункт 6): человек, что живёт здесь и помнит поступок Сенешаля, показывает это — редко и одной строкой; на один поступок — один раз.
function otklik(m: Marka, gde: GdeSeneshal, rng: Rng): Ref | null {
  if (!rng.chance(B.marka.otklik)) return null;
  const bylo = new Set(m.zhurnal.filter((z) => z.chto.rod === "bez_kartochki" && z.chto.vid === "otklik").map((z) => `${z.izZa[0]}|${Object.values(z.kto).flat()[0]}`));
  const pam = m.pamyat.find((x) => x.kto === m.seneschal.kto && zhiv(chelovek(m, x.u)) && (gde.mesta as string[]).includes(chelovek(m, x.u).gde) && !bylo.has(`${x.s}|${x.u}`));
  if (!pam) return null;
  const p = chelovek(m, pam.u), text = pam.znak === "dobro" ? `${p.polnoe} кланяется издали` : `${p.polnoe} отворачивается при встрече`;
  return zapisat(m, { chto: { rod: "bez_kartochki", vid: "otklik" }, text, kto: { "помнит": [pam.u] }, reshal: { kto: "nikto" }, vidimost: "na_vidu", izZa: [pam.s], gde: m.seneschal.gde });
}

// ---------- отрезок: четыре шага (4.3) ----------
// bylo — сколько следов и записей было до начала декады: что дошло при приезде (осмотр, ядро дела), печатается с первым отрезком.
function otrezok(m: Marka, igrok: Igrok, gde: GdeSeneshal, schyot: { n: number }, pervyyVDekade: boolean, bylo: Schyot, zn: KhronikaZnaniya): KhronikaOtrezka {
  const shag: Shag = { nMesyatsa: nomerMesyatsa(m.vremya), ...m.vremya }, khr: KhronikaOtrezka = {
    kogda: { ...m.vremya }, gde: [...gde.mesta, ...gde.vne], delo: gde.delo as DealId, razygrano: [], stroki: [], sborshchik: [], tikho: false, sledy: [], doshlo: [],
  };
  gromkoe(m);
  // 1. созревает
  const sbor = sozrevaet(m, ryad(m, "сборщик"), gde, schyot, (ev) => vOkno(ev, gde));
  khr.sborshchik.push(...sbor.zametki);
  // следы, что лежат здесь, сами становятся эпизодами окна (4.3, шаг 2): свой человек хочет что-то сказать; помеченное «проверить»
  for (const ev of epizodyZnaniya(m, gde, schyot)) { uchest(m, ev); sbor.sobytiya.push(ev); }
  // ядро дела — то, что дело даёт всегда (6.2, пункт 7): в первый отрезок декады
  const yadro = dealDef(gde.delo as DealId).yadro;
  if (pervyyVDekade && yadro) khr.stroki.push(zapisat(m, { chto: { rod: "bez_kartochki", vid: "yadro_dela" }, text: `ядро дела «${deloName(gde.delo as DealId)}»: ${yadro}`, reshal: { kto: "nikto" }, vidimost: "na_vidu", gde: m.seneschal.gde, metki: [gde.delo] }));
  const echo = otklik(m, gde, ryad(m, "отклик"));
  if (echo) khr.stroki.push(echo);
  // 2. окно: от нуля до трёх эпизодов; больше трёх — три с самой высокой ставкой, остальное идёт как невыбранное (6.3)
  const okno = sbor.sobytiya.filter((ev) => vOkno(ev, gde)).sort((a, b) => stavka(b) - stavka(a) || b.ves.v - a.ves.v || a.n - b.n).slice(0, B.marka.oknoDo);
  m.ritm.mesyats.epizodov += okno.length;
  // 3. игрок выбирает один эпизод и решает его
  const vybor = okno.length ? igrok.epizod(m, shag, okno.map((ev) => ({ ev, otsenki: otsenkiSeneshalya(m, ev) }))) : null, vzyat = vybor !== null ? okno[vybor] : undefined;
  if (vzyat) { m.ritm.mesyats.vidimykh++; khr.razygrano.push(reshitIgrokom(m, vzyat, igrok, shag, true)); }
  // 4. остальное разыгрывается само: сначала личное, потом должностное, потом пересечения, потом дела стола без Сенешаля
  const PORYADOK = ["lichnoe", "dolzhnostnoe", "peresechenie", "stol"];
  const poUrovnyu = (ev: Sobytie) => (ev.stol ? 3 : Math.max(0, PORYADOK.indexOf(ev.card.level ?? "lichnoe")));
  for (const ev of sbor.sobytiya.filter((x) => x !== vzyat).sort((a, b) => poUrovnyu(a) - poUrovnyu(b) || a.n - b.n)) khr.razygrano.push(reshitSamo(m, ev, okno.includes(ev)));
  // молва доходит туда, где Сенешаль; проситель с жалобой — в окне дела (13.1): по жребию за отрезок
  uslyshat(m, ryad(m, "молва"), [...gde.mesta, ...gde.vne]);
  prinyatZhaloby(m, ryad(m, "жалобы"), gde.mesta, false);
  zn.dogadki.push(...dogadatsya(m).map((d) => d.id));
  khr.sledy = m.sledy.slice(bylo.sledov).map((x) => x.id);
  khr.doshlo = m.zapisi.sledy.slice(bylo.doshlo).map((x) => x.sled);
  khr.tikho = !okno.length && !khr.stroki.length && !khr.doshlo.length;
  return khr;
}
interface Schyot { sledov: number; doshlo: number }
const schyotSledov = (m: Marka): Schyot => ({ sledov: m.sledy.length, doshlo: m.zapisi.sledy.length });

// ---------- стык декад (4.4) ----------
// «Выше»: условие подъёма на стол (10.3). Дело, которое не ждёт, приходит сейчас: его решает советник сферы или оставленный за главного (6.4, 6.5).
// Отложенные исходы: чьё условие сошлось. Память и поправки весов гаснут по срокам; слёгший встаёт. Счёт декад у нитей и доставка следов — И37г и И37б.
function stykDekad(m: Marka): { zapisi: Ref[]; sledy: number[]; pogasli: number[] } {
  const out: Ref[] = [], seychas = schyotKogda(m.vremya), { god, mesyats, dekada } = m.vremya, bylo = schyotSledov(m);
  for (const z of m.zhurnal.filter((x) => x.kogda.god === god && x.kogda.mesyats === mesyats && x.kogda.dekada === dekada)) {
    if (z.chto.rod !== "kartochka" || z.reshal.kto !== "chelovek" || z.vidimost === "na_stole" || m.stol.some((d) => d.card === (z.chto.rod === "kartochka" ? z.chto.card : ""))) continue;
    const card = cardById(z.chto.card);
    if (!podnyalos(m, z, card)) continue;
    const ev = sobytieIzOcheredi(m, { id: 0, otkuda: "vyshe", card: card.id, zapis: z.n, polozheno: { ...m.vremya }, zhdyot: true });
    out.push(naStol(m, { ...ev, izZa: [z.n] }, "vyshe", `поднялось на стол: ${card.vyshe ?? "участники не сошлись"}`));
  }
  for (const d of m.stol.filter((x) => !x.zhdyot)) { const n = reshitBezSeneshalya(m, d); if (n) out.push(n); }
  // следы (4.4, пункт 2): нити кладут следы, знающие болтают, молва шагает, невзятое гаснет; тайны утекают, сведения доходят до сил, своего человека могут заметить
  const sledy = stykSledov(m);
  out.push(...stykUtechek(m, sledy.pogasli));
  out.push(...proveritOtlozhennoe(m, ryad(m, "отложенное"), (card, s, roli) => pozvat(m, card, s, roli)));
  m.pamyat = m.pamyat.filter((x) => {
    const p = chelovek(m, x.u), srok = p.natura ? portretOf(m, x.u).memory.srok : 0;
    return seychas < schyotKogda(cherezMesyatsev(x.kogda, Math.max(1, Math.round(B.marka.pamyatMesyatsev * (1 + B.marka.pamyatSrok * srok)))));
  });
  m.popravki = m.popravki.filter((x) => !x.do || schyotKogda(x.do) > seychas);
  m.kromka.zver = m.kromka.zver.filter((x) => schyotKogda(x.do) > seychas);
  for (const p of Object.values(m.lyudi)) if (p.slyogDo && schyotKogda(p.slyogDo) <= seychas) { delete p.slyogDo; p.zdorovye.off = 0; }
  return { zapisi: out, sledy: m.sledy.slice(bylo.sledov).map((x) => x.id), pogasli: sledy.pogasli.map((x) => x.id) };
}

// ---------- конец месяца (4.5) ----------
// Стол: Сенешаль берёт до marka.stolDel дел, старые первыми; остальное ждёт. В отъезде стола нет. Счётчик ритма подводит месяц.
// Доклады и записи — И37б; жетоны, чей срок вышел, — И37в; дворы и слова деревень — И37г.
// Знание в конце месяца (4.5, пункты 1 и 2): доклады советников — с пристрастием; строка своих ушей — если включена; новые догадки; чьё пристрастие вскрылось;
// пометки «проверить». В отъезде докладов нет: они ждут Сенешаля — первый доклад по возвращении покроет всё, что случилось без него.
function znanieVKontse(m: Marka, igrok: Igrok, khr: KhronikaMesyatsa, shag: Shag, lyudiBylo: Map<string, string>): void {
  const zn = khr.znanie, M = B.marka;
  if (!m.seneschal.poezdka) {
    const d = dolozhit(m);
    zn.doklady = d.doklady; khr.konets.push(d.zapis);
    // свои уши — строка в конце месяца (19.1), выключателем: одна-две строки без события и выбора, в основном смутно; подробности — только в эпизоде
    if (M.ushiStroka) {
      const zhdut = m.ushi.filter((u) => ukhoNaSluzhbe(m, u)).flatMap((u) => uUkha(m, u.kto)).slice(0, M.ushiStrokDo);
      zn.ushi = zhdut.map((s) => dostavit(m, s, { sdvig: -1 }).id);
    }
    // помеченное «проверить», до чего за месяц дело не дошло, — на стол (16.3): общая карточка «По следу»
    for (const o of zhdutProverki(m)) {
      const ev = poSledu(m, o, 0);
      if (ev) khr.konets.push(naStol(m, ev, "sled", "вынесено из записей на стол: помечено «проверить»"));
    }
  }
  zn.dogadki.push(...dogadatsya(m).map((x) => x.id));
  zn.dogadki = [...new Set(zn.dogadki)].filter((id) => m.zapisi.dogadki.some((x) => x.id === id));
  zn.pristrastiya = vskrytPristrastiya(m).map((x) => `${ktoSlovo(m, x.kto)} — ${biasName(x.pristrastie)}`);
  if (!m.seneschal.poezdka) {
    const mozhno = mozhnoProverit(m), vybor = igrok.proverit(m, shag, mozhno);
    zn.pometki = pometit(m, vybor.filter((o) => mozhno.some((x) => x.o === o))).map((o) => ktoSlovo(m, o));
  }
  // что нового о людях: знакомство выросло, открылась черта
  for (const [id, z] of Object.entries(m.zapisi.lyudi)) {
    const bylo = lyudiBylo.get(id) ?? "chuzhoy|0", [stupen, otkryto] = bylo.split("|");
    if (stupen !== z.znakomstvo && !chelovek(m, id).net) zn.lyudi.push(`${ktoSlovo(m, id)} — теперь «${ZNAKOMSTVA.find((x) => x.id === z.znakomstvo)!.name}»`);
    for (const cherta of z.otkryto.slice(Number(otkryto))) zn.lyudi.push(`${ktoSlovo(m, id)} — открылось: «${cherta}»`);
  }
  zn.raskryto = m.zhurnal.filter((z) => z.kogda.god === khr.god && z.kogda.mesyats === khr.mesyats && z.chto.rod === "bez_kartochki" && z.chto.vid === "raskrytie").map((z) => z.n);
  zn.predvestie = predvestie(m, khr.god, khr.mesyats);
  zn.uUshey = m.ushi.reduce((n, u) => n + uUkha(m, u.kto).length, 0);
}
function konets(m: Marka, igrok: Igrok, khr: KhronikaMesyatsa, lyudiBylo: Map<string, string>): void {
  const shag: Shag = { nMesyatsa: nomerMesyatsa(m.vremya), ...m.vremya, stol: true };
  znanieVKontse(m, igrok, khr, shag, lyudiBylo);
  if (!m.seneschal.poezdka) {
    const ochered = [...m.stol].sort((a, b) => schyotKogda(a.polozheno) - schyotKogda(b.polozheno) || a.id - b.id).slice(0, B.marka.stolDel);
    for (const d of ochered) khr.stol.push(reshitDeloStola(m, d, igrok, shag));
  }
  khr.zhdutStola = m.stol.length;
  const b = m.ritm.mesyats;
  const text = `итог месяца: скрытых событий ${b.skrytykh}, эпизодов в окне ${b.epizodov}, выбрано ${b.vybrano}, следов дошло ${b.doshlo}, дел легло на стол ${b.naStole}, ждут стола ${m.stol.length}`;
  khr.konets.push(zapisat(m, { chto: { rod: "bez_kartochki", vid: "itog_mesyatsa" }, text, reshal: { kto: "nikto" }, vidimost: "na_vidu", izmenilos: [{ stroka: 29, text }] }));
  khr.byudzhet = { ...b };
}

// ---------- месяц целиком ----------
// Провести месяц от стыка до конца. После него время стоит на первом отрезке следующего месяца. Хроника — что случилось, для текста и мерок.
export function provestiMesyats(m: Marka, igrok: Igrok): KhronikaMesyatsa {
  m.vremya = { ...m.vremya, dekada: 1, otrezok: 1 };
  const lyudiBylo = new Map(Object.entries(m.zapisi.lyudi).map(([id, z]) => [id, `${z.znakomstvo}|${z.otkryto.length}`]));
  const khr: KhronikaMesyatsa = {
    god: m.vremya.god, mesyats: m.vremya.mesyats, styk: stykMesyatsev(m), plan: { zapis: 0, dela: [] }, dekady: [], stol: [], zhdutStola: 0, konets: [],
    byudzhet: { ...m.ritm.mesyats }, tikhiy: !!m.ritm.tikhiy, zametki: [],
    znanie: {
      sobranie: [], doklady: [], ushi: [], dogadki: [], raskryto: [], lyudi: [], pristrastiya: [], pometki: [], uUshey: 0,
      predvestie: { udarov: 0, sPrichinoy: 0, posleSleda: 0, stroki: [] },
    },
  };
  khr.plan = sobranie(m, igrok);
  khr.znanie.sobranie = zamechenoNaSobranii(m);
  const schyot = { n: 0 };
  for (let d = 1; d <= DEKAD; d++) {
    m.vremya = { ...m.vremya, dekada: d, otrezok: 1 };
    const bylo = schyotSledov(m), plan = khr.plan.dela.find((p) => p.dekada === d)!, gde = nachatDekadu(m, plan);
    const dek: KhronikaDekady = { dekada: d, plan, otrezki: [], styk: [], sledy: [], pogasli: [] };
    for (let o = 1; o <= OTREZKOV; o++) {
      m.vremya = { ...m.vremya, otrezok: o };
      dek.otrezki.push(otrezok(m, igrok, gde, schyot, o === 1, o === 1 ? bylo : schyotSledov(m), khr.znanie));
    }
    const styk = stykDekad(m);
    dek.styk = styk.zapisi; dek.sledy = styk.sledy; dek.pogasli = styk.pogasli;
    khr.dekady.push(dek);
  }
  konets(m, igrok, khr, lyudiBylo);
  khr.zametki = igrok.zametki.splice(0);
  // долгая поездка кончилась — к следующему собранию Сенешаль вернётся; конец этого месяца прошёл без него (6.5)
  if (m.seneschal.poezdka && m.seneschal.poezdka.ostalos <= 0) delete m.seneschal.poezdka;
  // Сенешаль дома к собранию — если он не в долгой поездке
  if (!m.seneschal.poezdka) { m.seneschal.gde = "zamok"; m.seneschal.mesta = ["zamok"]; m.seneschal.sNim = []; delete m.seneschal.delo; }
  m.vremya = cherezMesyatsev({ ...m.vremya, dekada: 1, otrezok: 1 }, 1);
  return khr;
}
export const provestiMesyatsy = (m: Marka, igrok: Igrok, skolko: number): KhronikaMesyatsa[] => Array.from({ length: skolko }, () => provestiMesyats(m, igrok));
