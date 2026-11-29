// «Месяц текстом» (задача И37а; замысел — docs/design/srez.md, раздел 6): один месяц в двух видах.
// Как видит игрок — заставка, собрание (пока план), по отрезкам — окно и выбор, конец месяца — стол, жетоны, итог.
// Взгляд дизайнера — журнал целиком: скрытый слой, кто решал и что перевесило, почему сборщик выбрал это, а не другое.
// Текст собирается из хроники месяца и журнала причин; состояния он не меняет. Следы, записи и доклады придут с И37б, реплики собрания — с И37в.
import { DEALS, cardById } from "../../data/deck";
import { TOKEN_STATES } from "../../data/marka/tokens";
import { chelovek, type Marka, type Zapis } from "./state";
import { zapis } from "./journal";
import { poDokladu, poKnige, slavaVidno, slovoDerevniText, vekhi, zapasText, zhilyeDvory, zhetonLezhit } from "./derive";
import { poraSlovo } from "./outcome";
import { SLOVA_VARIANTA, podkhodName } from "./weigh";
import { giriText, ktoSlovo, mestoName, poRodu, sTekstom, type KhronikaMesyatsa, type KhronikaOtrezka, type Razygrano } from "./events";
import { GOD } from "../../data/marka/calendar";

export type Vid = "igrok" | "dizayner";
const deloName = (id: string): string => DEALS.find((d) => d.id === id)?.name ?? id;
const OTREZKI = ["приезд", "середина", "отъезд"];
const ITOGI: Record<Razygrano["itog"], string> = { igrok: "решил Сенешаль", sami: "решили без него", na_stol: "легло на стол", ne_soshlis: "не сошлись — на стол", mimo: "прошло мимо" };
const chislo = (v: number): string => `${v > 0 ? "+" : "−"}${Math.abs(v).toFixed(1).replace(".", ",")}`;

