// «Месяц текстом» (задача И37а; замысел — docs/design/srez.md, раздел 6): один месяц в двух видах.
// Как видит игрок — заставка, собрание (пока план), по отрезкам — окно и выбор, конец месяца — стол, жетоны, итог.
// Взгляд дизайнера — журнал целиком: скрытый слой, кто решал и что перевесило, почему сборщик выбрал это, а не другое.
// Текст собирается из хроники месяца и журнала причин; состояния он не меняет. Знание (И37б): игрок видит, что замечено, доклады и свои записи — без ссылок
// на журнал; дизайнер — где след лёг и почему не лёг, что доклад исказил, какая догадка стоит на навете, счёт предвестия. Реплики собрания придут с И37в.
import { DEALS, cardById } from "../../data/deck";
import { sostoyanieSlovo } from "./derive";
import { chelovek, type Marka, type Zapis } from "./state";
import { zapis } from "./journal";
import { poDokladu, poKnige, rukiDerevni, rukiZamka, slavaVidno, slovoDerevniText, srokZhetona, vekhi, zhilyeDvory, zhetonLezhit } from "./derive";
import { ostatokUplaty, platyozh, podatnyy, primerit, prognoz, strokaText, type StrokaKhozyaystva } from "./dokhod";
import { MESYATS_NOVI } from "./mir";
import { pristrastieKlyuchnika, zapasKlyuchnikaText } from "./khozyaystvo";
import type { DeckPlace } from "../../data/deck";
import { DEREVNI } from "../../data/marka/people";
import { PLACE_STEPS, workDef } from "../../data/marka/places";
import type { Zapas } from "./state";
import { nitName, poraSlovo } from "./outcome";
import { SLOVA_VARIANTA, podkhodItog, podkhodName } from "./weigh";
import { ISKHOD_IGROKU } from "../../data/marka/iskhody";
import { giriText, igroku, imyaV, iskhodIgroku, ktoSlovo, mestoName, poRodu, sSlovami, sTekstom, type KhronikaMesyatsa, type KhronikaOtrezka, type Razygrano } from "./events";
import { GOD } from "../../data/marka/calendar";
import { CLARITY, threadDef } from "../../data/threads";
import { FORCES, SENESCHAL_SECRETS } from "../../data/forces";
import { ISKAZHENIYA, KANAL_SLOVA } from "../../data/marka/znanie";
import type { Sled } from "./state";
import { kogdaText } from "./derive";
import { biasName, biasPoTeme } from "./doklad";
import { VOICE_POS, VOICE_TOPICS } from "../../data/marka/voices";
import { POVODY_VOPROSA } from "./sobranie";
import { NAKAZY, PRAVA } from "../../data/marka/ramka";
import { strokaVedomosti, vedomostMesyatsa } from "./avtoritet";
import { pravoStepName } from "./ramka";
import { SPOR_KAK } from "./spor";
import { STATE_WORDS } from "../../data/conditions";
import { FAME } from "../../data/marka/sides";
import { GDE_DVOR, RUKA_SLOVA, VOLNA_ORIGINS, ZASHCHITY } from "../../data/marka/davleniya";
import type { Derevnya } from "../../data/marka/people";
import { BALANCE as B } from "../balance";
import { DOSTATOK_NAMES, UKRYTIYA } from "./state";
import { gdeStoit, pustyeIzby } from "./derive";
import { golovZaGod, shansNabega, tselNatiska, zashchity } from "./kromka";
import { chashiLikha } from "./likho";
import { tyagaUyti, zhdutUOkolits } from "./dvory";
import { nitiDizayneru } from "./niti";
import { RODY_UDARA, sledPoNomeru } from "./znanie";
import { silyDizayneru, silyVZapisyakh } from "./sily";

export type Vid = "igrok" | "dizayner";
const deloName = (id: string): string => DEALS.find((d) => d.id === id)?.name ?? id;
const OTREZKI = ["приезд", "середина", "отъезд"];
const ITOGI: Record<Razygrano["itog"], string> = { igrok: "решил Сенешаль", sami: "решили без него", na_stol: "легло на стол", ne_soshlis: "не сошлись — на стол", mimo: "прошло мимо" };
const chislo = (v: number): string => `${v > 0 ? "+" : "−"}${Math.abs(v).toFixed(1).replace(".", ",")}`;

// Роли события словами: «десятник Олвар, староста нижней Ладан».
const roliText = (m: Marka, roli: Record<string, string[]>): string => Object.values(roli).flat().map((id) => ktoSlovo(m, id)).join(", ");
// Строка записи для взгляда дизайнера: что, где, кто, кто решал, что выбрал и гири, из-за чего, перемены по строкам описи.
function zapisDizaynera(m: Marka, z: Zapis, otstup: string): string[] {
  const nit = z.chto.rod === "nit" ? `нить «${nitName(z.chto.nit)}», «${threadDef(z.chto.nit).steps[z.chto.stupen]?.name ?? "?"}»` : z.chto.rod;
  const khod = z.chto.rod === "khod" ? `ход силы — ${FORCES.find((f) => f.id === (z.chto as { sila: string }).sila)!.name}` : nit;
  const chto = z.chto.rod === "kartochka" ? `№ ${z.chto.n} «${cardById(z.chto.card).name}»` : z.chto.rod === "bez_kartochki" ? `[${z.chto.vid}]` : khod;
  const vid = z.vidimost === "skryto" ? "скрыто" : z.vidimost === "na_stole" ? "на столе" : "на виду";
  const kto = z.reshal.kto === "igrok" ? m.seneschal.kto : z.reshal.kto === "chelovek" ? z.reshal.id : undefined;
  const resh = z.reshal.kto === "igrok" ? "Сенешаль" : z.reshal.kto === "chelovek" ? ktoSlovo(m, z.reshal.id) : "никто";
  const out = [`${otstup}зап. ${z.n} · ${vid} · ${mestoName(z.gde)} · ${chto}${Object.keys(z.kto).length ? ` · ${roliText(m, z.kto)}` : ""}`];
  if (z.text) out.push(`${otstup}    ${z.text}`);
  if (z.vybor) out.push(`${otstup}    ${z.vidimost === "na_stole" ? "к столу склонялся к варианту" : `${poRodu(m, kto, "решал", "решала")} ${resh}:`} «${z.vybor.variant}»${z.vybor.giri.length ? ` — гири: ${giriText(z.vybor.giri)}` : ""}${z.vybor.neozhidanno ? ` — НЕОЖИДАННО: без случая ${poRodu(m, kto, "выбрал", "выбрала")} бы другое` : ""}`);
  if (z.izZa.length) out.push(`${otstup}    из-за чего: ${z.izZa.map((n) => `зап. ${n}`).join(", ")}`);
  for (const x of z.izmenilos) out.push(`${otstup}    · (строка ${x.stroka}) ${x.text}`);
  return out;
}
// Что вышло — для игрока: исход словами карточки и то, что он видит сам: жетон, слово, тягота, двор.
// строки 13 и 23 — свои уши и записи Сенешаля: что он узнал своим решением (И37б)
const VIDNO_IGROKU = [4, 13, 18, 19, 23, 25, 31, 32];
function chtoVyshlo(m: Marka, r: Razygrano, vid: Vid): string[] {
  const z = zapis(m, r.zapis), variant = r.ev.card.variants.find((v) => sTekstom(m, v.text, r.ev.roli) === z.vybor?.variant);
  // исход-правило игрок читает одной ветвью — той, что вышла (ISKHOD_IGROKU); взгляд дизайнера — строку колоды как есть
  const vetvi = variant && vid === "igrok" ? ISKHOD_IGROKU[`${r.ev.card.id}.${r.ev.card.variants.indexOf(variant) + 1}`] : undefined;
  const sobesednik = variant?.razgovor ? r.ev.roli[variant.razgovor]?.[0] : undefined, itog = r.podkhod && sobesednik ? podkhodItog(m, sobesednik, r.podkhod) : undefined;
  const stroka = vetvi ? vetvi.vsegda ?? (itog === "rabotaet" ? vetvi.da : itog === "ne_deystvuet" ? vetvi.net : vetvi.obychno) ?? "" : variant?.outcome.text ?? "";
  const text = stroka ? sTekstom(m, sSlovami(stroka, r.ev.slova), r.ev.roli) : "";
  const kakPodkhod = vetvi && itog && !vetvi.vsegda ? [`подход ${itog === "rabotaet" ? "сработал" : itog === "ne_deystvuet" ? "не действует" : "прошёл как обычно"}`] : [];
  // у игрока от строки может не остаться ничего: весь исход — о нити (И38)
  const chitaet = vid === "igrok" ? iskhodIgroku(text) : text;
  const out = [...kakPodkhod, ...(chitaet ? [chitaet] : [])];
  return [...out, ...z.izmenilos.filter((x) => VIDNO_IGROKU.includes(x.stroka)).map((x) => x.text)];
}

