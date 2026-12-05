// Отчёт прогона нового ядра текстом (задача И38; docs/design/srez.md, раздел 7): из мерок партий (merki.ts) — разделы по мерам, у каждой меры ориентир из замысла.
// Отчёт ничего не решает и не оценивает: числа рядом с ориентиром, выводы — за автором. Набор — партии одной манеры или одного расклада ручек.
import { BALANCE as B } from "../balance";
import { DECK_PLACES, OUTSIDE, cardById, type CardLevel } from "../../data/deck";
import { GOD, PORA_SLOVA, type Pora } from "../../data/marka/calendar";
import { TRUST_STEPS } from "../../data/marka/sides";
import { TOKEN_STATES } from "../../data/marka/tokens";
import { KARTOCHKI_MERKI, MESYATSEV_V_GODU, RODY_TRAT, type GodMerki, type MerkaMesyatsa, type MerkaPartii, type PodatGoda, type UdarMerki } from "./merki";
import { KHRAM_NE_USPET, KHRAM_VSTAL } from "./player";

export interface Nabor { name: string; partii: MerkaPartii[] }

// Откуда ориентир — номера разделов замысла: строками, чтобы правило «дробных чисел в логике нет» не приняло их за числа.
const OTKUDA = { roli: "svyazi.md, 8.3", zhetony: "svyazi.md, 33.3", dvory: "naselenie.md, 3.5" };

// ---------- счёт ----------
const summa = (xs: number[]): number => xs.reduce((a, b) => a + b, 0);
const do1 = (x: number): string => String(Math.round(x * 10) / 10);
const sred = (xs: number[]): string => (xs.length ? do1(summa(xs) / xs.length) : "—");
const protsent = (a: number, b: number): string => (b ? `${Math.round((a * 100) / b)}%` : "—");
const dolya = (a: number, b: number): string => `${a} из ${b} (${protsent(a, b)})`;
const ryad = (xs: number[]): string => (xs.length ? `${Math.min(...xs)}–${Math.max(...xs)}, в среднем ${sred(xs)}` : "—");
const vRamke = (xs: number[], ot: number, do_: number): string => protsent(xs.filter((x) => x >= ot && x <= do_).length, xs.length);
const mediana = (xs: number[]): string => { const s = [...xs].sort((a, b) => a - b); return s.length ? String(s[Math.floor((s.length - 1) / 2)]) : "—"; };
const vse = (n: Nabor): MerkaMesyatsa[] => n.partii.flatMap((p) => p.mesyatsy);
const gody = (n: Nabor, god?: number): GodMerki[] => n.partii.flatMap((p) => p.gody).filter((g) => !god || g.god === god);
const PORY = [...new Set(GOD)], pole = (s: string, n: number): string => s.padEnd(n), chislo = (s: string, n: number): string => s.padStart(n);
const mesyatsGoda = (i: number): string => `${String(i + 1).padStart(2)} ${PORA_SLOVA[GOD[i]]}`;
const zagolovok = (name: string, orientir?: string): string[] => ["", `== ${name} ==`, ...(orientir ? [`ориентир: ${orientir}`] : [])];
const poSchyotu = (xs: string[]): [string, number][] => { const c = new Map<string, number>(); for (const x of xs) c.set(x, (c.get(x) ?? 0) + 1); return [...c].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])); };
const imyaKartochki = (id: string): string => { const c = cardById(id); return `${c.n} «${c.name}»`; };

// ---------- бюджет, доброе, главные роли ----------
const BYUDZHET: { pole: "skrytykh" | "epizodov" | "vybrano" | "doshlo" | "naStole"; name: string; ot: number; do_: number }[] = [
  { pole: "skrytykh", name: "скрытых событий", ot: 10, do_: 25 }, { pole: "epizodov", name: "эпизодов в окне", ot: 15, do_: 25 }, { pole: "vybrano", name: "выбрано", ot: 7, do_: 9 },
  { pole: "doshlo", name: "следов дошло", ot: 3, do_: 6 }, { pole: "naStole", name: "дел легло на стол", ot: 1, do_: 3 },
];
export function razdelByudzhet(nabory: Nabor[]): string[] {
  const out = zagolovok("Бюджет месяца", "скрытых событий 10–25; эпизодов около 20; выбрано 9; следов дошло 3–6; дел на столе 1–3 (svyazi.md, 8.4)");
  for (const n of nabory) {
    out.push(`${n.name}:`);
    for (const b of BYUDZHET) { const xs = vse(n).map((x) => x.byudzhet[b.pole]); out.push(`  ${pole(b.name, 18)} ${ryad(xs)}; месяцев в рамке ${b.ot}–${b.do_}: ${vRamke(xs, b.ot, b.do_)}`); }
    const tikhikh = summa(vse(n).map((x) => x.tikhikh)), otrezkov = summa(vse(n).map((x) => x.otrezkov));
    out.push(`  тихих отрезков (окно пусто): ${dolya(tikhikh, otrezkov)}`);
  }
  out.push("по месяцам года — в среднем на месяц: скрытых · эпизодов · выбрано · дошло · на стол · доля доброго");
  for (const n of nabory) {
    out.push(`${n.name}:`);
    for (let i = 0; i < MESYATSEV_V_GODU; i++) {
      const ms = vse(n).filter((x) => x.mesyats === i + 1), b = (p: (typeof BYUDZHET)[number]["pole"]): string => chislo(sred(ms.map((x) => x.byudzhet[p])), 5);
      out.push(`  ${pole(mesyatsGoda(i), 16)} ${BYUDZHET.map((x) => b(x.pole)).join(" ·")} · ${protsent(summa(ms.map((x) => x.byudzhet.dobrykh)), summa(ms.map((x) => x.byudzhet.vidimykh)))}`);
    }
  }
  return out;
}
export function razdelDobroe(nabory: Nabor[]): string[] {
  const out = zagolovok("Доля доброго среди видимого", "около трети (niti.md, 1.11)");
  for (const n of nabory) out.push(`${pole(n.name, 22)} ${dolya(summa(vse(n).map((x) => x.byudzhet.dobrykh)), summa(vse(n).map((x) => x.byudzhet.vidimykh)))}`);
  return out;
}
export function razdelGlavnye(nabory: Nabor[]): string[] {
  const out = zagolovok("Один человек в главной роли", `не больше двух-трёх событий в месяц (${OTKUDA.roli}); сборщик держит не больше ${B.marka.glavnykhVMesyats}`);
  for (const n of nabory) {
    const xs = vse(n).map((x) => x.glavnykh), skolko = (f: (x: number) => boolean): string => protsent(xs.filter(f).length, xs.length);
    out.push(`${pole(n.name, 22)} самый занятой человек месяца: до двух событий — ${skolko((x) => x <= 2)} месяцев; три — ${skolko((x) => x === 3)}; больше — ${skolko((x) => x > 3)}; наибольшее ${Math.max(0, ...xs)}`);
  }
  return out;
}

