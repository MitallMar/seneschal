// Генератор старта партии по семени (задача И36; замысел — docs/design/svyazi.md, 48: старт смешанный, решено 28.11.2026).
// Руками задан каркас бумажного месяца — сценарий старта (src/data/marka/start.ts); по семени собираются люди, дворы, родство и первые нити.
// Одно семя — одна партия: тот же сценарий, разные люди. Числа — ручки раздела marka в src/sim/balance.ts.
import type { LinkKey, PoleKey, ThreadId } from "../../data/types";
import type { C3Post } from "../../data/deck";
import { SCALE_FORCE, STATE_WORDS } from "../../data/conditions";
import { FORCES, NEIGHBORS } from "../../data/forces";
import { threadDef } from "../../data/threads";
import { SENESCHAL_ORIGIN } from "../../data/origins";
import { GOD } from "../../data/marka/calendar";
import { SVADBA_MEZHDU, VID_ZIMOY } from "../../data/marka/niti";
import { PLACE_DEFS } from "../../data/marka/places";
import { START } from "../../data/marka/start";
import {
  CHELYAD, DEREVNI, DVOR_LET, FORCE_CORES, MASTERA, SLUZHBA_DEREVNI, SLUZHILYE, SOVET_HOMES, VOSPITANNIKI, type Derevnya, type SeatHome,
} from "../../data/marka/people";
import { BALANCE as B } from "../balance";
import { clamp } from "../util";
import { cos, isSeneschal, originById } from "../natura";
import { isNotable, portrait } from "../portrait";
import {
  chelovek, helperOf, paraKey, pustayaMarka, seat, vozrast, vseLyudi, type Dvor, type Marka, type Nit, type NitOtkuda, type Person, type PersonId, type Znakomstvo,
} from "./state";
import { zapisat } from "./journal";
import { datChertu, estCherta, polyus, razvernut, rodstvo } from "./people";
import { nuzhda, rukiDvora } from "./derive";
import { nitiDvorovNaStarte, privyazan } from "./dvory";
import { kalendarnyeZhetony } from "./zhetony";
import { izRamki, monetka, novyy, novyyGen, vybrat, type Gen } from "./gen";
import { razdatDolgi, razdatDostatok, semyaOrigin, sobratDvor, svyazatDvory } from "./start-dvory";
import type { Rng } from "../rng";

const homeOf = (post: C3Post, derevnya?: Derevnya): SeatHome => SOVET_HOMES.find((h) => h.post === post && h.derevnya === derevnya)!;

// ---------- сценарий: строки описи, заданные руками (48.1) ----------
function stsenariy(m: Marka): void {
  m.vremya = { god: START.vremya.god, mesyats: GOD.indexOf(START.vremya.mesyats as (typeof GOD)[number]) + 1, dekada: 1, otrezok: 1 };
  for (const p of PLACE_DEFS) m.mesta[p.id].stupen = START.mesta[p.id];
  m.kromka.ukrytie = { ...START.ukrytie };
  m.kromka.natisk = STATE_WORDS.natisk.indexOf(START.natisk as (typeof STATE_WORDS.natisk)[number]);
  m.storony = { ...START.storony };
  m.ramka.prava = { ...START.ramka.prava };
  m.likho.stupen = B.marka.likhoStart;
  m.avtoritet = B.marka.avtoritetStart;
  for (const s of START.sily) m.sily[SCALE_FORCE[s.scale]].shkaly[s.scale] = s.stupen;
  for (const f of FORCES) for (const fakt of f.znanie.start) m.sily[f.id].svedeniya.push({ fakt });
  // у соседей: что названо в записи стороны — три хутора Каменного Лога брошены (sily.md, 16)
  const log = NEIGHBORS.marki.find((x) => x.text.includes("хутора брошены"));
  if (log) m.sosedi.dela.push({ chto: "pustye_khutora", marka: log.name, text: log.text });
  zapisat(m, { chto: { rod: "bez_kartochki", vid: "start" }, text: START.vremya.text, reshal: { kto: "nikto" }, vidimost: "na_vidu", izmenilos: [{ stroka: 1, text: START.vremya.text }] });
  // зима до начала партии (ответ автора по сверке И37д, 2): что случилось и о чём марка помнит в первый день — запись с метками, по ним её находит словарь поводов
  for (const x of START.zimoy) {
    zapisat(m, {
      chto: { rod: "bez_kartochki", vid: VID_ZIMOY }, text: `зимой: ${x.text}`, gde: x.gde, reshal: { kto: "nikto" }, vidimost: "na_vidu", metki: [...x.metki],
      izmenilos: [{ stroka: 3, text: x.text }],
    });
  }
}

