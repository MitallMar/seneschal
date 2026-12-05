// Данные среза «Один месяц» (задача И35): места и работы, рамка, жетоны, стороны и слава, мешок голосов, сценарий старта, цены ручками, карточка 163.
// Замысел — docs/design/svyazi.md (пачки Г–Ж), golosa.md, srez.md. Движка ещё нет: тест держит связность — всякая ссылка ведёт на существующее.
import { test } from "node:test";
import assert from "node:assert/strict";
import { SIGNS } from "../src/data/natura";
import { BIASES, HOLDS, THREADS } from "../src/data/portrait";
import { ORIGINS } from "../src/data/origins";
import { DECK, DECK_PLACES, CARD_WHEN, C3_POSTS, LIKE_WORDS, ROLE_WORDS, cardById, roleWord } from "../src/data/deck";
import { COND_CHTO, COND_RODS, STATE_WORDS, SCALE_FORCE, flatConds, type Cond } from "../src/data/conditions";
import { FORCES, NEIGHBORS, SENESCHAL_SECRETS, forceById } from "../src/data/forces";
import { THREAD_DEFS } from "../src/data/threads";
import { PLACE_DEFS, PLACE_STEPS, PLACE_THREATS, WORKS, WORK_HANDS, placeDef, workDef } from "../src/data/marka/places";
import { PRAVA, PRAVO_STEPS, NAKAZY, NAKAZ_POLYA, EAR_POSTS, KRUPNOE, ZA_GLAVNOGO_PO_UMOLCHANIYU, krupnoe, pravoDef } from "../src/data/marka/ramka";
import { TOKENS, TOKEN_RODS, TOKEN_STATES, TOKEN_WORDS, DECK_TOKENS, tokenDef } from "../src/data/marka/tokens";
import { SIDES, TRUST_STEPS, FAME, FAME_PRISHLYE, sideDef, sideWants, sideAsks } from "../src/data/marka/sides";
import { VOICE_TOPICS, VOICE_POS, VOICE_FRAMES, VOICE_BIAS, VOICE_SLOTS, VOICE_REASONS, VOICE_OMENS, VOICE_COUNTS, voiceTopic, voiceSlots } from "../src/data/marka/voices";
import { START } from "../src/data/marka/start";
import { BALANCE, KNOBS } from "../src/sim/balance";

const ids = <T extends string>(list: { id: T }[]): string[] => list.map((x) => x.id);
const PLACES = ids(DECK_PLACES);
const POSTS = Object.keys(C3_POSTS);
const POLES = SIGNS.flatMap((s) => [`${s.id}+`, `${s.id}-`]);
const WORDS = LIKE_WORDS.map((w) => w.word);
const card = (id: string): boolean => DECK.some((c) => c.id === id);
const stepOf = (nit: string, step: string): boolean => {
  const t = THREAD_DEFS.find((x) => x.id === nit)!;
  return [...t.steps, ...t.endings].some((x) => x.name.toLowerCase().startsWith(step.toLowerCase()));
};
const checkCond = (c: Cond, at: string): void => {
  assert.ok(ids(COND_RODS).includes(c.rod) && c.chto in COND_CHTO[c.rod], `${at}: условие ${c.rod}.${c.chto}`);
  if (c.nit) assert.ok(ids(THREADS).includes(c.nit) && (!c.step || stepOf(c.nit, c.step)), `${at}: нить ${c.nit}`);
  for (const m of c.mesyatsy ?? []) assert.ok(CARD_WHEN[m] && m !== "lyuboy", `${at}: месяц ${m}`);
  const words: Record<string, readonly string[]> = {
    "khozyaystvo.khleb": STATE_WORDS.zapas, "khozyaystvo.seno": STATE_WORDS.zapas, "likho.stupen": STATE_WORDS.likho, "kromka.natisk": STATE_WORDS.natisk,
    "derevnya.slovo": STATE_WORDS.derevnya,
  };
  const list = words[`${c.rod}.${c.chto}`];
  if (list && c.slovo) assert.ok(list.includes(c.slovo), `${at}: слова «${c.slovo}» нет в описи`);
};

test("места: у каждого из 14 мест — кто ведёт, что даёт и просит, угроза и ступень на старте", () => {
  assert.deepEqual(ids(PLACE_DEFS), PLACES);
  assert.deepEqual(ids(PLACE_STEPS), ["brosheno", "zapushcheno", "ispravno", "krepko"]);
  for (const p of PLACE_DEFS) {
    assert.equal(placeDef(p.id), p);
    for (const k of p.vedyot) {
      assert.equal([!!k.post, !!k.master].filter(Boolean).length, 1, `${p.id}: ведёт должность или мастер`);
      if (k.post) assert.ok(POSTS.includes(k.post), `${p.id}: должность ${k.post}`);
      // мастер при месте — слот словаря ролей, служба при этом самом месте
      if (k.master) assert.ok(roleWord(k.master).rod === "sluzhba" && roleWord(k.master).mesto!.includes(p.id), `${p.id}: мастер {${k.master}}`);
      if (k.derevnya) assert.equal(k.post, "starosta", `${p.id}: деревня — у старосты`);
    }
    for (const f of [...p.dayot, ...p.prosit]) {
      assert.ok(f.chto, `${p.id}: даёт и просит словами`);
      for (const m of f.kogda ?? []) assert.ok(CARD_WHEN[m] && m !== "lyuboy", `${p.id}: месяц ${m}`);
    }
    for (const t of p.ugroza) assert.ok(PLACE_THREATS[t], `${p.id}: угроза ${t}`);
    assert.ok(ids(PLACE_STEPS).includes(p.start), `${p.id}: ступень на старте`);
  }
  // без ведущего — только старая шахта; без угрозы — шахта и делянка
  assert.deepEqual(PLACE_DEFS.filter((p) => !p.vedyot.length).map((p) => p.id), ["shakhta"]);
  assert.deepEqual(PLACE_DEFS.filter((p) => !p.ugroza.length).map((p) => p.id), ["delyanka", "shakhta"]);
  // сценарий старта: замок исправно, часовня запущена, шахта брошена, остальное исправно
  assert.deepEqual(PLACE_DEFS.filter((p) => p.start !== "ispravno").map((p) => [p.id, p.start]), [["chasovnya", "zapushcheno"], ["shakhta", "brosheno"]]);
  assert.deepEqual(placeDef("zamok").vedyot, [{ post: "klyuchnik", chto: "двор и кладовые" }, { post: "desyatnik", chto: "острог и тын" }]);
  assert.deepEqual(placeDef("pashnya").dayot, [{ chto: "хлеб", kogda: ["zhatva"] }]);
  assert.deepEqual(PLACE_DEFS.filter((p) => p.vedyot.some((k) => k.master)).map((p) => [p.id, p.vedyot[0].master]),
    [["melnitsa", "мельник"], ["perevoz", "перевозчик"], ["korchma", "корчмарь"], ["borti", "бортник"]]);
  assert.deepEqual(placeDef("kromka").ugroza, ["natisk"]);
  // все угрозы словаря где-то стоят
  assert.deepEqual(Object.keys(PLACE_THREATS).filter((t) => !PLACE_DEFS.some((p) => p.ugroza.includes(t as never))), []);
});

