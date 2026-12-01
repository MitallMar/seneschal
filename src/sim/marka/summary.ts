// Сводка старта текстом (задача И36): по описи первого дня — места и ступени, дворы и слова деревень, совет словами портрета, свои уши,
// дорожка с жетонами, стороны, хозяйство словами. Это взгляд дизайнера: видно и скрытое — нити, ядра, тайна. Команда — npm run marka -- семя.
// Сводка только читает состояние; люди, которых она называет подробно, развёрнуты генератором старта.
import { ZASHCHITY } from "../../data/marka/davleniya";
import { zashchity } from "./kromka";
import { chashiLikha } from "./likho";
import { CARD_WHEN, DECK_PLACES } from "../../data/deck";
import { STATE_WORDS } from "../../data/conditions";
import { FORCES, SENESCHAL_SECRETS } from "../../data/forces";
import { APPROACHES, BIASES, HOLDS, THREADS, WANTS } from "../../data/portrait";
import { threadDef } from "../../data/threads";
import { CHELYAD, DEREVNI, DEREVNYA_NAMES, type Derevnya } from "../../data/marka/people";
import { PLACE_STEPS, PLACE_THREATS, placeDef } from "../../data/marka/places";
import { EAR_POSTS, PRAVA, PRAVO_STEPS } from "../../data/marka/ramka";
import { SIDES, TRUST_STEPS, sideWants } from "../../data/marka/sides";
import { sostoyanieSlovo } from "./derive";
import { VOICE_REASONS, VOICE_TOPICS } from "../../data/marka/voices";
import { BALANCE as B } from "../balance";
import { originById } from "../natura";
import { isNotable, isStrong, polesOf, portrait, strengthWord, traitVis } from "../portrait";
import { DOSTATOK_NAMES, RUKA_NAMES, UKRYTIYA, ZNAKOMSTVA, chelovek, nitiOf, seatOf, vozrast, vseLyudi, zdes, znakomstvo, type Marka, type Nit, type Person, type PersonId } from "./state";
import { rodnyaDvorov } from "./people";
import {
  dobroMonet, dorozhka, edokiZamka, mesyatsevDoNovi, mesyatsevDoTravy, naLgote, postSlovo, raskhod, rtyDvora, rukiDerevni, rukiDvora, rukiText, slavaVidno,
  slovoDerevniText, smotr, vekhi, zapasText, zhiloy,
} from "./derive";
import { povod } from "./ask";

const name = <T extends string>(list: { id: T; name: string }[], id: T): string => list.find((x) => x.id === id)?.name ?? id;
const let_ = (n: number): string => { const d = n % 10, s = n % 100; return `${n} ${d === 1 && s !== 11 ? "год" : d >= 2 && d <= 4 && (s < 12 || s > 14) ? "года" : "лет"}`; };
const kto = (m: Marka, id: PersonId): string => chelovek(m, id).polnoe;