// ---------- повторы ----------
// Общие карточки — одна рамка на много разных дел: проситель, след, свой человек, семья у околицы; их повтор — не повтор текста.
const RAMKI = ["prosit", "po_sledu", "svoi_ushi", "u_okolitsy"];
function povtory(n: Nabor, chto: "okno" | "stol"): string[] {
  const let_ = n.partii[0] ? n.partii[0].mesyatsy.length / MESYATSEV_V_GODU : 1, chteniy: number[] = [], raznykh: number[] = [], dvazhdy: number[] = [], trizhdy: number[] = [], razryvy: number[] = [];
  const poKartochke = new Map<string, number>();
  for (const p of n.partii) {
    const kogda = new Map<string, number[]>();
    for (const m of p.mesyatsy) for (const id of m[chto]) kogda.set(id, [...(kogda.get(id) ?? []), m.n]);
    chteniy.push(summa([...kogda.values()].map((x) => x.length))); raznykh.push(kogda.size);
    dvazhdy.push([...kogda.values()].filter((x) => x.length >= 2).length); trizhdy.push([...kogda.values()].filter((x) => x.length >= 3).length);
    for (const [id, ms] of kogda) {
      poKartochke.set(id, (poKartochke.get(id) ?? 0) + ms.length);
      for (let i = 1; i < ms.length; i++) razryvy.push(ms[i] - ms[i - 1]);
    }
  }
  const istoriy = (ot: number): string => sred(n.partii.map((p) => {
    const schyot = new Map<string, number>();
    for (const m of p.mesyatsy) for (const id of m[chto]) if (!RAMKI.includes(id)) schyot.set(id, (schyot.get(id) ?? 0) + 1);
    return [...schyot.values()].filter((x) => x >= ot).length;
  }));
  const chashche = [...poKartochke].sort((a, b) => b[1] - a[1]).slice(0, 8).map(([id, v]) => `${imyaKartochki(id)} — ${do1(v / n.partii.length)}`);
  const razryv = (ot: number, do_: number): string => protsent(razryvy.filter((x) => x >= ot && x <= do_).length, razryvy.length);
  return [
    `${n.name}, ${chto === "okno" ? "окно дела" : "стол"} — за партию (${do1(let_)} г.): прочитано ${sred(chteniy)}, разных карточек ${sred(raznykh)}; дважды и чаще — ${sred(dvazhdy)}, трижды и чаще — ${sred(trizhdy)}`,
    `  между двумя выходами одной карточки: в тот же месяц — ${razryv(0, 0)}; через 1–2 месяца — ${razryv(1, 2)}; через 3–11 — ${razryv(3, 11)}; через год и больше — ${razryv(12, 999)} (всего повторов ${razryvy.length})`,
    `  без общих карточек (${RAMKI.map(imyaKartochki).join(", ")}): дважды и чаще — ${istoriy(2)} карточек на партию, трижды и чаще — ${istoriy(3)}`,
    `  чаще всех, выходов на партию: ${chashche.join("; ") || "—"}`,
  ];
}
export function razdelPovtory(nabory: Nabor[]): string[] {
  return [...zagolovok("Повторы в окне дела и на столе", "тот же текст — не чаще двух раз за акт (36 месяцев); эпизод календарного дела — раз в акт (svyazi.md, 21.8)"), ...nabory.flatMap((n) => [...povtory(n, "okno"), ...povtory(n, "stol")])];
}

