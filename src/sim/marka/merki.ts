// Мерки прогонов нового ядра (задача И38; замысел — docs/design/srez.md, раздел 7): одна партия на много месяцев, за игрока — Сенешаль-автомат в своей манере;
// после каждого месяца из хроники и описи снимаются числа, из которых отчёт (merki-otchyot.ts) собирает мерки. Здесь только счёт: движок мерки не читает,
// ручки под результат не подгоняются. Запуск — tools/progon.ts (npm run progon).
import { GOD, type Pora } from "../../data/marka/calendar";
import { cardById, type DeckPlace, type Outside } from "../../data/deck";
import { startMarka } from "./start";
import { provestiMesyats } from "./month";
import { avtomat, nichegoNeMenyaetsya, prepyatstvieKhrama, type Manera } from "./player";
import type { Marka, Ritm, Zapis, Zheton } from "./state";
import { BALANCE as B } from "../balance";
import { round1 } from "../util";
import type { KhronikaMesyatsa } from "./events";
import { estZhrets, srokZhetona, vekhi, zhilyeDvory } from "./derive";
import { podatnyy } from "./dokhod";
import { zapasyZastavki } from "./khozyaystvo";
import { poTemeOf } from "./doklad";
import { portretOf } from "./people";
import { METKA_OSLUSHALSYA } from "./ramka";
import { METKA_SKOT, VID_GOLOVA, VID_NABEG, VID_ZVER } from "./kromka";
import { VID_DVOR_CHASTYU, VID_DVOR_USHYOL } from "./dvory";
import { ispytanieKoncheno } from "./sily";
import type { RodUdara } from "./znanie";

export const MESYATSEV_V_GODU = GOD.length, METKA_SGNILO = "Сенешаль не принял", ZHETON_S_POKOSA = "долг деревне — с покоса";
// Карточки, чьи решения мерка считает по вариантам: кто решил и что выбрал.
export const KARTOCHKI_MERKI = ["znamenie", "seno_do_travy", "yamy_do_smotra", "noch_ottepeli"] as const;
export interface ReshenieMerki { card: string; mesyats: number; i: number; variant: string; igrok: boolean }
// Удар по испытанию или по Сенешалю (И38а; svyazi.md, 19.1): откуда пришёл, какого рода, лёг ли след причины у носителя и дошёл ли до Сенешаля раньше удара;
// prosil — дошло не следом: с тем же делом человек сам приходил к Сенешалю («Просит»); sam — удар вырос из решения самого Сенешаля; naVidu — причина стояла на виду (заставка месяца, запись на виду); pometa — у рода «счёт»: за сколько месяцев
// до удара жетон был помечен «впритык» или «под угрозой».
export interface UdarMerki { otkuda: string; rod: RodUdara; lyog: boolean; doshyol: boolean; prosil: boolean; sam: boolean; naVidu: boolean; pometa?: number }
// Роды трат серебра казны (И38а): счёт по строкам журнала; чего строки не объяснили — «не разнесено».
export const RODY_TRAT = ["работы", "траты по карточкам", "покупка сена", "жалованье", "уплата подати", "уплата по другим жетонам", "торг сорван"] as const;
export type RodTraty = (typeof RODY_TRAT)[number];
// Решения не Сенешаля по карточкам (И38а): resheniy — всего; nichego — выбран вариант, после которого ничего не меняется; sTikhim — среди вариантов был
// такой с меткой «покой»; tikhiy — он и выбран; sPokoem и pokoy — то же для любого варианта с меткой «покой».
export interface MerkaPokoya { resheniy: number; nichego: number; sTikhim: number; tikhiy: number; sPokoem: number; pokoy: number }