// Человек одной строкой: имя, возраст и откуда он — именем происхождения («Откуда и чей»).
const korotko = (m: Marka, p: Person): string => `${p.polnoe}, ${let_(vozrast(m, p))}, «${originById(p.origin).name}»`;
const nitSlovo = (n: Nit): string => `«${name(THREADS, n.nit)}» — ${threadDef(n.nit).steps[n.stupen].name.toLowerCase()}, ${n.idyot ? "идёт" : "спит"}`;
// Портрет словами: натура, заметные полюса, черты (скрытые помечены), желания и удержки сильнее и слабее обычного, чем взять, пристрастие доклада.
export function portretSlovami(m: Marka, id: PersonId): string[] {
  const p = chelovek(m, id), n = p.natura;
  if (!n) return ["натура ещё не развёрнута"];
  const por = portrait(n), out: string[] = [];
  const polyusa = polesOf(n.signs).filter((x) => isNotable(x.v)).map((x) => (isStrong(x.v) ? `${x.name.toLowerCase()} (сильно)` : x.name.toLowerCase()));
  out.push(`натура — ${n.nature.name}; заметно: ${polyusa.join(", ") || "ничего особого"}`);
  out.push(`черты: ${n.traits.map((t) => (traitVis(t) === "skrytaya" ? `${p.zh && t.nameF ? t.nameF : t.name} (скрытая)` : p.zh && t.nameF ? t.nameF : t.name)).join(", ") || "—"}`);
  const vesy = [...WANTS.map((w) => ({ n: w.name, v: por.wants[w.id] })), ...HOLDS.map((h) => ({ n: h.name, v: por.holds[h.id] }))].filter((x) => strengthWord(x.v));
  if (vesy.length) out.push(`весы: ${vesy.map((x) => `${x.n} — ${strengthWord(x.v)}`).join("; ")}`);
  if (por.approach.da.length || por.approach.net.length) {
    out.push(`чем взять: ${por.approach.da.map((a) => name(APPROACHES, a)).join(", ") || "—"}; не действует: ${por.approach.net.map((a) => name(APPROACHES, a)).join(", ") || "—"}`);
  }
  if (por.voice.bias !== "bez") out.push(`пристрастие доклада: ${name(BIASES, por.voice.bias)}`);
  if (p.vernost !== undefined) out.push(`верность Сенешалю ${p.vernost}, близость ${p.blizost}`);
  return out;
}

