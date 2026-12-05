// «Месяц текстом»: движок месяца нового ядра без экрана (задача И37а; docs/design/srez.md, разделы 6 и 13).
// Запуск: npm run mesyats -- [семя] [месяцев] [--vybory файл] [--vid igrok|dizayner|oba] [--manera ispytanie|natura|sluchay] [--start] [--out файл]
//   семя — по умолчанию «ледоход»; месяцев — сколько месяцев провести, по умолчанию один;
//   --vybory — файл выборов: решения автора по шагам, где он молчит — решает Сенешаль-автомат; строки собрания и рамки — docs/design/srez.md, раздел 25;
//   --vid — какой вид печатать: как видит игрок, взгляд дизайнера или оба (по умолчанию оба, один за другим);
//   --manera — манера Сенешаля-автомата (И38): на испытание (по умолчанию), по натуре или случайно;
//   --start — перед месяцами напечатать сводку старта; --out — писать в файл, а не на экран.
import { readFileSync, writeFileSync } from "node:fs";
import { startMarka } from "../src/sim/marka/start";
import { svodkaStarta } from "../src/sim/marka/summary";
import { provestiMesyats } from "../src/sim/marka/month";
import { MANERY, avtomat, type Manera } from "../src/sim/marka/player";
import { poFaylu, razobratVybory } from "../src/sim/marka/choices";
import { mesyatsTekstom, type Vid } from "../src/sim/marka/text";

const args = process.argv.slice(2), S_ZNACHENIEM = ["--vybory", "--vid", "--out", "--manera"];
const opt = (name: string): string | undefined => (args.includes(name) ? args[args.indexOf(name) + 1] : undefined);
const svobodnye = args.filter((a, i) => !a.startsWith("--") && !S_ZNACHENIEM.includes(args[i - 1]));
const seed = svobodnye[0] ?? "ледоход", mesyatsev = Math.max(1, Number(svobodnye[1] ?? 1) || 1);
const vybory = opt("--vybory"), out = opt("--out"), vidy: Vid[] = opt("--vid") === "igrok" ? ["igrok"] : opt("--vid") === "dizayner" ? ["dizayner"] : ["igrok", "dizayner"];

const manera: Manera = MANERY.find((x) => x.id === opt("--manera"))?.id ?? "ispytanie";
const m = startMarka(seed), sam = avtomat(seed, manera), igrok = vybory ? poFaylu(razobratVybory(readFileSync(vybory, "utf8")), sam) : sam;
const chasti: string[] = [`МЕСЯЦ ТЕКСТОМ — семя «${seed}», месяцев: ${mesyatsev}; за игрока — ${igrok.name}${vybory ? ` (${vybory})` : ""}`];
if (args.includes("--start")) chasti.push(svodkaStarta(m, false));
for (let i = 0; i < mesyatsev; i++) {
  const khr = provestiMesyats(m, igrok);
  for (const vid of vidy) chasti.push(mesyatsTekstom(m, khr, vid));
}
const text = chasti.join("\n\n");
if (out) { writeFileSync(out, `${text}\n`); console.log(`Записано: ${out}`); } else console.log(text);
