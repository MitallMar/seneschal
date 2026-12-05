// Мешок голосов: из чего собирается реплика советника на собрании совета (задача И35; замысел — docs/design/golosa.md, решено 28.11.2026; svyazi.md, 22–23).
// Реплика = [зачин] + строка темы + [концовка]. Строки и рамки перенесены из golosa.md дословно; движка собрания ещё нет — здесь только данные.
// Слоты строк — в фигурных скобках ({деревня}), род говорящего — парой в квадратных ([считал|считала]): движок берёт форму по полу говорящего.
import type { Bias, PoleKey } from "../types";
import type { C3Post } from "../deck";
import { u, type Usl } from "../conditions";

// Позиция — как советник стоит к теме по своим весам (golosa.md, 1.3).
export type VoicePos = "trevozhitsya" | "uspokaivaet" | "predlagaet" | "prosit";
export const VOICE_POS: { id: VoicePos; name: string; kogda: string }[] = [
  { id: "predlagaet", name: "предлагает", kogda: "по теме созреет карточка, где решает он сам: строка — того варианта, который он выбрал бы по своим весам" },
  { id: "prosit", name: "просит", kogda: "его вариант выходит за его право, стоит большой траты или рук чужой сферы — или решает по этой карточке Сенешаль" },
  { id: "trevozhitsya", name: "тревожится", kogda: "своей карточки по теме нет; чаще у осторожных и у «сгущает»" },
  { id: "uspokaivaet", name: "успокаивает", kogda: "своей карточки нет, а человек смелый, вольный, «преуменьшает» или «приукрашивает»; и тот, кто знает больше, чем говорит" },
];
// Строка темы. card и variant — у «предлагает»: карточка-анонс и её вариант словами голосов; k — оговорка из скобок, когда карточки за строкой нет.
// neSam — чьё это слово быть не может (И37ж): «вели старосте» староста о себе не скажет — строку говорит только другой.
export interface VoiceLine { text: string; card?: string; variant?: string; k?: string; neSam?: C3Post[] }
// Тема собрания. sfera — кто говорит, по порядку должностей (говорит первый, кто сидит на собрании); lyuboy — кто ещё может сказать.
// porog — когда тема созрела: условия словаря поводов, нужны все; anons — какие карточки тема обещает (реплика — анонс, svyazi.md, 23).
export interface VoiceTopic {
  id: string; name: string; sfera: C3Post[]; sferaText: string; lyuboy?: string;
  porog: Usl[]; porogText: string; anons: string[]; anonsText: string;
  stroki: Record<VoicePos, VoiceLine[]>;
  zametka?: string;
}
// Двенадцать тем ледохода (golosa.md, раздел 2). На акт будет около тридцати — по пять на сферу (svyazi.md, 23).
export const VOICE_TOPICS: VoiceTopic[] = [
  {
    id: "khleb_vprityk", name: "Хлеб впритык",
    sfera: ["klyuchnik"], sferaText: "ключник",
    porog: [u.ili(u.khozyaystvo("khleb", { slovo: "впритык" }), u.khozyaystvo("khleb", { slovo: "не хватит" }))],
    porogText: "хлеб замка «впритык» или «не хватит» до нови (`svyazi.md`, 44.1).",
    anons: ["payok_chelyadi", "chyornyy_den"], anonsText: "152 «Паёк челяди»; скрыто — 153 «Чёрный день».",
    stroki: {
      trevozhitsya: [
        { text: "До нови не дотянем, хозяин. [Считал|Считала] трижды — не сходится" },
        { text: "В закромах дно видно. Ещё месяц — и челядь на тульку посадим" },
      ],
      uspokaivaet: [
        { text: "Хлеба впритык, да не впервой — дотянем" },
        { text: "Зима была долгая, а закрома держатся. До нови хватит, если не баловать" },
      ],
      predlagaet: [
        { text: "До нови дотянем, если челяди урезать паёк на четверть", card: "payok_chelyadi", variant: "урезать челяди" },
        { text: "Урезать — так всем, и за нашим столом тоже. Тогда челядь не скажет, что её одну обделили", card: "payok_chelyadi", variant: "урезать всем" },
        { text: "Купить бы хлеба, пока цена у перевоза не поднялась", card: "payok_chelyadi", variant: "купить" },
        { text: "Займём у деревни до осени — с нови отдадим", card: "payok_chelyadi", variant: "взять у деревни" },
      ],
      prosit: [
        { text: "Дай серебра на хлеб, хозяин: такую трату я [сам|сама] не подниму" },
        { text: "Позволь урезать паёк — без твоего слова челядь меня со свету сживёт" },
      ],
    },
  },
  {
    id: "seno_konchaetsya", name: "Сено кончается",
    sfera: ["klyuchnik", "desyatnik", "starosta"], sferaText: "ключник — сено замка; десятник — кони служилых; староста — скот деревни",
    porog: [u.ili(u.khozyaystvo("seno", { slovo: "впритык" }), u.khozyaystvo("seno", { slovo: "не хватит" }))],
    porogText: "сено «впритык» или «не хватит» до травы.",
    anons: ["sena_sluzhilym_ne_dam", "seno_za_golovy"], anonsText: "63 «Сена служилым не дам»; 60 «Сено за головы».",
    stroki: {
      trevozhitsya: [
        { text: "Сена до травы не хватит. К смотру кони у нас ноги не потянут" },
        { text: "Сеновал пустой, хозяин. Скотину до выгона не дотянем" },
      ],
      uspokaivaet: [
        { text: "Трава в этом году рано полезет — дотянем" },
        { text: "Соломы подмешаем, веток нарубим — не впервой" },
      ],
      predlagaet: [
        { text: "Купить пару возов, пока по полторы монеты: к выгону будет по две" },
        { text: "Коней служилых — на выгон пораньше, а сено скотине" },
        { text: "Пусть деревня даст сена служилым — их кони деревню и стерегут", card: "sena_sluzhilym_ne_dam" },
      ],
      prosit: [
        { text: "Дай на сено, хозяин. Трата невелика, а без неё к смотру не поспеем" },
        { text: "Вели старосте дать сена служилым — моего слова там мало", neSam: ["starosta"] },
      ],
    },
  },
  {
    id: "konnykh_menshe", name: "Конных меньше нужного",
    sfera: ["desyatnik"], sferaText: "десятник",
    porog: [u.zheton("lezhit", { zheton: "люди к смотру" }), u.khozyaystvo("ruki", { net: true, slovo: "конные", text: "конных меньше нужного" })],
    porogText: "жетон «люди к смотру» на дорожке, а конных меньше нужного (`kraya/polosa.md`: конный с двадцати дворов).",
    anons: ["kon_k_smotru", "kon_zakhromal", "smotr_po_ledokhodu"], anonsText: "150 «Конь к смотру» — спор на собрании; 155 «Конь захромал»; 103 «Смотр по ледоходу».",
    stroki: {
      trevozhitsya: [
        { text: "По книге смотра конных — {сколько}, а коней под седло — один" },
        { text: "Без второго коня на смотр и ехать срамно" },
      ],
      uspokaivaet: [
        { text: "Одного конного воевода простит — не мы одни такие" },
        { text: "Коня найдём, хозяин. До смотра время есть" },
      ],
      predlagaet: [
        { text: "У старосты мерин без дела стоит — его и возьмём", card: "kon_k_smotru", variant: "мерин у старосты", neSam: ["starosta"] },
        { text: "Займём коня у соседей — отработаем на покосе", card: "kon_k_smotru", variant: "занять у соседа" },
        { text: "Купить коня в ставке — дорого, да зато свой", card: "kon_k_smotru", variant: "купить" },
        { text: "Поедем с одним — и скажем воеводе как есть", card: "kon_k_smotru", variant: "ехать с одним" },
      ],
      prosit: [
        { text: "Дай серебра на коня, хозяин: без коня я смотр не вытяну" },
        { text: "Скажи старосте своё слово про мерина. {староста} мерина бережёт пуще глаза", neSam: ["starosta"] },
      ],
    },
  },
  {
    id: "zver_u_syol", name: "Зверь у сёл",
    sfera: ["lovchiy", "desyatnik", "starosta"], sferaText: "ловчий; десятник — дозор и огни; староста — у кого укрытие слабое",
    porog: [u.ili(u.kromka("natisk", { slovo: "зверь у сёл", ot: true }), u.kromka("ukrytie", { net: true, text: "натиск «зверь у кромки», а укрытие деревни — «нет»" }))],
    porogText: "натиск не ниже «зверь у сёл» — или «зверь у кромки», когда укрытие деревни «нет» (`svyazi.md`, 43).",
    anons: ["yamy_do_smotra", "noch_ottepeli", "staya_idyot_na_derevnyu", "komu_kromka", "dva_doklada"], anonsText: "151 «Ямы до смотра»; 162 «Ночь оттепели»; 17 «Стая идёт на деревню»; 64 «Кому кромка»; 74 «Два доклада».",
    stroki: {
      trevozhitsya: [
        { text: "Следы у {деревни} свежие, волк крупнее прошлогоднего" },
        { text: "Стая ходит кругами, голов {сколько}, не меньше. Ночью к тыну подойдут" },
      ],
      uspokaivaet: [
        { text: "Пара волков, бабы напугались. Отгоним" },
        { text: "Зима кончилась, зверь отъелся — к дворам не полезет" },
      ],
      predlagaet: [
        { text: "Ямы рыть сейчас, пока земля мягкая", card: "yamy_do_smotra", variant: "рыть сейчас" },
        { text: "Ямы — после смотра, когда служилые вернутся. А пока огни на тыну", card: "yamy_do_smotra", variant: "после смотра" },
        { text: "Пусть мужики {деревни} сами ямы роют — их же коровы", card: "yamy_do_smotra", variant: "мужиками" },
        { text: "Нанять артель на ямы — дорого, да люди целы", card: "yamy_do_smotra", variant: "артель" },
      ],
      prosit: [
        { text: "Дай людей на ямы, хозяин: [один|одна] я тропы не перекрою" },
        { text: "Вели поставить дозор у {деревни}, хоть на ночь" },
      ],
    },
  },
  {
    id: "dvor_ukhodit", name: "Двор собирается уйти",
    sfera: ["starosta"], sferaText: "староста деревни",
    porog: [u.ili(u.nit("na_stupeni", { nit: "uyti", step: "собирается", ot: true }), u.derevnya("slovo", { slovo: "собираются уйти" }))],
    porogText: "у главы двора нить «уйти» на ступени «собирается» или выше — слово деревни «собираются уйти» (`niti.md`, 4.4).",
    anons: ["prosit", "poselenets_ukhodit_do_sroka"], anonsText: "144 «Просит» — нить «уйти»; 9 «Поселенец уходит до срока».",
    stroki: {
      trevozhitsya: [
        { text: "{двор} собирается уходить: {причина}. А за ним и другие потянутся" },
        { text: "{деревня} ворчит, хозяин. {двор} уже скотину продаёт" },
      ],
      uspokaivaet: [
        { text: "{двор} каждую весну грозится уйти. Покричит и останется" },
        { text: "{двор} поворчит да останется — куда с ребятишками по распутице" },
      ],
      predlagaet: [
        { text: "Уговорить можно, если причину снять. Тогда и держать никого не придётся", card: "prosit", variant: "снять причину" },
        { text: "Дать в долг до осени — останется, а осенью отдаст", card: "prosit", variant: "дать с условием" },
        { text: "Отпустить по-людски, с выпиской, — пусть о нас добром говорят", k: "развязка «отпустили с миром»" },
      ],
      prosit: [
        { text: "Поговори сам, хозяин: меня {двор} слушать не станет" },
        { text: "Скажи деревне хоть слово — без твоего слова они уже возы смазывают" },
      ],
    },
  },
  {
    id: "rabota_zhdyot", name: "Работа ждёт рук",
    sfera: ["lovchiy", "desyatnik", "starosta", "klyuchnik"], sferaText: "ведущий места (`svyazi.md`, 39.2): ловчий — ямы и тропы; десятник — тын и огни; староста — тын деревни, срубы; ключник — замок",
    porog: [u.mesto("rabota", { text: "в очереди места работа или работа брошена наполовину" }), u.khozyaystvo("ruki", { net: true, text: "руки «впритык» или «все в поле»" })],
    porogText: "в очереди места работа, а у деревни руки «впритык» или «все в поле» — или работа брошена наполовину (`svyazi.md`, 40.3–40.4).",
    anons: ["yamy_do_smotra", "snyali_muzhikov_s_yam"], anonsText: "151 «Ямы до смотра»; 75 «Сняли мужиков с ям»; работа без карточки — запись и след «место».",
    stroki: {
      trevozhitsya: [
        { text: "Рук нет, хозяин, а работа ждёт: {работа}" },
        { text: "{работа} — наполовину. Бросим сейчас — к осени всё заново" },
      ],
      uspokaivaet: [
        { text: "{работа} — подождёт до после сева. Не горит" },
        { text: "{работа} — потихоньку идёт. Двое ходят, и ладно" },
      ],
      predlagaet: [
        { text: "Нанять бы артель на декаду: {работа}. Бывалые без дела сидят" },
        { text: "Служилых бы туда, пока они дома: {работа}" },
        { text: "После сева — всей деревней, за один раз: {работа}" },
      ],
      prosit: [
        { text: "Дай рук, хозяин: {работа} — в одиночку не поднять" },
        { text: "Вели старосте дать мужиков — без них стоит: {работа}", neSam: ["starosta"] },
      ],
    },
  },
  {
    id: "srok_zhetona", name: "Срок жетона близко",
    sfera: ["desyatnik", "pisar", "starosta", "klyuchnik"], sferaText: "чей жетон по сфере: десятник — люди к смотру; писарь — подать и рост; староста — долг деревне, люди на гать; ключник — долг хлебом",
    porog: [u.zheton("srok_blizko", { text: "срок в этом месяце или в следующем, а жетон не закрыт или «под угрозой»" })],
    porogText: "срок жетона в этом месяце или в следующем, а жетон не закрыт или «под угрозой» (`svyazi.md`, 32).",
    anons: ["smotr_po_ledokhodu", "ne_khvataet_k_podati", "gat_soyuza"], anonsText: "карточка по жетону: 103 «Смотр по ледоходу», 79 «Не хватает к подати», 136 «Гать союза».",
    stroki: {
      trevozhitsya: [
        { text: "{жетон} — {срок}, а у нас не готово" },
        { text: "{сторона} ждать не станет: {жетон} — {срок}" },
      ],
      uspokaivaet: [
        { text: "{жетон} — {срок}. Успеем, хозяин, время есть" },
        { text: "{жетон} — считай, сделано. Осталось довезти" },
      ],
      predlagaet: [
        { text: "{жетон} — {срок}. Готовить надо сейчас: потом рук не будет" },
        { text: "{жетон} — {срок}. Может, попросим отсрочки, пока не поздно?" },
      ],
      prosit: [
        { text: "{жетон} — {срок}. Скажи, хозяин, чем закрывать — серебром или людьми" },
        { text: "Не забудь, хозяин: {жетон} — {срок}. Слово-то твоё" },
      ],
    },
  },
  {
    id: "torg_skupshchik", name: "Торг и скупщик",
    sfera: ["pisar", "klyuchnik"], sferaText: "писарь — ряды; ключник — добро к торгу",
    // когда скупщика ждут или он уже был (ответ автора по сверке И37д, 4): едет, в марке — или 76 «Скупщик ночует у…» уже выпадала
    porog: [
      u.vremya("mesyatsy", { mesyatsy: ["ledokhod", "sev", "mezhen", "zhatva", "torg"] }),
      u.ili(u.mir("proezzhiy", { text: "скупщик едет или уже в марке" }), u.bylo("kartochka", { card: "skupshchik_nochuet_u", text: "скупщик уже был" })),
      u.khozyaystvo("dobro"),
    ],
    porogText: "сезон от ледохода до торга; скупщика ждут — едет или уже в марке — или он уже был; добро к торгу есть.",
    anons: ["skupshchik_nochuet_u", "ryad_na_podpis", "myod_po_svoey_tsene"], anonsText: "76 «Скупщик ночует у…»; 154 «Ряд на подпись»; 54 «Мёд по своей цене»; вопрос права «ряды» (`svyazi.md`, 24.3).",
    stroki: {
      trevozhitsya: [
        { text: "{скупщик} опять цену сбивает. {товар} — даёт {цена}, хоть плачь" },
        { text: "Не сговоримся сейчас — к торгу цену дадут ещё хуже" },
      ],
      uspokaivaet: [
        { text: "{товар} у нас добрый, хозяин. Скупщик никуда не денется" },
        { text: "Торг ещё не скоро. Пусть {скупщик} походит — сам цену поднимет" },
      ],
      predlagaet: [
        { text: "Скупщик будет по ледоходу. Сговорим {товар} на осень заранее — к подати серебро будет верное", k: "сговорить заранее" },
        { text: "Отвезти {товар} в ставку самим — там дадут больше", card: "myod_po_svoey_tsene", variant: "везти самим" },
        { text: "Часть отдать сборщице в подать, остальное — скупщику", k: "подать добром, `svyazi.md`, 45.3" },
      ],
      prosit: [
        { text: "Позволь сговорить ряд, хозяин, пока {скупщик} не уехал к соседям" },
        { text: "Скажи, какую цену держать, — а то {скупщик} меня в угол загоняет" },
      ],
    },
  },
  {
    id: "znamenie", name: "Знамение",
    sfera: ["starosta"], sferaText: "староста при часовне; любой, у кого вера заметная или пристрастие «видит знамения»", lyuboy: "любой, у кого вера заметная или пристрастие «видит знамения»",
    porog: [
      u.dolzhnost("zanyata", { net: true, text: "в марке нет жреца" }),
      u.ili(u.mir("pogoda", { text: "мороз" }), u.mir("beda"), u.khozyaystvo("urozhay", { text: "недород" }), u.bylo("sobytie", { text: "колокол треснул в мороз" })),
    ],
    porogText: "в марке нет жреца; мороз, беда, недород — или колокол, что треснул в мороз.",
    anons: ["znamenie", "obeshchal_ot_imeni_seneshalya"], anonsText: "158 «Знамение»; 73 «Обещал от имени Сенешаля».",
    stroki: {
      trevozhitsya: [
        { text: "{примета}. Знамение, хозяин. Без жреца нам весна не в весну" },
        { text: "Бабы шепчутся: {примета}. Ждут беды" },
      ],
      uspokaivaet: [
        { text: "{примета} — так мороз же был. Нечего народ пугать" },
        { text: "Поговорят и забудут. К севу будет не до примет" },
      ],
      predlagaet: [
        { text: "Просить бы жреца у храма — пока деревня сама не попросила", card: "znamenie", variant: "просить жреца" },
        { text: "Позвать всех к часовне, отслужить, как сумеем. Боги услышат", card: "znamenie", variant: "молиться у колокола" },
        { text: "Колокол перелить — и знамению конец", card: "znamenie", variant: "лить колокол" },
      ],
      prosit: [
        { text: "Пошли за жрецом, хозяин, хоть на одну службу" },
        { text: "Скажи людям слово, хозяин. Меня они слушают, да не верят" },
      ],
    },
  },
  {
    id: "zhdut_obeshchannogo", name: "Деревня ждёт обещанного",
    sfera: ["starosta"], sferaText: "староста деревни",
    porog: [u.zheton("srok_blizko", { mesto: "derevnya", text: "жетон перед деревней: срок близко или прошёл" })],
    porogText: "жетон перед деревней — слово Сенешаля или чужое слово от его имени (73) — срок близко или прошёл.",
    anons: ["obeshchal_ot_imeni_seneshalya"], anonsText: "73 «Обещал от имени Сенешаля»; карточка по жетону.",
    stroki: {
      trevozhitsya: [
        { text: "Деревня ждёт: {обещание} — {срок}. Не будет — веры нам не будет" },
        { text: "Люди каждый день спрашивают: а как же {обещание}?" },
      ],
      uspokaivaet: [
        { text: "Ждут, хозяин, да терпят. До срока ещё далеко" },
        { text: "Подождут. Им лишь бы знать, что слово в силе" },
      ],
      predlagaet: [
        { text: "Сказать бы им при всех, что слово в силе, — и ждать будут спокойно" },
        { text: "Не успеваем — так лучше сказать сейчас, чем к сроку" },
      ],
      prosit: [
        { text: "Деревне от твоего имени обещано: {обещание}. Подтверди, хозяин, или поправь, только не молчи", k: "чужое слово" },
        { text: "Моя вина, хозяин: я [обещал|обещала] людям от твоего имени — {обещание}. Не держи зла — только подтверди", k: "своё слово" },
        { text: "Дай им хоть что-то к сроку, хозяин, — пусть видят, что слово помнят" },
      ],
    },
    zametka: "Строку «своё слово» скажет только прямой или тот, у кого «Как на духу»; лукавый промолчит, и обещание Сенешаль найдёт сам — 73 на объезде.",
  },
  {
    id: "sev_na_nosu", name: "Сев на носу",
    sfera: ["starosta"], sferaText: "староста деревни",
    porog: [u.vremya("mesyatsy", { mesyatsy: ["ledokhod", "sev"] }), u.khozyaystvo("ruki", { net: true, text: "руки деревни «впритык», семян или тягла мало" })],
    porogText: "ледоход или сев; руки деревни «впритык», семян или тягла мало.",
    anons: ["kon_k_smotru", "yamy_do_smotra", "snyali_muzhikov_s_yam", "prosit"], anonsText: "150 «Конь к смотру» — мерин пашет; 151 «Ямы до смотра» — мужики; 75 «Сняли мужиков с ям»; 144 «Просит» — семена.",
    stroki: {
      trevozhitsya: [
        { text: "Сев на носу, а семян у {деревни} — на полполя" },
        { text: "Лошадей мало, хозяин. Если ещё и мерина заберут — сев не поднять" },
      ],
      uspokaivaet: [
        { text: "Земля оттаивает дружно — отсеемся вовремя" },
        { text: "Семена есть, руки есть. С севом не подведём" },
      ],
      predlagaet: [
        { text: "Дать семян в долг до осени тем, у кого пусто, — осенью вернут с прибавкой" },
        { text: "До сева мужиков никуда не трогать — ни на ямы, ни на тын" },
        { text: "Пахать толокой, всей деревней, — и вдове вспашем" },
      ],
      prosit: [
        { text: "Дай семян из замка, хозяин, в долг до нови" },
        { text: "Не забирай у нас людей до сева, хозяин. Очень прошу" },
      ],
    },
  },
  {
    id: "likhie_shalyat", name: "Лихие шалят",
    sfera: ["desyatnik", "starosta"], sferaText: "десятник — стража; староста нижней — лихо с дороги",
    porog: [u.likho("stupen", { slovo: "шалят", ot: true, text: "по тому, что знает говорящий, или след лиха в его сфере" })],
    porogText: "лихо не ниже «шалят» по тому, что знает говорящий (`likho.md`, 2 и 6), или след лиха в его сфере.",
    anons: [], anonsText: "карточки лиха 41–50 по ступени; облава — дело «Суд и сход».",
    stroki: {
      trevozhitsya: [
        { text: "Шалят, хозяин. То мешок с мельницы, то дрова с делянки — и всё не найти" },
        { text: "Чужие крутятся по ночам — у перевоза, у корчмы. Не к добру" },
      ],
      uspokaivaet: [
        { text: "Мелочь, хозяин: курица со двора, драка в корчме. Где их нет" },
        { text: "Тихо у нас. Кто балует — тех я знаю" },
      ],
      predlagaet: [
        { text: "Поставить сторожа на ночь — и прекратится" },
        { text: "Взять одного при всех да высечь — другим неповадно будет" },
        { text: "Корчмаря прижать: он знает, кто ворованное берёт" },
      ],
      prosit: [
        { text: "Дай двоих служилых на ночь, хозяин: [сам|сама] я не устерегу" },
        { text: "Разреши судить по-строгому — по-доброму уже не понимают" },
      ],
    },
    zametka: "«Тихо у нас. Кто балует — тех я знаю» — любимая строка «прячет» и «выгораживает»: так говорит и тот, кого лихо прикрывает.",
  },
];

