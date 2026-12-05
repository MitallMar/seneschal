// Дворы старта (задача И36; замысел — docs/design/naselenie.md, 1 и 3; числа — docs/design/svyazi.md, 48.4): состав двора, достаток, льгота, ссуда и долги,
// родство между дворами. Двор складывается из людей: глава, жена, дети, старики; руки и рты считаются по ним.
import type { OriginDef } from "../../data/origins";
import { ORIGINS } from "../../data/origins";
import { DOLGI_DVOROV, DVOR_LET, ORIGIN_SEMYI, SSUDA, type Derevnya, type MasterDef } from "../../data/marka/people";
import { BALANCE as B } from "../balance";
import type { Rng } from "../rng";
import { makeFamily } from "../health";
import { placeWeight } from "../natura";
import { chelovek, vozrast, type Dom, type Dostatok, type Dvor, type Marka, type Person, type PersonId } from "./state";
import { rukiDvora } from "./derive";
import { izRamki, monetka, novyy, vybrat, type Gen } from "./gen";

// Заказ на двор: деревня, льготный ли, готовый глава (набольший совета), мастер при месте, нужен ли в доме взрослый родич-мужчина — будущий помощник.
// zhenikh — сценарий старта: в доме есть взрослый неженатый сын — жених свадьбы первого месяца (ответ автора по сверке И37д, 2).
export interface DvorSpec { derevnya: Derevnya; lgota?: boolean; glava?: Person; master?: MasterDef; nuzhenRodich?: boolean; vdoviy?: boolean; zhenikh?: boolean }

// Набросок человека двора до того, как он заведён: ключи вместо номеров.
interface Chlen { key: string; zh: boolean; age: number; dom: Dom; otets?: string; mat?: string; suprug?: string }
const rabotaet = (age: number) => age >= B.marka.rabotnikOt && age <= B.marka.rabotnikDo;

// План двора: едоков marka.dvorEdokovOt…Do, работников marka.dvorRabotnikovOt…Do; у вдовьего двора работник один — сама вдова.
function plan(rng: Rng, s: DvorSpec, glavaZh: boolean, glavaAge: number): Chlen[] | null {
  const M = B.marka, L = DVOR_LET, list: Chlen[] = [];
  const H: Chlen = { key: "H", zh: glavaZh, age: glavaAge, dom: "glava" };
  list.push(H);
  if (!glavaZh) {
    const S: Chlen = { key: "S", zh: true, age: Math.max(L.zhenaOt, glavaAge - izRamki(rng, L.zhenaMolozhe)), dom: "zhena", suprug: "H" };
    H.suprug = "S";
    list.push(S);
  }
  const mat = glavaZh ? H : list[1], roditeli = glavaZh ? { mat: "H" } : { otets: "H", mat: "S" };
  const ruk = () => list.filter((x) => rabotaet(x.age)).length;
  const W = s.vdoviy ? 1 : rng.int(M.dvorRabotnikovOt, M.dvorRabotnikovDo), E = rng.int(M.dvorEdokovOt, M.dvorEdokovDo);
  const zanyato = new Set<number>();
  const svobodnyy = (lo: number, hi: number): number | null => {
    const free = Array.from({ length: Math.max(0, hi - lo + 1) }, (_, i) => lo + i).filter((x) => !zanyato.has(x));
    if (!free.length) return null;
    const age = rng.pick(free);
    zanyato.add(age);
    return age;
  };
  // взрослые дети главы, а если мать для них молода — родич: младший брат главы
  const vzroslyyDo = Math.min(mat.age - M.roditelStarshe, L.vzroslyeDetiDo);
  const vzroslyy = (zh: boolean, lo = M.rabotnikOt): boolean => {
    const age = svobodnyy(lo, vzroslyyDo);
    if (age !== null) { list.push({ key: `D${list.length}`, zh, age, dom: "ditya", ...roditeli }); return true; }
    const brat = svobodnyy(lo, Math.min(H.age - 1, L.vzroslyeDetiDo));
    if (brat === null) return false;
    list.push({ key: `R${list.length}`, zh, age: brat, dom: "rodich" });
    return true;
  };
  if (s.nuzhenRodich && !vzroslyy(false, M.rabotnikOt + 2)) return null;
  while (ruk() < W) if (!vzroslyy(monetka(rng))) return null;
  // старик в доме: отец или мать главы
  if (list.length < E && rng.chance(M.starikVDome)) {
    const age = H.age + M.roditelStarshe + rng.int(0, L.materDo - M.roditelStarshe);
    if (!rabotaet(age) && age <= L.starikDo) {
      const zh = monetka(rng);
      list.push({ key: "P", zh, age, dom: "starik" });
      if (zh) H.mat = "P"; else H.otets = "P";
    }
  }
  // малые дети главы
  const malyeOt = Math.max(0, mat.age - L.materDo), malyeDo = Math.min(M.rabotnikOt - 1, mat.age - M.roditelStarshe);
  while (list.length < E) {
    const age = svobodnyy(malyeOt, malyeDo);
    if (age === null) break;
    list.push({ key: `K${list.length}`, zh: monetka(rng), age, dom: "ditya", ...roditeli });
  }
  // мать стара для малых детей: в доме живёт женатый сын — невестка и внуки
  const syn = list.find((x) => x.dom === "ditya" && !x.zh && x.age >= M.roditelStarshe + 1 && !x.suprug);
  if (list.length < E && syn && ruk() < M.dvorRabotnikovDo) {
    const nev: Chlen = { key: "N", zh: true, age: Math.max(L.zhenaOt, syn.age - rng.int(0, 4)), dom: "rodich", suprug: syn.key };
    syn.suprug = "N";
    list.push(nev);
    const vnukiDo = Math.min(M.rabotnikOt - 1, nev.age - M.roditelStarshe), vnuki = new Set<number>();
    while (list.length < E && vnuki.size <= vnukiDo) {
      const free = Array.from({ length: vnukiDo + 1 }, (_, i) => i).filter((x) => !vnuki.has(x));
      if (!free.length) break;
      const age = rng.pick(free);
      vnuki.add(age);
      list.push({ key: `V${list.length}`, zh: monetka(rng), age, dom: "ditya", otets: syn.key, mat: "N" });
    }
  }
  const r = ruk(), okRuk = s.vdoviy ? r === 1 : r >= M.dvorRabotnikovOt && r <= M.dvorRabotnikovDo;
  return okRuk && list.length >= M.dvorEdokovOt && list.length <= M.dvorEdokovDo ? list : null;
}