test("работы: восемнадцать работ первого акта — место, что даёт, цена словами, сезон; карточки и жетоны — существующие", () => {
  assert.equal(WORKS.length, 18);
  // острог — две работы руками деревень (И37г1з): лес по санному пути, без серебра; стена — в межень и торг, ждёт леса; ступень замку даёт стена
  const les = workDef("les_na_ostrog"), stena = workDef("ostrog");
  assert.deepEqual([les.mesto, les.sezon, les.tsena.serebro, les.dayot, les.ruki], ["zamok", ["sanny_put"], undefined, { novoe: "лес на острог" }, ["nizhnyaya", "verkhnyaya"]]);
  assert.deepEqual([stena.sezon, stena.nuzhno, stena.dayot.stupen, stena.ruki], [["mezhen", "torg"], "лес на острог", 1, ["nizhnyaya", "verkhnyaya", "chelyad"]]);
  for (const w of WORKS.filter((x) => x.nuzhno)) assert.ok(WORKS.some((x) => x.mesto === w.mesto && x.dayot.novoe === w.nuzhno), `${w.id}: что нужно прежде, даёт работа того же места`);
  // ступень, что приходит позже, — только у работы на ступень: новые борти ждут пчёл (И37г1г)
  assert.deepEqual(WORKS.filter((w) => w.dayot.stupenK).map((w) => [w.id, w.mesto, w.dayot.stupen, w.dayot.stupenK, w.sezon]), [["novye_borti", "borti", 1, "mezhen", ["ledokhod", "sev", "mezhen"]]]);
  assert.equal(new Set(ids(WORKS)).size, WORKS.length);
  for (const w of WORKS) {
    assert.ok(/^[a-z_]+$/.test(w.id) && w.name && workDef(w.id) === w, w.id);
    assert.ok(PLACES.includes(w.mesto), `${w.id}: место`);
    assert.ok(w.dayot.stupen || w.dayot.ukrytie || w.dayot.novoe || w.dayot.novoeMesto || w.dayot.derzhit, `${w.id}: что даёт`);
    assert.ok(WORK_HANDS[w.tsena.ruki], `${w.id}: руки`);
    if (w.tsena.serebro) assert.ok([-1, -2].includes(w.tsena.serebro), `${w.id}: трата или большая трата`);
    for (const m of w.sezon) assert.ok(CARD_WHEN[m] && m !== "lyuboy", `${w.id}: месяц ${m}`);
    for (const c of w.kartochki ?? []) assert.ok(card(c), `${w.id}: карточка ${c}`);
    if (w.zheton) assert.ok(ids(TOKENS).includes(w.zheton), `${w.id}: жетон ${w.zheton}`);
  }
  // числа рук — ручки: три размера, у каждого «от» и «до»
  assert.deepEqual(Object.keys(WORK_HANDS), ["malo", "sredne", "mnogo"]);
  const m = BALANCE.marka;
  assert.ok(m.rukiMaloOt <= m.rukiMaloDo && m.rukiMaloDo <= m.rukiSredneDo && m.rukiSredneOt <= m.rukiSredneDo && m.rukiSredneDo <= m.rukiMnogoDo && m.rukiMnogoOt <= m.rukiMnogoDo);
  // ямы — пока земля мягкая; гать — та же, что в 136, с жетоном «люди на гать»
  assert.deepEqual(workDef("yamy_na_tropakh").sezon, ["ledokhod", "sev", "torg"]);
  assert.deepEqual([workDef("gat_s_soyuzom").kartochki, workDef("gat_s_soyuzom").zheton], [["gat_soyuza"], "lyudi_na_gat"]);
  // шаг «исправно → крепко» — большая трата: острог, храм
  assert.deepEqual(WORKS.filter((w) => w.dayot.stupen && w.tsena.ruki === "mnogo").map((w) => [w.id, w.tsena.serebro ?? 0]), [["ostrog", -2], ["chasovnya_v_khram", -2], ["raschistka_pashni", 0]]);
  assert.deepEqual(WORKS.filter((w) => w.dayot.novoeMesto).map((w) => w.id), ["kuznya"]);
  // две работы по ответам автора (И35а) места не поднимают, а держат: тын замка снимает угрозу «гнилой тын», перевозу — то, что он просит
  assert.deepEqual(WORKS.filter((w) => w.dayot.derzhit).map((w) => [w.id, w.mesto, w.kartochki ?? null]), [["pochinka_tyna_zamka", "zamok", null], ["lodka_i_kanat", "perevoz", ["lodku_perevozchiku"]]]);
  assert.ok(placeDef("zamok").ugroza.includes("gniloy_tyn") && placeDef("perevoz").prosit.map((f) => f.chto).join() === "лодка,канат");
});

test("права: одиннадцать прав со ступенью «как повелось»; «крупное» — по полям исхода", () => {
  assert.deepEqual(ids(PRAVO_STEPS), ["sam", "krupnoe", "vsyo"]);
  assert.deepEqual(ids(PRAVA), ["ryady", "otpiski", "vydacha", "prodazha", "traty", "naryad", "sud", "sluzhba", "kromka", "priyom", "pokosy"]);
  for (const p of PRAVA) {
    assert.ok(p.name && p.chyoText && pravoDef(p.id) === p, p.id);
    for (const post of p.chyo) assert.ok(POSTS.includes(post), `${p.id}: должность ${post}`);
    for (const c of p.kartochki ?? []) assert.ok(card(c), `${p.id}: карточка ${c}`);
    if (p.svoyaDerevnya) assert.deepEqual(p.chyo, ["starosta"], `${p.id}: своя деревня — у старосты`);
  }
  assert.deepEqual(PRAVA.map((p) => p.start), ["sam", "sam", "sam", "krupnoe", "krupnoe", "sam", "sam", "sam", "sam", "vsyo", "krupnoe"]);
  // ничьё право — траты (у каждого в своей сфере) и приём пришлых (всё к Сенешалю)
  assert.deepEqual(PRAVA.filter((p) => !p.chyo.length).map((p) => [p.id, !!p.kazhdyy]), [["traty", true], ["priyom", false]]);
  assert.deepEqual(KRUPNOE.map((k) => k.pole), ["serebro", "dvory", "zheton", "doverie"]);
  // крупное: большая трата, двор, жетон, доверие стороны; трата и обида человека — мелкое
  const out = (id: string, v: number) => cardById(id).variants[v - 1].outcome;
  assert.deepEqual([out("kon_k_smotru", 3), out("u_okolitsy", 1), out("kon_k_smotru", 2), out("sosedi_meryayutsya_lyudmi", 1), out("payok_chelyadi", 1)].map(krupnoe), [true, true, true, true, true]);
  assert.deepEqual([out("payok_chelyadi", 3), out("kon_k_smotru", 1), out("znamenie", 3)].map(krupnoe), [false, false, false]);
  assert.equal(krupnoe({ otnosheniya: [{ kto: "{староста}", v: -1 }] }), false);
});

