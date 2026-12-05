// Прогоны и мерки нового ядра (задача И38; docs/design/srez.md, разделы 7 и 45): много семян, Сенешаль-автомат в трёх манерах, отчёт по мерам — текстом.
// Запуск: npm run progon -- [семян] [--let N] [--semyan-let N] [--bystro] [--out файл] [--potokov N]
//   семян — сколько партий на манеру в годовом прогоне, по умолчанию 30 (семена «прогон-1» … «прогон-N»);
//   --let — сколько лет в длинном прогоне манер «на испытание» и «по натуре», по умолчанию 3; --semyan-let — сколько в нём партий, по умолчанию 20;
//   --bystro — только годовой прогон трёх манер: без транжиры, способа своих ушей, развёртки порога ослушания и длинного прогона;
//   --out — писать отчёт в файл, а не на экран; --potokov — сколько партий считать разом, по умолчанию по числу ядер.
// Партии считают рабочие процессы — тот же файл с ключом --rabotnik: одно семя и одни ручки дают одну и ту же партию, сколько бы потоков ни было.
// Ручки под результат не подгоняются: расклады «транжира», «уши строкой» и развёртка порога меняют ручку только на время своей партии.
import { spawn } from "node:child_process";
import { writeFileSync } from "node:fs";
import { cpus } from "node:os";
import { fileURLToPath } from "node:url";
import { BALANCE as B } from "../src/sim/balance";
import { maneraName, type Manera } from "../src/sim/marka/player";
import { provestiPartiyu, type MerkaPartii } from "../src/sim/marka/merki";
import {
  razdelByudzhet, razdelDobroe, razdelDvory, razdelGlavnye, razdelIspytanie, razdelOslushaniya, razdelPodat, razdelPokoy, razdelPovtory, razdelPredvestie, razdelPristrastie,
  razdelSerebro, razdelSetka, razdelSoloma, razdelSPokosa, razdelStol, razdelUshi, razdelVoprosy, razdelYamy, razdelZhetony, razdelZnamenie, type Nabor,
} from "../src/sim/marka/merki-otchyot";

type Ruchki = Record<string, number>;
interface Zadanie { nabor: string; manera: Manera; mesyatsev: number; semena: string[]; ruchki: Ruchki }
const marka = B.marka as unknown as Record<string, number>;

// ---------- рабочий процесс: задание — в аргументе, партии — строкой JSON на выход ----------
if (process.argv.includes("--rabotnik")) {
  const z = JSON.parse(process.argv[process.argv.indexOf("--rabotnik") + 1]) as Zadanie;
  for (const [k, v] of Object.entries(z.ruchki)) marka[k] = v;
  process.stdout.write(JSON.stringify(z.semena.map((s) => provestiPartiyu(s, z.manera, z.mesyatsev))));
  process.exit(0);
}

const args = process.argv.slice(2), S_ZNACHENIEM = ["--let", "--semyan-let", "--out", "--potokov"];
const opt = (name: string): string | undefined => (args.includes(name) ? args[args.indexOf(name) + 1] : undefined);
const chislo = (name: string, poUmolchaniyu: number): number => Math.max(1, Number(opt(name) ?? poUmolchaniyu) || poUmolchaniyu);
const svobodnye = args.filter((a, i) => !a.startsWith("--") && !S_ZNACHENIEM.includes(args[i - 1]));
const semyan = Math.max(1, Number(svobodnye[0] ?? 30) || 30), let_ = chislo("--let", 3), semyanLet = chislo("--semyan-let", 20), bystro = args.includes("--bystro"), out = opt("--out");
const potokov = chislo("--potokov", Math.max(1, cpus().length));
const semena = (n: number): string[] => Array.from({ length: n }, (_, i) => `прогон-${i + 1}`);
const GOD = 12, POROGI = [0, 0.25, 0.5, 1, 1.5].filter((x) => x !== B.marka.oslushaniePorog);

// ---------- задания ----------
const nabory: { id: string; name: string; manera: Manera; mesyatsev: number; semyan: number; ruchki: Ruchki }[] = [
  { id: "ispytanie", name: maneraName("ispytanie"), manera: "ispytanie", mesyatsev: GOD, semyan, ruchki: {} },
  { id: "natura", name: maneraName("natura"), manera: "natura", mesyatsev: GOD, semyan, ruchki: {} },
  { id: "sluchay", name: maneraName("sluchay"), manera: "sluchay", mesyatsev: GOD, semyan, ruchki: {} },
];
if (!bystro) {
  nabory.push({ id: "tranzhira", name: "транжира", manera: "ispytanie", mesyatsev: GOD, semyan, ruchki: { avtomatBerezhyot: 0 } });
  nabory.push({ id: "ushi", name: `уши: способ ${B.marka.ushiStroka ? 0 : 1}`, manera: "ispytanie", mesyatsev: GOD, semyan, ruchki: { ushiStroka: B.marka.ushiStroka ? 0 : 1 } });
  for (const porog of POROGI) nabory.push({ id: `porog-${porog}`, name: `порог ${porog}`, manera: "ispytanie", mesyatsev: GOD, semyan, ruchki: { oslushaniePorog: porog } });
  nabory.push({ id: "ispytanie-let", name: `${maneraName("ispytanie")}, ${let_} г.`, manera: "ispytanie", mesyatsev: GOD * let_, semyan: semyanLet, ruchki: {} });
  nabory.push({ id: "natura-let", name: `${maneraName("natura")}, ${let_} г.`, manera: "natura", mesyatsev: GOD * let_, semyan: semyanLet, ruchki: {} });
}
// длинные партии — первыми: так потоки заняты ровнее
const zadaniya: Zadanie[] = nabory.flatMap((n) => semena(n.semyan).map((s) => ({ nabor: n.id, manera: n.manera, mesyatsev: n.mesyatsev, semena: [s], ruchki: n.ruchki })))
  .sort((a, b) => b.mesyatsev - a.mesyatsev);