// ---------- следы ----------
// След в записях Сенешаля: что замечено; о ком; через что и через кого дошло; насколько ясно. Ссылки на журнал игрок не видит (14).
// Искажение видно, только когда причина раскрыта; у молвы, что потеряла имя, — «о ком — не говорят».
const vKavychkakh = (text: string): string => (/^[«"]/.test(text) ? text : `«${text}»`);
function sledIgroku(m: Marka, s: Sled): string {
  const zap = m.zapisi.sledy.find((x) => x.sled === s.id), bezImeni = s.iskazhenie?.chto === "poteryal" && !s.raskryt && s.kanal === "molva";
  const oKom = bezImeni ? "о ком — не говорят: " : s.o ? `${ktoSlovo(m, s.o)} — ` : "";
  const gde = s.kanal === "mesto" && s.nositel.mesto ? ` (${mestoName(s.nositel.mesto)})` : "";
  const cherez = `${KANAL_SLOVA[s.kanal]}${gde}${zap?.otKogo ? `, ${ktoSlovo(m, zap.otKogo)}` : ""}${s.pereskaz ? ", с чужих слов" : ""}`;
  return `${oKom}${vKavychkakh(s.text)}: ${cherez}; ${CLARITY[s.yasnost]}${s.raskryt && s.iskazhenie ? ` (на деле: ${s.iskazhenie.detal})` : ""}`;
}
// След для взгляда дизайнера: источник, запись журнала, где лежит и до какого срока — или почему не лёг; искажение и навет.
const ISTOCHNIKI: Record<Sled["istochnik"], string> = { kartochka: "карточка", nit: "ступень нити", cherta: "черта", boltaet: "знающий болтает", mesto: "перемена на месте", znanie: "исход «знание»", doklad: "доклад", khozyaystvo: "ведомость месяца", davlenie: "давления и дворы", reshenie: "решение Сенешаля", sila: "ход силы" };
function sledDizayneru(m: Marka, s: Sled): string {
  const gde = s.nositel.kto ? `у ${ktoSlovo(m, s.nositel.kto)}` : s.kanal === "molva" && s.gde ? `молва: ${s.gde.map((x) => mestoName(x)).join(", ")}` : s.nositel.mesto ? `на месте: ${mestoName(s.nositel.mesto)}` : "";
  const sudba = s.doshyol ? `дошёл — ${kogdaText(s.doshyol)}` : s.pogas ? `не дошёл: ${s.pochemu ?? "погас"}` : `лежит до: ${kogdaText(s.do)}`;
  const iskazhenie = s.iskazhenie ? `; ${ISKAZHENIYA[s.iskazhenie.chto]} — ${s.iskazhenie.detal}` : "";
  const chto = `след ${s.id} · ${ISTOCHNIKI[s.istochnik]} · зап. ${s.zapis} · ${KANAL_SLOVA[s.kanal]}, ${CLARITY[s.yasnost]} · ${vKavychkakh(s.text)}`;
  return `${chto}${s.o ? ` · о ком — ${ktoSlovo(m, s.o)}` : ""}${gde ? ` · ${gde}` : ""} · ${sudba}${iskazhenie}`;
}
// У игрока два следа с одними словами об одном человеке — одна строка: «сруб у деревни» видно и по нити, и по карточке.
const zamecheno = (m: Marka, ids: number[], otstup: string, vid: Vid): string[] => {
  const stroki = ids.map((id) => sledPoNomeru(m, id)).filter((x) => x.istochnik !== "doklad").map((x) => `${otstup}${vid === "dizayner" ? `[след ${x.id}] ` : ""}${sledIgroku(m, x)}`);
  return vid === "igrok" ? [...new Set(stroki.map(igroku))] : stroki;
};

// ---------- эпизод окна ----------
function epizod(m: Marka, r: Razygrano, vid: Vid, n: number): string[] {
  const c = r.ev.card, out = [`      ${n}. «${c.name}» — ${mestoName(r.ev.gde)}; ${roliText(m, r.ev.roli)}`];
  const intro = !r.vOkne && c.introStol ? c.introStol : c.intro;
  if (intro) out.push(`         ${sTekstom(m, sSlovami(intro, r.ev.slova), r.ev.roli)}`);
  if (r.slova) {
    for (const s of r.slova) {
      const v = c.variants[s.i];
      out.push(`           ${s.i + 1}) ${sTekstom(m, v.text, r.ev.roli)} — ${SLOVA_VARIANTA[s.slovo]}${vid === "dizayner" ? ` (тяга ${chislo(s.tyaga)})` : ""}`);
    }
  }
  return out;
}
// Остальные семьи той же волны у той же околицы (И37ж): дело одно, ответ — по каждой семье, следом за первой.
function semiText(m: Marka, r: Razygrano, vid: Vid, otstup: string): string[] {
  const out: string[] = [];
  if (r.semi?.length) out.push(`${otstup}У той же околицы ждут ещё — семей ${r.semi.length}; Сенешаль отвечает каждой:`);
  for (const x of r.semi ?? []) {
    const z = zapis(m, x.zapis), slovo = x.slova?.find((s) => sTekstom(m, x.ev.card.variants[s.i].text, x.ev.roli) === z.vybor?.variant);
    out.push(`${otstup}  ${roliText(m, x.ev.roli)}: «${z.vybor?.variant}»${slovo ? ` — ${SLOVA_VARIANTA[slovo.slovo]}` : ""}.`);
    for (const t of chtoVyshlo(m, x, vid)) out.push(`${otstup}    → ${t}`);
    if (vid === "dizayner") out.push(...zapisDizaynera(m, z, `${otstup}    `));
  }
  return out;
}
function otrezok(m: Marka, o: KhronikaOtrezka, vid: Vid): string[] {
  const out: string[] = [], okno = o.razygrano.filter((r) => r.vOkne), vzyat = okno.find((r) => r.vybran), neVzyato = okno.filter((r) => !r.vybran);
  const zagolovok = `  Отрезок ${o.kogda.otrezok} — ${OTREZKI[o.kogda.otrezok - 1]}`;
  if (vid === "igrok" && !okno.length && !o.stroki.length && !o.doshlo.length) return [`${zagolovok}: тихо.`];
  if (vid === "dizayner" && !okno.length && !o.stroki.length && !o.doshlo.length && !o.razygrano.length && !o.davleniya.length && !o.sledy.length && !o.sborshchik.length) return [`${zagolovok}: тихо.`];
  out.push(`${zagolovok}`);
  for (const n of o.stroki) out.push(`    ${zapis(m, n).text}`, ...(zapis(m, n).chto.rod === "bez_kartochki" && (zapis(m, n).chto as { vid: string }).vid === "obmen" ? peremeny(m, n, "      ") : []));
  if (okno.length) {
    out.push(`    В окне — ${okno.length}:`);
    // взятый эпизод печатается с вариантами; невзятый — завязкой
    for (const [i, r] of okno.entries()) out.push(...epizod(m, r, vid, i + 1));
    if (vzyat) {
      const z = zapis(m, vzyat.zapis), slovo = vzyat.slova?.find((s) => sTekstom(m, vzyat.ev.card.variants[s.i].text, vzyat.ev.roli) === z.vybor?.variant);
      out.push(`    Сенешаль берёт «${vzyat.ev.card.name}»: «${z.vybor?.variant}»${slovo ? ` — ${SLOVA_VARIANTA[slovo.slovo]}` : ""}${vzyat.podkhod ? `; подход — ${podkhodName(vzyat.podkhod)}` : ""}.`);
      for (const t of chtoVyshlo(m, vzyat, vid)) out.push(`      → ${t}`);
      out.push(...semiText(m, vzyat, vid, "    "));
      for (const n of o.posle ?? []) out.push(`    ${zapis(m, n).text}`);
    } else out.push("    Сенешаль не берёт ничего.");
    if (neVzyato.length) out.push(`    Не взято: ${neVzyato.map((r) => `«${r.ev.card.name}» — ${r.itog === "na_stol" || r.itog === "ne_soshlis" ? "ляжет на стол" : r.itog === "mimo" ? "прошло мимо" : "решат без него"}`).join("; ")}.`);
  } else if (vid === "igrok") out.push("    Окно пустое.");
  const doshlo = zamecheno(m, o.doshlo, "      ", vid);
  if (doshlo.length) out.push("    Замечено:", ...doshlo);
  if (vid === "dizayner") {
    for (const n of o.davleniya) out.push(...zapisDizaynera(m, zapis(m, n), "    "));
    for (const id of o.sledy) out.push(`    ${sledDizayneru(m, sledPoNomeru(m, id))}`);
    for (const s of o.sborshchik) out.push(`    ${s}`);
    if (!o.razygrano.length) out.push("    событий нет");
    for (const r of o.razygrano) {
      out.push(`    событие ${r.ev.n}: «${r.ev.card.name}» — ${ITOGI[r.itog]}${r.vOkne ? "; было в окне" : ""}${r.ev.okno ? "; добрано под окно" : ""}; вес ${r.ev.ves.v.toFixed(2).replace(".", ",")}${r.ev.ves.pochemu.length ? ` (${r.ev.ves.pochemu.join("; ")})` : ""}`);
      out.push(...zapisDizaynera(m, zapis(m, r.zapis), "      "));
    }
  }
  return out;
}

// ---------- собрание совета (22–24) ----------
// Что игрок видит сам из перемен записи без карточки: жетон, авторитет, рамка, доверие стороны, слава.
const VIDNO_BEZ_KARTOCHKI = [3, 12, 14, 15, 17, 18, 19, 26, 31];
// Шкалы сил игрок видит словом «по последним вестям» (sily.md, 3.4): из строки 15 ему печатается только то, что названо ценой жетона, — расположение палаты
// сменило ступень, недоимка легла в книгу. Счёт поводов, подозрение и шкалы Ратши — скрытый слой.
const vidnoSily = (text: string): boolean => /^расположение (вверх|вниз): «/.test(text) || /недоимк/.test(text);
const peremeny = (m: Marka, n: number, otstup: string): string[] =>
  zapis(m, n).izmenilos.filter((x) => VIDNO_BEZ_KARTOCHKI.includes(x.stroka) && (x.stroka !== 15 || vidnoSily(x.text))).map((x) => `${otstup}→ ${x.text}`);
function sobranieText(m: Marka, k: KhronikaMesyatsa, vid: Vid): string[] {
  const s = k.sobranie, out: string[] = [];
  if (!s.byl) return [`  Собрания не было: Сенешаль в отлучке.${s.zhdut ? ` Споров ждёт собрания — ${s.zhdut}.` : ""}`];
  if (s.repliki.length) out.push("  Слово советников:"); else out.push("  Советникам сказать нечего.");
  for (const r of s.repliki) {
    out.push(`    ${zapis(m, r.zapis).text}`);
    if (vid !== "dizayner") continue;
    const tema = VOICE_TOPICS.find((t) => t.id === r.tema)!, card = r.card ? cardById(r.card) : undefined, poz = VOICE_POS.find((x) => x.id === r.poz)!.name;
    const poKartochke = card && r.variant !== undefined ? ` — по «${card.name}»: «${card.variants[r.variant].text}»${r.pravo ? `; ${POVODY_VOPROSA[r.povod ?? "za_pravom"]}` : ""}` : "";
    const golos = r.vstavka ? `вставка пристрастия «${biasName(r.vstavka)}»` : r.ramka ? `рамка полюса ${r.ramka.pole}, ${r.ramka.gde === "zachin" ? "зачин" : "концовка"}${r.ramka.priskazka ? " — любимая присказка" : ""}` : "без рамки";
    out.push(`        [тема «${tema.name}»; позиция — ${poz}${poKartochke}; ${golos}${r.dveStroki ? "; две строки" : ""}${r.bezStrok ? "; строк к теме нет — названа тема" : ""}; анонс: ${tema.anons.map((c) => `«${cardById(c).name}»`).join(", ") || "—"}]`);
  }
  const del = s.spory.length + s.voprosy.length + (s.ruki?.length ?? 0);
  if (del || s.soshlis.length) out.push(`  Споры и вопросы — ${del}:`);
  let i = 0;
  for (const x of s.spory) {
    const ev = x.spor.ev;
    // в шапке спора у игрока — те, кто говорит: стороны и голоса; человек на роли без слова (сосед в «Коне к смотру») в списке не стоит (И37е)
    const sporyat = [...new Set([...x.spor.storony.map((st) => st.kto), ...x.spor.golosa.map((g) => g.kto)])].map((id) => ktoSlovo(m, id)).join(", ");
    out.push(`    ${++i}. ${x.otvet.kak === "pereshit" ? "Сошлись сами" : "Спор"} «${ev.card.name}» — ${vid === "dizayner" ? roliText(m, ev.roli) : sporyat}`);
    if (ev.card.intro) out.push(`       ${sTekstom(m, sSlovami(ev.card.intro, ev.slova), ev.roli)}`);
    for (const st of x.spor.storony) {
      // гирь нет — у игрока двоеточие после варианта не висит
      const pochemu = vid === "dizayner" ? giriText(st.giri) : st.giri.map((g) => g.chto).join(", ");
      out.push(`         ${ktoSlovo(m, st.kto)} — «${sTekstom(m, st.o.variant.text, ev.roli)}»${pochemu || vid === "dizayner" ? `: ${pochemu}` : ""}`);
    }
    for (const g of x.spor.golosa) out.push(`         голос: ${ktoSlovo(m, g.kto)} — за то же, что ${ktoSlovo(m, g.za)}${g.gira ? `: ${g.gira.chto}` : ""}`);
    const schyot = x.otvet.kak === "rassudit" || x.otvet.kak === "tretiy" || x.otvet.kak === "pereshit" ? ` (голосов за — ${x.za}, против — ${x.protiv})` : "";
    out.push(`       Сенешаль: ${x.otvet.kak === "sami" ? `${SPOR_KAK.sami}` : x.text}${schyot}.`);
    if (x.r) { const z = zapis(m, x.zapis); out.push(`         «${z.vybor?.variant}»`); for (const t of chtoVyshlo(m, x.r, vid)) out.push(`         → ${t}`); }
    else if (x.otvet.kak === "sami") out.push("         → чем кончилось, скажет доклад");
    else out.push(`         → ${x.text}`);
    if (x.prodavleny.length && vid === "dizayner") out.push(`         продавлены: ${x.prodavleny.map((id) => ktoSlovo(m, id)).join(", ")}`);
    if (vid === "dizayner") out.push(...zapisDizaynera(m, zapis(m, x.zapis), "       "));
  }
  for (const v of s.voprosy) { out.push(`    ${++i}. ${sBolshoy(zapis(m, v.zapis).text ?? "")}`, ...peremeny(m, v.zapis, "         ")); if (vid === "dizayner") out.push(...zapisDizaynera(m, zapis(m, v.zapis), "       ")); }
  for (const v of s.ruki ?? []) { out.push(`    ${++i}. ${sBolshoy(zapis(m, v.zapis).text ?? "")}`, ...peremeny(m, v.zapis, "         ")); if (vid === "dizayner") out.push(...zapisDizaynera(m, zapis(m, v.zapis), "       ")); }
  for (const r of s.soshlis) {
    const z = zapis(m, r.zapis);
    out.push(`    «${r.ev.card.name}»: ${z.text ?? ITOGI[r.itog]}${z.vybor && z.vidimost !== "na_stole" ? ` — «${z.vybor.variant}»` : ""}`);
    if (z.vidimost === "na_vidu" && z.vybor) for (const t of chtoVyshlo(m, r, vid)) out.push(`         → ${t}`);
    if (vid === "dizayner") out.push(...zapisDizaynera(m, z, "       "));
  }
  // приглашение, принесённое на собрание: завязка, варианты, ответ Сенешаля
  for (const r of s.zovut ?? []) {
    const z = zapis(m, r.zapis), slovo = r.slova?.find((x) => sTekstom(m, r.ev.card.variants[x.i].text, r.ev.roli) === z.vybor?.variant);
    out.push("  Зовут:", ...epizod(m, r, vid, 1).map((x) => x.slice(2)));
    out.push(`    Сенешаль: «${z.vybor?.variant}»${slovo ? ` — ${SLOVA_VARIANTA[slovo.slovo]}` : ""}.`);
    for (const t of chtoVyshlo(m, r, vid)) out.push(`      → ${t}`);
    if (vid === "dizayner") out.push(...zapisDizaynera(m, z, "    "));
  }
  if (s.ramka) {
    // что названо в самой строке рамки, вторым разом не печатается: остаются цена в авторитете и доверие
    out.push(`  ${sBolshoy(zapis(m, s.ramka).text ?? "")}`, ...peremeny(m, s.ramka, "    ").filter((x) => !/наказ|надзор|милость|право «|жетон/.test(x)));
    if (vid === "dizayner") out.push(...zapisDizaynera(m, zapis(m, s.ramka), "    "));
  }
  if (s.ruka) { out.push(`  ${sBolshoy(zapis(m, s.ruka).text ?? "")}`, ...zapis(m, s.ruka).izmenilos.map((x) => `    → ${x.text}`)); if (vid === "dizayner") out.push(...zapisDizaynera(m, zapis(m, s.ruka), "    ")); }
  if (s.raboty) { out.push(`  ${sBolshoy(zapis(m, s.raboty).text ?? "")}`); if (vid === "dizayner") out.push(...zapisDizaynera(m, zapis(m, s.raboty), "    ")); }
  if (s.zhdut) out.push(`  Споров ждёт следующего собрания — ${s.zhdut}.`);
  return out;
}
const sBolshoy = (t: string): string => (t ? t[0].toUpperCase() + t.slice(1) : t);
// Рамка сейчас — для взгляда дизайнера: права не «как повелось», наказы, надзор, кто у стола, ответы на вопросы права.
function ramkaDizayneru(m: Marka): string[] {
  const r = m.ramka, prava = PRAVA.filter((p) => r.prava[p.id] !== p.start).map((p) => `«${p.name}» — ${pravoStepName(r.prava[p.id])}`);
  const nakazy = r.nakazy.map((x) => `${ktoSlovo(m, x.komu)} — «${NAKAZY.find((n) => n.id === x.nakaz)!.name}»`), nadzor = r.nadzor.map((x) => `${ktoSlovo(m, x.kto)} за ${imyaV(m, x.za, "t")}`);
  const otvety = [...(r.razresheno ?? []).map((x) => `«${cardById(x.card).name}» — позволено ${ktoSlovo(m, x.kto)}`), ...(r.zaprety ?? []).map((x) => `«${cardById(x.card).name}» — запрет ${ktoSlovo(m, x.kto)}`),
    ...(r.koMne ?? []).map((x) => `«${cardById(x.card).name}» — к Сенешалю`)];
  return [
    "", "РАМКА",
    `  права не «как повелось»: ${prava.join("; ") || "нет"}`, `  наказы: ${nakazy.join("; ") || "нет"}`, `  надзор: ${nadzor.join("; ") || "нет"}`,
    `  у стола: ${r.uStola.map((id) => ktoSlovo(m, id)).join(", ") || "никого"}; за главного — ${r.zaGlavnogo ? ktoSlovo(m, r.zaGlavnogo) : "никто"}`,
    `  ответы на вопросы права: ${otvety.join("; ") || "нет"}`,
  ];
}
// Конец месяца сверх стола: вскрывшиеся ослушания, «оказался прав», дела, что пролежали дольше срока; авторитет за месяц — ведомостью.
function vKontseText(m: Marka, k: KhronikaMesyatsa, vid: Vid): string[] {
  const out: string[] = [];
  for (const n of k.vKontse) { out.push(`  ${sBolshoy(zapis(m, n).text ?? "")}`, ...peremeny(m, n, "    ")); if (vid === "dizayner") out.push(...zapisDizaynera(m, zapis(m, n), "    ")); }
  const vedomost = vedomostMesyatsa(m, k.god, k.mesyats), stalo = k.avtoritetBylo + vedomost.reduce((a, x) => a + x.v, 0);
  out.push(`  Авторитет за месяц: ${k.avtoritetBylo} → ${stalo}${vedomost.length ? "" : " — без перемен"}`);
  for (const x of vedomost) out.push(`    ${strokaVedomosti(x)}`);
  return out;
}

// ---------- места и хозяйство в конце месяца (39.4, 44.2) ----------
// Игрок видит, что случилось на местах на виду, и приход с расходом; запасы числом — в докладе ключника. Дизайнер — записи целиком и правду.
function khozyaystvoText(m: Marka, k: KhronikaMesyatsa, vid: Vid): string[] {
  const out: string[] = [], kh = k.khozyaystvo;
  for (const n of k.mesta) {
    const z = zapis(m, n);
    if (vid === "dizayner") out.push(...zapisDizaynera(m, z, "  "));
    else if (z.vidimost !== "skryto") out.push(`  ${sBolshoy(z.text ?? "")}`, ...peremeny(m, n, "    "));
  }
  if (!kh) return out;
  const stroki = (list: StrokaKhozyaystva[]): string => list.map(strokaText).join("; ") || "ничего";
  out.push(`  Хозяйство за месяц: приход — ${stroki(kh.prikhod)}`, `    расход — ${stroki(kh.raskhod)}`);
  for (const t of kh.nekhvatilo) out.push(`    ${sBolshoy(t)}`);
  if (kh.prodano.length) out.push(`    Продано на торгу: ${kh.prodano.join("; ")}`);
  if (vid === "dizayner") out.push(...zapisDizaynera(m, zapis(m, kh.zapis), "    "));
  return out;
}
// Хозяйство и места сейчас — для взгляда дизайнера: запас по правде, что спрятано, платёж подати к сроку, места не в порядке, очередь работ, руки.
const zhdyotText = (zh: Marka["mesta"][DeckPlace]["zhdyot"]): string => (zh ? `, ждёт: ${workDef(zh.rabota).name} — месяц ${zh.kogda.mesyats} года ${zh.kogda.god}` : "");
function khozyaystvoDizayneru(m: Marka): string[] {
  const kh = m.khozyaystvo, mery: [Zapas, string][] = [["khleb", "хлеба"], ["seno", "сена"], ["serebro", "серебра"], ["myod", "мёда"], ["vosk", "воска"], ["shkury", "шкур"], ["lesnoe", "лесного добра"]];
  const chislo = (v: number): string => String(Math.round(v * 10) / 10).replace(".", ",");
  const out = ["", "ХОЗЯЙСТВО И МЕСТА", `  по правде: ${mery.map(([chto, slovo]) => `${slovo} — ${chislo(kh[chto])}`).join("; ")}`];
  const spryatano = kh.spryatano.filter((s) => s.skolko > 0 || s.khudoe).map((s) => `${ktoSlovo(m, s.kem)} — ${mery.find(([chto]) => chto === s.chto)![1]} ${chislo(s.skolko)}${s.khudoe ? " (недостача)" : ""}`);
  out.push(`  спрятано: ${spryatano.join("; ") || "ничего"}; ключник называет запас: ${biasName(pristrastieKlyuchnika(m))}`);
  if (kh.vPuti?.length) out.push(`  выручка в пути: ${kh.vPuti.map((x) => `${x.chto} — ${chislo(x.monet)} мон., придут в месяц ${x.mesyats} года ${x.god}${x.dekada ? `, на стыке декады ${x.dekada}` : ""}`).join("; ")}`);
  const urozhay = m.mir.urozhay ? (m.mir.urozhay === "dobryy" ? "урожай добрый" : "недород") : m.vremya.mesyats > MESYATS_NOVI ? "урожай обычный" : `урожай не решён, счёт погоды ${m.mir.schyotUrozhaya ?? 0}`;
  out.push(`  год: ${urozhay}${m.mir.pokos ? `; покос ${m.mir.pokos > 0 ? "в вёдро" : "в дожди"}` : ""}`);
  // подать — числом: что будет к сроку из серебра и добра; остальная уплата — как её видит примерка: рост платят после подати
  for (const z of m.zhetony.filter((x) => zhetonLezhit(x) && x.zakryt.includes("uplata"))) {
    const p = primerit(m, z), vklady = podatnyy(z) && kh.podatVklad?.length ? `; вклады — ${kh.podatVklad.map((v) => `${v.chto}: ${v.monet}`).join(", ")}` : "";
    if (podatnyy(z)) out.push(`  «${z.chto}»: к сроку платёж ${platyozh(m, z, prognoz(m, srokZhetona(z)))} мон. из ${ostatokUplaty(m, z)}${vklady}${kh.podatZerno ? "; зерно на подать смолото" : ""}`);
    else if (p) out.push(`  «${z.chto}»: ${p.khvatit ? "к сроку хватит" : p.prichina}`);
  }
  const neVPoryadke = (x: Marka["mesta"][DeckPlace]): boolean => x.stupen !== "ispravno" || x.nedostayot.length > 0 || x.novoe.length > 0 || !!x.zhdyot;
  const mestoText = (id: DeckPlace): string => {
    const x = m.mesta[id], nePoluchilo = x.nedostayot.length ? `, не получило: ${x.nedostayot.join(", ")}` : "", est = x.novoe.length ? `, есть: ${x.novoe.join(", ")}` : "";
    return `${mestoName(id)} — ${PLACE_STEPS.find((s) => s.id === x.stupen)!.name}${nePoluchilo}${est}${zhdyotText(x.zhdyot)}`;
  };
  const mesta = (Object.keys(m.mesta) as DeckPlace[]).filter((id) => neVPoryadke(m.mesta[id])).map(mestoText);
  out.push(`  места: ${mesta.join("; ") || "все исправны"}`);
  // у работы в несколько рук — чьи они: «нижняя 2, верхняя 2, челядь 2»
  const CHYI: Record<string, string> = { nizhnyaya: "нижняя", verkhnyaya: "верхняя", chelyad: "челядь" };
  const rukiChyi = (r: Marka["mesta"][DeckPlace]["raboty"][number]): string => (r.rukPo ? ` (${Object.entries(r.rukPo).map(([k, n]) => `${CHYI[k]} ${n}`).join(", ")})` : "");
  const rabotaText = (id: DeckPlace, r: Marka["mesta"][DeckPlace]["raboty"][number]): string =>
    `${workDef(r.id).name} (${mestoName(id)}) — ${chislo(r.sdelano)} из ${r.nado}${r.stoit ? `, стоит: ${r.stoit}` : r.ruk ? `, рук ${r.ruk}${rukiChyi(r)}` : ""}${r.seneschal ? "; Сенешаль велел" : ""}${r.smeta ? `; смета ${r.smeta} мон.${r.izSvoego ? `, из своего ${r.izSvoego}` : ""}` : ""}`;
  const raboty = (Object.keys(m.mesta) as DeckPlace[]).flatMap((id) => m.mesta[id].raboty.map((r) => rabotaText(id, r)));
  out.push(`  очередь работ: ${raboty.join("; ") || "пусто"}`);
  out.push(`  руки: ${DEREVNI.map((d) => { const r = rukiDerevni(m, d); return `${d === "nizhnyaya" ? "нижняя" : "верхняя"} — свободных ${r.svobodnykh} из ${r.vsego}`; }).join("; ")}; челядь замка — ${rukiZamka(m)}`
    + `${m.rukiZanyaty?.length ? `; заняты: ${m.rukiZanyaty.map((r) => `${r.chto} — ${r.skolko}`).join(", ")}` : ""}`);
  return out;
}

// ---------- давления и дворы (И37г2) ----------
const ukrytieSlovo = (m: Marka, d: Derevnya): string => `${UKRYTIYA.find((x) => x.id === m.kromka.ukrytie[d])!.name}${m.kromka.tynGniyot?.includes(d) ? " (подгнил)" : ""}`;
// Конец месяца у дворов: что видно всем — двор ушёл, обеднел, волна схлынула; дизайнеру — и скрытая сводка перемен слов с гирями.
const VIDNO_DVORY = [4, 6, 14, 30, 31];
function dvoryText(m: Marka, k: KhronikaMesyatsa, vid: Vid): string[] {
  const out: string[] = [], d = k.dvory;
  if (!d) return out;
  for (const n of d.naVidu) {
    const z = zapis(m, n);
    out.push(`  ${sBolshoy(z.text ?? "")}`);
    if (vid === "dizayner") out.push(...zapisDizaynera(m, z, "    ")); else out.push(...z.izmenilos.filter((x) => VIDNO_DVORY.includes(x.stroka)).map((x) => `    → ${x.text}`));
  }
  if (vid === "dizayner" && d.skryto) out.push(...zapisDizaynera(m, zapis(m, d.skryto), "  "));
  return out;
}
const procent = (v: number): string => `${String(Math.round(v * 1000) / 10).replace(".", ",")}%`;
// Давления и дворы сейчас — для взгляда дизайнера: натиск и к чему он идёт, защиты кромки, шанс набега, книга головных; лихо — ступень, счёт, чаши, рука,
// гнездо и что знает Сенешаль; дворы — слова по деревням, кто собирается и что у него на весах, кто ждёт у околиц; слава числами.
function davleniyaDizayneru(m: Marka, k: KhronikaMesyatsa): string[] {
  const out = ["", "ДАВЛЕНИЯ И ДВОРЫ"], kr = m.kromka, tsel = tselNatiska(m), l = m.likho, ch = chashiLikha(m);
  for (const n of k.davleniya) out.push(...zapisDizaynera(m, zapis(m, n), "  "));
  out.push(`  кромка: натиск «${STATE_WORDS.natisk[kr.natisk]}», идёт к «${STATE_WORDS.natisk[tsel.tsel]}» — ${tsel.pora}; растит: ${tsel.rastit.join(", ") || "ничего"}; сбивает: ${tsel.padaet.join(", ") || "ничего"}`);
  out.push(`    защиты: ${zashchity(m).map((z) => { const def = ZASHCHITY.find((x) => x.id === z.id)!; return z.est ? def.est : def.net; }).join("; ")}`);
  out.push(`    укрытие: ${DEREVNI.map((d) => `${d === "nizhnyaya" ? "нижняя" : "верхняя"} — ${ukrytieSlovo(m, d)}, набег за отрезок ${procent(shansNabega(m, d))}`).join("; ")}`);
  out.push(`    книга головных: голов за год — ${golovZaGod(m, m.vremya.god)}; долг казны — ${String(kr.dolgKazny).replace(".", ",")} мон.${kr.zver.length ? `; зверь сдвинут: ${kr.zver.map((z) => (z.derevnya === "nizhnyaya" ? "к нижней" : "к верхней")).join(", ")}` : ""}`);
  const chasha = (list: { name: string; v: number }[]): string => list.map((x) => `${x.name} ${x.v}`).join(", ") || "ничего";
  out.push(`  лихо: «${STATE_WORDS.likho[l.stupen]}», счёт ${l.ochki} из ${B.marka.likhoPorog}; рука — ${RUKA_SLOVA[l.ruka].name}${l.zapas ? `, скрыто ${l.zapas}` : ""}; гнёзда: ${l.gnyozda.map((x) => mestoName(x)).join(", ") || "нет"}${l.bezPrismotra ? `; корчма без присмотра месяцев — ${l.bezPrismotra}` : ""}`);
  out.push(`    сейчас растит: ${chasha(ch.rastit)}; сбивает: ${chasha(ch.sbivaet)}`, `    Сенешаль знает: «${STATE_WORDS.likho[m.zapisi.likho.stupen]}»${m.zapisi.likho.gnyozda.length ? `, гнёзда: ${m.zapisi.likho.gnyozda.map((x) => mestoName(x)).join(", ")}` : ""}`);
  for (const d of DEREVNI) {
    const dvory = zhilyeDvory(m, d), po = (slovo: string): number => dvory.filter((x) => x.slovo === slovo).length;
    out.push(`  дворы, ${d === "nizhnyaya" ? "нижняя" : "верхняя"}: жилых ${dvory.length} — держатся ${po("derzhitsya")}, ворчат ${po("vorchit")}, собираются ${po("sobiraetsya")}; пустых изб ${pustyeIzby(m, d).length}`);
    for (const x of dvory.filter((y) => y.slovo === "sobiraetsya")) {
      const t = tyagaUyti(m, x), glava = x.glava ? chelovek(m, x.glava).polnoe : x.id, s = x.sobiraetsyaS;
      out.push(`    собирается: ${glava} (${GDE_DVOR[gdeStoit(m, x)]}, ${DOSTATOK_NAMES[x.dostatok]})${s ? ` — с месяца ${s.mesyats} года ${s.god}` : ""}; тяга ${chislo(t.v)}: ${giriText(t.giri)}`);
    }
  }
  const zhdut = zhdutUOkolits(m), naProbe = m.gosti.filter((g) => g.rod === "prishlyy" && !!g.do);
  if (zhdut.length) out.push(`  у околиц ждут — ${zhdut.length}: ${zhdut.map((g) => `${chelovek(m, g.kto).polnoe} (${VOLNA_ORIGINS.find((o) => o.origin === chelovek(m, g.kto).origin)?.name ?? "пришлые"}, ${g.gde === "verkhnyaya" ? "верхняя" : "нижняя"})`).join("; ")}`);
  if (naProbe.length) out.push(`  на пробе до конца торга: ${naProbe.map((g) => chelovek(m, g.kto).polnoe).join("; ")}`);
  out.push(`  слава: ${FAME.map((f) => `${f.dobrym} ${m.slava[f.id] > 0 ? "+" : ""}${m.slava[f.id]}`).join("; ")}`);
  return out;
}

// ---------- итог месяца: стол марки словами ----------
function itog(m: Marka): string[] {
  const kh = m.khozyaystvo, zhetony = m.zhetony.filter(zhetonLezhit), slava = slavaVidno(m);
  return [
    `  Дворов — ${zhilyeDvory(m).length}: нижняя деревня — «${slovoDerevniText(m, "nizhnyaya")}», верхняя — «${slovoDerevniText(m, "verkhnyaya")}».`,
    `  Хлеб — «${zapasKlyuchnikaText(m, "khleb")}», сено — «${zapasKlyuchnikaText(m, "seno")}»; серебра — ${Math.round(poDokladu(m, "serebro"))} мон., из них в книге — ${Math.round(poKnige(m, "serebro"))}; урок подати — ${kh.urok}.`,
    `  Авторитет — ${m.avtoritet}; тягота — ${m.seneschal.tyagota}; кошель Сенешаля — ${Math.round(m.koshel)} мон.`,
    `  Жетоны на дорожке: ${zhetony.length ? zhetony.map((z) => `«${z.chto}» — ${poraSlovo(z.srok.pora)}, год ${z.srok.god}, ${sostoyanieSlovo(z)}`).join("; ") : "нет"}.`,
    `  Кромка — «${STATE_WORDS.natisk[m.kromka.natisk]}»; укрытие: нижняя — ${ukrytieSlovo(m, "nizhnyaya")}, верхняя — ${ukrytieSlovo(m, "verkhnyaya")}${m.kromka.dolgKazny ? `; долг казны по головным — ${String(m.kromka.dolgKazny).replace(".", ",")} мон.` : ""}.`,
    `  Вехи испытания: ${vekhi(m).map((v) => v.text).join("; ")}.`,
    ...(slava.length ? [`  О марке говорят: ${slava.join("; ")}.`] : []),
  ];
}

// ---------- знание в конце месяца: доклады и записи Сенешаля (4.5, пункты 1 и 2; раздел 14) ----------
function doklady(m: Marka, k: KhronikaMesyatsa, vid: Vid): string[] {
  const out: string[] = [], zn = k.znanie;
  if (!zn.doklady.length) return ["  Докладов нет."];
  out.push("  Доклады:");
  for (const d of zn.doklady) {
    // пристрастие, что уже вскрылось, идёт пометой при докладе (17)
    // пристрастие по теме вскрывается и печатается отдельно от главного — с темой: «про зверя и кромку сгущает»
    const izvestnye = [...(d.izvestno && d.pristrastie !== "bez" ? [biasName(d.pristrastie)] : []), ...d.poTeme.filter((x) => x.izvestno).map(biasPoTeme)];
    const pometa = izvestnye.length ? ` (${izvestnye.join("; ")})` : "", zaKogo = d.govorit !== d.kto ? ` — за ${poRodu(m, d.kto, "него", "неё")} ${ktoSlovo(m, d.govorit)}` : "";
    const vsyo = `[пристрастие: ${[biasName(d.pristrastie), ...d.poTeme.map(biasPoTeme)].join("; ")}; строк — до ${d.strokDo}]`;
    out.push(`    ${ktoSlovo(m, d.kto)}${pometa}${zaKogo}${vid === "dizayner" ? ` ${vsyo}` : ""}:${d.stroki.length ? "" : " сказать нечего"}`);
    for (const x of d.stroki) {
      out.push(`      — ${x.text}`);
      if (vid === "dizayner") out.push(`          зап. ${x.zapis}${x.pravda ? `; ${x.pravda}` : "; как есть"}`);
    }
    if (vid === "dizayner" && d.umolchal.length) out.push(`      умолчано: ${d.umolchal.map((n) => `зап. ${n}`).join(", ")}`);
  }
  return out;
}
function zapisiSeneshalya(m: Marka, k: KhronikaMesyatsa, vid: Vid): string[] {
  const zn = k.znanie, out: string[] = ["  Записи Сенешаля:"];
  const strokDokladov = zn.doklady.reduce((n, d) => n + d.stroki.length, 0), doklad = zn.doklady.flatMap((d) => d.stroki.map((x) => x.sled));
  const zaMesyats = m.zapisi.sledy.filter((x) => x.kogda.god === k.god && x.kogda.mesyats === k.mesyats && !doklad.includes(x.sled)).map((x) => sledPoNomeru(m, x.sled));
  const poKanalam = Object.entries(KANAL_SLOVA).map(([kanal, slovo]) => ({ slovo, n: zaMesyats.filter((x) => x.kanal === kanal).length })).filter((x) => x.n > 0);
  out.push(`    за месяц дошло следов — ${zaMesyats.length}${poKanalam.length ? `: ${poKanalam.map((x) => `${x.slovo} — ${x.n}`).join(", ")}` : ""}; строк докладов — ${strokDokladov}`);
  const ushi = zamecheno(m, zn.ushi, "      ", vid);
  if (ushi.length) out.push("    От своих людей:", ...ushi);
  const dogadki = zn.dogadki.map((id) => m.zapisi.dogadki.find((d) => d.id === id)).filter((d): d is NonNullable<typeof d> => !!d);
  if (dogadki.length) {
    out.push("    Догадки:");
    for (const d of dogadki) out.push(`      — ${d.text}${vid === "dizayner" ? ` [догадка ${d.id}, ступень ${d.stupen ?? 1}, следы: ${d.sledy.join(", ") || "—"}${d.naLozhnom ? "; СТОИТ НА НАВЕТЕ" : ""}]` : ""}`);
  }
  for (const n of zn.raskryto) out.push(`    ${zapis(m, n).text}${vid === "dizayner" ? ` [зап. ${n}]` : ""}`);
  if (zn.lyudi.length) out.push(`    О людях: ${zn.lyudi.join("; ")}.`);
  if (zn.pristrastiya.length) out.push(`    Доклад разошёлся с тем, что известно, — пристрастие: ${zn.pristrastiya.join("; ")}.`);
  if (zn.pometki.length) out.push(`    Помечено «проверить»: ${zn.pometki.join(", ")}.`);
  const tayny = m.tayny.map((t) => {
    const znayut = t.znayut.filter((id) => id !== m.seneschal.kto).map((id) => ktoSlovo(m, id));
    return `${SENESCHAL_SECRETS.find((x) => x.id === t.id)!.name} — ${znayut.length ? `знает ${znayut.join(", ")}` : "не знает никто"}`;
  });
  if (tayny.length) out.push(`    Свои тайны: ${tayny.join("; ")}.`);
  // силы — словом шкал «по последним вестям» (sily.md, 3.4): откуда слово и когда
  const sily = silyVZapisyakh(m, k.god, k.mesyats);
  if (sily.length) out.push("    Силы, по последним вестям:", ...sily.map((x) => `      ${x}`));
  return out;
}
// Следы месяца счётом — для взгляда дизайнера и мерок: сколько легло и почему не легло, сколько дошло и погасло; предвестие (19.1); сведения сил (18).
function sledyDizayneru(m: Marka, k: KhronikaMesyatsa): string[] {
  const zn = k.znanie, vse = [...k.dekady.flatMap((d) => [...d.otrezki.flatMap((o) => o.sledy), ...d.sledy])].map((id) => sledPoNomeru(m, id)).filter((s) => s.istochnik !== "doklad");
  const neLegli = vse.filter((s) => s.pogas && s.pochemu !== "не взяли за срок"), prichiny = new Map<string, number>();
  for (const s of neLegli) prichiny.set(s.pochemu ?? "", (prichiny.get(s.pochemu ?? "") ?? 0) + 1);
  const pogasli = k.dekady.flatMap((d) => d.pogasli), p = zn.predvestie;
  const out = [
    "", "СЛЕДЫ",
    `  за месяц: легло у носителей — ${vse.length - neLegli.length}; не легло — ${neLegli.length}${prichiny.size ? ` (${[...prichiny].map(([slovo, n]) => `${slovo} — ${n}`).join("; ")})` : ""}`,
    `  дошло до Сенешаля — ${k.byudzhet.doshlo}; строк докладов сверх того — ${zn.doklady.reduce((n, d) => n + d.stroki.length, 0)}; погасло невзятыми — ${pogasli.length}; у своих людей ждёт — ${zn.uUshey}`,
    `  предвестие: ударов по испытанию и по Сенешалю — ${p.udarov}; с причиной в журнале — ${p.sPrichinoy}; после дошедшего следа причины — ${p.posleSleda}`,
  ];
  for (const x of p.stroki) {
    const rod = RODY_UDARA.find((r) => r.id === x.rod)!.name, sam = x.sam ? " · решил сам Сенешаль" : "", naVidu = x.naVidu ? " · причина была на виду" : "";
    const sled = x.sled ? ` · до удара дошёл след ${x.sled}` : x.prosil ? " · с тем же приходили просить к Сенешалю" : x.lyog ? ` · след ${x.lyog} лёг у носителя, до Сенешаля не дошёл` : " · следа причины не было";
    const pometa = x.rod === "schyot" ? (x.pometa ? ` · помета жетона была на виду за ${x.pometa.zaMesyatsev} мес.` : " · пометы жетона не было") : "";
    out.push(`    зап. ${x.zapis} · ${x.chto} · род — ${rod} · причин — ${x.prichin}${x.rod === "schyot" ? pometa : sled}${naVidu}${sam}`);
  }
  for (const d of k.dekady) {
    if (!d.sledy.length && !d.pogasli.length) continue;
    out.push(`  стык декады ${d.dekada}:`);
    for (const id of d.sledy) out.push(`    ${sledDizayneru(m, sledPoNomeru(m, id))}`);
    for (const id of d.pogasli) out.push(`    погас: ${sledDizayneru(m, sledPoNomeru(m, id))}`);
  }
  const molva = m.sledy.filter((s) => s.kanal === "molva" && !s.pogas && !!s.iskazhenie);
  if (molva.length) out.push(`  молва с искажением: ${molva.map((s) => `след ${s.id} — ${ISKAZHENIYA[s.iskazhenie!.chto]}`).join("; ")}`);
  const smotryat = m.ushi.filter((u) => u.smotrit).map((u) => `${ktoSlovo(m, u.kto)} — за ${imyaV(m, u.smotrit!.za, "t")}`);
  if (smotryat.length) out.push(`  присмотр: ${smotryat.join("; ")}`);
  return out;
}

// ---------- месяц целиком ----------
export function mesyatsTekstom(m: Marka, k: KhronikaMesyatsa, vid: Vid): string {
  const pora = poraSlovo(GOD[k.mesyats - 1]), out: string[] = [];
  out.push(`═══ ${pora.toUpperCase()}, ГОД ${k.god}, МЕСЯЦ ${k.mesyats} — ${vid === "igrok" ? "как видит игрок" : "взгляд дизайнера"}${k.tikhiy && vid === "dizayner" ? " (тихий месяц: бюджет вдвое меньше)" : ""} ═══`);
  out.push("", "ЗАСТАВКА");
  for (const n of k.styk) for (const x of zapis(m, n).izmenilos) out.push(`  ${x.text}`);
  out.push("", "СОБРАНИЕ СОВЕТА");
  out.push(...sobranieText(m, k, vid));
  out.push(`  ${sBolshoy(zapis(m, k.plan.zapis).text ?? "")}`);
  if (vid === "dizayner") out.push(...zapisDizaynera(m, zapis(m, k.plan.zapis), "  "));
  const naSobranii = zamecheno(m, k.znanie.sobranie, "    ", vid);
  if (naSobranii.length) out.push("  На собрании замечено:", ...naSobranii);
  for (const d of k.dekady) {
    out.push("", `ДЕКАДА ${d.dekada} — «${deloName(d.plan.delo)}»: ${d.otrezki[0].gde.map((g) => mestoName(g)).join(", ") || "марка"}${d.plan.sNim?.length ? `; с ним ${d.plan.sNim.map((id) => chelovek(m, id).imya).join(", ")}` : ""}`);
    if (d.osmotr) { out.push(`  ${sBolshoy(zapis(m, d.osmotr).text ?? "")}`, ...peremeny(m, d.osmotr, "    ")); if (vid === "dizayner") out.push(...zapisDizaynera(m, zapis(m, d.osmotr), "    ")); }
    for (const o of d.otrezki) out.push(...otrezok(m, o, vid));
    const styk = d.styk.map((n) => zapis(m, n));
    if (vid === "dizayner") { out.push("  Стык декады:"); if (!styk.length) out.push("    без событий"); for (const z of styk) out.push(...zapisDizaynera(m, z, "    ")); }
    else for (const z of styk.filter((x) => x.vidimost !== "skryto")) {
      out.push(`  На стыке декады: ${z.chto.rod === "kartochka" ? `«${cardById(z.chto.card).name}» — ` : ""}${z.text ?? ""}`);
      if (z.chto.rod === "bez_kartochki" && ["zheton", "dolzhnik", "rabota"].includes(z.chto.vid)) out.push(...peremeny(m, z.n, "    "));
    }
  }
  out.push("", "КОНЕЦ МЕСЯЦА");
  out.push(...khozyaystvoText(m, k, vid));
  out.push(...doklady(m, k, vid), ...zapisiSeneshalya(m, k, vid));
  if (k.stol.length) {
    out.push(`  Стол — дел ${k.stol.length}:`);
    for (const [i, r] of k.stol.entries()) {
      out.push(...epizod(m, r, vid, i + 1));
      const z = zapis(m, r.zapis), slovo = r.slova?.find((s) => sTekstom(m, r.ev.card.variants[s.i].text, r.ev.roli) === z.vybor?.variant);
      out.push(`      Сенешаль решает: «${z.vybor?.variant}»${slovo ? ` — ${SLOVA_VARIANTA[slovo.slovo]}` : ""}${r.podkhod ? `; подход — ${podkhodName(r.podkhod)}` : ""}.`);
      for (const t of chtoVyshlo(m, r, vid)) out.push(`        → ${t}`);
      out.push(...semiText(m, r, vid, "      "));
      if (vid === "dizayner") out.push(...zapisDizaynera(m, z, "      "));
    }
  } else out.push("  Стол пуст.");
  if (k.zhdutStola) out.push(`  Ждут стола до следующего месяца — ${k.zhdutStola}.`);
  out.push(...vKontseText(m, k, vid));
  out.push(...dvoryText(m, k, vid));
  out.push(...itog(m));
  if (vid === "dizayner") {
    const b = k.byudzhet;
    out.push("", "СЧЁТЧИК РИТМА", `  скрытых событий — ${b.skrytykh}; эпизодов в окне — ${b.epizodov}; выбрано — ${b.vybrano}; следов дошло — ${b.doshlo}; дел легло на стол — ${b.naStole}; видимых — ${b.vidimykh}, из них добрых — ${b.dobrykh}`);
    out.push(`  отложенных исходов ждёт — ${m.otlozheno.length}; карточек, позванных строкой «дальше», — ${m.ritm.zhdut.length}${m.ritm.zhdut.length ? `: ${m.ritm.zhdut.map((z) => `«${cardById(z.card).name}»`).join(", ")}` : ""}`);
    for (const n of k.konets) out.push(...zapisDizaynera(m, zapis(m, n), "  "));
    out.push(...khozyaystvoDizayneru(m));
    out.push(...davleniyaDizayneru(m, k));
    out.push(...nitiDizayneru(m, k.god, k.mesyats));
    out.push(...silyDizayneru(m, k));
    out.push(...ramkaDizayneru(m));
    out.push(...sledyDizayneru(m, k));
    if (k.zametki.length) { out.push("", "ЗАМЕТКИ"); for (const z of k.zametki) out.push(`  ${z}`); }
  }
  // слова автора — ссылки на документы, номера карточек, «на картинке» — в вид игрока не попадают (И37е)
  // строка, от которой у игрока не осталось ничего, не печатается; пустые строки-разделители стоят как стояли
  return (vid === "igrok" ? out.map((x) => ({ x, t: igroku(x) })).filter(({ x, t }) => !x.trim() || !!t.trim()).map(({ t }) => t) : out).join("\n");
}