// ---------- сетка покрытия ----------
const UROVNI: { id: CardLevel; name: string }[] = [{ id: "lichnoe", name: "личное" }, { id: "dolzhnostnoe", name: "должностное" }, { id: "peresechenie", name: "пересечение" }, { id: "stol", name: "стол" }];
const MESTA_SETKI: { id: string; name: string }[] = [...DECK_PLACES.map((p) => ({ id: p.id as string, name: p.name })), ...Object.entries(OUTSIDE).map(([id, name]) => ({ id, name })), { id: "marka", name: "без места" }];
export function razdelSetka(n: Nabor): string[] {
  const out = zagolovok(`Сетка покрытия «место × пора × уровень» — ${n.name}`, "где сборщику нечего вытянуть (svyazi.md, 21.8); в клетке — событий на партию за год, «·» — ни одного ни в одной партии");
  const let_ = n.partii[0] ? n.partii[0].mesyatsy.length / MESYATSEV_V_GODU : 1, vKletke = (mesto: string, pora: Pora, u: CardLevel): number => summa(n.partii.map((p) => p.setka[`${mesto}|${pora}|${u}`] ?? 0));
  let pustykh = 0;
  for (const u of UROVNI) {
    out.push(`уровень «${u.name}»:`, `  ${pole("", 26)}${PORY.map((p) => chislo(PORA_SLOVA[p].slice(0, 7), 8)).join("")}`);
    for (const mesto of MESTA_SETKI) {
      const kletki = PORY.map((p) => vKletke(mesto.id, p, u.id));
      pustykh += kletki.filter((x) => !x).length;
      out.push(`  ${pole(mesto.name, 26)}${kletki.map((x) => chislo(x ? do1(x / n.partii.length / let_) : "·", 8)).join("")}`);
    }
  }
  out.push(`пустых клеток: ${dolya(pustykh, UROVNI.length * MESTA_SETKI.length * PORY.length)}`);
  for (const mesto of MESTA_SETKI) {
    const pustye = PORY.filter((p) => UROVNI.every((u) => !vKletke(mesto.id, p, u.id)));
    if (pustye.length) out.push(`  ${mesto.name}: ни одного события — ${pustye.map((p) => PORA_SLOVA[p]).join(", ")}`);
  }
  return out;
}

// ---------- предвестие, вопросы права, ослушания ----------
const UDAR_BEZ_KARTOCHKI: Record<string, string> = { otlozhennoe: "отложенный исход", dvor_ushyol: "двор ушёл", dvor_chastyu: "двор ушёл частью", nabeg: "набег" };
const otkudaSlovo = (k: string): string => (k.startsWith("карточка ") ? imyaKartochki(k.slice(9)) : k.replace(/^без карточки: (.+)$/, (_, vid: string) => UDAR_BEZ_KARTOCHKI[vid] ?? `без карточки: ${vid}`));
// Общая доля по счёту И38 — все удары разом, без родов: снимок прогона И38 на тридцати семенах, для строки «было — стало».
const BYLO_I38: Record<string, string> = { "на испытание": "1 из 45 (2%)", "по натуре": "4 из 84 (5%)", "случайно": "6 из 98 (6%)" };
export function razdelPredvestie(nabory: Nabor[]): string[] {
  const out = zagolovok("Предвестие", "первая ступень лестницы (svyazi.md, 19.1): причина удара из рода «люди и место» кладёт след у носителя раньше удара; дойдёт ли он — дело игрока. «Счёт» предупреждает помета жетона, «случай» в долю не идёт");
  for (const n of nabory) {
    const udary = n.partii.flatMap((p) => p.mesyatsy.flatMap((m) => m.udary)), roda = (rod: UdarMerki["rod"]): UdarMerki[] => udary.filter((x) => x.rod === rod);
    const lyudi = roda("lyudi"), schyot = roda("schyot"), sluchay = roda("sluchay"), bezSleda = lyudi.filter((x) => !x.lyog);
    const otkuda = (xs: UdarMerki[], f: (x: UdarMerki) => boolean = () => true): string =>
      poSchyotu(xs.map((x) => x.otkuda)).slice(0, 8).map(([k, v]) => `${otkudaSlovo(k)} — ${xs.filter((x) => x.otkuda === k && f(x)).length} из ${v}`).join("; ") || "—";
    out.push(`${n.name}: ударов ${udary.length} (${do1(udary.length / Math.max(1, n.partii.length))} на партию): люди и место — ${lyudi.length}, счёт — ${schyot.length}, случай — ${sluchay.length}`);
    out.push(`  люди и место: след причины лёг у носителя раньше удара — ${dolya(lyudi.filter((x) => x.lyog).length, lyudi.length)}; дошёл до Сенешаля раньше удара — ${dolya(lyudi.filter((x) => x.doshyol).length, lyudi.length)}, из них человек сам приходил просить — ${lyudi.filter((x) => x.prosil).length}`);
    out.push(`    без следа — ${bezSleda.length}: решил сам Сенешаль — ${bezSleda.filter((x) => x.sam).length}; причина стояла на виду — ${bezSleda.filter((x) => !x.sam && x.naVidu).length}; ни следа, ни вида — ${bezSleda.filter((x) => !x.sam && !x.naVidu).length}`);
    out.push(`    по источникам, след лёг — из скольких: ${otkuda(lyudi, (x) => x.lyog)}`);
    const sPometoy = schyot.filter((x) => x.pometa !== undefined), za = (ot: number, do_: number): number => sPometoy.filter((x) => x.pometa! >= ot && x.pometa! <= do_).length;
    out.push(`  счёт: помета жетона «впритык» или «под угрозой» была на виду раньше удара — ${dolya(sPometoy.length, schyot.length)}; за три месяца и раньше — ${za(3, 999)}, за два — ${za(2, 2)}, за месяц — ${za(1, 1)}, только в месяц срока — ${za(0, 0)} (до него примерка сходилась)`);
    out.push(`    по источникам, с пометой — из скольких: ${otkuda(schyot, (x) => x.pometa !== undefined)}`);
    out.push(`  случай (в долю не идёт): ${sluchay.length}${sluchay.length ? ` — ${otkuda(sluchay)}` : ""}`);
    const udarov = summa(vse(n).map((x) => x.udarov)), posle = summa(vse(n).map((x) => x.posleSleda));
    out.push(`  прежняя общая доля — все удары разом, после дошедшего следа причины: было ${BYLO_I38[n.name] ?? "—"} (снимок И38), стало ${dolya(posle, udarov)}; с причиной в журнале — ${dolya(summa(vse(n).map((x) => x.sPrichinoy)), udarov)}`);
  }
  return out;
}
export function razdelVoprosy(nabory: Nabor[]): string[] {
  const out = zagolovok("Вопросы права по месяцам года", "около одного в месяц в первом полугодии, реже потом (srez.md, 27, ответ 1)");
  for (const n of nabory) {
    const poMesyatsu = (i: number): number[] => vse(n).filter((x) => x.mesyats === i + 1).map((x) => x.voprosov), polgoda = (ot: number, do_: number): string => sred(vse(n).filter((x) => x.mesyats >= ot && x.mesyats <= do_).map((x) => x.voprosov));
    out.push(`${n.name}: в первом полугодии ${polgoda(1, 6)} в месяц, во втором ${polgoda(7, 12)}; споров при всех — ${sred(vse(n).map((x) => x.sporov))} в месяц`);
    out.push(`  по месяцам: ${GOD.map((_, i) => `${i + 1} — ${sred(poMesyatsu(i))}`).join("; ")}`);
  }
  return out;
}
const oslushaniyStroka = (n: Nabor): string => {
  const xs = gody(n).map((g) => g.oslushaniy), vskrylos = gody(n).map((g) => g.vskrylos);
  return `за год на партию ${ryad(xs)}; ни одного — ${protsent(xs.filter((x) => !x).length, xs.length)} партий, одно-три — ${vRamke(xs, 1, 3)}, больше — ${protsent(xs.filter((x) => x > 3).length, xs.length)}; вскрылось ${sred(vskrylos)}`;
};
export function razdelOslushaniya(nabory: Nabor[], razvyortka: { porog: number; nabor: Nabor }[]): string[] {
  const out = zagolovok("Ослушания", `одно-три за год на партию (srez.md, 25, ответ 8); порог marka.oslushaniePorog сейчас ${B.marka.oslushaniePorog}`);
  for (const n of nabory) out.push(`${pole(n.name, 22)} ${oslushaniyStroka(n)}`);
  if (razvyortka.length) out.push("развёртка порога (манера «на испытание»):", ...razvyortka.map((x) => `  порог ${pole(String(x.porog), 5)} ${oslushaniyStroka(x.nabor)}`));
  return out;
}