test("наказы: двенадцать из таблицы; «за» — слова колоды, «против» — слова, удержки и поля исхода", () => {
  assert.equal(NAKAZY.length, 12);
  assert.equal(new Set(ids(NAKAZY)).size, 12);
  for (const n of NAKAZY) {
    assert.ok(n.name && n.protivText, n.id);
    for (const w of [...n.za, ...(n.protiv.slova ?? [])]) assert.ok(WORDS.includes(w), `${n.id}: слово «${w}»`);
    for (const h of n.protiv.derzhit ?? []) assert.ok(ids(HOLDS).includes(h), `${n.id}: удержка ${h}`);
    for (const f of n.protiv.polya ?? []) assert.ok(NAKAZ_POLYA[f], `${n.id}: поле ${f}`);
    if (n.protiv.nit) assert.ok(ids(THREADS).includes(n.protiv.nit), `${n.id}: нить`);
    if (n.protiv.gde) assert.ok(PLACES.includes(n.protiv.gde), `${n.id}: место`);
    assert.ok(Object.keys(n.protiv).length >= 1, `${n.id}: против чего`);
    // «за» и «против» не называют одно слово
    assert.deepEqual(n.za.filter((w) => n.protiv.slova?.includes(w)), [], `${n.id}: слово и за, и против`);
  }
  assert.deepEqual(NAKAZY.slice(0, 8).map((n) => n.za), [["основа"], [], ["забота"], ["мир"], ["правда"], ["порядок"], ["мир", "забота"], ["смелость"]]);
  // четыре по ответам автора (И35а): слово держать, лихо давить — за «по правде» и «порядок», а не «жёсткость», с палатой не спорить, чужих не брать
  assert.deepEqual(NAKAZY.slice(8).map((n) => [n.id, n.za, n.protiv.polya]), [
    ["slovo_derzhat", ["прямота"], ["zheton_ugroza", "zheton_sorvan"]], ["likho_davit", ["правда", "порядок"], ["likho_vverkh"]],
    ["s_palatoy_ne_sporit", ["порядок"], ["shkaly_palaty_vniz"]], ["chuzhikh_ne_brat", [], ["beglye_sverkh_prava"]],
  ]);
  assert.deepEqual(NAKAZY.filter((n) => n.komu).map((n) => n.id), ["s_palatoy_ne_sporit", "chuzhikh_ne_brat"]);
  assert.deepEqual(NAKAZY.find((n) => n.id === "zverya_bit")!.protiv, { slova: ["покой"], gde: "kromka" });
  assert.deepEqual(NAKAZY.find((n) => n.id === "gostintsev_ne_brat")!.protiv, { slova: ["лукавство"], nit: "posuly" });
  // каждое поле исхода из словаря наказов кому-то нужно
  assert.deepEqual(Object.keys(NAKAZ_POLYA).filter((f) => !NAKAZY.some((n) => n.protiv.polya?.includes(f as never))), []);
  assert.equal(BALANCE.marka.nakazTsena, 1);
});

test("свои уши: семь мест службы, два — «позже»; на старте трое", () => {
  assert.deepEqual(ids(EAR_POSTS), ["pisarskaya", "kukhnya", "konyushnya", "pokoi", "vorota", "korchma", "derevnya"]);
  for (const e of EAR_POSTS) {
    assert.ok(e.name && e.slyshno && e.chyiDela && PLACES.includes(e.mesto), e.id);
    for (const p of e.posty) assert.ok(POSTS.includes(p), `${e.id}: должность ${p}`);
  }
  assert.deepEqual(EAR_POSTS.filter((e) => e.pozzhe).map((e) => e.id), ["korchma", "derevnya"]);
  assert.deepEqual(START.ushi.map((u) => [u.kto, u.gde, u.yasnost]), [["старший воспитанник", "pisarskaya", "yasno"], ["истопник", "kukhnya", "smutno"], ["служанка", "pokoi", "yasno"]]);
  for (const u of START.ushi) assert.ok(!EAR_POSTS.find((e) => e.id === u.gde)!.pozzhe, `${u.kto}: место службы есть на старте`);
});

test("жетоны: шестнадцать видов — кому, срок, род закрытия, цена срыва, слово; жетоны колоды связаны с видами", () => {
  assert.deepEqual(ids(TOKEN_RODS), ["uplata", "ruki", "sostoyanie", "vozderzhanie"]);
  assert.deepEqual([Object.keys(TOKEN_STATES), Object.keys(TOKEN_WORDS)], [["lezhit", "ugroza", "zakryt", "sdvinut", "sorvan"], ["maloe", "bolshoe", "chuzhoe"]]);
  assert.equal(TOKENS.length, 16);
  assert.equal(new Set(ids(TOKENS)).size, 16);
  for (const t of TOKENS) {
    assert.ok(t.name && t.komuText && t.kladyot && t.srokText && t.zakrytText && t.sryv.text && tokenDef(t.id) === t, t.id);
    assert.ok(t.komu.length >= 1, `${t.id}: кому`);
    for (const k of t.komu) {
      if ("storona" in k) assert.ok(ids(SIDES).includes(k.storona), `${t.id}: сторона`);
      if ("sila" in k) assert.ok(FORCES.some((f) => f.id === k.sila), `${t.id}: сила`);
    }
    assert.ok(t.zakryt.length >= 1 && t.zakryt.every((r) => ids(TOKEN_RODS).includes(r)), `${t.id}: род закрытия`);
    if (t.srok) assert.ok(CARD_WHEN[t.srok] && t.srok !== "lyuboy", `${t.id}: срок`);
    for (const c of t.kartochki ?? []) assert.ok(card(c), `${t.id}: карточка ${c}`);
    if (t.hod) assert.ok(forceById(t.hod.sila).moves.some((m) => m.n === t.hod!.n), `${t.id}: ход силы`);
    if (t.sryv.doverie) assert.ok([...ids(SIDES), "komu"].includes(t.sryv.doverie.storona), `${t.id}: чьё доверие падает`);
    // «у того, кому положен» — когда жетон перед одной из двух деревень
    if (t.sryv.doverie?.storona === "komu") assert.ok(t.komu.length === 2, `${t.id}: «кому» — у жетона деревне`);
    // кто-то жетон кладёт: календарь, ход силы, карточка — или обещание без карточки
    assert.ok(TOKEN_WORDS[t.slovo], `${t.id}: слово`);
  }
  // чужое слово — только долг Сенешалю: его закрывает другой человек, решает Сенешаль
  assert.deepEqual(TOKENS.filter((t) => t.slovo === "chuzhoe").map((t) => [t.id, t.sryv.reshaetSeneschal]), [["dolg_seneshalyu", true]]);
  assert.deepEqual(TOKENS.filter((t) => t.slovo === "bolshoe").map((t) => t.id), ["podat", "lyudi_k_smotru", "otsrochka_podati", "zhrets_k_pokosu", "slovo_derevnyam"]);
  assert.deepEqual(TOKENS.filter((t) => t.kalendar).map((t) => [t.id, t.srok]), [["podat", "torg"], ["lyudi_k_smotru", "ledokhod"], ["rost_zaimodavtsu", "torg"]]);
  assert.deepEqual(TOKENS.filter((t) => t.zakryt.includes("vozderzhanie")).map((t) => t.id), ["zakryt_glaza", "dolg_seneshalyu"]);
  // каждый род закрытия встречается
  assert.deepEqual(ids(TOKEN_RODS).filter((r) => !TOKENS.some((t) => t.zakryt.includes(r as never))), []);
  // жетоны, названные в исходах карточек: каждый — в таблице связи и у каждого есть вид; «обещание деревням» (10.1) — свой вид «слово деревням» (И35а)
  const named = new Set<string>();
  for (const c of DECK) for (const v of c.variants) {
    const list = [v.outcome, ...(v.outcome.otlozhen ?? []).flatMap((d) => [d.pole ?? {}, ...(d.vetvi ?? []).map((b) => b.pole ?? {})])];
    // долг сеном (178.2) кладёт дело о сене: жетон назван в тексте исхода, а кладёт его senoDelo — с числом возов (И37ж)
    for (const o of list) { if (o.zheton) named.add(o.zheton); if (o.zhetonHod) named.add(o.zhetonHod.zheton); if (o.senoDelo === "zanyat") named.add(/жетон «([^»]+)»/.exec(v.outcome.text)![1]); }
  }
  assert.deepEqual([...named].sort(), Object.keys(DECK_TOKENS).sort());
  for (const [name, vid] of Object.entries(DECK_TOKENS)) if (vid) assert.ok(ids(TOKENS).includes(vid), `жетон «${name}»`);
  assert.deepEqual(Object.entries(DECK_TOKENS).filter(([, vid]) => !vid).map(([name]) => name), []);
  const slovo = tokenDef("slovo_derevnyam");
  assert.deepEqual([DECK_TOKENS["обещание деревням"], slovo.srok, slovo.zakryt, slovo.sryv.doverie, slovo.kartochki],
    ["slovo_derevnyam", "sanny_put", ["sostoyanie"], { storona: "komu", v: -2 }, ["pustye_marki_prodayut_grafam"]]);
  assert.equal(cardById("pustye_marki_prodayut_grafam").variants[0].outcome.zheton, "обещание деревням");
  // «конь соседу» (ветвь 155.1, И33б): пал занятый конь — долг соседям, уплата к торгу
  assert.deepEqual([DECK_TOKENS["конь соседу"], tokenDef("kon_sosedu").zakryt, tokenDef("kon_sosedu").srok], ["kon_sosedu", ["uplata"], "torg"]);
  assert.deepEqual([tokenDef("kon_sosedu").zakrytText, tokenDef("kon_sosedu").slovo, tokenDef("kon_sosedu").sryv.doverie], ["уплата — цена коня", "maloe", { storona: "sosedi", v: -1 }]);
  // «долг к торгу» (53.4) — к росту заимодавцу: соль в долг до торга, закрывается на торге (54.3)
  assert.equal(DECK_TOKENS["долг к торгу"], "rost_zaimodavtsu");
  assert.equal(cardById("svoy_oboz_za_solyu").variants[3].text, "Взять соль в долг до торга");
  assert.deepEqual([DECK_TOKENS["условие просителю"], DECK_TOKENS["люди на гать"], DECK_TOKENS["подводы сена острожку"]], ["dolg_seneshalyu", "lyudi_na_gat", "ukaz"]);
});

