// Тайны Сенешаля наружу и цена своих ушей (задача И37б; замысел — docs/design/svyazi.md, разделы 18 и 27.4; docs/design/sily.md, 7): то же правило, что у следов,
// в обратную сторону. Тайна — запись с «кто знает»; каждый знающий — носитель. Раз в декаду у знающего шанс утечки: по полю «чужие тайны», против верности Сенешалю,
// через его нити — пьянство, месть, уйти, соглядатай. Дошедшее становится сведением силы — зеркалом следа: с ясностью и дорогой; пока оно в пути, сила его не знает.
// Что сила делает со сведением — её ход месяца (И37г). Здесь же: жалоба, которую не приняли, идёт выше — к воеводе; своего человека на присмотре могут заметить.
import { FORCES, SENESCHAL_SECRETS, SVED_PATHS, type SvedPath } from "../../data/forces";
import { UTECHKA_NITI, UTECHKA_PUTI, UTECHKA_YAZYK } from "../../data/marka/znanie";
import { BALANCE as B } from "../balance";
import { Rng } from "../rng";
import { chelovek, cherezDekad, cherezMesyatsev, nitiOf, schyotKogda, zhiv, type Marka, type Ref, type Sled } from "./state";
import { zapisat } from "./journal";
import { poraSeychas } from "./derive";
import { portretOf } from "./people";
import { boltaet, ukhoNaSluzhbe, zapisO } from "./sledy";
import { ktoSlovo, poRodu } from "./events";

const seychas = (m: Marka): number => schyotKogda(m.vremya);
const putName = (p: SvedPath): string => SVED_PATHS.find((x) => x.id === p)!.name;
const silaName = (id: string): string => FORCES.find((f) => f.id === id)!.name;