// ---------- подать ----------
const PODAT: Record<PodatGoda["itog"], string> = { zakryta: "закрыта сполна", nedoimka: "малая недоимка в книгу", sorvana: "сорвана", lezhit: "ещё лежит", net: "жетона нет" };
export function razdelPodat(nabory: Nabor[]): string[] {
  const out = zagolovok("Подать у бережливого и у транжиры", "бережливый закрывает в большинстве партий, транжира срывает с малой недоимкой (srez.md, 29, ответ 1)");
  for (const n of nabory) {
    const let_ = Math.max(0, ...n.partii.map((p) => p.gody.length));
    for (let god = 1; god <= let_; god++) {
      const g = gody(n, god), stroka = (Object.keys(PODAT) as PodatGoda["itog"][]).map((k) => [k, g.filter((x) => x.podat.itog === k).length] as const).filter(([, v]) => v > 0).map(([k, v]) => `${PODAT[k]} — ${v}`);
      const nedoimki = g.filter((x) => x.podat.nedoimka > 0).map((x) => x.podat.nedoimka), sryvy = g.filter((x) => x.podat.itog === "sorvana").map((x) => x.podat.neKhvatilo);
      out.push(`${pole(n.name, 22)} ${let_ > 1 ? `год ${god}: ` : ""}${stroka.join("; ")} (партий ${g.length})${nedoimki.length ? `; недоимка в книгу — ${ryad(nedoimki)} мон.` : ""}${sryvy.length ? `; при срыве не хватило ${ryad(sryvy)} мон.` : ""}; урок — ${sred(g.map((x) => x.podat.nado))} мон.`);
    }
  }
  return out;
}

// Куда ушло серебро за первый год и тронут ли кошель к сроку подати (И38а): только счёт, по строкам журнала.
export function razdelSerebro(nabory: Nabor[]): string[] {
  const out = zagolovok("Серебро за первый год: куда ушло, по родам трат, и кошель к сроку подати", "строка к разговору о транжире (srez.md, 45, ответ автора 4); на партию, в среднем, монет");
  for (const n of nabory) {
    const god = (p: MerkaPartii): MerkaMesyatsa[] => p.mesyatsy.filter((m) => m.n <= MESYATSEV_V_GODU), zaGod = (f: (m: MerkaMesyatsa) => number): string => sred(n.partii.map((p) => summa(god(p).map(f))));
    const doSroka = (p: MerkaPartii): number => summa(god(p).filter((m) => m.n <= (p.podatMesyats ?? MESYATSEV_V_GODU)).map((m) => m.izKoshelya));
    const tronut = n.partii.filter((p) => doSroka(p) > 0), srok = n.partii.map((p) => p.podatMesyats).filter((x): x is number => !!x);
    out.push(`${n.name} (партий ${n.partii.length}): серебро казны на старте ${sred(n.partii.map((p) => p.serebroBylo))}, на конец года ${sred(n.partii.map((p) => god(p).at(-1)?.serebro ?? 0))}; приход серебром за год ${zaGod((m) => m.prikhod)}`);
    out.push(`  ушло: ${RODY_TRAT.map((r) => `${r} — ${zaGod((m) => m.traty[r] ?? 0)}`).join("; ")}; не разнесено по строкам — ${zaGod((m) => m.neRazneseno)}`);
    out.push(`  до срока подати (месяц ${mediana(srok)}): ${RODY_TRAT.filter((r) => !r.startsWith("уплата")).map((r) => `${r} — ${sred(n.partii.map((p) => summa(god(p).filter((m) => m.n < (p.podatMesyats ?? MESYATSEV_V_GODU)).map((m) => m.traty[r] ?? 0))))}`).join("; ")}`);
    out.push(`  кошель Сенешаля: на старте ${sred(n.partii.map((p) => p.koshelBylo))}; к сроку подати тронут — в ${dolya(tronut.length, n.partii.length)} партий${tronut.length ? `, ушло из него ${ryad(tronut.map(doSroka))}` : ""}; за весь год из кошеля — ${zaGod((m) => m.izKoshelya)}`);
  }
  return out;
}