export const semyaOrigin = (o: string): string => ORIGIN_SEMYI[o] ?? o;
// Сколько раз перебирается состав двора ради жениха сценария — счёт попыток, не баланс.
const ZHENIKH_POPYTOK = 150;
// Откуда глава: льготный двор — пришлый (доли — как при приёме пришлых), остальные — здешние старожилы.
const originGlavy = (rng: Rng, lgota: boolean): string => (lgota ? vybrat<OriginDef>(rng, ORIGINS, (o) => placeWeight(o, "priyom"))!.id : "starozhil");

// Собрать двор и завести его людей. Глава в круге видных, остальные — строки двора; молодёжь на выданье и на смотр поднимет в видные генератор старта.
export function sobratDvor(g: Gen, s: DvorSpec): Dvor {
  const m = g.m, id = `dv${++m.schyot.dvory}`, rng = g.r(`двор/${id}`), L = DVOR_LET;
  const d: Dvor = { id, derevnya: s.derevnya, lyudi: [], dostatok: "seredniy", dolgi: [], slovo: "derzhitsya", prichiny: [], nuzhdy: [] };
  const semya = makeFamily(rng.fork("семья"), id);
  const glavaZh = s.glava ? !!s.glava.zh : !!s.vdoviy;
  let chleny: Chlen[] | null = null;
  // возраст главы и состав подбираются, пока двор не сойдётся с рамками 48.4
  for (let i = 0; !chleny; i++) {
    const r = rng.fork(`план/${i}`);
    const age = s.glava ? vozrast(m, s.glava) : izRamki(r, s.vdoviy ? L.vdova : s.lgota ? L.glavaNaLgote : L.glava);
    chleny = plan(r, s, glavaZh, age);
    // жених сценария: состав перебирается, пока в доме не окажется взрослый неженатый сын; не выходит по годам главы — двор остаётся без него
    if (chleny && s.zhenikh && i < ZHENIKH_POPYTOK && !chleny.some((c) => c.dom === "ditya" && !c.zh && !c.suprug && c.age >= L.zhenaOt && c.age <= L.vzroslyeDetiDo)) chleny = null;
    if (i > 200) throw new Error(`Двор ${id} не сошёлся с рамками состава`);
  }
  const origin = s.glava?.origin ?? originGlavy(rng.fork("откуда"), !!s.lgota), rodnya = semyaOrigin(origin);
  const zavedeny = new Map<string, PersonId>();
  // сначала старшие: отец и мать должны быть заведены раньше детей, муж — раньше жены
  const poryadok = [...chleny].sort((a, b) => b.age - a.age || (a.zh ? 1 : 0) - (b.zh ? 1 : 0));
  for (const c of poryadok) {
    const svoy = c.key === "H" && s.glava;
    const suprug = c.suprug ? zavedeny.get(c.suprug) : undefined;
    const p = svoy || novyy(g, {
      vozrast: c.age, gde: s.derevnya, origin: c.dom === "glava" ? origin : rodnya, zh: c.zh, dvor: id, dom: c.dom, krug: c.dom === "glava" ? "vidnye" : "ostalnye",
      otets: c.otets ? zavedeny.get(c.otets) : undefined, mat: c.mat ? zavedeny.get(c.mat) : undefined, suprug,
      semya: c.dom === "zhena" || c.key === "N" ? undefined : semya,
    });
    if (svoy) { p.dvor = id; p.dom = "glava"; p.gde = s.derevnya; if (suprug) { p.suprug = suprug; chelovek(m, suprug).suprug = p.id; } }
    zavedeny.set(c.key, p.id);
  }
  // старик заведён раньше главы: родство главе ставится после
  const H = chleny.find((c) => c.key === "H")!, glava = chelovek(m, zavedeny.get("H")!);
  if (H.otets) glava.otets = zavedeny.get(H.otets);
  if (H.mat) glava.mat = zavedeny.get(H.mat);
  // родич в доме — младший брат или сестра главы: родители у них общие
  for (const c of chleny) if (c.key.startsWith("R")) { const r = chelovek(m, zavedeny.get(c.key)!); if (glava.otets) r.otets = glava.otets; if (glava.mat) r.mat = glava.mat; }
  d.glava = glava.id;
  d.lyudi = chleny.map((c) => zavedeny.get(c.key)!);
  if (s.master) { glava.sluzhba = s.master.slot; glava.pri = s.master.mesto; glava.yadro = { slovo: s.master.slot, polyusa: [], cherty: s.master.cherty }; }
  if (s.master?.zhena && glava.suprug) { const zhena = chelovek(m, glava.suprug); zhena.sluzhba = s.master.zhena; zhena.pri = s.master.mesto; zhena.krug = "vidnye"; }
  if (s.lgota) d.lgotaDo = m.vremya.god + B.marka.lgotaLet - rng.fork("льгота").int(1, B.marka.lgotaLet - 1);
  m.dvory.push(d);
  return d;
}