test("стороны: восемь сторон первого акта — желания, встречные, старт доверия; соседи — из записи стороны в forces.ts", () => {
  assert.deepEqual(ids(TRUST_STEPS), ["kosyatsya", "terpyat", "ladyat", "zaodno"]);
  assert.deepEqual(TRUST_STEPS.map((t) => t.name), NEIGHBORS.doverie.steps);
  assert.deepEqual(ids(SIDES), ["nizhnyaya", "verkhnyaya", "sluzhilye", "lesnye", "zaimodavets", "sosedi", "khram", "palata"]);
  for (const s of SIDES) {
    assert.ok(s.name && sideDef(s.id) === s, s.id);
    if (s.mesto) assert.ok(PLACES.includes(s.mesto), `${s.id}: место`);
    if (s.start) assert.ok(ids(TRUST_STEPS).includes(s.start), `${s.id}: старт`);
    if (!s.start) assert.ok(s.startNote, `${s.id}: почему доверия на старте нет`);
    assert.ok(sideWants(s.id).length >= 1, `${s.id}: чего хочет`);
    if (s.sila) assert.ok(FORCES.some((f) => f.id === s.sila), `${s.id}: сила`);
    // «косятся» описано у каждой стороны с доверием
    assert.equal(!!s.kosyatsya, !!s.start, `${s.id}: что даёт «косятся»`);
  }
  assert.deepEqual(SIDES.map((s) => s.start), ["ladyat", "terpyat", "terpyat", "terpyat", "terpyat", "terpyat", null, null]);
  // соседей не дублируем: желания и встречные — из NEIGHBORS, старт — тот же
  const sosedi = sideDef("sosedi");
  assert.ok(sosedi.izSosedey && !sosedi.khochet.length && !sosedi.vstrechnye.length);
  assert.deepEqual([sideWants("sosedi"), sideAsks("sosedi")], [NEIGHBORS.khotyat, NEIGHBORS.vstrechnye]);
  assert.equal(TRUST_STEPS.find((t) => t.id === sosedi.start)!.name, NEIGHBORS.doverie.start);
  assert.deepEqual(SIDES.filter((s) => s.izSosedey).map((s) => s.id), ["sosedi"]);
  // верхняя хочет того же, что нижняя, и жреца
  assert.deepEqual(sideWants("verkhnyaya").slice(0, 4), sideWants("nizhnyaya"));
  assert.equal(sideDef("palata").sila, "svetlost");
});

test("слава марки: четыре стороны, у каждой доброе и худое слово; слова колоды — из них", () => {
  assert.deepEqual(ids(FAME), ["prinimayut", "slovo", "pravda", "ukryto"]);
  for (const f of FAME) {
    assert.ok(f.dobrym && f.khudym && f.dvigaet && f.dobrym !== f.khudym, f.id);
    for (const c of f.kartochki ?? []) assert.ok(card(c), `${f.id}: карточка ${c}`);
  }
  for (const p of FAME_PRISHLYE) {
    assert.ok(ORIGINS.some((o) => o.id === p.origin), `происхождение ${p.origin}`);
    for (const s of p.slava) assert.ok(ids(FAME).includes(s), `слава ${s}`);
  }
  // «здесь не принимают» у 161.4 — худое слово стороны «принимают»
  assert.equal(cardById("u_okolitsy").variants[3].outcome.slava!.slovo, FAME[0].khudym);
});