// ---------- знание: пристрастие, помета, свои уши ----------
const pervyy = (p: MerkaPartii, f: (m: MerkaMesyatsa) => boolean, do_ = MESYATSEV_V_GODU): number | undefined => p.mesyatsy.find((m) => m.n <= do_ && f(m))?.n;
export function razdelPristrastie(nabory: Nabor[]): string[] {
  const out = zagolovok("Находка пристрастия по теме и помета в заставке", "в партиях, где такой советник есть, за год вскрылось больше чем в половине (srez.md, 23, ответ 1)");
  for (const n of nabory) {
    const sTemoy = n.partii.filter((p) => p.sTemoy), nashli = sTemoy.map((p) => pervyy(p, (m) => m.temaIzvestna)).filter((x): x is number => !!x);
    const sGlavnym = n.partii.filter((p) => p.sGlavnym), glavnoe = sGlavnym.map((p) => pervyy(p, (m) => m.glavnoeIzvestno)).filter((x): x is number => !!x);
    const pomety = n.partii.map((p) => pervyy(p, (m) => m.pometa)).filter((x): x is number => !!x);
    out.push(`${n.name}:`);
    out.push(`  по теме: советник с таким пристрастием — в ${dolya(sTemoy.length, n.partii.length)} партий; за год вскрылось — ${dolya(nashli.length, sTemoy.length)}; месяц находки — медиана ${mediana(nashli)}`);
    out.push(`  главное пристрастие: есть в ${dolya(sGlavnym.length, n.partii.length)} партий; за год вскрылось — ${dolya(glavnoe.length, sGlavnym.length)}; месяц находки — медиана ${mediana(glavnoe)}`);
    out.push(`  помета «по записям — с пристрастием» у слова о запасах в заставке: показалась за год в ${dolya(pomety.length, n.partii.length)} партий; первый раз — медиана ${mediana(pomety)}-й месяц`);
  }
  return out;
}
export function razdelUshi(nabory: Nabor[]): string[] {
  const out = zagolovok("Свои уши при двух способах", "решит автор, читая месяцы (svyazi.md, 19.1): способ 0 — следы своих людей приходят только эпизодом; способ 1 — и строкой в конце месяца");
  for (const n of nabory) {
    const p = n.partii, u = (f: (x: MerkaPartii["ushi"]) => number): string => sred(p.map((x) => f(x.ushi)));
    const sledy = `за партию у них легло следов ${u((x) => x.leglo)}, дошло ${u((x) => x.doshlo)}, погасло невзятыми ${u((x) => x.pogaslo)}`, mes = vse(n);
    const vMesyats = `строк в конце месяца ${sred(mes.map((x) => x.ushiStrok))}; ждёт у своих людей на конец месяца ${sred(mes.map((x) => x.uUshey))}; всего следов дошло за месяц ${sred(mes.map((x) => x.byudzhet.doshlo))}`;
    out.push(`${pole(n.name, 26)} своих людей к концу ${u((x) => x.lyudey)}; ${sledy}; ${vMesyats}`);
  }
  return out;
}