// Достаток дворов деревни — по долям (48.4): двор набольшего и мастера бедным не бывает, льготный чаще бедный, вдовий двор с одним работником крепким не бывает.
export function razdatDostatok(g: Gen, derevnya: Derevnya, osobye: Dvor[]): void {
  const M = B.marka, dvory = g.m.dvory.filter((d) => d.derevnya === derevnya), n = dvory.length, rng = g.r(`достаток/${derevnya}`);
  const krepkikh = Math.round(n * (derevnya === "nizhnyaya" ? M.krepkikhNizhnyaya : M.krepkikhVerkhnyaya));
  const bednykh = Math.round(n * (derevnya === "nizhnyaya" ? M.bednykhNizhnyaya : M.bednykhVerkhnyaya));
  const ostalos: Record<Dostatok, number> = { krepkiy: krepkikh, bednyy: bednykh, seredniy: Math.max(0, n - krepkikh - bednykh) };
  for (const d of dvory) {
    const osobyy = osobye.includes(d), vdoviy = rukiDvora(g.m, d) < M.dvorRabotnikovOt;
    const ves = (x: Dostatok) => ostalos[x] * (x === "bednyy" ? (osobyy ? 0 : d.lgotaDo ? M.lgotaBednyy : 1) : x === "krepkiy" && vdoviy ? 0 : 1);
    d.dostatok = vybrat<Dostatok>(rng, ["krepkiy", "seredniy", "bednyy"], ves) ?? "seredniy";
    ostalos[d.dostatok] = Math.max(0, ostalos[d.dostatok] - 1);
  }
}
// Ссуда по ряду не выплачена у нескольких льготных дворов — у тех, кто пришёл позже; долги заимодавцу — у бедных дворов (48.4).
export function razdatDolgi(g: Gen, zaimodavets: PersonId): void {
  const M = B.marka, m = g.m, rng = g.r("долги");
  const lgotnye = m.dvory.filter((d) => d.lgotaDo).sort((a, b) => b.lgotaDo! - a.lgotaDo! || a.id.localeCompare(b.id));
  for (const d of lgotnye.slice(0, rng.int(M.ssudaOt, Math.max(M.ssudaOt, M.ssudaDo)))) d.ssuda = [...SSUDA];
  const bednye = rng.shuffle(m.dvory.filter((d) => d.dostatok === "bednyy"));
  for (const d of bednye.slice(0, rng.int(M.dolgiDvorovOt, Math.max(M.dolgiDvorovOt, M.dolgiDvorovDo)))) {
    d.dolgi.push({ komu: zaimodavets, chto: rng.pick(DOLGI_DVOROV), monet: Math.max(1, Math.round(rng.range(0, M.dolgDvoraDo) * 2)) / 2 });
  }
}