test("мешок голосов: двенадцать тем ледохода — сфера, порог условиями, анонс карточками, строки по четырём позициям", () => {
  assert.deepEqual(ids(VOICE_POS).sort(), ["predlagaet", "prosit", "trevozhitsya", "uspokaivaet"]);
  assert.deepEqual(ids(VOICE_TOPICS), [
    "khleb_vprityk", "seno_konchaetsya", "konnykh_menshe", "zver_u_syol", "dvor_ukhodit", "rabota_zhdyot", "srok_zhetona", "torg_skupshchik", "znamenie", "zhdut_obeshchannogo",
    "sev_na_nosu", "likhie_shalyat",
  ]);
  const SLOTS = VOICE_SLOTS.flatMap((s) => s.slots);
  assert.equal(new Set(SLOTS).size, SLOTS.length);
  let strok = 0;
  for (const t of VOICE_TOPICS) {
    assert.ok(t.name && t.sferaText && t.porogText && t.anonsText && voiceTopic(t.id) === t, t.id);
    assert.ok(t.sfera.length >= 1 && t.sfera.every((p) => POSTS.includes(p)), `${t.id}: сфера`);
    assert.ok(t.porog.length >= 1, `${t.id}: порог условием`);
    for (const c of flatConds(t.porog)) checkCond(c, t.id);
    for (const c of t.anons) assert.ok(card(c), `${t.id}: анонс ${c}`);
    for (const pos of ids(VOICE_POS) as (keyof typeof t.stroki)[]) {
      const list = t.stroki[pos];
      // на позицию две–четыре строки
      assert.ok(list.length >= 2 && list.length <= 4, `${t.id}, ${pos}: строк ${list.length}`);
      assert.equal(new Set(list.map((l) => l.text)).size, list.length, `${t.id}, ${pos}: строка дважды`);
      for (const l of list) {
        strok++;
        assert.ok(/^[А-ЯЁ{]/.test(l.text) && !l.text.includes("«") && !l.text.endsWith("»"), `${t.id}: «${l.text}»`);
        for (const s of voiceSlots(l.text)) assert.ok(SLOTS.includes(s), `${t.id}: слот {${s}}`);
        // пара по роду говорящего — две формы через черту
        for (const m of l.text.matchAll(/\[([^\]]+)\]/g)) assert.equal(m[1].split("|").length, 2, `${t.id}: род говорящего в «${l.text}»`);
        if (l.card) assert.ok(card(l.card) && pos === "predlagaet", `${t.id}: карточка строки — у «предлагает»`);
        if (l.variant) assert.ok(l.card, `${t.id}: вариант без карточки`);
        assert.ok(!(l.card && l.k), `${t.id}: и карточка, и оговорка`);
      }
    }
  }
  assert.equal(strok, 110);
  // строка «предлагает» с карточкой: карточка — из анонса темы
  for (const t of VOICE_TOPICS) for (const l of t.stroki.predlagaet) if (l.card) assert.ok(t.anons.includes(l.card), `${t.id}: ${l.card} не в анонсе`);
  const kh = voiceTopic("khleb_vprityk");
  assert.deepEqual([kh.sfera, kh.anons], [["klyuchnik"], ["payok_chelyadi", "chyornyy_den"]]);
  assert.equal(kh.stroki.trevozhitsya[0].text, "До нови не дотянем, хозяин. [Считал|Считала] трижды — не сходится");
  assert.deepEqual(kh.stroki.predlagaet.map((l) => [l.card, l.variant]),
    [["payok_chelyadi", "урезать челяди"], ["payok_chelyadi", "урезать всем"], ["payok_chelyadi", "купить"], ["payok_chelyadi", "взять у деревни"]]);
  // у «предлагает» 152 — по строке на каждый вариант карточки
  assert.equal(kh.stroki.predlagaet.length, cardById("payok_chelyadi").variants.length);
  assert.deepEqual(voiceTopic("zver_u_syol").sfera, ["lovchiy", "desyatnik", "starosta"]);
  assert.deepEqual(voiceSlots(voiceTopic("dvor_ukhodit").stroki.trevozhitsya[0].text), ["двор", "причина"]);
  // говорит и не хозяин сферы: знамение — у любого с заметной верой
  assert.deepEqual(VOICE_TOPICS.filter((t) => t.lyuboy).map((t) => t.id), ["znamenie"]);
  // слоты-списки: причины ухода, приметы (под срез одна), ступени числа
  assert.equal(VOICE_REASONS.length, 8);
  assert.deepEqual(VOICE_OMENS.filter((o) => !o.pozzhe).map((o) => o.fraza), ["колокол на часовне треснул в мороз"]);
  assert.deepEqual([VOICE_COUNTS.length, VOICE_COUNTS[3], VOICE_COUNTS[4]], [7, "восемь", "десяток"]);
  // каждый слот словаря встречается в строках тем или во вставках пристрастий
  const used = new Set([...VOICE_TOPICS.flatMap((t) => Object.values(t.stroki).flat().flatMap((l) => voiceSlots(l.text))), ...VOICE_BIAS.flatMap((b) => b.vstavki.flatMap(voiceSlots))]);
  assert.deepEqual(SLOTS.filter((s) => !used.has(s)), []);
});

test("мешок голосов: 96 рамок 24 полюсов и вставки восьми пристрастий", () => {
  assert.deepEqual(VOICE_FRAMES.map((f) => f.pole).sort(), [...POLES].sort());
  const POS = ids(VOICE_POS);
  let n = 0;
  for (const f of VOICE_FRAMES) {
    assert.ok(f.name && f.manera && f.ramki.length >= 3 && f.ramki.length <= 6, `${f.pole}: рамок ${f.ramki.length}`);
    assert.equal(new Set(f.ramki.map((r) => r.text)).size, f.ramki.length, `${f.pole}: рамка дважды`);
    for (const r of f.ramki) {
      n++;
      // зачин кончается двоеточием, многоточием или восклицанием; концовка начинается с многоточия
      if (r.gde === "zachin") assert.match(r.text, /[:…!]$/, `${f.pole}: зачин «${r.text}»`);
      else assert.match(r.text, /^…/, `${f.pole}: концовка «${r.text}»`);
      for (const p of [...(r.k ?? []), ...(r.krome ?? [])]) assert.ok(POS.includes(p), `${f.pole}: позиция ${p}`);
      assert.ok(!(r.k && r.krome), `${f.pole}: и «к», и «кроме»`);
    }
    // у полюса есть и зачин, и концовка
    assert.ok(f.ramki.some((r) => r.gde === "zachin") && f.ramki.some((r) => r.gde === "kontsovka"), `${f.pole}: зачин и концовка`);
  }
  assert.equal(n, 96);
  assert.deepEqual([3, 4, 5, 6].map((k) => VOICE_FRAMES.filter((f) => f.ramki.length === k).length), [5, 15, 3, 1]);
  const frames = (pole: string) => VOICE_FRAMES.find((f) => f.pole === pole)!.ramki;
  assert.deepEqual(frames("chestnost+")[0], { gde: "zachin", text: "Скажу прямо:" });
  assert.deepEqual(frames("gordost+")[2], { gde: "kontsovka", text: "…Честь марки дороже.", krome: ["uspokaivaet"] });
  assert.deepEqual(frames("vera+")[3], { gde: "kontsovka", text: "…Без жреца-то оно всё не так.", k: ["trevozhitsya"], tolko: "только когда в марке нет жреца" });
  // у каждого полюса есть рамка к каждой из четырёх позиций: шесть недостающих дописаны по ответу автора (И35а; golosa.md, раздел 3)
  const fits = (pole: string, pos: string) => frames(pole).some((r) => (!r.k || r.k.includes(pos as never)) && !r.krome?.includes(pos as never));
  assert.deepEqual(POLES.flatMap((p) => POS.filter((pos) => !fits(p, pos)).map((pos) => `${p} ${pos}`)), []);
  assert.deepEqual(frames("zhestkost+").slice(4), [{ gde: "kontsovka", text: "…И думать тут нечего.", k: ["prosit"] }, { gde: "kontsovka", text: "…А кто пикнет — уйму.", k: ["uspokaivaet"] }]);
  assert.deepEqual(frames("chestolyubie-").slice(3), [{ gde: "kontsovka", text: "…Нам бы своё удержать, не до жиру.", k: ["trevozhitsya"] }, { gde: "zachin", text: "Можно и попроще:", k: ["predlagaet"] }]);
  assert.deepEqual([frames("terpenie-")[4], frames("poryadok-")[4]], [{ gde: "zachin", text: "Да чего всполошились-то!", k: ["uspokaivaet"] }, { gde: "kontsovka", text: "…Дай — а там разберёмся!", k: ["prosit"] }]);
  // вставки пристрастий: все пристрастия словаря; без пристрастия — без вставки
  assert.deepEqual(VOICE_BIAS.map((b) => b.bias), ids(BIASES));
  for (const b of VOICE_BIAS) {
    assert.equal(b.vstavki.length === 0, b.bias === "bez", `${b.bias}: вставки`);
    for (const v of b.vstavki) assert.match(v, /^….+\.$/, `${b.bias}: вставка «${v}»`);
  }
  assert.deepEqual(VOICE_BIAS.find((b) => b.bias === "chernit")!.vstavki.flatMap(voiceSlots), ["соперник", "соперник"]);
  assert.equal(VOICE_BIAS.reduce((s, b) => s + b.vstavki.length, 0), 13);
});