// Рамки голоса (golosa.md, раздел 3): зачин или концовка по манере полюса. k — к каким позициям рамка годится (нет — к любой), krome — к каким не годится;
// tolko — оговорка словами. Рамок 96: у полюса от трёх до шести, и у каждого полюса есть рамка к каждой из четырёх позиций (шесть дописаны по ответу автора, И35а).
export interface VoiceFrame { gde: "zachin" | "kontsovka"; text: string; k?: VoicePos[]; krome?: VoicePos[]; tolko?: string }
export const VOICE_FRAMES: { pole: PoleKey; name: string; manera: string; ramki: VoiceFrame[] }[] = [
  {
    pole: "gordost+", name: "Гордость", manera: "свысока, о роде и чести",
    ramki: [
      { gde: "zachin", text: "Мне ли не знать, хозяин:" },
      { gde: "zachin", text: "Не в моём обычае жаловаться, а скажу:", k: ["trevozhitsya", "prosit"] },
      { gde: "kontsovka", text: "…Честь марки дороже.", krome: ["uspokaivaet"] },
      { gde: "kontsovka", text: "…За своё дело я перед людьми не [краснел|краснела] и не стану." },
    ],
  },
  {
    pole: "gordost-", name: "Смирение", manera: "тихо, с оговорками",
    ramki: [
      { gde: "zachin", text: "Не моего ума дело, хозяин, только…" },
      { gde: "zachin", text: "Прости, хозяин, коли не к месту:" },
      { gde: "kontsovka", text: "…А решать тебе — как скажешь, так и будет." },
      { gde: "kontsovka", text: "…Это я так, к слову.", k: ["trevozhitsya", "uspokaivaet"] },
    ],
  },
  {
    pole: "shchedrost+", name: "Щедрость", manera: "хлебосольно",
    ramki: [
      { gde: "zachin", text: "Ты присядь, хозяин, в ногах правды нет:" },
      { gde: "kontsovka", text: "…Людям дать — не убудет.", k: ["predlagaet", "prosit"] },
      { gde: "kontsovka", text: "…Что отдашь — то твоё.", k: ["predlagaet", "prosit"] },
      { gde: "kontsovka", text: "…Голодный человек — плохой работник." },
    ],
  },
  {
    pole: "shchedrost-", name: "Скупость", manera: "о цене и убытке",
    ramki: [
      { gde: "zachin", text: "[Считал|Считала] я, хозяин, и так и этак:" },
      { gde: "kontsovka", text: "…Покупать не на что.", k: ["trevozhitsya", "predlagaet"] },
      { gde: "kontsovka", text: "…Каждый пуд на счету." },
      { gde: "kontsovka", text: "…Серебро-то не в поле растёт.", k: ["trevozhitsya", "predlagaet"] },
    ],
  },
  {
    pole: "smelost+", name: "Смелость", manera: "коротко, напористо",
    ramki: [
      { gde: "zachin", text: "Чего тянуть:", k: ["predlagaet", "prosit"] },
      { gde: "zachin", text: "Коротко скажу:" },
      { gde: "kontsovka", text: "…Делать надо, а не судить.", k: ["predlagaet", "prosit"] },
      { gde: "kontsovka", text: "…Справимся.", k: ["uspokaivaet", "predlagaet"] },
    ],
  },
  {
    pole: "smelost-", name: "Осторожность", manera: "с оговорками",
    ramki: [
      { gde: "zachin", text: "Я, может, и зря тревожусь, а только:", k: ["trevozhitsya"] },
      { gde: "zachin", text: "Как бы худа не вышло, хозяин:", krome: ["uspokaivaet"] },
      { gde: "kontsovka", text: "…Лучше загодя, чем потом локти кусать.", k: ["predlagaet", "prosit"] },
      { gde: "kontsovka", text: "…Не сглазить бы.", k: ["uspokaivaet"] },
    ],
  },
  {
    pole: "vera+", name: "Вера", manera: "с божьим словом и приметами",
    ramki: [
      { gde: "zachin", text: "Боги видят, хозяин:" },
      { gde: "zachin", text: "Помолясь, скажу:" },
      { gde: "kontsovka", text: "…А там как боги рассудят." },
      { gde: "kontsovka", text: "…Без жреца-то оно всё не так.", k: ["trevozhitsya"], tolko: "только когда в марке нет жреца" },
    ],
  },
  {
    pole: "vera-", name: "Сомнение", manera: "насмешливо о приметах",
    ramki: [
      { gde: "zachin", text: "Без всяких примет скажу:" },
      { gde: "zachin", text: "Бабы сказали бы — знамение, а я скажу проще:", k: ["trevozhitsya", "uspokaivaet"] },
      { gde: "kontsovka", text: "…И никакой тут ворожбы." },
      { gde: "kontsovka", text: "…Боги, может, и слышат, да мешки за нас не потащат.", k: ["predlagaet", "prosit"] },
    ],
  },
  {
    pole: "lyubopytstvo+", name: "Любопытство", manera: "расспрашивает",
    ramki: [
      { gde: "zachin", text: "Я тут [поспрашивал|поспрашивала]:" },
      { gde: "zachin", text: "А вот что любопытно, хозяин:", k: ["trevozhitsya", "uspokaivaet"] },
      { gde: "kontsovka", text: "…Разузнать бы ещё, откуда что идёт.", k: ["trevozhitsya"] },
      { gde: "kontsovka", text: "…А ты сам как мыслишь?" },
    ],
  },
  {
    pole: "lyubopytstvo-", name: "Косность", manera: "«так деды делали»",
    ramki: [
      { gde: "zachin", text: "Испокон веку у нас как было:" },
      { gde: "zachin", text: "По старине если:", k: ["predlagaet"] },
      { gde: "kontsovka", text: "…Так деды делали, и мы так сделаем.", k: ["predlagaet"] },
      { gde: "kontsovka", text: "…Нечего новое выдумывать.", k: ["uspokaivaet", "predlagaet"] },
    ],
  },
  {
    pole: "zhestkost+", name: "Жёсткость", manera: "приказом, угрозой",
    ramki: [
      { gde: "zachin", text: "Тут разговор короткий:", k: ["predlagaet"] },
      { gde: "zachin", text: "Жалеть тут нечего:", k: ["trevozhitsya", "predlagaet"] },
      { gde: "kontsovka", text: "…А кто не согласен — с того и спросим.", k: ["predlagaet"] },
      { gde: "kontsovka", text: "…Распустились люди, хозяин.", k: ["trevozhitsya"] },
      { gde: "kontsovka", text: "…И думать тут нечего.", k: ["prosit"] },
      { gde: "kontsovka", text: "…А кто пикнет — уйму.", k: ["uspokaivaet"] },
    ],
  },
  {
    pole: "zhestkost-", name: "Мягкость", manera: "уговаривает",
    ramki: [
      { gde: "zachin", text: "Ты уж послушай, хозяин:" },
      { gde: "zachin", text: "Не серчай, а подумай:", k: ["predlagaet", "prosit"] },
      { gde: "kontsovka", text: "…Люди ведь, не скотина.", k: ["predlagaet", "prosit"] },
      { gde: "kontsovka", text: "…По-хорошему бы.", k: ["predlagaet"] },
    ],
  },
  {
    pole: "privyazannost+", name: "Привязанность", manera: "о семье",
    ramki: [
      { gde: "zachin", text: "Свои ведь люди, хозяин:" },
      { gde: "kontsovka", text: "…У самого дети — знаю, каково.", k: ["trevozhitsya", "prosit"] },
      { gde: "kontsovka", text: "…Своих в беде не бросают.", k: ["predlagaet", "prosit"] },
    ],
  },
  {
    pole: "privyazannost-", name: "Отстранённость", manera: "сухо",
    ramki: [
      { gde: "zachin", text: "По делу:" },
      { gde: "kontsovka", text: "…Остальное — не моя забота." },
      { gde: "kontsovka", text: "…Решай.", k: ["predlagaet", "prosit"] },
    ],
  },
  {
    pole: "chestolyubie+", name: "Честолюбие", manera: "о должностях",
    ramki: [
      { gde: "zachin", text: "Кому, как не мне, хозяин:", k: ["predlagaet", "prosit"] },
      { gde: "kontsovka", text: "…Дай мне право — сам управлюсь.", k: ["predlagaet", "prosit"] },
      { gde: "kontsovka", text: "…В ставке на такое смотрят." },
      { gde: "kontsovka", text: "…А кто за это отвечать будет — скажи сразу.", k: ["trevozhitsya", "prosit"] },
    ],
  },
  {
    pole: "chestolyubie-", name: "Довольство малым", manera: "манеры в таблице нет — скромно",
    ramki: [
      { gde: "zachin", text: "Мне много не надо, хозяин, а скажу:", k: ["prosit"] },
      { gde: "kontsovka", text: "…А так — живём, и ладно.", k: ["uspokaivaet"] },
      { gde: "kontsovka", text: "…Лишнего не прошу.", k: ["prosit"] },
      { gde: "kontsovka", text: "…Нам бы своё удержать, не до жиру.", k: ["trevozhitsya"] },
      { gde: "zachin", text: "Можно и попроще:", k: ["predlagaet"] },
    ],
  },
  {
    pole: "chestnost+", name: "Прямота", manera: "в глаза",
    ramki: [
      { gde: "zachin", text: "Скажу прямо:" },
      { gde: "zachin", text: "Как есть скажу:" },
      { gde: "kontsovka", text: "…Вот и весь сказ." },
      { gde: "kontsovka", text: "…Хочешь — сердись, а правда такая.", k: ["trevozhitsya"] },
    ],
  },
  {
    pole: "chestnost-", name: "Лукавство", manera: "уклончиво",
    ramki: [
      { gde: "zachin", text: "Тут как посмотреть:" },
      { gde: "zachin", text: "Оно, может, и так, а может, и не так:", k: ["trevozhitsya", "uspokaivaet"] },
      { gde: "kontsovka", text: "…Впрочем, тебе виднее." },
      { gde: "kontsovka", text: "…Я, конечно, ничего не утверждаю.", k: ["trevozhitsya"] },
    ],
  },
  {
    pole: "terpenie+", name: "Терпение", manera: "ровно",
    ramki: [
      { gde: "zachin", text: "Не спеша если:", k: ["predlagaet"] },
      { gde: "kontsovka", text: "…Подождём — увидим.", k: ["uspokaivaet"] },
      { gde: "kontsovka", text: "…Всему свой срок." },
    ],
  },
  {
    pole: "terpenie-", name: "Вспыльчивость", manera: "горячо",
    ramki: [
      { gde: "zachin", text: "Да сколько ж можно, хозяин!", k: ["trevozhitsya", "prosit"] },
      { gde: "zachin", text: "Скажу — не сдержусь:", k: ["trevozhitsya", "predlagaet"] },
      { gde: "kontsovka", text: "…Сил моих нет!", k: ["trevozhitsya", "prosit"] },
      { gde: "kontsovka", text: "…Вот где оно у меня сидит!", k: ["trevozhitsya"] },
      { gde: "zachin", text: "Да чего всполошились-то!", k: ["uspokaivaet"] },
    ],
  },
  {
    pole: "obshchitelnost+", name: "Общительность", manera: "многословно",
    ramki: [
      { gde: "zachin", text: "Вот, хозяин, слушай, как дело было:", k: ["trevozhitsya"] },
      { gde: "kontsovka", text: "…Мне и кум то же говорил, и бабы у колодца.", k: ["trevozhitsya", "uspokaivaet"] },
      { gde: "kontsovka", text: "…Ну да это долгий разговор, после доскажу." },
    ],
  },
  {
    pole: "obshchitelnost-", name: "Замкнутость", manera: "коротко",
    ramki: [
      { gde: "zachin", text: "Раз уж спрашиваешь:" },
      { gde: "zachin", text: "Одно скажу:" },
      { gde: "kontsovka", text: "…Больше нечего." },
    ],
  },
  {
    pole: "poryadok+", name: "Порядок", manera: "по пунктам",
    ramki: [
      { gde: "zachin", text: "По порядку, хозяин:" },
      { gde: "zachin", text: "Перво-наперво:", k: ["predlagaet"] },
      { gde: "kontsovka", text: "…Так по книге и выходит.", k: ["trevozhitsya", "uspokaivaet"] },
      { gde: "kontsovka", text: "…Записать бы это, хозяин.", k: ["predlagaet"] },
    ],
  },
  {
    pole: "poryadok-", name: "Вольность", manera: "с прибаутками",
    ramki: [
      { gde: "zachin", text: "Была не была:", k: ["predlagaet"] },
      { gde: "kontsovka", text: "…Авось да небось — проживём.", k: ["uspokaivaet"] },
      { gde: "kontsovka", text: "…Чему быть, того не миновать.", k: ["trevozhitsya", "uspokaivaet"] },
      { gde: "kontsovka", text: "…Где наша не пропадала!", k: ["predlagaet"] },
      { gde: "kontsovka", text: "…Дай — а там разберёмся!", k: ["prosit"] },
    ],
  },
];