// ---------- жетоны, авторитет, стол, дворы ----------
export function razdelZhetony(nabory: Nabor[]): string[] {
  const out = zagolovok("Жетоны и авторитет за год", `8–14 жетонов; авторитет не копится в потолок (${B.marka.avtoritetPotolok}) и не падает в ноль (${OTKUDA.zhetony})`);
  for (const n of nabory) {
    const g = gody(n), zh = g.map((x) => x.zhetonov), av = vse(n).map((x) => x.avtoritet), kontsy = n.partii.map((p) => p.mesyatsy.at(-1)?.avtoritet ?? 0);
    out.push(`${n.name}:`);
    out.push(`  жетонов со сроком в году: ${ryad(zh)}; лет в рамке 8–14: ${vRamke(zh, 8, 14)}; закрыто ${sred(g.map((x) => x.zakryto))}, сорвано ${sred(g.map((x) => x.sorvano))}`);
    out.push(`  авторитет на конец месяца: ${ryad(av)}; месяцев в потолке — ${protsent(av.filter((x) => x >= B.marka.avtoritetPotolok).length, av.length)}, в нуле — ${protsent(av.filter((x) => x <= 0).length, av.length)}; на конец партии ${ryad(kontsy)}; сгорело сверх потолка за год ${sred(g.map((x) => x.sgorelo))}`);
    out.push(`  по месяцам года, в среднем: ${GOD.map((_, i) => sred(vse(n).filter((x) => x.mesyats === i + 1).map((x) => x.avtoritet))).join(" · ")}`);
  }
  return out;
}
export function razdelStol(nabory: Nabor[]): string[] {
  const out = zagolovok("Очередь стола", `дело сгнило — редко, но бывает (svyazi.md, 26); за стол Сенешаль берёт до ${B.marka.stolDel} дел в месяц`);
  for (const n of nabory) {
    const sgnilo = gody(n).map((g) => g.sgnilo);
    out.push(`${pole(n.name, 22)} сгнило за год на партию ${ryad(sgnilo)}; лет хотя бы с одним — ${protsent(sgnilo.filter((x) => x > 0).length, sgnilo.length)}; ждут следующего месяца — ${ryad(vse(n).map((x) => x.zhdutStola))}; решено за столом в месяц ${sred(vse(n).map((x) => x.stol.length))}`);
  }
  return out;
}
export function razdelDvory(nabory: Nabor[]): string[] {
  const out = zagolovok("Дворы", `убыль и прибыль соизмеримы; испытание держится на решениях (${OTKUDA.dvory}); веха — ${B.marka.dvoryTsel} жилых дворов`);
  for (const n of nabory) {
    const let_ = Math.max(0, ...n.partii.map((p) => p.gody.length)), bylo = n.partii.map((p) => p.dvorovBylo);
    const naKonets = (god: number): number[] => n.partii.map((p) => p.mesyatsy.find((m) => m.n === god * MESYATSEV_V_GODU)?.dvorov).filter((x): x is number => x !== undefined);
    out.push(`${n.name}: жилых дворов на старте ${ryad(bylo)}; ${Array.from({ length: let_ }, (_, i) => `к концу года ${i + 1} — ${ryad(naKonets(i + 1))}`).join("; ")}`);
    const g = gody(n), zver = `набегов ${sred(g.map((x) => x.nabegov))}, из них со скотом ${sred(g.map((x) => x.skotPorvan))}; голов в книгу ${sred(g.map((x) => x.golov))}`;
    out.push(`  за год на партию: ушло целиком ${sred(g.map((x) => x.ushloDvorov))}, частью ${sred(g.map((x) => x.ushloChastyu))}; новых дворов за партию ${ryad(n.partii.map((p) => p.novykhDvorov))}; ${zver}`);
    const itog = n.partii.map((p) => (p.mesyatsy.at(-1)?.dvorov ?? p.dvorovBylo) - p.dvorovBylo);
    out.push(`  итог партии: дворов прибыло у ${protsent(itog.filter((x) => x > 0).length, itog.length)}, убыло у ${protsent(itog.filter((x) => x < 0).length, itog.length)}; разница ${ryad(itog)}`);
  }
  return out;
}