// Роли события словами: «десятник Олвар, староста нижней Ладан».
const roliText = (m: Marka, roli: Record<string, string[]>): string => Object.values(roli).flat().map((id) => ktoSlovo(m, id)).join(", ");
// Строка записи для взгляда дизайнера: что, где, кто, кто решал, что выбрал и гири, из-за чего, перемены по строкам описи.
function zapisDizaynera(m: Marka, z: Zapis, otstup: string): string[] {
  const chto = z.chto.rod === "kartochka" ? `№ ${z.chto.n} «${cardById(z.chto.card).name}»` : z.chto.rod === "bez_kartochki" ? `[${z.chto.vid}]` : z.chto.rod;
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
const VIDNO_IGROKU = [4, 18, 19, 25, 31];
function chtoVyshlo(m: Marka, r: Razygrano): string[] {
  const z = zapis(m, r.zapis), variant = r.ev.card.variants.find((v) => sTekstom(m, v.text, r.ev.roli) === z.vybor?.variant);
  const out = variant?.outcome.text ? [sTekstom(m, variant.outcome.text, r.ev.roli)] : [];
  return [...out, ...z.izmenilos.filter((x) => VIDNO_IGROKU.includes(x.stroka)).map((x) => x.text)];
}

// ---------- эпизод окна ----------
function epizod(m: Marka, r: Razygrano, vid: Vid, n: number): string[] {
  const c = r.ev.card, out = [`      ${n}. «${c.name}» — ${mestoName(r.ev.gde)}; ${roliText(m, r.ev.roli)}`];
  if (c.intro) out.push(`         ${sTekstom(m, c.intro, r.ev.roli)}`);
  if (r.slova) {
    for (const s of r.slova) {
      const v = c.variants[s.i];
      out.push(`           ${s.i + 1}) ${sTekstom(m, v.text, r.ev.roli)} — ${SLOVA_VARIANTA[s.slovo]}${vid === "dizayner" ? ` (тяга ${chislo(s.tyaga)})` : ""}`);
    }
  }
  return out;
}
function otrezok(m: Marka, o: KhronikaOtrezka, vid: Vid): string[] {
  const out: string[] = [], okno = o.razygrano.filter((r) => r.vOkne), vzyat = okno.find((r) => r.vybran), neVzyato = okno.filter((r) => !r.vybran);
  const zagolovok = `  Отрезок ${o.kogda.otrezok} — ${OTREZKI[o.kogda.otrezok - 1]}`;
  if (vid === "igrok" && !okno.length && !o.stroki.length) return [`${zagolovok}: тихо.`];
  out.push(`${zagolovok}`);
  for (const n of o.stroki) out.push(`    ${zapis(m, n).text}`);
  if (okno.length) {
    out.push(`    В окне — ${okno.length}:`);
    // взятый эпизод печатается с вариантами; невзятый — завязкой
    for (const [i, r] of okno.entries()) out.push(...epizod(m, r, vid, i + 1));
    if (vzyat) {
      const z = zapis(m, vzyat.zapis), slovo = vzyat.slova?.find((s) => sTekstom(m, vzyat.ev.card.variants[s.i].text, vzyat.ev.roli) === z.vybor?.variant);
      out.push(`    Сенешаль берёт «${vzyat.ev.card.name}»: «${z.vybor?.variant}»${slovo ? ` — ${SLOVA_VARIANTA[slovo.slovo]}` : ""}${vzyat.podkhod ? `; подход — ${podkhodName(vzyat.podkhod)}` : ""}.`);
      for (const t of chtoVyshlo(m, vzyat)) out.push(`      → ${t}`);
    } else out.push("    Сенешаль не берёт ничего.");
    if (neVzyato.length) out.push(`    Не взято: ${neVzyato.map((r) => `«${r.ev.card.name}» — ${r.itog === "na_stol" || r.itog === "ne_soshlis" ? "ляжет на стол" : r.itog === "mimo" ? "прошло мимо" : "решат без него"}`).join("; ")}.`);
  } else if (vid === "igrok") out.push("    Окно пустое.");
  if (vid === "dizayner") {
    for (const s of o.sborshchik) out.push(`    ${s}`);
    if (!o.razygrano.length) out.push("    событий нет");
    for (const r of o.razygrano) {
      out.push(`    событие ${r.ev.n}: «${r.ev.card.name}» — ${ITOGI[r.itog]}${r.vOkne ? "; было в окне" : ""}${r.ev.okno ? "; добрано под окно" : ""}; вес ${r.ev.ves.v.toFixed(2).replace(".", ",")}${r.ev.ves.pochemu.length ? ` (${r.ev.ves.pochemu.join("; ")})` : ""}`);
      out.push(...zapisDizaynera(m, zapis(m, r.zapis), "      "));
    }
  }
  return out;
}

// ---------- итог месяца: стол марки словами ----------
function itog(m: Marka): string[] {
  const kh = m.khozyaystvo, zhetony = m.zhetony.filter(zhetonLezhit), slava = slavaVidno(m);
  return [
    `  Дворов — ${zhilyeDvory(m).length}: нижняя деревня — «${slovoDerevniText(m, "nizhnyaya")}», верхняя — «${slovoDerevniText(m, "verkhnyaya")}».`,
    `  Хлеб — «${zapasText(m, "khleb", true)}», сено — «${zapasText(m, "seno", true)}»; серебра — ${Math.round(poDokladu(m, "serebro"))} мон., из них в книге — ${Math.round(poKnige(m, "serebro"))}; урок подати — ${kh.urok}.`,
    `  Авторитет — ${m.avtoritet}; тягота — ${m.seneschal.tyagota}.`,
    `  Жетоны на дорожке: ${zhetony.length ? zhetony.map((z) => `«${z.chto}» — ${poraSlovo(z.srok.pora)}, год ${z.srok.god}, ${TOKEN_STATES[z.sostoyanie]}`).join("; ") : "нет"}.`,
    `  Вехи испытания: ${vekhi(m).map((v) => v.text).join("; ")}.`,
    ...(slava.length ? [`  О марке говорят: ${slava.join("; ")}.`] : []),
  ];
}

// ---------- месяц целиком ----------
export function mesyatsTekstom(m: Marka, k: KhronikaMesyatsa, vid: Vid): string {
  const pora = poraSlovo(GOD[k.mesyats - 1]), out: string[] = [];
  out.push(`═══ ${pora.toUpperCase()}, ГОД ${k.god}, МЕСЯЦ ${k.mesyats} — ${vid === "igrok" ? "как видит игрок" : "взгляд дизайнера"}${k.tikhiy && vid === "dizayner" ? " (тихий месяц: бюджет вдвое меньше)" : ""} ═══`);
  out.push("", "ЗАСТАВКА");
  for (const n of k.styk) for (const x of zapis(m, n).izmenilos) out.push(`  ${x.text}`);
  out.push("", "СОБРАНИЕ СОВЕТА");
  out.push(`  ${zapis(m, k.plan.zapis).text}`);
  if (vid === "dizayner") out.push(...zapisDizaynera(m, zapis(m, k.plan.zapis), "  "));
  for (const d of k.dekady) {
    out.push("", `ДЕКАДА ${d.dekada} — «${deloName(d.plan.delo)}»: ${d.otrezki[0].gde.map((g) => mestoName(g)).join(", ") || "марка"}${d.plan.sNim?.length ? `; с ним ${d.plan.sNim.map((id) => chelovek(m, id).imya).join(", ")}` : ""}`);
    for (const o of d.otrezki) out.push(...otrezok(m, o, vid));
    const styk = d.styk.map((n) => zapis(m, n));
    if (vid === "dizayner") { out.push("  Стык декады:"); if (!styk.length) out.push("    без событий"); for (const z of styk) out.push(...zapisDizaynera(m, z, "    ")); }
    else for (const z of styk.filter((x) => x.vidimost !== "skryto")) out.push(`  На стыке декады: ${z.chto.rod === "kartochka" ? `«${cardById(z.chto.card).name}» — ` : ""}${z.text ?? ""}`);
  }
  out.push("", "КОНЕЦ МЕСЯЦА");
  if (k.stol.length) {
    out.push(`  Стол — дел ${k.stol.length}:`);
    for (const [i, r] of k.stol.entries()) {
      out.push(...epizod(m, r, vid, i + 1));
      const z = zapis(m, r.zapis), slovo = r.slova?.find((s) => sTekstom(m, r.ev.card.variants[s.i].text, r.ev.roli) === z.vybor?.variant);
      out.push(`      Сенешаль решает: «${z.vybor?.variant}»${slovo ? ` — ${SLOVA_VARIANTA[slovo.slovo]}` : ""}${r.podkhod ? `; подход — ${podkhodName(r.podkhod)}` : ""}.`);
      for (const t of chtoVyshlo(m, r)) out.push(`        → ${t}`);
      if (vid === "dizayner") out.push(...zapisDizaynera(m, z, "      "));
    }
  } else out.push("  Стол пуст.");
  if (k.zhdutStola) out.push(`  Ждут стола до следующего месяца — ${k.zhdutStola}.`);
  out.push(...itog(m));
  if (vid === "dizayner") {
    const b = k.byudzhet;
    out.push("", "СЧЁТЧИК РИТМА", `  скрытых событий — ${b.skrytykh}; эпизодов в окне — ${b.epizodov}; выбрано — ${b.vybrano}; дел легло на стол — ${b.naStole}; видимых — ${b.vidimykh}, из них добрых — ${b.dobrykh}`);
    out.push(`  отложенных исходов ждёт — ${m.otlozheno.length}; карточек, позванных строкой «дальше», — ${m.ritm.zhdut.length}${m.ritm.zhdut.length ? `: ${m.ritm.zhdut.map((z) => `«${cardById(z.card).name}»`).join(", ")}` : ""}`);
    for (const n of k.konets) out.push(...zapisDizaynera(m, zapis(m, n), "  "));
    if (k.zametki.length) { out.push("", "ЗАМЕТКИ"); for (const z of k.zametki) out.push(`  ${z}`); }
  }
  return out.join("\n");
}