test("сценарий старта: ледоход первого года; места, совет, рамка, свои уши, стороны, силы, жетоны, тайна — из словарей", () => {
  assert.deepEqual(START.vremya, { mesyats: "ledokhod", god: 1, text: "ледоход, первый месяц первого года испытания" });
  assert.deepEqual(Object.keys(START.mesta), PLACES);
  for (const p of PLACE_DEFS) assert.equal(START.mesta[p.id], p.start, p.id);
  assert.deepEqual(START.ukrytie, { nizhnyaya: "tyn", verkhnyaya: "net" });
  // шесть набольших: должности Концепта 3 без жреца, два старосты — по деревням; ядро — полюса признаков
  assert.deepEqual(START.sovet.map((s) => [s.post, s.derevnya ?? null]), [["klyuchnik", null], ["desyatnik", null], ["starosta", "nizhnyaya"], ["pisar", null], ["starosta", "verkhnyaya"], ["lovchiy", null]]);
  for (const s of START.sovet) {
    assert.ok(POSTS.includes(s.post) && s.slovo && s.polyusa.length >= 1 && s.polyusa.length <= 2, s.slovo);
    for (const p of s.polyusa) assert.ok(POLES.includes(p), `${s.slovo}: полюс ${p}`);
  }
  assert.deepEqual(START.sovet.filter((s) => s.pol === "zh").map((s) => s.slovo), ["ключница скупая", "староста верхней набожная"]);
  // рамка «как повелось»: права — по таблице, за главного — ключник, наказов, надзора и милости нет
  assert.deepEqual(Object.keys(START.ramka.prava), ids(PRAVA));
  for (const p of PRAVA) assert.equal(START.ramka.prava[p.id], p.start, p.id);
  assert.deepEqual([START.ramka.zaGlavnogo, ZA_GLAVNOGO_PO_UMOLCHANIYU, START.ramka.nakazy, START.ramka.nadzor, START.ramka.uStola], ["klyuchnik", "klyuchnik", [], [], []]);
  assert.deepEqual(Object.keys(START.storony), ids(SIDES));
  // шкалы сил — ступени из forces.ts, на своём старте
  assert.deepEqual(START.sily.map((s) => s.scale), ["raspolozhenie", "podozrenie", "napor", "ves"]);
  for (const s of START.sily) {
    const scale = forceById(SCALE_FORCE[s.scale]).scales.find((x) => x.id === s.scale)!;
    assert.ok(scale.steps.some((x) => x.name === s.stupen), `${s.scale}: ступень «${s.stupen}»`);
    assert.equal(scale.start, s.stupen, `${s.scale}: старт`);
  }
  assert.ok(STATE_WORDS.likho.includes(START.likho.ot as never) && STATE_WORDS.likho.includes(START.likho.do as never));
  assert.equal(STATE_WORDS.likho[BALANCE.marka.likhoStart], "тихо");
  assert.ok(STATE_WORDS.natisk.includes(START.natisk as never));
  assert.deepEqual(START.zhetony.map((z) => [z.vid, z.srok]), [["lyudi_k_smotru", "ledokhod"], ["podat", "torg"], ["rost_zaimodavtsu", "torg"]]);
  for (const z of START.zhetony) assert.equal(tokenDef(z.vid).srok, z.srok, `${z.vid}: срок — как у вида`);
  assert.ok(SENESCHAL_SECRETS.some((s) => s.id === START.tayna.id));
  assert.ok(STATE_WORDS.zapas.includes(START.khozyaystvo.khleb as never) && STATE_WORDS.zapas.includes(START.khozyaystvo.seno as never));
  // хлеб «впритык» на старте — тема собрания «Хлеб впритык» созревает в первый же месяц
  assert.ok(flatConds(voiceTopic("khleb_vprityk").porog).some((c) => c.slovo === START.khozyaystvo.khleb));
  assert.deepEqual(START.niti, [{ post: "pisar", nit: "dengi", spit: true, text: "у писаря «деньги» — спит" }]);
});

test("ручки среза: дворы, авторитет, деньги старта и цены лора — в разделе marka; «от» не больше «до»", () => {
  const m = BALANCE.marka;
  const marka = KNOBS.filter((q) => q.path.startsWith("marka."));
  assert.equal(marka.length, Object.keys(m).length);
  // 44 двора: нижняя — 26, верхняя — 18; авторитет 10 из 15
  assert.deepEqual([m.dvoryNizhnyaya + m.dvoryVerkhnyaya, m.avtoritetStart, m.avtoritetPotolok], [44, 10, 15]);
  const pairs = Object.keys(m).filter((k) => k.endsWith("Ot")).map((k) => [k, `${k.slice(0, -2)}Do`] as const);
  // 11 пар — данные среза (И35), ещё 11 — население и хозяйство старта (И36), три — движок месяца (И37а): события на отрезок, окно, возраст приезжего;
  // две — знание (И37б): сведение в пути к Ратше и воеводе, сведение в пути к палате; две — волна пришлых (И37г2): семей у ворот и возраст главы;
  // одна — силы (И37г4): письмо Ратши в палату в пути
  assert.equal(pairs.length, 30);
  for (const [ot, d] of pairs) assert.ok((m as Record<string, number>)[ot] <= (m as Record<string, number>)[d], `${ot} ≤ ${d}`);
  // слова исхода: мелочь — до траты, трата — до большой траты; конь — большая трата, корова — трата
  assert.ok(m.melochDo <= m.trataOt && m.trataDo <= m.bolshayaTrataOt);
  assert.ok(m.konOt >= m.trataDo && m.konDo <= m.bolshayaTrataDo && m.korovaDo >= m.trataOt && m.korovaDo <= m.trataDo);
  // цены лора: мёд — 3 монеты пуд, горький — 2; воз сена — монета, к весне полторы; урок — около 500, серебром его не закрыть
  assert.deepEqual([m.pudMyoda, m.pudGorkogoMyoda, m.vozSena, m.vozSenaVesnoy, m.artelDen, m.medyakovVMonete], [3, 2, 1, 1.5, 1, 20]);
  assert.ok(m.urok > m.serebroDo * 3 && m.rost < m.serebroOt);
  // отдача места растёт со ступенью
  assert.ok(m.otdachaBrosheno < m.otdachaZapushcheno && m.otdachaZapushcheno < m.otdachaIspravno && m.otdachaIspravno < m.otdachaKrepko);
});

test("163 «Правка чернилами»: эпизод дела «Книги и счёт»; таблица повода — данными; совесть не держит «отметить и промолчать»", () => {
  const c = cardById("pravka_chernilami");
  assert.deepEqual([c.n, c.kind, c.delo, c.level, c.when, c.kogda, c.theme], [163, "epizod", "knigi_i_schyot", "stol", "lyuboy", "sezon", "znanie"]);
  assert.deepEqual(c.who.map((r) => r.slot), ["писарь", "ключник", "староста"]);
  for (const r of c.who) assert.ok(ROLE_WORDS.some((w) => w.slots.includes(r.slot!)), `слот {${r.slot}}`);
  for (const x of flatConds(c.usl)) checkCond(x, "163");
  // три повода, от тяжёлого к лёгкому: деньги, посулы, «прячет»; те же условия — группой «или» в поводе карточки
  assert.deepEqual(c.povody!.map((p) => [p.usl.nit ?? p.usl.bias, p.usl.step ?? null, p.usl.ot ?? null]), [["dengi", "первая кража", true], ["posuly", "за решение", true], ["pryachet", null, null]]);
  const ili = c.usl[1];
  assert.ok("ili" in ili);
  assert.deepEqual("ili" in ili ? ili.ili : [], c.povody!.map((p) => p.usl));
  for (const p of c.povody!) {
    checkCond(p.usl, "163, повод");
    assert.ok(p.povod && p.zapisText && p.pod && p.zapis.length === 2, p.povod);
    for (const s of [...p.zapis, p.pod].flatMap(voiceSlots)) assert.ok(c.vstavki!.includes(s), `вставка {${s}}`);
  }
  assert.deepEqual(c.vstavki, ["запись", "сколько", "двор", "дающий"]);
  assert.match(c.intro!, /^Писарь подаёт книгу за книгой и стоит за плечом\. На строке «\{запись\}» палец Сенешаля останавливается/);
  assert.deepEqual(c.variants.map((v) => [v.text, v.words, v.derzhit ?? null, v.razgovor ?? null]), [
    ["Спросить сразу, в глаза", ["прямота"], null, "писарь"], ["Сверить с биркой", ["порядок", "терпение"], null, null],
    ["Отметить и промолчать", ["лукавство", "терпение"], null, null], ["Простить ошибку", ["мир"], null, null],
  ]);
  // знание: раскрытие — у «спросить», ясный след ведомости — у «сверить» и «отметить»
  assert.deepEqual(c.variants.map((v) => v.outcome.znanie?.kak ?? null), ["raskrytie", "sled", "sled", null]);
  assert.deepEqual(c.variants[1].outcome.otlozhen!.map((d) => d.card), ["kniga_protiv_zakroma"]);
  // развилки «по натуре» — с ветвями и метками
  const forks = c.variants.flatMap((v) => (v.outcome.otlozhen ?? []).filter((d) => d.vetvi));
  assert.equal(forks.length, 2);
  for (const d of forks) for (const b of d.vetvi!) assert.ok(b.po?.length && (b.pole || b.nichego), b.text);
  for (const d of c.dalshe) if (d.card) assert.ok(card(d.card), d.card);
  assert.deepEqual(c.dalshe.map((d) => d.card ?? d.nit ?? "заметка"), ["po_sledu", "kniga_protiv_zakroma", "dengi", "заметка"]);
  assert.deepEqual(c.traces.map((t) => [t.gde, t.yasnost]), [[["vedomost"], "zametno"], [["ushi"], "smutno"]]);
  assert.equal(c.zametki!.length, 2);
});