// Утечки декады: кто из знающих вынес тайну и какой дорогой. Сила, которой тайна не важна, её не ловит: чужое окно — только через агента или другую силу.
// Той же силе та же тайна второй раз не идёт. Письмом зимой послать не с кем — путь спит.
function tayny(m: Marka): Ref[] {
  const M = B.marka, out: Ref[] = [];
  for (const t of m.tayny) for (const id of t.znayut) {
    const p = chelovek(m, id);
    if (id === m.seneschal.kto || p.net?.chto === "umer") continue;
    const ushyol = p.net?.chto === "ushyol", niti = nitiOf(m, id).filter((n) => n.idyot && !!UTECHKA_NITI[n.nit]);
    const put: SvedPath = ushyol ? "ushedshie" : niti[0] ? UTECHKA_NITI[niti[0].nit]! : UTECHKA_YAZYK, kuda = UTECHKA_PUTI[put];
    if (!kuda || !FORCES.find((f) => f.id === kuda.sila)!.tayny.some((x) => x.id === t.id) || m.sily[kuda.sila].svedeniya.some((s) => s.tayna === t.id)) continue;
    if (kuda.pismom && poraSeychas(m) === "zima") continue;
    const chuzhie = p.natura ? portretOf(m, id).traces.chuzhie : undefined, vernost = (p.vernost ?? M.vernostStart) - M.vernostStart;
    const shans = M.utechkaDekada * (chuzhie === "boltaet" ? M.utechkaBoltun : chuzhie === "molchit" ? M.utechkaMolchun : 1) * Math.max(0, 1 - M.utechkaVernost * vernost)
      + (niti.length + (ushyol ? 1 : 0)) * M.utechkaNit;
    const rng = new Rng(`${m.semya}/утечка/${t.id}/${id}/${seychas(m)}`);
    if (!rng.chance(shans)) continue;
    const doydyot = kuda.vPalatu ? cherezMesyatsev(m.vremya, rng.int(M.utechkaPalataMesyatsevOt, Math.max(M.utechkaPalataMesyatsevOt, M.utechkaPalataMesyatsevDo)))
      : cherezDekad(m.vremya, rng.int(M.utechkaDekadOt, Math.max(M.utechkaDekadOt, M.utechkaDekadDo)));
    const name = SENESCHAL_SECRETS.find((x) => x.id === t.id)!.name, text = `тайна «${name}» ушла наружу: ${ktoSlovo(m, id)} — ${putName(put)}; ${silaName(kuda.sila)} узнает, когда весть дойдёт`;
    const n = zapisat(m, {
      chto: { rod: "bez_kartochki", vid: "utechka" }, text, kto: { "знающий": [id] }, reshal: { kto: "nikto" }, vidimost: "skryto", izZa: t.s && t.s > 1 ? [t.s] : [],
      metki: ["утечка"], izmenilos: [{ stroka: 24, text: `тайна «${name}»: ${p.imya} ${poRodu(m, id, "вынес", "вынесла")}` }, { stroka: 15, text: `${silaName(kuda.sila)}: сведение в пути — ${putName(put)}` }],
    });
    m.sily[kuda.sila].svedeniya.push({ fakt: name, yasnost: kuda.yasnost, otkuda: put, kogda: doydyot, s: n, tayna: t.id, vPuti: true });
    out.push(n);
  }
  return out;
}
// Жалоба, которую так и не приняли, идёт выше — к воеводе (13.1): это сведение силы путём жалоб.
function zhalobyVyshe(m: Marka, pogasli: Sled[]): Ref[] {
  const M = B.marka, out: Ref[] = [];
  for (const s of pogasli.filter((x) => x.kanal === "zhaloba" && !!x.nositel.kto && zhiv(chelovek(m, x.nositel.kto)))) {
    const kto = s.nositel.kto!, rng = new Rng(`${m.semya}/жалоба выше/${s.id}`);
    const n = zapisat(m, {
      chto: { rod: "bez_kartochki", vid: "zhaloba_vyshe" }, text: `жалобу не приняли — ${ktoSlovo(m, kto)} ${poRodu(m, kto, "пошёл", "пошла")} выше, к воеводе: ${s.text}`, kto: { "проситель": [kto] },
      reshal: { kto: "nikto" }, vidimost: "skryto", izZa: s.zapis > 1 ? [s.zapis] : [], metki: ["жалоба выше"], izmenilos: [{ stroka: 15, text: `${silaName("svetlost")}: сведение в пути — ${putName("zhaloby")}` }],
    });
    const doydyot = cherezDekad(m.vremya, rng.int(M.utechkaDekadOt, Math.max(M.utechkaDekadOt, M.utechkaDekadDo)));
    m.sily.svetlost.svedeniya.push({ fakt: s.text, yasnost: "zametno", otkuda: "zhaloby", kogda: doydyot, s: n, vPuti: true });
    out.push(n);
  }
  return out;
}
// Сведение дошло: дорога кончилась — теперь сила его знает.
function doshli(m: Marka): void {
  for (const f of FORCES) for (const s of m.sily[f.id].svedeniya) if (s.vPuti && s.kogda && schyotKogda(s.kogda) <= seychas(m)) delete s.vPuti;
}
// «Заметили» (27.4; 146): своего человека на присмотре могут заметить — болтливого вернее. Тот, за кем смотрели, знает, что Сенешаль что-то знает:
// он осторожнее, следов о нём меньше; присмотр снят, своему человеку страшно. Запись несёт мету «узнали»: по ней срабатывает отложенный исход карточки.
function zametili(m: Marka): Ref[] {
  const M = B.marka, out: Ref[] = [];
  for (const u of m.ushi) {
    if (!u.smotrit || !ukhoNaSluzhbe(m, u) || !zhiv(chelovek(m, u.smotrit.za))) continue;
    if (!new Rng(`${m.semya}/заметили/${u.kto}/${seychas(m)}`).chance(M.zametiliDekada * (boltaet(m, u.kto) ? M.zametiliBoltun : 1))) continue;
    const za = u.smotrit.za, s = u.smotrit.s, do_ = cherezMesyatsev(m.vremya, M.zamknulsyaMesyatsev);
    delete u.smotrit;
    zapisO(m, za).zamknulsyaDo = do_;
    m.popravki.push({ u: za, chto: "strakh", v: 1, prichina: "заметил присмотр", do: cherezMesyatsev(m.vremya, M.popravkaMesyatsev) }, { u: u.kto, chto: "strakh", v: 1, prichina: "выдал себя на присмотре", do: do_ });
    out.push(zapisat(m, {
      chto: { rod: "bez_kartochki", vid: "zametili" }, text: `${ktoSlovo(m, u.kto)} ${poRodu(m, u.kto, "выдал", "выдала")} себя: ${ktoSlovo(m, za)} знает, что за ${poRodu(m, za, "ним", "ней")} смотрят`,
      kto: { "свой человек": [u.kto], "тот, за кем смотрели": [za] }, reshal: { kto: "nikto" }, vidimost: "skryto", izZa: s > 1 ? [s] : [], metki: ["узнали", "если заметят"],
      izmenilos: [{ stroka: 13, text: `присмотр снят: ${chelovek(m, u.kto).imya} ${poRodu(m, u.kto, "замечен", "замечена")}` }, { stroka: 8, text: `${chelovek(m, za).imya}: страх вверх — осторожнее` }],
    }));
  }
  return out;
}
// Стык декад: утечки тайн, жалобы выше, «заметили», сведения, что дошли. pogasli — следы, что погасли на этом стыке.
export function stykUtechek(m: Marka, pogasli: Sled[]): Ref[] {
  doshli(m);
  return [...zametili(m), ...tayny(m), ...zhalobyVyshe(m, pogasli)];
}