// ---------- Сенешаль, совет, люди сил и лора ----------
const KOSHEL: Record<string, "koshelSluzhilyRod" | "koshelVtoroySyn" | "koshelKhramovyVyuchenik" | "koshelIzVadely"> = {
  sluzhily_rod: "koshelSluzhilyRod", vtoroy_syn: "koshelVtoroySyn", khramovy_vyuchenik: "koshelKhramovyVyuchenik", iz_vadely: "koshelIzVadely",
};
function seneshal(g: Gen): void {
  const p = novyy(g, { vozrast: START.seneschal.vozrast, gde: "zamok", origin: SENESCHAL_ORIGIN.ids[0], krug: "blizhnie", vKrugu: true });
  g.m.seneschal.kto = p.id;
  // откуда он — одно из четырёх, по генератору натуры Сенешаля; на людях он зовётся тем же
  p.origin = razvernut(g.m, p.id).origin;
  // кошель — его собственные сбережения, по происхождению (srez.md, 29, ответ автора 8)
  g.m.koshel = KOSHEL[p.origin] ? B.marka[KOSHEL[p.origin]] : 0;
}
function sovet(g: Gen): void {
  const m = g.m, rng = g.r("совет");
  for (const s of START.sovet) {
    const home = homeOf(s.post, s.derevnya);
    const p = novyy(g, {
      vozrast: izRamki(rng, home.vozrast), gde: home.gde, origin: rng.pick(home.origins), zh: s.pol === "zh", krug: "blizhnie", vKrugu: true,
      yadro: { slovo: s.slovo, polyusa: s.polyusa, cherty: [] },
    });
    if (home.zhalovanye) p.zhalovanye = true;
    m.sovet.push({ post: s.post, ...(s.derevnya ? { derevnya: s.derevnya } : {}), kto: p.id, pomoshchniki: [null, null] });
  }
  m.ramka.zaGlavnogo = seat(m, START.ramka.zaGlavnogo)?.kto;
}
function silyILor(g: Gen): void {
  const m = g.m, rng = g.r("силы");
  for (const c of FORCE_CORES) {
    const p = novyy(g, {
      vozrast: izRamki(rng, c.vozrast), gde: c.gde, origin: c.origin, zh: c.zh, krug: "vidnye", imya: c.imya ?? (c.bezImeni ? c.name : undefined),
      yadro: { slovo: c.slova, polyusa: c.polyusa, cherty: c.cherty }, sluzhba: c.name,
    });
    if (c.imya) p.lor = true;
    if (c.sila && c.rep) { p.sila = c.sila; p.rep = c.rep; m.sily[c.sila].lyudi[c.rep] = p.id; }
    if (c.storona) { p.storona = c.storona; m.sosedi.lyudi[c.id] = p.id; }
  }
  const zaim = chelovek(m, m.sily.ratsha.lyudi.zaimodavets), ratsha = chelovek(m, m.sily.ratsha.lyudi.ratsha), ratibor = chelovek(m, m.sosedi.lyudi.ratibor);
  zaim.storona = "zaimodavets";
  // Ратша — младший брат барона Ратибора: отец у них один, покойный барон Доброгост (lore2, tablicy/imena.md)
  const otets = novyy(g, { vozrast: vozrast(m, ratibor) + B.marka.roditelStarshe + rng.int(4, 12), gde: "sosedi", origin: ratibor.origin, krug: "ostalnye", imya: "Доброгост" });
  otets.lor = true;
  otets.net = { chto: "umer", kogda: { god: m.vremya.god - 16, mesyats: 1, dekada: 1, otrezok: 1 } };
  ratsha.otets = otets.id; ratibor.otets = otets.id;
  m.likho.litsa.push({ rol: "zaimodavets", kto: zaim.id });
}