// ---------- данные генератора старта (задача И36): календарь года и люди ----------
import { BAG } from "../src/data/natura";
import { NAMES_BASE, NAMES_TINT, RESERVED_NAMES } from "../src/data/names";
import { GOD, KALENDAR, STRADA, STOYLO, NOV, SROK_KAK, SROK_SLOVA, srokIzSlov, srokMesyats } from "../src/data/marka/calendar";
import { CHELYAD, DOLGI_DVOROV, DVOR_LET, FORCE_CORES, MASTERA, ORIGIN_SEMYI, SLUZHBA_DEREVNI, SLUZHILYE, SOVET_HOMES, SSUDA, VOSPITANNIKI, coreDef } from "../src/data/marka/people";

test("календарь года: двенадцать месяцев, семь пор по порядку дорожки; страда и стойло — из них", () => {
  const pory = Object.keys(CARD_WHEN).filter((k) => k !== "lyuboy");
  assert.equal(GOD.length, 12);
  assert.deepEqual([...new Set(GOD)], pory, "поры идут в порядке календаря и каждая — подряд");
  assert.deepEqual(Object.keys(KALENDAR), pory);
  assert.deepEqual([GOD[0], KALENDAR.ledokhod, KALENDAR.torg.slice(0, 2), NOV], ["ledokhod", ["смотр"], ["подать", "рост"], "zhatva"]);
  for (const p of [...STRADA, ...STOYLO]) assert.ok(GOD.includes(p), p);
  assert.equal(STRADA.some((p) => STOYLO.includes(p)), false, "в страду скот на траве");
});

test("срок жетона — по его слову (ответ автора на вопрос И36): «к поре» — первый месяц поры, «до поры» — месяц перед ней, без предлога — последний", () => {
  assert.deepEqual(Object.keys(SROK_KAK), ["k", "do", "v"]);
  // межень — третий и четвёртый месяцы: «жрец к покосу» — третий, «подмога на покосе в межень» — четвёртый
  assert.deepEqual([srokMesyats("mezhen", "k"), srokMesyats("mezhen"), srokMesyats("mezhen", "v")], [{ mesyats: 3, god: 0 }, { mesyats: 4, god: 0 }, { mesyats: 4, god: 0 }]);
  // «до снега» — месяц перед санным путём, торг; «до нови» — последний месяц межени; «до ледохода» — последний месяц прежнего года
  assert.deepEqual([srokMesyats("sanny_put", "do"), srokMesyats("zhatva", "do"), srokMesyats("ledokhod", "do")], [{ mesyats: 7, god: 0 }, { mesyats: 4, god: 0 }, { mesyats: 12, god: -1 }]);
  // у поры в один месяц слово срока ничего не сдвигает
  assert.deepEqual([srokMesyats("torg", "k"), srokMesyats("torg")], [{ mesyats: 7, god: 0 }, { mesyats: 7, god: 0 }]);
  assert.deepEqual(srokMesyats("sanny_put"), { mesyats: 9, god: 0 }, "приговор года — в конце санного пути");
  for (const p of Object.values(SROK_SLOVA)) assert.ok(GOD.includes(p), p);
  // слова срока: предлог и пора
  const iz = (t: string) => srokIzSlov(t);
  assert.deepEqual([iz("жрец к покосу"), iz("жрец к первому покосу"), iz("тын к лету"), iz("двор на земле к севу")],
    [{ pora: "mezhen", kak: "k" }, { pora: "mezhen", kak: "k" }, { pora: "mezhen", kak: "k" }, { pora: "sev", kak: "k" }]);
  assert.deepEqual([iz("сруб под крышу до снега"), iz("до нови"), iz("родич на месте до осени")], [{ pora: "sanny_put", kak: "do" }, { pora: "zhatva", kak: "do" }, { pora: "torg", kak: "do" }]);
  assert.deepEqual([iz("подмога на покосе в межень"), iz("по указу"), iz("к сроку"), iz("подать")], [null, null, null, null]);
  // виды жетонов: помета «к» или «до» сходится со словами имени и срока; где слов нет — срок без предлога
  for (const t of TOKENS.filter((x) => x.srok)) {
    const poSlovu = srokIzSlov(`${t.name}; ${t.srokText}`);
    if (poSlovu) assert.deepEqual([poSlovu.pora, poSlovu.kak], [t.srok, t.srokKak ?? "v"], `${t.id}: срок по слову`);
    else assert.equal(t.srokKak, undefined, `${t.id}: слов срока нет — пометы тоже`);
  }
  assert.deepEqual(TOKENS.filter((t) => t.srokKak).map((t) => [t.id, t.srokKak]), [["lyudi_k_smotru", "k"], ["zhrets_k_pokosu", "k"], ["dolg_derevne", "k"]]);
  // колода: у каждой просьбы 144 «Просит» срок читается по слову
  const prosby = cardById("prosit").prosby!;
  assert.deepEqual(prosby.map((p) => srokIzSlov(p.srok)), [
    { pora: "zhatva", kak: "do" }, { pora: "sev", kak: "k" }, { pora: "torg", kak: "k" }, { pora: "sanny_put", kak: "do" }, { pora: "sev", kak: "k" }, { pora: "torg", kak: "do" },
    { pora: "torg", kak: "k" },
  ]);
  for (const p of prosby) assert.deepEqual(srokIzSlov(p.zheton), srokIzSlov(p.srok), `${p.zheton}: имя жетона и его срок — об одном`);
  // жетоны, названные в исходах карточек: слова срока в имени не спорят с видом
  for (const [name, vid] of Object.entries(DECK_TOKENS)) {
    const poSlovu = srokIzSlov(name), def = vid ? tokenDef(vid) : undefined;
    // «долг деревне — с покоса» — тот же вид долга, а срок свой: покос, не осень (И37ж)
    if (poSlovu && def?.srok && name !== "долг деревне — с покоса") assert.equal(poSlovu.pora, def.srok, `«${name}»: пора`);
  }
});