// Месяц партии числами. n — месяц от начала партии с единицы; okno — карточки, что игрок читал в окне дела; stol — дела, решённые за столом.
export interface MerkaMesyatsa {
  n: number; god: number; mesyats: number; pora: Pora; byudzhet: Ritm["mesyats"]; glavnykh: number; otrezkov: number; tikhikh: number;
  okno: string[]; stol: string[]; udarov: number; sPrichinoy: number; posleSleda: number; udary: UdarMerki[]; voprosov: number; sporov: number; zhdutStola: number;
  avtoritet: number; ushiStrok: number; uUshey: number; dvorov: number; koshel: number; serebro: number; sosedi: string | null; zhrets: boolean; zhretsEzdit: boolean;
  pometa: boolean; soloma: boolean; toshchiy?: "toshchiy" | "padyozh"; urozhay?: "dobryy" | "khudoy"; yamy: boolean; temaIzvestna: boolean; glavnoeIzvestno: boolean;
  // khram — что стоит между маркой и вехой «храм и жрец» на конец месяца; traty — серебро казны по родам трат, prikhod — приход серебром,
  // neRazneseno — перемена серебра, которой строки журнала не объяснили; izKoshelya — сколько ушло из кошеля Сенешаля.
  khram: string; traty: Partial<Record<RodTraty, number>>; prikhod: number; neRazneseno: number; izKoshelya: number;
}
// nedoimka — малая недоимка, что легла в книгу; neKhvatilo — сколько не хватило, когда подать сорвана.
export interface PodatGoda { god: number; itog: "zakryta" | "nedoimka" | "sorvana" | "lezhit" | "net"; nado: number; nedoimka: number; neKhvatilo: number }
export interface GodMerki {
  god: number; podat: PodatGoda; zhetonov: number; zakryto: number; sorvano: number; oslushaniy: number; vskrylos: number; sgnilo: number;
  sgorelo: number; ushloDvorov: number; ushloChastyu: number; nabegov: number; skotPorvan: number; golov: number; zverBil: number;
}
export interface PrigovorMerki { god: number; mesyats: number; slovo: string; vekhi: Record<string, boolean> }
// Партия числами. setka — сколько событий сборщик вытянул в клетке «место | пора | уровень»; sTemoy и sGlavnym — был ли за партию советник с пристрастием
// по теме и с главным пристрастием; ushi — следы своих ушей: легло у своих людей, дошло, погасло; sPokosa — жетоны «долг деревне — с покоса»;
// pokoy — решения не Сенешаля и «ничего не делать»; podatMesyats — месяц срока подати первого года; serebroBylo и koshelBylo — на старте.
export interface MerkaPartii {
  semya: string; manera: Manera; mesyatsy: MerkaMesyatsa[]; gody: GodMerki[]; setka: Record<string, number>; resheniya: ReshenieMerki[];
  sTemoy: boolean; sGlavnym: boolean; ushi: { leglo: number; doshlo: number; pogaslo: number; lyudey: number };
  sPokosa: { polozhen: number; zakryt: string | null; sostoyanie: string }[]; pokoy: MerkaPokoya; podatMesyats?: number; serebroBylo: number; koshelBylo: number; dvorovBylo: number; novykhDvorov: number; prigovory: PrigovorMerki[]; koncheno?: number;
}

const kartochka = (z: Zapis): string | undefined => (z.chto.rod === "kartochka" ? z.chto.card : undefined);
const vid = (z: Zapis): string | undefined => (z.chto.rod === "bez_kartochki" ? z.chto.vid : undefined);
const sovetniki = (m: Marka): string[] => m.sovet.map((s) => s.kto).filter((x): x is string => !!x);
const zhetonKogda = (m: Marka, z: Zheton): number => { const k = m.zhurnal.find((x) => x.n === z.otkuda)?.kogda; return k ? (k.god - 1) * MESYATSEV_V_GODU + k.mesyats : 0; };

function podatGoda(m: Marka, god: number): PodatGoda {
  const z = m.zhetony.filter((x) => podatnyy(x) && x.srok.god === god).at(-1), nado = z?.nado?.monet ?? 0;
  if (!z) return { god, itog: "net", nado, nedoimka: 0, neKhvatilo: 0 };
  const itog = z.sostoyanie === "sorvan" ? "sorvana" : z.sostoyanie !== "zakryt" ? "lezhit" : z.nedoimka ? "nedoimka" : "zakryta";
  // сорвана: сколько не хватило, сказано в записи о срыве — «недоимка записана в книгу — N мон.»
  const sryv = itog === "sorvana" ? m.zhurnal.filter((x) => x.metki.includes(z.chto) && !!x.text?.includes("сорван")).at(-1) : undefined;
  const neKhvatilo = Number(sryv?.izmenilos.map((x) => /недоимка записана в книгу — (\d+) мон/.exec(x.text)?.[1]).find((x) => !!x) ?? 0);
  return { god, itog, nado, nedoimka: z.nedoimka ?? 0, neKhvatilo };
}