// ---------- дворы двух деревень ----------
function dvory(g: Gen): void {
  const m = g.m, M = B.marka;
  for (const derevnya of DEREVNI) {
    const rng = g.r(`деревня/${derevnya}`), osobye: Dvor[] = [];
    const vsego = derevnya === "nizhnyaya" ? M.dvoryNizhnyaya : M.dvoryVerkhnyaya, lgotnykh = derevnya === "nizhnyaya" ? M.lgotaNizhnyaya : M.lgotaVerkhnyaya;
    // дворы набольших совета и мастеров при местах — первые
    for (const s of m.sovet) {
      const home = homeOf(s.post, s.derevnya);
      // сценарий: у отца жениха в доме есть взрослый неженатый сын
      const zhenikh = START.svadba.otets.post === s.post && START.svadba.otets.derevnya === s.derevnya;
      if (home.dvor && home.gde === derevnya) osobye.push(sobratDvor(g, { derevnya, glava: chelovek(m, s.kto!), nuzhenRodich: home.pomoshchnik.kak === "rodich", zhenikh }));
    }
    for (const master of MASTERA.filter((x) => x.derevnya === derevnya)) osobye.push(sobratDvor(g, { derevnya, master }));
    const prochikh = Math.max(0, vsego - osobye.length), lgota = rng.shuffle(Array.from({ length: prochikh }, (_, i) => i)).slice(0, Math.min(prochikh, lgotnykh));
    // сценарий: в деревне, где на старте говорит об уходе вдовий двор на льготе, такой двор есть наверняка
    const poStsenariyu = START.ukhodyat.some((x) => x.derevnya === derevnya && x.dvor === "vdoviy_na_lgote") ? lgota[0] : undefined;
    for (let i = 0; i < prochikh; i++) {
      const vdoviy = rng.chance(M.vdoviyDvor);
      sobratDvor(g, { derevnya, lgota: lgota.includes(i), vdoviy: vdoviy || i === poStsenariyu });
    }
    razdatDostatok(g, derevnya, osobye);
  }
  razdatDolgi(g, m.sily.ratsha.lyudi.zaimodavets);
  svyazatDvory(g);
  for (const master of MASTERA) m.mesta[master.mesto].vedut.push(vseLyudi(m).find((p) => p.sluzhba === master.slot)!.id);
}

// ---------- замок: помощники, челядь, воспитанники, служилые; свои уши ----------
function zamok(g: Gen): void {
  const m = g.m, M = B.marka, rng = g.r("замок");
  const vZamke = (name: string, vozr: [number, number], origin: string, zh?: boolean, blizhniy = true) =>
    novyy(g, { vozrast: izRamki(rng, vozr), gde: "zamok", origin, zh, krug: blizhniy ? "blizhnie" : "vidnye", vKrugu: blizhniy, sluzhba: name });
  // челядь: без кого замок не стоит — все, остальные — пока не наберётся число из ручек. Челядь — видные; в ближних из неё только свои люди Сенешаля:
  // сироты, которых сценарий назвал его ушами, — первый с такой ролью
  const skolko = rng.int(M.chelyadOt, Math.max(M.chelyadOt, M.chelyadDo)), poRoli = new Map<string, Person>();
  const ushi = START.ushi.filter((u) => u.iz === "chelyad").map((u) => CHELYAD.find((c) => c.name === u.kto && c.sirota)?.id);
  for (const c of CHELYAD.filter((x, i) => x.nuzhen || i < skolko)) {
    const p = vZamke(c.name, c.vozrast, c.sirota ? VOSPITANNIKI.origin : "iz_chelyadi", c.zh, ushi.includes(c.id));
    p.pri = "zamok";
    poRoli.set(c.id, p);
  }
  // воспитанники: старший — взрослый, свой человек при писарской; младшие — дети и отроки
  const vosp = Array.from({ length: rng.int(M.vospitannikiOt, Math.max(M.vospitannikiOt, M.vospitannikiDo)) }, (_, i) =>
    vZamke("воспитанник", i === 0 ? VOSPITANNIKI.starshiy : VOSPITANNIKI.mladshie, VOSPITANNIKI.origin, i > 0 && monetka(rng)));
  // служилые десятка: живут в замке, конь — у первых marka.koneySluzhilykh
  const sluzhilye = Array.from({ length: M.sluzhilykh }, (_, i) => {
    const p = novyy(g, { vozrast: izRamki(rng, SLUZHILYE.vozrast), gde: "zamok", origin: rng.pick(SLUZHILYE.origins), krug: "vidnye", sluzhba: SLUZHILYE.slot });
    p.pri = "zamok";
    if (i < M.koneySluzhilykh) p.kon = true;
    return p;
  });
  // первые помощники — свои люди советников; второе место пусто: его ставит Сенешаль (карточка 69)
  for (const s of m.sovet) {
    const home = homeOf(s.post, s.derevnya), sovetnik = chelovek(m, s.kto!), kak = home.pomoshchnik;
    let p: Person | undefined;
    if (kak.kak === "zamok") p = vZamke(kak.name, kak.vozrast!, rng.pick(kak.origins!));
    else if (kak.kak === "sluzhilyy") p = sluzhilye[0];
    else {
      const dom = m.dvory.find((d) => d.glava === sovetnik.id)!.lyudi.map((id) => chelovek(m, id));
      p = dom.filter((x) => !x.zh && x.id !== sovetnik.id && vozrast(m, x) >= M.rabotnikOt + 2 && ["ditya", "rodich"].includes(x.dom!)).sort((a, b) => vozrast(m, b) - vozrast(m, a))[0];
    }
    if (!p) continue;
    p.chey = sovetnik.id; p.krug = "blizhnie";
    s.pomoshchniki[0] = p.id;
  }
  // свои уши — трое, как в бумажном месяце: кто и где служит — сценарий, люди — из воспитанников и челяди (svyazi.md, 27.2)
  const ukho = (kto: string): Person | undefined => (kto === "старший воспитанник" ? vosp[0] : kto === "истопник" ? poRoli.get("istopnik") : poRoli.get("sluzhanka"));
  for (const u of START.ushi) {
    const p = ukho(u.kto);
    if (p) m.ushi.push({ kto: p.id, gde: u.gde, yasnost: u.yasnost });
  }
  // кто ведёт места: должность совета — её держатель
  for (const def of PLACE_DEFS) for (const k of def.vedyot) {
    const kto = k.post ? seat(m, k.post, k.derevnya)?.kto : undefined;
    if (kto && !m.mesta[def.id].vedut.includes(kto)) m.mesta[def.id].vedut.push(kto);
  }
}
// Служба в деревне: сторож, повитуха, служка при часовне — из людей дворов, по полу и возрасту; повитухе — её умение.
function sluzhbaDereven(g: Gen): void {
  const m = g.m, rng = g.r("служба");
  for (const job of SLUZHBA_DEREVNI) for (const derevnya of job.gde) {
    const goden = (p: Person, strogo: boolean) => p.gde === derevnya && !!p.dvor && !p.sluzhba && !m.sovet.some((s) => s.kto === p.id || s.pomoshchniki.includes(p.id))
      && !!p.zh === !!job.zh && (!strogo || (vozrast(m, p) >= job.vozrast[0] && vozrast(m, p) <= job.vozrast[1]));
    const all = vseLyudi(m), pool = all.filter((p) => goden(p, true));
    const p = rng.pick(pool.length ? pool : all.filter((x) => goden(x, false) && vozrast(m, x) >= B.marka.rabotnikOt));
    if (!p) continue;
    p.sluzhba = job.slot; p.krug = p.krug === "blizhnie" ? "blizhnie" : "vidnye";
    if (job.mesto) p.pri = job.mesto;
    if (job.cherty.length) p.yadro = { slovo: job.slot, polyusa: [], cherty: job.cherty };
  }
}