// ---------- решения по карточкам: ямы, солома, знамение ----------
const KARTOCHKA_MERKI: Record<(typeof KARTOCHKI_MERKI)[number], string> = { znamenie: "158 «Знамение»", seno_do_travy: "178 «Сена до травы не хватит»", yamy_do_smotra: "151 «Ямы до смотра»", noch_ottepeli: "162 «Ночь оттепели»" };
// Решения по карточке за срок: у скольких партий она вышла, что выбирали и кто — все решения, а не только первое.
function resheniya(partii: MerkaPartii[], card: (typeof KARTOCHKI_MERKI)[number], ot = 1, do_ = MESYATSEV_V_GODU): string {
  const vSrok = (p: MerkaPartii) => p.resheniya.filter((r) => r.card === card && r.mesyats >= ot && r.mesyats <= do_), vse_ = partii.flatMap(vSrok);
  const stroki = poSchyotu(vse_.map((r) => `«${r.variant}»${r.igrok ? " (Сенешаль)" : ""}`)).map(([v, k]) => `${v} — ${k} (${protsent(k, vse_.length)})`);
  return `${KARTOCHKA_MERKI[card]}: вышла в ${dolya(partii.filter((p) => vSrok(p).length).length, partii.length)} партий, решений ${vse_.length}${stroki.length ? `: ${stroki.join("; ")}` : ""}`;
}
export function razdelZnamenie(nabory: Nabor[]): string[] {
  const out = zagolovok("Староста при «Знамении»", "ориентир чата: «промолчать» — не больше половины, «сказать Сенешалю» — около трети, «пообещать жреца» — около одной партии из шести (srez.md, 43)");
  for (const n of nabory) out.push(`${n.name}: ${resheniya(n.partii, "znamenie", 1, n.partii[0]?.mesyatsy.length ?? MESYATSEV_V_GODU)}`);
  return out;
}
// Тянет ли «покой» к варианту, после которого ничего не меняется, когда решает не Сенешаль (И38а): только счёт.
export function razdelPokoy(nabory: Nabor[]): string[] {
  const out = zagolovok("«Покой» и «ничего не делать», когда решает не Сенешаль", "строка в «Замечено» (srez.md, 45, ответ автора 1): править — нет, только доля; «ничего не делать» — вариант, после которого ничего не меняется, кроме чьей-то обиды");
  for (const n of nabory) {
    const s = (f: (p: MerkaPartii["pokoy"]) => number): number => summa(n.partii.map((p) => f(p.pokoy)));
    out.push(`${pole(n.name, 22)} решений не Сенешаля ${s((x) => x.resheniy)}; выбрано «ничего не делать» — ${dolya(s((x) => x.nichego), s((x) => x.resheniy))}`);
    out.push(`  среди вариантов был «покой — ничего не делать» — ${s((x) => x.sTikhim)} решений, он и выбран — ${dolya(s((x) => x.tikhiy), s((x) => x.sTikhim))}; был любой вариант с меткой «покой» — ${s((x) => x.sPokoem)}, он выбран — ${dolya(s((x) => x.pokoy), s((x) => x.sPokoem))}`);
  }
  return out;
}
export function razdelYamy(nabory: Nabor[]): string[] {
  const out = zagolovok("Ямы «после смотра»", "доля сделанных к концу месяца и что зверь делает с недоделанными (srez.md, 44, «Замечено», 4)");
  for (const n of nabory) {
    const posle = n.partii.filter((p) => /после смотра/i.test(p.resheniya.find((r) => r.card === "yamy_do_smotra" && r.mesyats === 1)?.variant ?? ""));
    const kMesyatsu = (ps: MerkaPartii[], k: number): number => ps.filter((p) => p.mesyatsy.find((m) => m.n === k)?.yamy).length;
    const gruppa = (name: string, ps: MerkaPartii[]): string => {
      const g = ps.map((p) => p.gody[0]).filter((x) => !!x), s = (f: (x: GodMerki) => number): string => sred(g.map(f));
      return `  ${name} (партий ${ps.length}): за год набегов ${s((x) => x.nabegov)}, со скотом ${s((x) => x.skotPorvan)}, «зверь бьёт» на месте ${s((x) => x.zverBil)}, голов в книгу ${s((x) => x.golov)}, дворов ушло ${s((x) => x.ushloDvorov)}; ${resheniya(ps, "noch_ottepeli", 1, ps[0]?.mesyatsy.length ?? MESYATSEV_V_GODU)}`;
    };
    out.push(`${n.name}: ${resheniya(n.partii, "yamy_do_smotra", 1, 1)}`);
    out.push(`  «Рыть после смотра» — ${posle.length} партий: ямы вырыты к концу ледохода — ${dolya(kMesyatsu(posle, 1), posle.length)}; к концу сева — ${dolya(kMesyatsu(posle, 2), posle.length)}; к концу года — ${dolya(kMesyatsu(posle, MESYATSEV_V_GODU), posle.length)}`);
    out.push(`  все партии: ямы к концу ледохода — ${dolya(kMesyatsu(n.partii, 1), n.partii.length)}; к концу года — ${dolya(kMesyatsu(n.partii, MESYATSEV_V_GODU), n.partii.length)}`);
    out.push(gruppa("ямы к концу ледохода вырыты", n.partii.filter((p) => p.mesyatsy[0]?.yamy)), gruppa("ямы к концу ледохода не вырыты", n.partii.filter((p) => !p.mesyatsy[0]?.yamy)));
  }
  return out;
}
const doverie = (id: string | null): string => TRUST_STEPS.find((x) => x.id === id)?.name ?? "стороны нет";
const UROZHAY = { dobryy: "добрый", khudoy: "худой", obychnyy: "обычный" };
export function razdelSoloma(nabory: Nabor[]): string[] {
  const out = zagolovok("«Солома» у автомата", `как часто и во что обходится урожаю (srez.md, 44, «Замечено», 3): тощий скот — счёт урожая в сев вниз на ${B.marka.toshchiySkotUrozhay}, падёж — на ${B.marka.padyozhUrozhay}`);
  for (const n of nabory) {
    // урожай года решается к жатве: смотрим конец шестого месяца; скот — каким дошёл до сева: конец первого месяца
    const urozhay = (ps: MerkaPartii[]): string => poSchyotu(ps.map((p) => UROZHAY[p.mesyatsy.find((m) => m.n === 6)?.urozhay ?? "obychnyy"])).map(([v, k]) => `${v} — ${k}`).join(", ") || "—";
    const soloma = n.partii.filter((p) => p.mesyatsy[0]?.soloma), toshchiy = n.partii.filter((p) => p.mesyatsy[0]?.toshchiy === "toshchiy"), padyozh = n.partii.filter((p) => p.mesyatsy[0]?.toshchiy === "padyozh");
    const syt = n.partii.filter((p) => !p.mesyatsy[0]?.toshchiy);
    out.push(`${n.name}, ледоход первого года: ${resheniya(n.partii, "seno_do_travy", 1, 1)}`);
    out.push(`  за всю партию: ${resheniya(n.partii, "seno_do_travy", 1, n.partii[0]?.mesyatsy.length ?? MESYATSEV_V_GODU)}`);
    out.push(`  к севу первого года: на соломе — ${dolya(soloma.length, n.partii.length)} партий; скот тощий — ${toshchiy.length}, падёж — ${padyozh.length}`);
    out.push(`  урожай первого года: скот сыт (${syt.length}) — ${urozhay(syt)}; тощий (${toshchiy.length}) — ${urozhay(toshchiy)}; падёж (${padyozh.length}) — ${urozhay(padyozh)}`);
    const pozzhe = n.partii.filter((p) => p.mesyatsy.some((m) => m.n > 1 && m.soloma)).length;
    if (n.partii[0]?.mesyatsy.length > MESYATSEV_V_GODU) out.push(`  солома в следующие зимы — в ${dolya(pozzhe, n.partii.length)} партий`);
  }
  return out;
}
export function razdelSPokosa(nabory: Nabor[]): string[] {
  const out = zagolovok("Жетон «долг деревне — с покоса»", "закрывается на покосе — в межень (srez.md, 44, «Замечено», 5)");
  for (const n of nabory) {
    const zh = n.partii.flatMap((p) => p.sPokosa), zakryt = zh.filter((z) => z.sostoyanie === "zakryt");
    const kogda = poSchyotu(zakryt.map((z) => (z.zakryt ? PORA_SLOVA[z.zakryt as Pora] : "запись не найдена"))).map(([v, k]) => `${v} — ${k}`).join(", ");
    const prochie = poSchyotu(zh.filter((z) => z.sostoyanie !== "zakryt").map((z) => TOKEN_STATES[z.sostoyanie as keyof typeof TOKEN_STATES] ?? z.sostoyanie)).map(([v, k]) => `${v} — ${k}`).join(", ");
    out.push(`${pole(n.name, 22)} положен ${zh.length} раз в ${n.partii.filter((p) => p.sPokosa.length).length} партиях; закрыт — ${zakryt.length}${kogda ? ` (${kogda})` : ""}${prochie ? `; прочие: ${prochie}` : ""}`);
  }
  return out;
}