// Вставки пристрастия (golosa.md, раздел 4): концовка вместо рамки, когда пристрастие тронуло тему. delaet — что пристрастие делает с репликой.
export const VOICE_BIAS: { bias: Bias; delaet: string; vstavki: string[]; zametka?: string }[] = [
  { bias: "bez", delaet: "ничего", vstavki: [] },
  { bias: "sgushchaet", delaet: "число — на ступень вверх; позиция чаще «тревожится»", vstavki: ["…И это я ещё не всё сказал.", "…Дальше хуже будет, помяни моё слово."] },
  { bias: "preumenshaet", delaet: "число — на ступень вниз; позиция чаще «успокаивает»", vstavki: ["…Бывало и хуже.", "…Обойдётся."] },
  { bias: "priukrashivaet", delaet: "своё дело — лучше, чем есть", vstavki: ["…Хорошо, я загодя [позаботился|позаботилась].", "…Кабы не я — было бы хуже."] },
  { bias: "pryachet", delaet: "тему, где он решил против права или себе в пользу, не поднимает; поднял — «успокаивает»", vstavki: ["…А в остальном всё ладно."], zametka: "«всё ладно» сверх вопроса само по себе примета" },
  { bias: "vygorazhivaet", delaet: "имена своих и слабых опускает: вместо `{двор}` — «один двор»", vstavki: ["…Имён называть не стану — люди не со зла.", "…Тут никто не виноват, так уж вышло."] },
  { bias: "chernit", delaet: "вину — на соперника", vstavki: ["…А всё оттого, что {соперник} недосмотрел.", "…Спроси лучше, куда {соперник} глядел."] },
  { bias: "znameniya", delaet: "беду объясняет приметой", vstavki: ["…И собаки ночью выли — неспроста.", "…Сорока на тыну третий день стрекочет."] },
];