// ---------- сценарий: свадьба первого месяца (ответ автора по сверке И37д, 2) ----------
// Сын советника берёт невесту из другой деревни: у жениха нить на ступени сценария, день свадьбы — в названную декаду, в деревне невесты.
// Жених и невеста — из тех, кто есть: взрослые неженатые дети дворов. Двор отца собран с женихом; невесты на выданье в деревне нет — сценарий заводит дочь во дворе,
// где родители годятся по годам, а состав остаётся в рамках.
function svadbaStsenariya(g: Gen): void {
  const m = g.m, S = START.svadba, L = DVOR_LET, rng = g.r("свадьба");
  const otets = seat(m, S.otets.post, S.otets.derevnya)?.kto, dvorOttsa = m.dvory.find((d) => !!otets && d.glava === otets);
  if (!dvorOttsa) return;
  const naVydanye = (p: Person, zh: boolean): boolean => !p.net && !!p.zh === zh && p.dom === "ditya" && !p.suprug && vozrast(m, p) >= L.zhenaOt && vozrast(m, p) <= L.vzroslyeDetiDo;
  // невеста уходит в дом мужа — занятых службой и местом свадьба не трогает; жених остаётся дома, ему служба не помеха
  const svobodna = (p: Person): boolean => !p.sluzhba && !p.pri && !helperOf(m, p.id);
  const lyudiDvora = (d: Dvor): Person[] => d.lyudi.map((id) => chelovek(m, id));
  // до скольких лет в этом дворе может быть взрослый ребёнок: родители старше не меньше чем на marka.roditelStarshe
  const roditeli = (d: Dvor): { otets?: PersonId; mat?: PersonId; do: number } => {
    const glava = chelovek(m, d.glava!), suprug = glava.suprug ? chelovek(m, glava.suprug) : undefined, oba = [glava, ...(suprug ? [suprug] : [])];
    const o = oba.find((x) => !x.zh)?.id, ma = oba.find((x) => !!x.zh)?.id;
    return { ...(o ? { otets: o } : {}), ...(ma ? { mat: ma } : {}), do: Math.min(L.vzroslyeDetiDo, ...oba.map((x) => vozrast(m, x) - B.marka.roditelStarshe)) };
  };
  // двор после этого остаётся в рамках состава (48.4): едоков и работников не больше меры, вдовий двор — не трогается
  const zavesti = (d: Dvor, zh: boolean, r: Rng): Person | undefined => {
    const rod = roditeli(d), ruki = rukiDvora(m, d);
    if (rod.do < L.zhenaOt || ruki < B.marka.dvorRabotnikovOt || ruki >= B.marka.dvorRabotnikovDo || d.lyudi.length >= B.marka.dvorEdokovDo) return undefined;
    const p = novyy(g, {
      vozrast: r.int(L.zhenaOt, rod.do), gde: d.derevnya, origin: semyaOrigin(chelovek(m, d.glava!).origin), zh, dvor: d.id, dom: "ditya", krug: "vidnye",
      ...(rod.otets ? { otets: rod.otets } : {}), ...(rod.mat ? { mat: rod.mat } : {}),
    });
    d.lyudi.push(p.id);
    return p;
  };
  // жених — взрослый неженатый сын (двор отца собран с ним: start-dvory.ts, zhenikh); из двух — тот, кто не в помощниках, потом старший
  const synovya = lyudiDvora(dvorOttsa).filter((p) => naVydanye(p, false)).sort((a, b) => Number(!!helperOf(m, a.id)) - Number(!!helperOf(m, b.id)) || vozrast(m, b) - vozrast(m, a));
  const zhenikh = synovya[0];
  if (!zhenikh) return;
  const dvoryNevesty = m.dvory.filter((d) => d.derevnya === S.nevestaIz && !!d.glava && !d.pust), nevesty = dvoryNevesty.flatMap(lyudiDvora).filter((p) => naVydanye(p, true) && svobodna(p));
  const nevesta = nevesty.length ? rng.pick(nevesty) : rng.shuffle(dvoryNevesty.filter((d) => d.lgotaDo === undefined)).map((d) => zavesti(d, true, rng.fork("невеста"))).find((p) => !!p);
  if (!nevesta) return;
  m.niti = m.niti.filter((n) => !(n.u === zhenikh.id && n.nit === S.nit));
  m.niti.push({ u: zhenikh.id, nit: S.nit, stupen: Math.max(0, stupenPoImeni(S.nit, S.step)), idyot: true, dekad: 0, znayut: [], otkuda: { chto: "stsenariy" } });
  m.mir.dni.push({ chto: "svadba", kogda: { ...m.vremya, dekada: S.dekada }, gde: S.nevestaIz, text: SVADBA_MEZHDU, dekada: S.dekada, para: { zhenikh: zhenikh.id, nevesta: nevesta.id } });
}