function mesta(m: Marka): string[] {
  return DECK_PLACES.map((d) => {
    const x = m.mesta[d.id], def = placeDef(d.id);
    const vedut = x.vedut.map((id) => { const s = seatOf(m, id); return `${s ? postSlovo(m, s) : chelovek(m, id).sluzhba} ${chelovek(m, id).imya}`; });
    const ugroza = def.ugroza.map((u) => PLACE_THREATS[u]);
    return `  ${d.name} — ${name(PLACE_STEPS, x.stupen)}${def.startNote ? ` (${def.startNote})` : ""}; ведёт: ${vedut.join(", ") || "никто"}${ugroza.length ? `; угроза: ${ugroza.join(", ")}` : ""}`;
  });
}
function derevnya(m: Marka, d: Derevnya): string[] {
  const dvory = m.dvory.filter((x) => x.derevnya === d && zhiloy(x)), ruki = rukiDerevni(m, d), dush = dvory.reduce((s, x) => s + rtyDvora(m, x), 0);
  const skolko = (f: (x: (typeof dvory)[number]) => boolean) => dvory.filter(f).length;
  const prichiny = [...new Set(dvory.flatMap((x) => x.prichiny))].map((id) => VOICE_REASONS.find((r) => r.id === id)?.prichina ?? id);
  const doverie = m.storony[d];
  return [
    `  ${DEREVNYA_NAMES[d]}: дворов ${dvory.length}, из них на льготе ${skolko((x) => naLgote(m, x))}; душ ${dush}; слово — «${slovoDerevniText(m, d)}»; доверие — «${doverie ? name(TRUST_STEPS, doverie) : "—"}»`,
    `    укрытие — ${name(UKRYTIYA, m.kromka.ukrytie[d])}; руки — «${rukiText(m, d)}»: работников ${ruki.vsego}, свободных ${ruki.svobodnykh}`,
    `    достаток: крепких ${skolko((x) => x.dostatok === "krepkiy")}, середних ${skolko((x) => x.dostatok === "seredniy")}, бедных ${skolko((x) => x.dostatok === "bednyy")}`
      + `; ссуда не выплачена у ${skolko((x) => !!x.ssuda)}; в долгу у заимодавца ${skolko((x) => x.dolgi.length > 0)}`,
    `    ворчат ${skolko((x) => x.slovo === "vorchit")}, собираются уйти ${skolko((x) => x.slovo === "sobiraetsya")}${prichiny.length ? `; причины: ${prichiny.join(", ")}` : ""}`,
  ];
}
function dvoryPodrobno(m: Marka, d: Derevnya): string[] {
  return m.dvory.filter((x) => x.derevnya === d).map((x) => {
    const glava = chelovek(m, x.glava!), pometki = [DOSTATOK_NAMES[x.dostatok], ...(naLgote(m, x) ? [`льгота до года ${x.lgotaDo}`] : []), ...(x.ssuda ? ["ссуда"] : []),
      ...(x.dolgi.length ? [`долг ${x.dolgi.map((q) => `${q.monet} за ${q.chto}`).join(", ")}`] : []), ...(x.slovo !== "derzhitsya" ? [x.slovo === "vorchit" ? "ворчит" : "собирается уйти"] : [])];
    return `    ${glava.polnoe}${glava.sluzhba ? ` (${glava.sluzhba})` : seatOf(m, glava.id) ? ` (${postSlovo(m, seatOf(m, glava.id)!)})` : ""}, ${vozrast(m, glava)}: руки ${rukiDvora(m, x)}, рты ${rtyDvora(m, x)}; ${pometki.join(", ")}`;
  });
}
function sovet(m: Marka): string[] {
  return m.sovet.flatMap((s) => {
    const p = chelovek(m, s.kto!), pom = s.pomoshchniki[0] ? chelovek(m, s.pomoshchniki[0]) : undefined;
    return [
      `  ${postSlovo(m, s)} ${korotko(m, p)} — ядро: «${p.yadro?.slovo ?? "—"}»${p.zhalovanye ? "; на жалованье владения, двор в деревне" : ""}`,
      ...portretSlovami(m, p.id).map((x) => `    ${x}`),
      `    первый помощник — ${pom ? `${korotko(m, pom)}${pom.sluzhba ? ` (${pom.sluzhba})` : ""}` : "нет"}; второе место пусто`,
      ...nitiOf(m, p.id).map((n) => `    нить ${nitSlovo(n)}`),
    ];
  });
}
function zamok(m: Marka): string[] {
  const poSluzhbe = (f: (p: Person) => boolean) => zdes(m).filter((p) => p.gde === "zamok" && f(p)).map((p) => `${p.sluzhba} ${p.imya} (${vozrast(m, p)})${p.kon ? " — с конём" : ""}`).join(", ");
  const sovetIPom = new Set(m.sovet.flatMap((s) => [s.kto, ...s.pomoshchniki]));
  return [
    `  челядь: ${poSluzhbe((p) => CHELYAD.some((c) => c.name === p.sluzhba) && !sovetIPom.has(p.id))}`,
    `  воспитанники: ${poSluzhbe((p) => p.sluzhba === "воспитанник")}`,
    `  служилые: ${poSluzhbe((p) => p.sluzhba === "служилый")}`,
    `  едоков в замке — ${edokiZamka(m).length}`,
  ];
}
function ushi(m: Marka): string[] {
  return m.ushi.map((u) => {
    const p = chelovek(m, u.kto);
    return `  ${p.sluzhba} ${korotko(m, p)} — ${name(EAR_POSTS, u.gde)}: ${EAR_POSTS.find((e) => e.id === u.gde)!.slyshno}; видит ${u.yasnost === "yasno" ? "ясно" : "смутно"}; верность ${p.vernost ?? "—"}`;
  });
}
function dorozhkaText(m: Marka): string[] {
  const out = dorozhka(m).filter((x) => x.kalendar.length || x.zhetony.length).map((x) => {
    const zh = x.zhetony.map((z) => `${z.chto}${z.srok.dekada ? ` (декада ${z.srok.dekada})` : ""} — ${sostoyanieSlovo(z)}${z.prichina ? `: ${z.prichina}` : ""}`);
    return `  год ${x.god}, месяц ${x.mesyats}, ${CARD_WHEN[x.pora]}: ${x.kalendar.join(", ") || "—"}${zh.length ? `; жетоны: ${zh.join("; ")}` : ""}`;
  });
  return [...out, `  вехи испытания: ${vekhi(m).map((v) => v.text).join("; ")}`];
}
function storony(m: Marka): string[] {
  return SIDES.map((s) => {
    const d = m.storony[s.id];
    return `  ${s.name} — ${d ? `«${name(TRUST_STEPS, d)}»` : `стороны пока нет (${s.startNote ?? "—"})`}; хочет: ${sideWants(s.id).join("; ") || "—"}`;
  });
}
function sily(m: Marka): string[] {
  const out = FORCES.flatMap((f) => {
    const st = m.sily[f.id];
    return [
      `  ${f.name}: ${f.scales.map((s) => `${s.name} — «${st.shkaly[s.id]}»`).join(", ")}`,
      ...f.reps.map((r) => `    ${r.name}: ${korotko(m, chelovek(m, st.lyudi[r.id]))} — ${chelovek(m, st.lyudi[r.id]).natura?.nature.name ?? "—"}`),
      ...(st.agenty.length ? [`    агент в марке: ${st.agenty.map((id) => kto(m, id)).join(", ")} — черта спит`] : []),
    ];
  });
  const sosedi = Object.values(m.sosedi.lyudi).map((id) => `${chelovek(m, id).sluzhba}, ${let_(vozrast(m, chelovek(m, id)))}`);
  return [...out, `  соседи по Талице: ${sosedi.join("; ")}${m.sosedi.dela.length ? `; у соседей: ${m.sosedi.dela.map((d) => `${d.marka} — ${d.chto === "pustye_khutora" ? "пустые хутора" : d.chto}`).join(", ")}` : ""}`];
}
function khozyaystvo(m: Marka): string[] {
  const kh = m.khozyaystvo, umolchano = kh.spryatano.filter((s) => s.chto === "serebro").reduce((a, s) => a + s.skolko, 0);
  return [
    `  хлеб — «${zapasText(m, "khleb")}» до нови: ${kh.khleb} пудов при расходе ${Math.round(raskhod(m, "khleb"))} в месяц, до нови ${mesyatsevDoNovi(m)} мес.`,
    `  сено — «${zapasText(m, "seno")}» до травы: ${kh.seno} возов при расходе ${Math.round(raskhod(m, "seno"))} в месяц, до травы ${mesyatsevDoTravy(m)} мес.`,
    `  серебро, монет: в казне ${kh.serebro - umolchano}${umolchano ? `, умолчано ${umolchano}` : ""}; урок подати — ${kh.urok}, рост заимодавцу — ${kh.rost}`,
    `  добро после зимы: мёд ${kh.myod} пуд., воск ${kh.vosk} пуд., шкур ${kh.shkury} — всего на ${dobroMonet(m)} монет`,
  ];
}
function skrytoe(m: Marka): string[] {
  const out = m.niti.map((n) => `  ${kto(m, n.u)}: ${nitSlovo(n)}${n.derzhit ? `; держит ${kto(m, n.derzhit)}` : ""}`);
  const tayny = m.tayny.map((t) => `  тайна: ${name(SENESCHAL_SECRETS, t.id)} — знают: ${t.znayut.map((id) => kto(m, id)).join(", ")}`);
  return [`  нитей — ${m.niti.length}, из них идёт ${m.niti.filter((n) => n.idyot).length}`, ...out, ...tayny];
}
function lyudiSchyot(m: Marka): string[] {
  const all = vseLyudi(m).filter((p) => !p.net), poKrugu = (k: Person["krug"]) => all.filter((p) => p.krug === k).length;
  const znak = ZNAKOMSTVA.map((z) => `${z.name} — ${all.filter((p) => p.id !== m.seneschal.kto && znakomstvo(m, p.id) === z.id).length}`).join(", ");
  const sm = smotr(m);
  return [
    `  людей ${all.length}: ближних ${poKrugu("blizhnie")}, видных ${poKrugu("vidnye")}, остальных ${poKrugu("ostalnye")}; натура развёрнута у ${all.filter((p) => p.natura).length}`,
    `  знакомство Сенешаля: ${znak}`,
    `  родство между дворами — ${rodnyaDvorov(m).length} связей; с меткой прилива — ${all.filter((p) => p.metka).length}`,
    `  смотр: нужно людей ${sm.nadoLyudey}, из них конных ${sm.nadoKonnykh}; есть ${sm.estLyudey} и ${sm.estKonnykh}`,
  ];
}