// Слоты строк (golosa.md, 1.6). Слот в начале предложения пишется с большой буквы; людей из слотов в прошедшем времени строки не называют.
export const VOICE_SLOTS: { slots: string[]; chto: string; primer?: string }[] = [
  { slots: ["деревня", "деревни"], chto: "деревня темы: две формы — именительная и для «у», «в», «мужики …»", primer: "верхняя; верхней" },
  { slots: ["двор"], chto: "глава двора на роли — имя" },
  { slots: ["причина"], chto: "причина ухода короткой фразой (VOICE_REASONS)", primer: "волк третий раз в хлеву" },
  { slots: ["сколько"], chto: "число словом; его двигает пристрастие (VOICE_COUNTS)", primer: "восемь" },
  { slots: ["работа"], chto: "работа из очереди места (svyazi.md, 40.1)", primer: "ямы, тын, сруб" },
  { slots: ["жетон"], chto: "жетон словом, как на дорожке", primer: "люди к смотру; подать" },
  { slots: ["срок"], chto: "когда — обстоятельством", primer: "через две декады; к торгу" },
  { slots: ["сторона"], chto: "кому жетон", primer: "палата; соседи; деревня" },
  { slots: ["скупщик", "староста", "соперник"], chto: "человек на роли — имя" },
  { slots: ["товар"], chto: "добро к торгу", primer: "мёд, воск, шкуры" },
  { slots: ["цена"], chto: "что даёт скупщик", primer: "две с половиной за пуд" },
  { slots: ["примета"], chto: "знамение фразой (VOICE_OMENS)", primer: "колокол на часовне треснул в мороз" },
  { slots: ["обещание"], chto: "что обещано — именем жетона", primer: "жрец к покосу" },
];
// {причина} — по причинам ухода (naselenie.md, 1.2; niti.md, 4.4).
export const VOICE_REASONS: { id: string; prichina: string; fraza: string }[] = [
  { id: "zver", prichina: "зверь", fraza: "волк третий раз в хлеву" },
  { id: "negde_spryatatsya", prichina: "негде спрятаться", fraza: "тына нет, прятаться негде" },
  { id: "golod", prichina: "голод", fraza: "хлеба до нови не хватит" },
  { id: "nepravyy_sud", prichina: "неправый суд", fraza: "говорит, суда у нас не доищешься" },
  { id: "tyazhyolaya_sluzhba", prichina: "тяжёлая служба", fraza: "сына на смотр гонят, а пахать некому" },
  { id: "lgota_vyshla", prichina: "льгота вышла", fraza: "льгота вышла, а платить нечем" },
  { id: "slukh_o_zemle", prichina: "слух о земле", fraza: "слышал, за рекой землю дают даром" },
  { id: "obida", prichina: "обида", fraza: "обиду затаил" },
];
// {примета} — под срез одна: у 158 «Знамение» одна завязка — колокол. Остальные ждут мешка обстоятельств карточки (svyazi.md, 21.8).
export const VOICE_OMENS: { fraza: string; pozzhe?: true }[] = [
  { fraza: "колокол на часовне треснул в мороз" },
  { fraza: "ворон третий день сидит на коньке часовни", pozzhe: true },
  { fraza: "вода в колодце потемнела", pozzhe: true },
  { fraza: "лёд тронулся до срока", pozzhe: true },
  { fraza: "сова кричала над дворами", pozzhe: true },
];
// {сколько} — ступени числа словом (golosa.md, 1.4): «сгущает» — на ступень вверх, «преуменьшает» — вниз. Восемь голов у того, кто сгущает, становятся десятком.
export const VOICE_COUNTS: string[] = ["пара", "три-четыре", "с полдесятка", "восемь", "десяток", "дюжина", "два десятка"];
// До какого числа ступень: два — «пара», до четырёх — «три-четыре» … больше дюжины — «два десятка».
export const VOICE_COUNTS_DO: number[] = [2, 4, 5, 8, 10, 12];