// ---------- круги и знакомство на старте (15.1) ----------
function krugiIZnakomstvo(m: Marka): void {
  const znaet = (p: Person, z: Znakomstvo) => { if (p.id !== m.seneschal.kto) m.zapisi.lyudi[p.id] = { znakomstvo: z, otkryto: [] }; };
  for (const p of vseLyudi(m)) {
    const let_ = vozrast(m, p), glava = m.dvory.some((d) => d.glava === p.id);
    // видные: главы дворов и мастера уже отмечены; сюда же — молодёжь на выданье и на смотр
    if (p.krug === "ostalnye" && p.dvor && !p.suprug && let_ >= B.marka.rabotnikOt && let_ <= DVOR_LET.vzroslyeDetiDo && p.dom === "ditya") p.krug = "vidnye";
    if (p.net) continue;
    // Сенешаль давно управляет маркой: совет, челядь и воспитанников знает, глав дворов и мастеров — в лицо, остальные — чужие
    const svoiVZamke = p.gde === "zamok" && (p.krug === "blizhnie" || CHELYAD.some((c) => c.name === p.sluzhba));
    if (m.sovet.some((s) => s.kto === p.id) || svoiVZamke) znaet(p, "znaet");
    else if (glava || p.pri || p.sluzhba === SLUZHILYE.slot || m.sovet.some((s) => s.pomoshchniki.includes(p.id)) || (p.sila && p.rep !== "ego_chelovek") || p.storona) znaet(p, "v_litso");
  }
}
// Кого разворачивает старт: ближних, видных с местом или службой, глав дворов, людей сил и лора. Остальные ждут повода.
// Жених сценария — тоже: у него нить с первого дня.
const naDvizhke = (m: Marka, p: Person): boolean => !p.net && (p.krug === "blizhnie" || !!p.yadro || !!p.sluzhba || m.dvory.some((d) => d.glava === p.id) || m.niti.some((n) => n.u === p.id));