// ---------- манера «на испытание»: соседи, жрец, вехи, кошель ----------
// Почему веха «храм и жрец» не встала к приговору последнего года испытания (И38а): по партиям — что стояло между маркой и вехой на конец каждого месяца
// до приговора. Только счёт: «главное» — препятствие, что держалось дольше всех; «последнее» — в последний месяц, когда работа ещё успевала.
function khram(n: Nabor): string[] {
  const god = B.marka.ispytanieLet, sPrigovorom = n.partii.map((p) => ({ p, pr: p.prigovory.find((x) => x.god === god) })).filter((x) => !!x.pr);
  if (!sPrigovorom.length) return [];
  const neVstala = sPrigovorom.filter((x) => !x.pr!.vekhi["храм и жрец"]);
  const doPrigovora = (x: (typeof sPrigovorom)[number]): string[] => x.p.mesyatsy.filter((m) => m.n < x.pr!.mesyats).map((m) => m.khram), zhivye = (xs: string[]): string[] => xs.filter((k) => k !== KHRAM_NE_USPET && k !== KHRAM_VSTAL);
  const schyot = (xs: string[]): string => poSchyotu(xs).map(([k, v]) => `${k} — ${v}`).join("; ") || "—";
  const glavnoe = neVstala.map((x) => poSchyotu(zhivye(doPrigovora(x)))[0]?.[0] ?? KHRAM_NE_USPET), poslednee = neVstala.map((x) => zhivye(doPrigovora(x)).at(-1) ?? KHRAM_NE_USPET);
  return [
    `  веха «храм и жрец» к приговору года ${god} не встала — в ${dolya(neVstala.length, sPrigovorom.length)} партий; почему — по концам месяцев до приговора:`,
    `    месяцев по препятствиям, все эти партии: ${schyot(neVstala.flatMap(doPrigovora))}`,
    `    главное препятствие партии (держалось дольше всех): ${schyot(glavnoe)}`,
    `    последнее, пока работа ещё успевала: ${schyot(poslednee)}`,
    `    ни одного месяца со жрецом до приговора — ${neVstala.filter((x) => doPrigovora(x).every((k) => k === "нет жреца")).length} партий; жрец был хоть месяц — ${neVstala.filter((x) => doPrigovora(x).some((k) => k !== "нет жреца")).length}`,
  ];
}
export function razdelIspytanie(nabory: Nabor[]): string[] {
  const out = zagolovok("Цели манеры «на испытание»: соседи ладят, жрец ездит, вехи к приговору, кошель по годам", "ответы автора на вопросы И37г1и (srez.md, 38)");
  for (const n of nabory) {
    const let_ = Math.max(0, ...n.partii.map((p) => p.gody.length)), naKonets = (god: number): MerkaMesyatsa[] => n.partii.map((p) => p.mesyatsy.find((m) => m.n === god * MESYATSEV_V_GODU)).filter((x) => !!x);
    const ladyat = (m: MerkaMesyatsa): boolean => m.sosedi === "ladyat" || m.sosedi === "zaodno";
    const kogdaLadyat = n.partii.map((p) => p.mesyatsy.find(ladyat)?.n).filter((x): x is number => !!x), kogdaZhrets = n.partii.map((p) => p.mesyatsy.find((m) => m.zhretsEzdit)?.n).filter((x): x is number => !!x);
    out.push(`${n.name} (партий ${n.partii.length}, лет ${let_}):`);
    out.push(`  соседи «ладят» или выше хоть раз — ${dolya(kogdaLadyat.length, n.partii.length)}, впервые — медиана ${mediana(kogdaLadyat)}-й месяц; жрец союза ездит хоть раз — ${dolya(kogdaZhrets.length, n.partii.length)}, впервые — медиана ${mediana(kogdaZhrets)}-й месяц`);
    for (let god = 1; god <= let_; god++) {
      const k = naKonets(god), slova = poSchyotu(k.map((m) => doverie(m.sosedi))).map(([v, c]) => `${v} — ${c}`).join(", ");
      out.push(`  конец года ${god}: соседи ${slova}; жрец союза ездит у ${dolya(k.filter((m) => m.zhretsEzdit).length, k.length)}, жрец есть (свой или союза) у ${dolya(k.filter((m) => m.zhrets).length, k.length)}; кошель ${ryad(k.map((m) => m.koshel))} мон.; серебро казны ${ryad(k.map((m) => m.serebro))}`);
    }
    for (let god = 1; god <= let_; god++) {
      const pr = n.partii.flatMap((p) => p.prigovory.filter((x) => x.god === god));
      if (!pr.length) continue;
      const vekhi = Object.keys(pr[0].vekhi).map((v) => `${v} — ${dolya(pr.filter((x) => x.vekhi[v]).length, pr.length)}`).join("; ");
      out.push(`  приговор года ${god}: ${poSchyotu(pr.map((x) => `«${x.slovo}»`)).map(([v, c]) => `${v} — ${c}`).join(", ")}`, `    вехи при приговоре: ${vekhi}`);
    }
    out.push(...khram(n));
    const srok = (B.marka.ispytanieLet - 1) * MESYATSEV_V_GODU + GOD.indexOf("sanny_put") + 1, ranshe = n.partii.filter((p) => p.koncheno && p.koncheno < srok).map((p) => p.koncheno!);
    if (let_ >= B.marka.ispytanieLet || ranshe.length) out.push(`  испытание кончилось раньше приговора третьего года (месяц ${srok}): ${dolya(ranshe.length, n.partii.length)}${ranshe.length ? `, месяц — ${ryad(ranshe)}` : ""}`);
  }
  return out;
}