// Сводка старта: podrobno — со списком всех дворов.
export function svodkaStarta(m: Marka, podrobno = false): string {
  const s = chelovek(m, m.seneschal.kto), ruka = RUKA_NAMES[m.likho.ruka], temy = VOICE_TOPICS.filter((t) => povod(m, t.porog)).map((t) => t.name);
  const zaGlavnogo = m.ramka.zaGlavnogo ? kto(m, m.ramka.zaGlavnogo) : "—";
  const blocks: [string, string[]][] = [
    ["МЕСТА И СТУПЕНИ", mesta(m)],
    ["ДВОРЫ И СЛОВА ДЕРЕВЕНЬ", DEREVNI.flatMap((d) => [...derevnya(m, d), ...(podrobno ? dvoryPodrobno(m, d) : [])])],
    ["СЕНЕШАЛЬ", [`  ${korotko(m, s)}; авторитет ${m.avtoritet} из ${B.marka.avtoritetPotolok}; в замке`, ...portretSlovami(m, s.id).map((x) => `    ${x}`)]],
    ["СОВЕТ", sovet(m)],
    ["РАМКА", [
      `  права «как повелось»: ${PRAVA.map((p) => `${p.name.split(" — ")[0]} — ${name(PRAVO_STEPS, m.ramka.prava[p.id])}`).join("; ")}`,
      `  наказов ${m.ramka.nakazy.length}, надзоров ${m.ramka.nadzor.length}, у стола ${m.ramka.uStola.length}; за главного — ${zaGlavnogo}`,
    ]],
    ["ЗАМОК", zamok(m)],
    ["СВОИ УШИ", ushi(m)],
    ["ДОРОЖКА ГОДА", dorozhkaText(m)],
    ["СТОРОНЫ", [...storony(m), `  слава марки: ${slavaVidno(m).join("; ") || "о марке пока не говорят ни доброго, ни худого"}`]],
    ["СИЛЫ", sily(m)],
    ["КРОМКА И ЛИХО", [
      `  натиск — «${STATE_WORDS.natisk[m.kromka.natisk]}»; лихо — «${STATE_WORDS.likho[m.likho.stupen]}», рука — ${ruka}; гнёзд ${m.likho.gnyozda.length}`,
      `  кромку держат: ${zashchity(m).filter((z) => z.est).map((z) => ZASHCHITY.find((x) => x.id === z.id)!.est).join(", ") || "ничего"}; долг казны по головным — ${m.kromka.dolgKazny} мон.`,
      `  лихо сбивают: ${chashiLikha(m).sbivaet.map((x) => x.name).join(", ") || "ничего"}; растят: ${chashiLikha(m).rastit.map((x) => x.name).join(", ") || "ничего"}`,
    ]],
    ["ХОЗЯЙСТВО", khozyaystvo(m)],
    ["ЛЮДИ", lyudiSchyot(m)],
    ["СКРЫТЫЙ СЛОЙ (взгляд дизайнера)", skrytoe(m)],
    ["К СОБРАНИЮ СОЗРЕЛИ ТЕМЫ", [`  ${temy.join("; ") || "ни одной"}`]],
  ];
  return [`СТАРТ ПАРТИИ — семя «${m.semya}»`, `${CARD_WHEN[dorozhka(m)[0].pora]}: год ${m.vremya.god}, месяц ${m.vremya.mesyats}`, "", ...blocks.flatMap(([title, lines]) => [title, ...lines, ""])].join("\n");
}