test("сценарий старта: два двора говорят об уходе — нить и ступень из каталога, причины — из причин ухода", () => {
  assert.deepEqual(START.ukhodyat.map((u) => [u.derevnya, u.dvor, u.nit, u.step]), [["verkhnyaya", "vdoviy_na_lgote", "uyti", "Собирается"], ["verkhnyaya", "lyuboy", "uyti", "Собирается"]]);
  for (const u of START.ukhodyat) {
    assert.ok(THREAD_DEFS.find((t) => t.id === u.nit)!.steps.some((s) => s.name === u.step), `${u.nit}: ступень ${u.step}`);
    assert.deepEqual(u.prichiny, ["zver", "negde_spryatatsya"]);
    for (const p of u.prichiny) assert.ok(VOICE_REASONS.some((r) => r.id === p), p);
  }
  // тема собрания «Двор собирается уйти» ждёт именно этой ступени
  assert.ok(flatConds(voiceTopic("dvor_ukhodit").porog).some((c) => c.nit === "uyti" && c.step?.toLowerCase() === START.ukhodyat[0].step.toLowerCase()));
  assert.deepEqual(SOVET_HOMES.filter((h) => h.zhalovanye).map((h) => [h.post, h.gde, h.dvor]), [["lovchiy", "verkhnyaya", true]]);
});

test("люди старта: совет — по сценарию; челядь, мастера и служба деревни — слотами словаря ролей", () => {
  assert.deepEqual(SOVET_HOMES.map((h) => [h.post, h.derevnya]), START.sovet.map((s) => [s.post, s.derevnya]));
  for (const h of SOVET_HOMES) {
    for (const o of [...h.origins, ...(h.pomoshchnik.origins ?? [])]) assert.ok(ids(ORIGINS).includes(o), `${h.post}: происхождение ${o}`);
    assert.ok(h.vozrast[0] <= h.vozrast[1] && (!h.dvor || h.gde === h.derevnya || h.post === "lovchiy"), `${h.post}: где живёт`);
    assert.equal(h.pomoshchnik.kak === "zamok", !!h.pomoshchnik.vozrast && !!h.pomoshchnik.origins, `${h.post}: помощник из замка заводится генератором`);
    assert.equal(h.pomoshchnik.kak === "rodich", !!h.dvor, `${h.post}: родич-помощник — у того, кто держит двор`);
  }
  // челядь: десять ролей таблицы 48.4, восемь из них — обязательные; уши — по местам службы; свои уши сценария — среди сирот
  assert.equal(CHELYAD.length, 10);
  assert.equal(CHELYAD.filter((c) => c.nuzhen).length, BALANCE.marka.chelyadOt);
  assert.deepEqual(CHELYAD.map((c) => c.nuzhen).lastIndexOf(true), 7, "обязательные роли — первые: остальных отсекает ручка");
  for (const c of CHELYAD) {
    if (c.uho) assert.ok(ids(EAR_POSTS).includes(c.uho), `${c.id}: место службы`);
    if (c.slot) assert.ok(roleWord(c.slot), `${c.id}: слот`);
    assert.ok(c.vozrast[0] <= c.vozrast[1]);
  }
  assert.deepEqual(START.ushi.filter((u) => u.iz === "chelyad").map((u) => CHELYAD.find((c) => c.name === u.kto && c.sirota)?.uho), ["kukhnya", "pokoi"]);
  assert.ok(ids(ORIGINS).includes(VOSPITANNIKI.origin) && SLUZHILYE.origins.every((o) => ids(ORIGINS).includes(o)) && roleWord(SLUZHILYE.slot).rod === "sluzhba");
  // мастера — те, кого место называет ведущим; умение — из мешка
  const master = PLACE_DEFS.flatMap((p) => p.vedyot.filter((k) => k.master).map((k) => `${p.id}:${k.master}`));
  assert.deepEqual(MASTERA.map((x) => `${x.mesto}:${x.slot}`).sort(), master.sort());
  for (const x of [...MASTERA, ...SLUZHBA_DEREVNI]) {
    assert.equal(roleWord(x.slot).rod, "sluzhba", x.slot);
    for (const t of x.cherty) assert.ok(BAG.some((b) => b.id === t && b.kind === "perk"), `${x.slot}: умение ${t}`);
  }
  for (const x of MASTERA.filter((q) => q.zhena)) assert.equal(roleWord(x.zhena!).dom, "zhena");
  for (const [iz, v] of Object.entries(ORIGIN_SEMYI)) assert.ok(ids(ORIGINS).includes(iz) && ids(ORIGINS).includes(v), iz);
  assert.deepEqual([SSUDA.length, DOLGI_DVOROV.length], [3, 3]);
  assert.ok(DVOR_LET.glava[0] - DVOR_LET.zhenaMolozhe[1] >= DVOR_LET.zhenaOt && DVOR_LET.vdova[1] <= BALANCE.marka.rabotnikDo, "вдова — работница, жена главы — взрослая");
});

test("ядра людей сил и лора (48.2): до трёх полюсов и одна-две черты мешка, без новых черт; представители — из записей сил", () => {
  assert.deepEqual(FORCE_CORES.map((c) => c.id), ["sborshchitsa", "voevoda", "podyachiy", "ratsha", "ego_chelovek", "zaimodavets", "ratibor", "snovid"]);
  const reps = FORCES.flatMap((f) => f.reps.map((r) => `${f.id}:${r.id}`));
  assert.deepEqual(FORCE_CORES.filter((c) => c.sila).map((c) => `${c.sila}:${c.rep}`).sort(), reps.sort(), "у каждого представителя силы есть ядро");
  for (const c of FORCE_CORES) {
    assert.ok(c.polyusa.length >= 1 && c.polyusa.length <= 3 && c.polyusa.every((k) => POLES.includes(k)), `${c.id}: полюса`);
    assert.equal(new Set(c.polyusa.map((k) => k.slice(0, -1))).size, c.polyusa.length, `${c.id}: полюса не спорят`);
    assert.ok(c.cherty.length >= 1 && c.cherty.length <= 2, `${c.id}: одна-две черты`);
    const cherty = c.cherty.map((t) => BAG.find((b) => b.id === t)!);
    assert.ok(cherty.every((t) => t && !t.seneschal), `${c.id}: черты — из мешка`);
    assert.equal(cherty.some((a) => cherty.some((b) => a !== b && (a.conflicts?.includes(b.id) || b.conflicts?.includes(a.id)))), false, `${c.id}: черты уживаются`);
    // черта не тянет против полюса ядра
    for (const t of cherty) for (const k of c.polyusa) assert.ok((t.vec[k.slice(0, -1) as keyof typeof t.vec] ?? 0) * (k.endsWith("+") ? 1 : -1) >= 0, `${c.id}: ${t.id} против ${k}`);
    assert.ok(ids(ORIGINS).includes(c.origin) && c.vozrast[0] <= c.vozrast[1] && c.slova.length > 10 && c.otkuda.length > 3, c.id);
    assert.ok(!!c.sila !== !!c.storona, `${c.id}: человек силы или стороны`);
    assert.equal(coreDef(c.id), c);
  }
  // имена людей лора в мешках имён не лежат; Ратша занят сюжетом
  const meshki = [...NAMES_BASE.m, ...NAMES_BASE.f, ...NAMES_TINT.m, ...NAMES_TINT.f];
  for (const c of FORCE_CORES.filter((x) => x.imya)) assert.equal(meshki.includes(c.imya!), false, `${c.imya} — в мешке имён`);
  assert.ok(RESERVED_NAMES.includes("Ратша"));
  // соседи: барон Ратибор и жрец Сновид названы в записи стороны
  for (const c of FORCE_CORES.filter((x) => x.storona)) assert.ok(NEIGHBORS.lyudi.includes(c.imya!), c.id);
});
