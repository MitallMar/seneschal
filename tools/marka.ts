// Сводка старта нового ядра без экрана: семя → опись первого дня текстом (задача И36; docs/design/srez.md).
// Запуск: npm run marka -- [семя] [--dvory] [--stol] [--out файл]
//   --dvory — со списком всех дворов; --stol — вместо сводки печатает модель стола (JSON); --out — писать в файл, а не на экран.
import { writeFileSync } from "node:fs";
import { startMarka } from "../src/sim/marka/start";
import { svodkaStarta } from "../src/sim/marka/summary";
import { stolModel } from "../src/sim/marka/table";

const args = process.argv.slice(2), flag = (name: string) => args.includes(name);
const out = args.includes("--out") ? args[args.indexOf("--out") + 1] : undefined;
const seed = args.find((a, i) => !a.startsWith("--") && args[i - 1] !== "--out") ?? "ледоход";
const m = startMarka(seed);
const text = flag("--stol") ? JSON.stringify(stolModel(m), null, 2) : svodkaStarta(m, flag("--dvory"));
if (out) { writeFileSync(out, `${text}\n`); console.log(`Записано: ${out}`); } else console.log(text);