// ---------- первые нити (niti.md, 1.4) ----------
const norm = (s: string) => s.toLowerCase().trim();
function stupenPoImeni(nit: ThreadId, step: string): number {
  const x = norm(step);
  return threadDef(nit).steps.findIndex((s) => { const n = norm(s.name); return n === x || n.startsWith(x) || x.includes(n); });
}
// Нить из предыстории: её открывает черта человека или к ней склоняет происхождение; черта-ступень ставит нить сразу на свою ступень.
function kandidaty(p: Person): { nit: ThreadId; stupen: number; otkuda: NitOtkuda }[] {
  const out: { nit: ThreadId; stupen: number; otkuda: NitOtkuda }[] = [];
  for (const t of p.natura!.traits) for (const th of t.threads ?? []) {
    if (th.uDrugogo || (th.kak !== "otkryvaet" && th.kak !== "stupen")) continue;
    const stupen = th.kak === "stupen" && th.step ? stupenPoImeni(th.nit, th.step) : 0;
    if (stupen >= 0 && stupen < threadDef(th.nit).steps.length - 1) out.push({ nit: th.nit, stupen, otkuda: { chto: "cherta", id: t.id } });
  }
  for (const nit of originById(p.natura!.origin).threads) out.push({ nit, stupen: 0, otkuda: { chto: "proiskhozhdenie", id: p.natura!.origin } });
  return out.filter((x, i, all) => all.findIndex((y) => y.nit === x.nit) === i);
}
// Держатель нити на ступени — если такой человек в марке уже есть: заимодавец, корчмарь.
function derzhatel(m: Marka, nit: ThreadId, stupen: number): PersonId | undefined {
  const roli = threadDef(nit).steps[stupen].holder?.roles ?? [];
  return m.likho.litsa.find((x) => roli.includes(x.rol))?.kto;
}
function datNit(m: Marka, p: Person, k: { nit: ThreadId; stupen: number; otkuda: NitOtkuda }, idyot: boolean): Nit {
  const derzhit = derzhatel(m, k.nit, k.stupen);
  const nit: Nit = { u: p.id, nit: k.nit, stupen: k.stupen, idyot, dekad: 0, znayut: derzhit ? [derzhit] : [], otkuda: k.otkuda, ...(derzhit ? { derzhit } : {}) };
  m.niti.push(nit);
  return nit;
}
function pervyeNiti(g: Gen): void {
  const m = g.m, M = B.marka, rng = g.r("нити");
  const lyudi = vseLyudi(m).filter((p) => p.natura && !p.net && p.id !== m.seneschal.kto && !p.sila && !p.storona && vozrast(m, p) >= M.rabotnikOt);
  // у трети людей на движке — одна нить из предыстории, чаще спящая
  let ostalos = Math.round(lyudi.length * M.nitShare);
  for (const p of rng.shuffle(lyudi)) {
    if (ostalos <= 0) break;
    const k = kandidaty(p);
    if (!k.length) continue;
    datNit(m, p, rng.pick(k), rng.chance(M.nitIdyotShare));
    ostalos--;
  }
  // у ближнего круга — несколько идущих: сначала будим те, что есть, потом даём тем, у кого нити нет
  const blizhnie = rng.shuffle(lyudi.filter((p) => p.krug === "blizhnie")), nado = rng.int(M.nitBlizhnikhOt, Math.max(M.nitBlizhnikhOt, M.nitBlizhnikhDo));
  const idut = () => m.niti.filter((n) => n.idyot && chelovek(m, n.u).krug === "blizhnie").length;
  for (const p of blizhnie) { const n = m.niti.find((x) => x.u === p.id); if (idut() < nado && n) n.idyot = true; }
  for (const p of blizhnie) {
    if (idut() >= nado) break;
    const k = kandidaty(p);
    if (k.length && !m.niti.some((x) => x.u === p.id)) datNit(m, p, rng.pick(k), true);
  }
  // сценарий: нить писаря «деньги» спит — если её не дало ядро писаря (48.2)
  for (const s of START.niti) {
    const kto = seat(m, s.post)?.kto;
    if (kto && !m.niti.some((n) => n.u === kto && n.nit === s.nit)) datNit(m, chelovek(m, kto), { nit: s.nit, stupen: 0, otkuda: { chto: "stsenariy" } }, !s.spit);
  }
  // сценарий: два двора говорят об уходе — у глав нить на ступени сценария, идёт; причина — одна из названных (ответ автора на вопрос И36)
  const zanyaty = new Set<PersonId>([...m.sovet.map((s) => s.kto!), ...MASTERA.map((x) => m.mesta[x.mesto].vedut[0])]);
  for (const u of START.ukhodyat) {
    // двор, что не уходит, — глава при месте или в помощниках у советника — об уходе не говорит (И37е)
    const glavy = m.dvory.filter((d) => d.derevnya === u.derevnya && !zanyaty.has(d.glava!) && !privyazan(m, d)).map((d) => ({ d, glava: chelovek(m, d.glava!) }));
    const vdoviy = glavy.filter((x) => x.d.lgotaDo !== undefined && x.glava.zh && !x.glava.suprug && rukiDvora(m, x.d) < M.dvorRabotnikovOt);
    const vybor = u.dvor === "vdoviy_na_lgote" ? vdoviy[0] : rng.pick(glavy.filter((x) => !vdoviy.includes(x)));
    if (!vybor) continue;
    zanyaty.add(vybor.glava.id);
    const stupen = Math.max(0, stupenPoImeni(u.nit, u.step)), otkuda: NitOtkuda = { chto: "stsenariy", id: rng.pick(u.prichiny) };
    const est = m.niti.find((n) => n.u === vybor.glava.id && n.nit === u.nit);
    if (est) Object.assign(est, { stupen, idyot: true, otkuda });
    else datNit(m, vybor.glava, { nit: u.nit, stupen, otkuda }, true);
  }
  // агент палаты: у кого-то из совета спит черта «Пишет в палату» (sily.md, 5) — у того, чьей натуре она ближе; заказчик — подьячий палаты.
  // Бывает не в каждой партии — шанс marka.agentPalaty: подозрение в совете может оказаться пустым (ответ автора на вопрос И36)
  if (rng.chance(M.agentPalaty)) {
    const cherta = "pishet_v_palatu", vec = { chestolyubie: 1, chestnost: -2 };
    const sovetniki = m.sovet.map((s) => chelovek(m, s.kto!)).filter((p) => !p.yadro?.polyusa.includes("chestnost+"));
    const agent = vybrat(rng, sovetniki, (p) => Math.max(0, cos(p.natura!.signs, vec))) ?? rng.pick(sovetniki);
    if (agent) {
      datChertu(m, agent.id, cherta);
      const podyachiy = m.sily.svetlost.lyudi.podyachiy, stupen = Math.max(0, stupenPoImeni("soglyadatay", "пишет"));
      m.niti.push({ u: agent.id, nit: "soglyadatay", stupen, idyot: false, dekad: 0, derzhit: podyachiy, znayut: [podyachiy], otkuda: { chto: "sila", id: "svetlost" } });
      m.sily.svetlost.agenty.push(agent.id);
    }
  }
}