function godMerki(m: Marka, god: number): GodMerki {
  const zapisi = m.zhurnal.filter((z) => z.kogda.god === god), skolko = (f: (z: Zapis) => boolean): number => zapisi.filter(f).length;
  const zhetony = m.zhetony.filter((z) => z.srok.god === god);
  return {
    god, podat: podatGoda(m, god), zhetonov: zhetony.length, zakryto: zhetony.filter((z) => z.sostoyanie === "zakryt").length, sorvano: zhetony.filter((z) => z.sostoyanie === "sorvan").length,
    oslushaniy: skolko((z) => z.metki.includes(METKA_OSLUSHALSYA)), vskrylos: skolko((z) => vid(z) === "oslushalsya"), sgnilo: skolko((z) => z.metki.includes(METKA_SGNILO)),
    sgorelo: (m.vedomost ?? []).filter((x) => x.kogda.god === god).reduce((a, x) => a + (x.sgorelo ?? 0), 0),
    ushloDvorov: skolko((z) => vid(z) === VID_DVOR_USHYOL), ushloChastyu: skolko((z) => vid(z) === VID_DVOR_CHASTYU),
    nabegov: skolko((z) => vid(z) === VID_NABEG), skotPorvan: skolko((z) => z.metki.includes(METKA_SKOT)), golov: skolko((z) => vid(z) === VID_GOLOVA), zverBil: skolko((z) => vid(z) === VID_ZVER),
  };
}

// Откуда удар: карточка, жетон или род записи без карточки.
const otkudaUdar = (z: Zapis): string => { const card = kartochka(z); return card ? `карточка ${card}` : vid(z) === "zheton" ? `жетон «${z.metki[1]}»` : `без карточки: ${vid(z) ?? z.chto.rod}`; };
// Серебро казны за месяц по строкам журнала: траты по родам и приход. Числа в строках — с запятой.
const TRATY: { rod: RodTraty; re: RegExp; vid?: string }[] = [
  { rod: "работы", re: /^серебро: на работу ([\d.,]+) мон/ }, { rod: "траты по карточкам", re: /^серебро: (?:большая )?трата ([\d.,]+) мон/ },
  { rod: "покупка сена", re: /^сено: куплено у соседей \d+ воз\. за ([\d.,]+) мон/ }, { rod: "жалованье", re: /^расход: жалованье — ([\d.,]+) мон/ },
  { rod: "торг сорван", re: /казна недобрала ([\d.,]+) мон/ },
];
const PRIKHOD = [/^приход: .+ — ([\d.,]+) мон\./, /^серебро: приход ([\d.,]+) мон/, /^продано на торгу: .+ за ([\d.,]+) мон/, /продан скупщику по его цене: ([\d.,]+) мон/], UPLATA = /серебром ([\d.,]+) мон/;
const monet = (re: RegExp, text: string): number => Number((re.exec(text)?.[1] ?? "0").replace(",", "."));
function schyotSerebra(zapisi: Zapis[]): { traty: Partial<Record<RodTraty, number>>; prikhod: number } {
  const traty: Partial<Record<RodTraty, number>> = {}, v = (rod: RodTraty, n: number): void => { if (n) traty[rod] = (traty[rod] ?? 0) + n; };
  let prikhod = 0;
  for (const z of zapisi) {
    for (const x of z.izmenilos) {
      for (const t of TRATY) v(t.rod, monet(t.re, x.text));
      prikhod += Math.max(0, ...PRIKHOD.map((re) => monet(re, x.text)));
    }
    // уплата по жетону: сколько ушло серебром, сказано в записи жетона — в её тексте или в переменах
    if (vid(z) === "zheton") v(z.metki.includes("подать") ? "уплата подати" : "уплата по другим жетонам", monet(UPLATA, z.text ?? "") || Math.max(0, ...z.izmenilos.map((x) => monet(UPLATA, x.text))));
  }
  return { traty, prikhod };
}