// ---------- очередь рабочих процессов ----------
const etotFayl = fileURLToPath(import.meta.url), gotovo = new Map<string, MerkaPartii[]>(nabory.map((n) => [n.id, []]));
function rabotnik(z: Zadanie): Promise<void> {
  return new Promise((resolve, reject) => {
    const p = spawn(process.execPath, [...process.execArgv, etotFayl, "--rabotnik", JSON.stringify(z)], { stdio: ["ignore", "pipe", "inherit"] });
    const kuski: Buffer[] = [];
    p.stdout.on("data", (d: Buffer) => kuski.push(d));
    p.on("error", reject);
    p.on("close", (kod) => {
      if (kod !== 0) { reject(new Error(`партия ${z.nabor}/${z.semena.join(",")} упала с кодом ${kod}`)); return; }
      gotovo.get(z.nabor)!.push(...(JSON.parse(Buffer.concat(kuski).toString("utf8")) as MerkaPartii[]));
      resolve();
    });
  });
}
const nachalo = Date.now();
let sdelano = 0, sleduyushchee = 0;
async function potok(): Promise<void> {
  while (sleduyushchee < zadaniya.length) {
    await rabotnik(zadaniya[sleduyushchee++]);
    if (++sdelano % 20 === 0 || sdelano === zadaniya.length) console.error(`  партий ${sdelano} из ${zadaniya.length}, ${Math.round((Date.now() - nachalo) / 1000)} с`);
  }
}
await Promise.all(Array.from({ length: Math.min(potokov, zadaniya.length) }, () => potok()));

// ---------- отчёт ----------
const poPoryadku = (ps: MerkaPartii[]): MerkaPartii[] => [...ps].sort((a, b) => Number(a.semya.split("-")[1]) - Number(b.semya.split("-")[1]));
const nabor = (id: string): Nabor => ({ name: nabory.find((n) => n.id === id)!.name, partii: poPoryadku(gotovo.get(id) ?? []) });
const est = (id: string): boolean => nabory.some((n) => n.id === id);
const manery: Nabor[] = [nabor("ispytanie"), nabor("natura"), nabor("sluchay")], dlinnye: Nabor[] = ["ispytanie-let", "natura-let"].filter(est).map(nabor);
const berezhlivyy: Nabor = { ...nabor("ispytanie"), name: "бережливый" }, tranzhira: Nabor[] = est("tranzhira") ? [nabor("tranzhira")] : [];
const ushi: Nabor[] = [{ ...nabor("ispytanie"), name: `уши: способ ${B.marka.ushiStroka}` }, ...(est("ushi") ? [nabor("ushi")] : [])];
const razvyortka = [...POROGI.filter((p) => est(`porog-${p}`)).map((porog) => ({ porog, nabor: nabor(`porog-${porog}`) })), { porog: B.marka.oslushaniePorog, nabor: nabor("ispytanie") }]
  .sort((a, b) => a.porog - b.porog);

const stroki: string[] = [
  "ПРОГОН И МЕРКИ НОВОГО ЯДРА (И38, И38а)",
  `Годовой прогон: ${semyan} семян («прогон-1» … «прогон-${semyan}») по двенадцать месяцев, за игрока — Сенешаль-автомат в трёх манерах: ${manery.map((n) => n.name).join(", ")}.`,
  ...(bystro ? [] : [
    `Расклады ручек на тех же семенах, манера «${maneraName("ispytanie")}»: транжира — marka.avtomatBerezhyot = 0; свои уши другим способом — marka.ushiStroka = ${B.marka.ushiStroka ? 0 : 1}; порог ослушания — ${POROGI.join(", ")}.`,
    `Длинный прогон: ${semyanLet} семян по ${GOD * let_} месяцев, манеры «${maneraName("ispytanie")}» и «${maneraName("natura")}».`,
  ]),
  "Ручки стоят как в src/sim/balance.ts; под ориентиры ничего не подогнано. Числа — рядом с ориентиром замысла; выводы — docs/design/srez.md, разделы 45 и 46.",
  ...razdelByudzhet(manery), ...razdelDobroe(manery), ...razdelGlavnye(manery), ...razdelPovtory([...manery, ...dlinnye]), ...razdelSetka(manery[0]), ...razdelPredvestie(manery),
  ...razdelPodat([berezhlivyy, ...tranzhira, manery[1], manery[2], ...dlinnye]), ...razdelSerebro([berezhlivyy, ...tranzhira]), ...razdelVoprosy(manery), ...razdelOslushaniya(manery, bystro ? [] : razvyortka),
  ...razdelPristrastie(manery), ...razdelUshi(ushi), ...razdelZhetony([...manery, ...dlinnye]), ...razdelStol(manery), ...razdelDvory([...manery, ...dlinnye]),
  ...razdelYamy(manery), ...razdelSoloma([...manery, ...dlinnye]), ...razdelSPokosa([...manery, ...dlinnye]), ...razdelZnamenie(manery), ...razdelPokoy(manery),
  ...razdelIspytanie(dlinnye.length ? dlinnye : manery),
];
const text = stroki.join("\n");
if (out) { writeFileSync(out, `${text}\n`); console.log(`Записано: ${out}`); } else console.log(text);