// ---------- отношения на старте: связи портрета «ладит» и «не ладит» между Сенешалем, советом и помощниками ----------
const PRISHLYE = ["prishly_na_lgotu", "beglyy_s_zakata", "byvaly", "vtoroy_syn"];
function vGruppe(m: Marka, b: Person, a: Person, key: LinkKey): boolean {
  switch (key) {
    case "chelyad": return ["iz_chelyadi", "zamkovy_sirota"].includes(b.origin);
    case "sluzhilye": return b.sluzhba === SLUZHILYE.slot || b.origin === "sluzhily_rod" || seat(m, "desyatnik")?.kto === b.id;
    case "derevni": return b.gde === "nizhnyaya" || b.gde === "verkhnyaya";
    case "starozhily": return b.origin === "starozhil";
    case "prishlye": return PRISHLYE.includes(b.origin);
    case "khram": return b.origin === "khramovy_vyuchenik";
    case "byvalye": return b.origin === "byvaly";
    case "lesnye": return b.origin === "polukrovka";
    case "kuptsy": return b.origin === "iz_vadely";
    case "palata": return b.sila === "svetlost";
    case "sosedi": return b.storona === "sosedi";
    case "rodnya": return !!rodstvo(m, a.id, b.id);
    case "likhie": return estCherta(b, "znaetsya_s_likhimi") || estCherta(b, "gulyal_na_doroge");
    default: return isNotable(Math.max(0, polyus(b.natura!.signs, key as PoleKey)));
  }
}
function otnosheniyaNaStarte(m: Marka): void {
  const krug = [m.seneschal.kto, ...m.sovet.flatMap((s) => [s.kto, ...s.pomoshchniki])].filter((x): x is PersonId => !!x).map((id) => chelovek(m, id));
  const tyanet = (a: Person, b: Person): number => {
    const l = portrait(a.natura!).links, chuzhie = isSeneschal(a.natura!) ? [] : l.neLadit;
    return B.marka.svyazShag * (l.ladit.filter((k) => vGruppe(m, b, a, k)).length - chuzhie.filter((k) => vGruppe(m, b, a, k)).length);
  };
  for (const a of krug) for (const b of krug) {
    if (a.id >= b.id) continue;
    const v = clamp(tyanet(a, b) + tyanet(b, a) + (rodstvo(m, a.id, b.id) ? B.marka.svyazRodnya : 0), -10, 10);
    if (v) m.otnosheniya[paraKey(a.id, b.id)] = v;
  }
}