function mesyatsMerki(m: Marka, khr: KhronikaMesyatsa, n: number, pometa: boolean, bylo: { serebro: number; koshel: number; zapisey: number }): MerkaMesyatsa {
  const zapisi = m.zhurnal.slice(bylo.zapisey), poNomeru = new Map(zapisi.map((z) => [z.n, z])), s = schyotSerebra(zapisi);
  const ushlo = Object.values(s.traty).reduce((a, x) => a + x, 0);
  const otrezki = khr.dekady.flatMap((d) => d.otrezki), razygrano = otrezki.flatMap((o) => o.razygrano), kh = m.khozyaystvo, znayut = m.zapisi.lyudi;
  return {
    n, god: khr.god, mesyats: khr.mesyats, pora: GOD[khr.mesyats - 1], byudzhet: { ...khr.byudzhet }, glavnykh: Math.max(0, ...Object.values(m.ritm.glavnye)),
    otrezkov: otrezki.length, tikhikh: otrezki.filter((o) => o.tikho).length,
    okno: razygrano.filter((r) => r.vOkne).map((r) => r.ev.card.id), stol: khr.stol.map((r) => r.ev.card.id),
    udarov: khr.znanie.predvestie.udarov, sPrichinoy: khr.znanie.predvestie.sPrichinoy, posleSleda: khr.znanie.predvestie.posleSleda,
    udary: khr.znanie.predvestie.stroki.map((x) => ({
      otkuda: poNomeru.has(x.zapis) ? otkudaUdar(poNomeru.get(x.zapis)!) : "без карточки: ?", rod: x.rod,
      lyog: x.lyog !== undefined || x.sled !== undefined || !!x.prosil, doshyol: x.sled !== undefined || !!x.prosil, prosil: !!x.prosil, sam: !!x.sam, naVidu: !!x.naVidu,
      ...(x.pometa ? { pometa: x.pometa.zaMesyatsev } : {}),
    })),
    khram: prepyatstvieKhrama(m), traty: s.traty, prikhod: round1(s.prikhod), neRazneseno: round1(kh.serebro - bylo.serebro - s.prikhod + ushlo),
    izKoshelya: round1(bylo.koshel + B.marka.koshelMesyats - m.koshel),
    voprosov: khr.sobranie.voprosy.length, sporov: khr.sobranie.spory.length, zhdutStola: khr.zhdutStola, avtoritet: m.avtoritet,
    ushiStrok: khr.znanie.ushi.length, uUshey: khr.znanie.uUshey, dvorov: zhilyeDvory(m).length, koshel: Math.round(m.koshel), serebro: Math.round(kh.serebro),
    sosedi: m.storony.sosedi, zhrets: estZhrets(m), zhretsEzdit: !!m.sosedi.zhretsEzdit, pometa, soloma: !!kh.skot?.soloma, ...(kh.skot?.toshchiy ? { toshchiy: kh.skot.toshchiy } : {}),
    ...(m.mir.urozhay ? { urozhay: m.mir.urozhay } : {}), yamy: m.mesta.kromka.novoe.includes("ямы"),
    temaIzvestna: sovetniki(m).some((id) => poTemeOf(m, id).some((x) => znayut[id]?.poTeme?.includes(x.tema))),
    glavnoeIzvestno: sovetniki(m).some((id) => !!znayut[id]?.pristrastie),
  };
}