// ---------- родство между дворами (naselenie.md, 3.3): жена — дочь другого двора, глава — отделившийся сын ----------
const predki = (m: Marka, p: Person): PersonId[] => {
  const r1 = [p.otets, p.mat].filter((x): x is PersonId => !!x);
  return [...r1, ...r1.flatMap((id) => [m.lyudi[id].otets, m.lyudi[id].mat].filter((x): x is PersonId => !!x))];
};
// Близкая кровь: один из двоих — предок другого или у них общий предок до деда.
export const blizkayaKrov = (m: Marka, a: Person, b: Person): boolean => {
  const pa = [a.id, ...predki(m, a)], pb = [b.id, ...predki(m, b)];
  return pa.some((x) => pb.includes(x));
};
// Годятся ли в родители: отец и мать старше ребёнка не меньше чем на marka.roditelStarshe лет, мать — не больше чем на рамку материнства.
function roditeliDlya(m: Marka, rebyonok: Person, kto: Person): { otets?: PersonId; mat?: PersonId } | null {
  const L = DVOR_LET, raznitsa = (x: Person) => vozrast(m, x) - vozrast(m, rebyonok);
  const goden = (x: Person) => raznitsa(x) >= B.marka.roditelStarshe && raznitsa(x) <= (x.zh ? L.materDo : L.ottsuDo);
  if (!goden(kto)) return null;
  const para = kto.suprug ? m.lyudi[kto.suprug] : undefined;
  if (para && !goden(para)) return null;
  const otets = kto.zh ? para : kto, mat = kto.zh ? kto : para;
  return { ...(otets ? { otets: otets.id } : {}), ...(mat ? { mat: mat.id } : {}) };
}
export function svyazatDvory(g: Gen): void {
  const m = g.m, M = B.marka, rng = g.r("родство");
  const vDvorakh = (derevnya: Derevnya, krome: string) => m.dvory.filter((d) => d.derevnya === derevnya && d.id !== krome).flatMap((d) => d.lyudi.map((id) => m.lyudi[id]));
  // новые родители меняют предков не только у самого человека, но и у его детей и внуков: после каждой связи сверяются все браки марки
  const braki = Object.values(m.lyudi).filter((p) => p.suprug && p.id < p.suprug).map((p): [Person, Person] => [p, m.lyudi[p.suprug!]]);
  const chisto = () => braki.every(([a, b]) => !blizkayaKrov(m, a, b));
  const dat = (rebyonok: Person, kandidaty: Person[]): boolean => {
    for (const kto of rng.shuffle(kandidaty)) {
      if (kto.zh && kto.suprug) continue; // пару берём по мужу, одинокую мать — саму
      const r = roditeliDlya(m, rebyonok, kto);
      if (!r) continue;
      Object.assign(rebyonok, r);
      if (chisto()) return true;
      delete rebyonok.otets; delete rebyonok.mat; // связь даётся только тому, у кого родителей в марке ещё нет
    }
    return false;
  };
  for (const d of [...m.dvory]) {
    const glava = m.lyudi[d.glava!], zhena = d.lyudi.map((id) => m.lyudi[id]).find((p) => p.dom === "zhena");
    const drugaya: Derevnya = d.derevnya === "nizhnyaya" ? "verkhnyaya" : "nizhnyaya";
    if (zhena && !zhena.otets && !zhena.mat && rng.chance(M.zhenaIzMarki)) {
      const iz = rng.chance(M.zhenaIzDrugoyDerevni) ? drugaya : d.derevnya;
      if (dat(zhena, vDvorakh(iz, d.id))) zhena.origin = semyaOrigin(m.lyudi[(zhena.otets ?? zhena.mat)!].origin);
    }
    if (!glava.zh && !glava.otets && !glava.mat && glava.origin === "starozhil" && rng.chance(M.bratyaDvory)) dat(glava, vDvorakh(d.derevnya, d.id));
  }
}