// ---------- хозяйство, тайна, жетоны, записи Сенешаля ----------
function khozyaystvo(g: Gen): void {
  const m = g.m, M = B.marka, rng = g.r("хозяйство"), kh = m.khozyaystvo;
  // хлеб и сено — от нужды до нови и до травы: так слово на старте выходит тем, что в сценарии, а число — своим у каждого семени
  kh.khleb = Math.round(nuzhda(m, "khleb") * rng.range(M.khlebStartOt, Math.max(M.khlebStartOt, M.khlebStartDo)));
  kh.seno = Math.round(nuzhda(m, "seno") * rng.range(M.senoStartOt, Math.max(M.senoStartOt, M.senoStartDo)));
  const kazna = rng.int(M.serebroOt, Math.max(M.serebroOt, M.serebroDo)), umolchano = Math.round(rng.range(0, M.spryatanoDo));
  kh.serebro = kazna + umolchano;
  kh.myod = rng.int(M.myodStartOt, Math.max(M.myodStartOt, M.myodStartDo));
  kh.vosk = Math.round(rng.range(0, M.voskStartDo) * 2) / 2;
  kh.shkury = rng.int(M.shkuryStartOt, Math.max(M.shkuryStartOt, M.shkuryStartDo));
  kh.urok = M.urok; kh.rost = M.rost;
  // тайна Сенешаля: умолчанный излишек — знает он сам, а писарь — если «чует выгоду» (48.1)
  if (umolchano > 0) kh.spryatano.push({ chto: "serebro", skolko: umolchano, kem: m.seneschal.kto, s: 1 });
  const pisar = seat(m, "pisar")?.kto;
  m.tayny.push({ id: START.tayna.id, znayut: [m.seneschal.kto, ...(pisar && estCherta(chelovek(m, pisar), "chuet_vygodu") ? [pisar] : [])], monet: umolchano, s: 1 });
}
function zhetony(m: Marka): void {
  // жетоны календаря — тем же счётом, что и в каждый новый год; первая примерка — у смотра конного не хватает, как в бумажном месяце
  kalendarnyeZhetony(m, START.zhetony.map((z) => ({ vid: z.vid, pora: z.srok as (typeof GOD)[number] })), 1);
}
function zapisiSeneshalya(m: Marka): void {
  for (const f of FORCES) for (const [scale, stupen] of Object.entries(m.sily[f.id].shkaly)) m.zapisi.sily[scale] = { stupen, kogda: { ...m.vremya } };
  m.zapisi.likho = { stupen: m.likho.stupen, gnyozda: [...m.likho.gnyozda], kogda: { ...m.vremya } };
  m.zapisi.mesta.zamok = { ...m.vremya };
}
// Слова дворов на старте. Причины ухода (naselenie.md, 1.2), что видны в первый день: негде спрятаться, зверь у деревни возле кромки, голод бедного двора.
// Двор ворчит, если причин не меньше marka.dvorVorchitPrichin — или у главы идёт или спит нить «уйти»: её ступень и есть слово двора.
function slovaDvorov(m: Marka): void {
  for (const d of m.dvory) {
    if (m.kromka.ukrytie[d.derevnya] === "net") d.prichiny.push("negde_spryatatsya");
    if (m.kromka.natisk >= 1 && d.derevnya === "verkhnyaya") d.prichiny.push("zver");
    if (d.dostatok === "bednyy") d.prichiny.push("golod");
    const uyti = m.niti.find((n) => n.u === d.glava && n.nit === "uyti");
    if (uyti) d.slovo = uyti.stupen >= 1 ? "sobiraetsya" : "vorchit";
    else if (d.prichiny.length >= B.marka.dvorVorchitPrichin) d.slovo = "vorchit";
  }
}

// Партия в первый день: опись состояния целиком.
export function startMarka(semya: string): Marka {
  const m = pustayaMarka(semya), g = novyyGen(m);
  stsenariy(m);
  seneshal(g);
  sovet(g);
  silyILor(g);
  dvory(g);
  zamok(g);
  sluzhbaDereven(g);
  svadbaStsenariya(g);
  // корчмарь — лицо, через которое лихо может действовать: слот «кто держит» (likho.md, 4)
  const korchmar = vseLyudi(m).find((p) => p.sluzhba === "корчмарь");
  if (korchmar) m.likho.litsa.push({ rol: "korchmar", kto: korchmar.id });
  krugiIZnakomstvo(m);
  for (const p of vseLyudi(m)) if (naDvizhke(m, p)) razvernut(m, p.id);
  pervyeNiti(g);
  otnosheniyaNaStarte(m);
  khozyaystvo(g);
  zhetony(m);
  zapisiSeneshalya(m);
  slovaDvorov(m);
  // двор, что собрался уйти, уже у ворот: нить главы встаёт на просьбу по правилу слоя дворов (ответ автора по сверке И37д, 1)
  nitiDvorovNaStarte(m);
  return m;
}