// Провести партию и снять мерки. Ручки читаются как есть: другой расклад (транжира, способ своих ушей, порог ослушания) ставит тот, кто зовёт.
export function provestiPartiyu(semya: string, manera: Manera, mesyatsev: number): MerkaPartii {
  const m = startMarka(semya), igrok = avtomat(semya, manera), dvorovBylo = zhilyeDvory(m).length, vsegoDvorovBylo = m.dvory.length;
  const p: MerkaPartii = {
    semya, manera, mesyatsy: [], gody: [], setka: {}, resheniya: [], sTemoy: false, sGlavnym: false, ushi: { leglo: 0, doshlo: 0, pogaslo: 0, lyudey: 0 },
    sPokosa: [], pokoy: { resheniy: 0, nichego: 0, sTikhim: 0, tikhiy: 0, sPokoem: 0, pokoy: 0 }, serebroBylo: m.khozyaystvo.serebro, koshelBylo: m.koshel, dvorovBylo, novykhDvorov: 0, prigovory: [],
  };
  for (let n = 1; n <= mesyatsev; n++) {
    const pometa = zapasyZastavki(m).includes("с пристрастием"), prigovorov = m.prigovory?.length ?? 0, zapisey = m.zhurnal.length;
    const bylo = { serebro: m.khozyaystvo.serebro, koshel: m.koshel, zapisey };
    p.sTemoy ||= sovetniki(m).some((id) => poTemeOf(m, id).length > 0);
    p.sGlavnym ||= sovetniki(m).some((id) => portretOf(m, id).voice.bias !== "bez");
    const khr = provestiMesyats(m, igrok);
    p.mesyatsy.push(mesyatsMerki(m, khr, n, pometa, bylo));
    for (const r of khr.dekady.flatMap((d) => d.otrezki).flatMap((o) => o.razygrano)) {
      const gde: DeckPlace | Outside | "marka" = r.ev.gde ?? "marka", kletka = `${gde}|${GOD[khr.mesyats - 1]}|${r.ev.card.level}`;
      p.setka[kletka] = (p.setka[kletka] ?? 0) + 1;
    }
    for (const z of m.zhurnal.slice(zapisey)) {
      const card = kartochka(z);
      // решил не Сенешаль: тянет ли «покой» к варианту, после которого ничего не меняется
      const varianty = card && z.reshal.kto === "chelovek" && z.vybor?.i !== undefined ? cardById(card).variants : [], vybran = varianty[z.vybor?.i ?? -1];
      if (vybran) {
        const pokoy = (v: (typeof varianty)[number]): boolean => v.words.includes("покой"), tikhiy = (v: (typeof varianty)[number]): boolean => pokoy(v) && nichegoNeMenyaetsya(v);
        p.pokoy.resheniy++; p.pokoy.nichego += Number(nichegoNeMenyaetsya(vybran));
        p.pokoy.sTikhim += Number(varianty.some(tikhiy)); p.pokoy.tikhiy += Number(tikhiy(vybran));
        p.pokoy.sPokoem += Number(varianty.some(pokoy)); p.pokoy.pokoy += Number(pokoy(vybran));
      }
      if (card && z.vybor && (KARTOCHKI_MERKI as readonly string[]).includes(card)) p.resheniya.push({ card, mesyats: n, i: z.vybor.i ?? -1, variant: z.vybor.variant, igrok: z.reshal.kto === "igrok" });
    }
    // приговор года: вехи — какими они были, когда его читали
    for (const x of (m.prigovory ?? []).slice(prigovorov)) p.prigovory.push({ god: x.god, mesyats: n, slovo: x.slovo, vekhi: Object.fromEntries(vekhi(m).map((v) => [v.id, v.vypolneno])) });
    if (!p.koncheno && ispytanieKoncheno(m)) p.koncheno = n;
  }
  for (let god = 1; god <= Math.ceil(mesyatsev / MESYATSEV_V_GODU); god++) p.gody.push(godMerki(m, god));
  const ushi = m.sledy.filter((s) => s.kanal === "ushi");
  p.ushi = { leglo: ushi.length, doshlo: ushi.filter((s) => s.doshyol).length, pogaslo: ushi.filter((s) => s.pogas && !s.doshyol).length, lyudey: m.ushi.length };
  p.sPokosa = m.zhetony.filter((z) => z.chto === ZHETON_S_POKOSA).map((z) => {
    const slovo = `жетон «${ZHETON_S_POKOSA}» закрыт`, oZakrytii = (x: Zapis): boolean => !!x.text?.includes(slovo) || x.izmenilos.some((y) => y.text.includes(slovo));
    const zakryl = z.sostoyanie === "zakryt" ? m.zhurnal.filter(oZakrytii).at(-1) : undefined;
    return { polozhen: zhetonKogda(m, z), zakryt: zakryl ? GOD[zakryl.kogda.mesyats - 1] : null, sostoyanie: z.sostoyanie };
  });
  p.novykhDvorov = m.dvory.length - vsegoDvorovBylo;
  const podat = m.zhetony.find((z) => podatnyy(z) && z.srok.god === 1);
  if (podat) p.podatMesyats = srokZhetona(podat).mesyats;
  return p;
}