export const voiceTopic = (id: string): VoiceTopic => {
  const t = VOICE_TOPICS.find((x) => x.id === id);
  if (!t) throw new Error(`В мешке голосов нет темы ${id}`);
  return t;
};
// Слоты строки: «{двор} собирается уходить: {причина}» → ["двор", "причина"].
export const voiceSlots = (text: string): string[] => [...text.matchAll(/\{([^}]+)\}/g)].map((m) => m[1]);

// ---------- что нужно движку собрания (И37в) ----------
// О чём говорить, когда у советника созрело несколько тем (golosa.md, 1.2): чужое слово от имени Сенешаля — прежде всего, срочное прежде дальнего,
// беда прежде доброго. Список — от тяжёлой темы к лёгкой; темы, которой в нём нет, — в конце.
export const VOICE_ORDER: string[] = [
  "zhdut_obeshchannogo", "konnykh_menshe", "srok_zhetona", "zver_u_syol", "khleb_vprityk", "seno_konchaetsya", "dvor_ukhodit", "likhie_shalyat", "znamenie",
  "sev_na_nosu", "rabota_zhdyot", "torg_skupshchik",
];
// Тема — беда: о ней тревожатся и её сгущают; остальные — дело и срок.
export const VOICE_BEDY: string[] = ["khleb_vprityk", "seno_konchaetsya", "zver_u_syol", "dvor_ukhodit", "likhie_shalyat", "znamenie", "konnykh_menshe"];
// Особые манеры черт в споре (svyazi.md, 23 и 24.2): меняют не текст, а силу в споре — «не уступает» прибавляет, «уступает» отнимает.
export const SPOR_MANERY: Record<string, 1 | -1> = { porokh: 1, shapku_ne_lomaet: 1, khot_kol_teshi: 1, myagko_stelet: -1, nizhe_travy: -1 };
// Деревня в строке — две формы (golosa.md, 1.6): {деревня} — именительная, {деревни} — для «у», «в», «мужики …».
export const VOICE_DEREVNI: Record<"nizhnyaya" | "verkhnyaya", { im: string; rod: string }> = { nizhnyaya: { im: "нижняя", rod: "нижней" }, verkhnyaya: { im: "верхняя", rod: "верхней" } };
// Наказ, который просится по теме-беде: кому и какой. Его ставит Сенешаль-автомат, когда советник о беде сказал (player.ts).
export const VOICE_NAKAZ: Record<string, string> = { khleb_vprityk: "berech_khleb", zver_u_syol: "zverya_bit", dvor_ukhodit: "dvory_derzhat", likhie_shalyat: "likho_davit" };
// {сторона} — кому жетон, в именительном падеже (golosa.md, 1.6): в списке жетонов «кому» записано в дательном.
export const VOICE_KOMU: Record<string, string> = {
  "палате": "палата", "воеводе": "воевода", "воеводе и палате": "воевода", "палате через сборщицу": "палата", "заимодавцу": "заимодавец", "соседям": "соседи",
  "союзу": "союз", "деревне": "деревня", "обеим деревням": "деревни", "гостю": "гость",
};
