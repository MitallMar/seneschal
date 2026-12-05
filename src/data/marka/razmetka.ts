// Разметка колоды под движок месяца (задача И37а2; ответы автора на вопросы И37а — docs/design/srez.md, раздел 13): у каждой карточки знак, у карточки стола — право,
// у дела, которое до конца месяца испортится, — помета «не ждёт». Таблица закрытая: тест сверяет её с колодой — карточка без строки и строка без карточки не пройдут.
import type { DeckCard } from "../deck";
import { cardDecider } from "../deck";
import type { PravoId } from "./ramka";

// Знак — по завязке: доброе — радость, удача, помощь, свадьба, находка, гость с добром; дурное — беда, убыток, ссора, нажим; смешанное — и то и другое, или как решишь.
export type CardZnak = "dobroe" | "durnoe" | "smeshannoe";
export const CARD_ZNAKI: Record<CardZnak, string> = { dobroe: "доброе", durnoe: "дурное", smeshannoe: "смешанное" };
// Почему дело не ждёт (6.4): беда — зверь у дворов, огонь, вода, кровь, болезнь; срок короче месяца — гонец, смотр, торг на носу; человек вот-вот уйдёт или уедет.
export type NeZhdyot = "beda" | "srok" | "ukhodit";
export const NE_ZHDYOT: Record<NeZhdyot, string> = { beda: "беда", srok: "срок короче месяца", ukhodit: "человек вот-вот уйдёт или уедет" };
// pravo — право словаря прав (svyazi.md, 25.1), которое покрывает дело, по предмету карточки; null — ничьё: дело ждёт стола. Покос и межа — право старосты «покосы и межа» (И37а3). Стоит у каждой карточки стола —
// той, где решает Сенешаль или которая поднимается на стол. Спор двух советников, где хозяин права сам в споре, — ничьё: своим правом чужое дело не решают.
// krupnoe — дело крупное само по себе, какой бы вариант ни выбрал советник: при праве «крупное — ко мне» оно ждёт Сенешаля на столе (И37е). Ряд на весь мёд — такое.
// sam — Сенешаль в карточке сам на месте: слушает или сидит с людьми. Такая карточка встаёт только там, где Сенешаль, и на стол не ложится: не взял — прошло мимо (И37е).
// bezNego — что вышло без него: вариант (номер с единицы), который случается сам, роль того, кто его делает, и слово для записи: чашу поднял староста.
// slovo — в завязке роль при всех называет взять чужое добро (И37ж; ответ автора по И37е, 2): кто говорит и чьё добро — «у старосты мерин без дела стоит».
export interface CardMark {
  znak: CardZnak; pravo?: PravoId | null; neZhdyot?: NeZhdyot; krupnoe?: true; sam?: true; bezNego?: { variant: number; rol: string; text: string };
  slovo?: { govorit: string; chyo: string; chto: string };
  zhdal?: string; // слот того, кто ждёт Сенешаля с разговором: дело дождалось его на столе — малая память «ждал» (И37ж; мера — marka.pamyatZhdal)
}
export const ZHDAL = "ждал";
export const RAZMETKA: Record<string, CardMark> = {
  mezha_do_sukhoy_beryozy: { znak: "durnoe", pravo: "pokosy" }, // 1 «Межа «до сухой берёзы»»
  kosyat_pod_ruku: { znak: "durnoe", pravo: "pokosy" }, // 2 «Косят «под руку»»
  klin_za_pud_myoda: { znak: "smeshannoe", pravo: "pokosy" }, // 3 «Клин за пуд мёда»
  pomol_ispolu_na_zalome: { znak: "durnoe" }, // 4 «Помол исполу на заломе»
  dopakhat_polosu_vdovy: { znak: "smeshannoe", pravo: "sud" }, // 5 «Допахать полосу вдовы»
  chuzhie_v_izbe: { znak: "durnoe", pravo: "sud" }, // 6 «Чужие в избе»
  ushyol_do_vesny: { znak: "durnoe", neZhdyot: "ukhodit" }, // 7 ««Ушёл до весны»»
  vtorye_synovya_bez_otpuska: { znak: "smeshannoe", pravo: "priyom", neZhdyot: "ukhodit" }, // 8 «Вторые сыновья без отпуска»
  poselenets_ukhodit_do_sroka: { znak: "durnoe", neZhdyot: "ukhodit" }, // 9 «Поселенец уходит до срока»
  pustye_marki_prodayut_grafam: { znak: "durnoe", pravo: null, neZhdyot: "ukhodit" }, // 10 ««Пустые марки продают графам»»
  dobro_broshennykh_dvorov: { znak: "durnoe" }, // 11 «Добро брошенных дворов»
  vy_ukhodite_my_sadimsya: { znak: "smeshannoe", pravo: "priyom" }, // 12 ««Вы уходите — мы садимся»»
  sledy_na_ldu: { znak: "durnoe" }, // 13 «Следы на льду»
  ushastaya_na_vyshku: { znak: "smeshannoe" }, // 14 ««Ушастая» на вышку»
  chya_golova: { znak: "smeshannoe" }, // 15 «Чья голова»
  ukho_snova: { znak: "durnoe" }, // 16 «Ухо снова»
  staya_idyot_na_derevnyu: { znak: "durnoe", pravo: "kromka", neZhdyot: "beda" }, // 17 «Стая идёт на деревню»
  sheptat_lesu: { znak: "durnoe" }, // 18 ««Шептать лесу»»
  pyan_v_dozore: { znak: "durnoe" }, // 19 «Пьян в дозоре»
  pokhoronit_po_staromu: { znak: "durnoe", pravo: "sud" }, // 20 «Похоронить по-старому»
  melnichikha_pri_kotoroy_bog_otvechaet: { znak: "smeshannoe" }, // 21 «Мельничиха, при которой бог отвечает»
  knigi_po_slukhu: { znak: "durnoe" }, // 22 «Книги «по слуху»»
  desyatyy_snop: { znak: "durnoe", pravo: null }, // 23 «Десятый сноп»
  gde_zhech_myortvykh: { znak: "durnoe" }, // 24 «Где жечь мёртвых»
  drova_v_dolg: { znak: "durnoe" }, // 25 «Дрова в долг»
  dve_knigi_skupshchika: { znak: "durnoe" }, // 26 «Две книги скупщика»
  seno_palaty: { znak: "durnoe", pravo: "prodazha" }, // 27 «Сено палаты»
  plata_s_vdovyey_telezhki: { znak: "durnoe" }, // 28 «Плата с вдовьей тележки»
  utonul_v_obkhod: { znak: "durnoe", pravo: "traty" }, // 29 «Утонул в обход»
  sol_po_vadelinskoy_tsene: { znak: "smeshannoe" }, // 30 «Соль по ваделинской цене»
  pridanoe_nazad: { znak: "durnoe", pravo: "sud" }, // 31 «Приданое назад»
  mechenyy_zhenikh: { znak: "durnoe" }, // 32 «Меченый жених»
  otets_zovyot_k_torgu: { znak: "smeshannoe", neZhdyot: "ukhodit" }, // 33 «Отец зовёт к торгу»
  povitukha_ne_doedet: { znak: "durnoe", neZhdyot: "beda" }, // 34 «Повитуха не доедет»
  smotr_metki: { znak: "smeshannoe" }, // 35 «Смотр метки»
  izba_starika: { znak: "durnoe", pravo: "sud" }, // 36 «Изба старика»
  meshki_s_melnitsy: { znak: "durnoe" }, // 37 «Мешки с мельницы»
  gramota_kotoroy_nikto_ne_chital: { znak: "durnoe", pravo: "sud" }, // 38 «Грамота, которой никто не читал»
  srok_vyshel: { znak: "durnoe" }, // 39 «Срок вышел»
  sosed_ushyol_perezhdat: { znak: "smeshannoe", pravo: null }, // 40 «Сосед ушёл «переждать»»
  sveli_koney_u_perevoza: { znak: "durnoe", pravo: null }, // 41 «Свели коней у перевоза»
  pesok_vmesto_soli: { znak: "durnoe", pravo: "traty" }, // 42 «Песок вместо соли»
  beglyy_prositsya_na_voz: { znak: "durnoe", pravo: "priyom", neZhdyot: "srok" }, // 43 «Беглый просится на воз»
  skupshchik_prosit_mesto_u_perevoza: { znak: "smeshannoe", pravo: "ryady" }, // 44 «Скупщик просит место у перевоза»
  zaimodavets_na_osennem_torge: { znak: "durnoe", pravo: "traty", neZhdyot: "srok" }, // 45 «Заимодавец на осеннем торге»
  oblava_v_korchme_a_tam_pusto: { znak: "durnoe", pravo: null }, // 46 «Облава в корчме, а там пусто»
  izba_do_razbora: { znak: "durnoe", pravo: "priyom" }, // 47 «Изба «до разбора»»
  dolya: { znak: "durnoe", pravo: null, neZhdyot: "srok" }, // 48 «Доля»
  vozhak_u_ostrozhka: { znak: "smeshannoe", pravo: "ryady", neZhdyot: "ukhodit" }, // 49 «Вожак у острожка»
  pripiska: { znak: "durnoe", pravo: null, neZhdyot: "srok" }, // 50 «Приписка»
  lodku_perevozchiku: { znak: "smeshannoe", pravo: "traty" }, // 51 «Лодку перевозчику»
  polmedyaka_na_storozhu: { znak: "durnoe", pravo: "traty", neZhdyot: "srok" }, // 52 «Полмедяка на сторожу»
  svoy_oboz_za_solyu: { znak: "smeshannoe", pravo: "traty" }, // 53 «Свой обоз за солью»
  myod_po_svoey_tsene: { znak: "durnoe", pravo: "prodazha", neZhdyot: "srok" }, // 54 «Мёд по своей цене»
  nochnoy_krug: { znak: "durnoe", pravo: null, neZhdyot: "beda" }, // 55 «Ночной круг»
  gostinyy_dvor_u_perevoza: { znak: "smeshannoe", pravo: "ryady" }, // 56 «Гостиный двор у перевоза»
  voda_pribyla: { znak: "durnoe", pravo: null, neZhdyot: "beda" }, // 57 «Вода прибыла»
  chuzhoe_pismo_v_sumke: { znak: "durnoe", pravo: null, neZhdyot: "srok" }, // 58 «Чужое письмо в сумке»
  tyn_v_pokos: { znak: "durnoe", pravo: null, neZhdyot: "srok" }, // 59 «Тын в покос»
  seno_za_golovy: { znak: "smeshannoe" }, // 60 «Сено за головы»
  kniga_protiv_zakroma: { znak: "durnoe", pravo: null }, // 61 «Книга против закрома»
  sbor_na_poryadok: { znak: "durnoe", pravo: null }, // 62 «Сбор «на порядок»»
  sena_sluzhilym_ne_dam: { znak: "durnoe", pravo: "vydacha", neZhdyot: "srok" }, // 63 «Сена служилым не дам»
  komu_kromka: { znak: "durnoe", pravo: null }, // 64 «Кому кромка»
  chya_delyanka: { znak: "durnoe" }, // 65 «Чья делянка»
  ochered_k_zhernovam: { znak: "durnoe", pravo: null, neZhdyot: "srok" }, // 66 «Очередь к жерновам»
  soglasilsya_na_sovete: { znak: "durnoe", pravo: null }, // 67 «Согласился на совете»
  mesto_u_stola: { znak: "durnoe", pravo: null }, // 68 «Место у стола»
  vtoroy_pomoshchnik: { znak: "smeshannoe", pravo: null }, // 69 «Второй помощник»
  slyog_pered_torgom: { znak: "durnoe", pravo: null, neZhdyot: "beda" }, // 70 «Слёг перед торгом»
  kogo_na_smotr: { znak: "smeshannoe", pravo: null, neZhdyot: "srok" }, // 71 «Кого на смотр»
  tiun_nad_starostami: { znak: "smeshannoe", pravo: null }, // 72 «Тиун над старостами»
  obeshchal_ot_imeni_seneshalya: { znak: "smeshannoe", pravo: null }, // 73 «Обещал от имени Сенешаля»
  dva_doklada: { znak: "durnoe", pravo: null, neZhdyot: "beda" }, // 74 «Два доклада»
  snyali_muzhikov_s_yam: { znak: "durnoe", neZhdyot: "srok" }, // 75 «Сняли мужиков с ям»
  skupshchik_nochuet_u: { znak: "durnoe" }, // 76 «Скупщик ночует у…»
  nedostacha_na_myshey: { znak: "durnoe", pravo: null }, // 77 «Недостача на мышей»
  brat_s_pustoy_telegoy: { znak: "durnoe", pravo: null }, // 78 «Брат с пустой телегой»
  ne_khvataet_k_podati: { znak: "durnoe", pravo: null, neZhdyot: "srok" }, // 79 «Не хватает к подати»
  kto_to_znaet: { znak: "durnoe", pravo: null }, // 80 «Кто-то знает»
  s_gorya: { znak: "durnoe" }, // 81 «С горя»
  tretiy_den_ne_vykhodit: { znak: "durnoe", pravo: null }, // 82 «Третий день не выходит»
  prospal_ogni: { znak: "durnoe", pravo: "sluzhba" }, // 83 «Проспал огни»
  propil_dolyu: { znak: "durnoe", pravo: null }, // 84 «Пропил долю»
  vykhodila_ranenogo: { znak: "dobroe" }, // 85 «Выходила раненого»
  otluchki_po_vecheram: { znak: "durnoe", pravo: null }, // 86 «Отлучки по вечерам»
  sergi_ne_po_zhalovanyu: { znak: "durnoe", pravo: null }, // 87 «Серьги не по жалованью»
  prosit_dvor_pod_svadbu: { znak: "dobroe", pravo: null }, // 88 «Просит двор под свадьбу»
  muzh_vernulsya_ranshe: { znak: "durnoe", pravo: "sud", neZhdyot: "beda" }, // 89 «Муж вернулся раньше»
  ukhodit_kogda_priezzhayut_iz_stavki: { znak: "durnoe", pravo: null }, // 90 «Уходит, когда приезжают из ставки»
  staryy_tovarishch_u_perevoza: { znak: "durnoe", pravo: null, neZhdyot: "ukhodit" }, // 91 «Старый товарищ у перевоза»
  khram_trebuet_vydat: { znak: "durnoe", pravo: null, neZhdyot: "ukhodit" }, // 92 «Храм требует выдать»
  vypravka_ne_muzhitskaya: { znak: "smeshannoe", pravo: null }, // 93 «Выправка не мужицкая»
  rasskazy_o_rzhavtse: { znak: "dobroe", pravo: null, sam: true }, // 94 «Рассказы о Ржавце»
  kniga_protiv_dela: { znak: "durnoe", pravo: "otpiski", neZhdyot: "srok" }, // 95 «Книга против дела»
  podvody_sena_ostrozhku: { znak: "durnoe", pravo: "vydacha" }, // 96 «Подводы сена острожку»
  pishi_ukhodyashchikh: { znak: "durnoe", pravo: "otpiski" }, // 97 «Пиши уходящих»
  rassprosy_na_torgu: { znak: "durnoe" }, // 98 «Расспросы на торгу»
  ishchut_kto_napishet: { znak: "durnoe" }, // 99 «Ищут, кто напишет»
  podyachiy_v_pomoshch: { znak: "durnoe", pravo: null }, // 100 «Подьячий в помощь»
  otsrochka_u_sborshchitsy: { znak: "smeshannoe", pravo: null, neZhdyot: "srok" }, // 101 «Отсрочка у сборщицы»
  milost_po_nuzhde: { znak: "dobroe", pravo: null }, // 102 «Милость по нужде»
  smotr_po_ledokhodu: { znak: "smeshannoe", pravo: "sluzhba", neZhdyot: "srok" }, // 103 «Смотр по ледоходу»
  sluzhilykh_na_dorogu: { znak: "durnoe", pravo: "sluzhba" }, // 104 «Служилых на дорогу»
  revizor: { znak: "durnoe", pravo: null, neZhdyot: "srok" }, // 105 «Ревизор»
  penya_i_vygovor: { znak: "durnoe", pravo: null }, // 106 «Пеня и выговор»
  poit_sluzhilykh: { znak: "durnoe" }, // 107 «Поить служилых»
  pismo_v_palatu: { znak: "durnoe" }, // 108 «Письмо в палату»
  dary_pistsam: { znak: "durnoe" }, // 109 «Дары писцам»
  skupit_dolgi: { znak: "durnoe" }, // 110 «Скупить долги»
  kormit_likho: { znak: "durnoe" }, // 111 «Кормить лихо»
  priezzhiy_igrok: { znak: "durnoe" }, // 112 «Приезжий игрок»
  pustit_slukh: { znak: "durnoe" }, // 113 «Пустить слух»
  nayti_obizhennogo: { znak: "durnoe" }, // 114 «Найти обиженного»
  podderzhat_togo_kto_metit: { znak: "durnoe" }, // 115 «Поддержать того, кто метит»
  smanit_dvor: { znak: "durnoe", pravo: null, neZhdyot: "ukhodit" }, // 116 «Сманить двор»
  lovushka_s_doley: { znak: "durnoe" }, // 117 «Ловушка с долей»
  sosed_v_gostyakh: { znak: "durnoe", pravo: null, neZhdyot: "ukhodit" }, // 118 «Сосед в гостях»
  prigovor_goda: { znak: "smeshannoe" }, // 119 «Приговор года»
  glavnyy_khod_ratshi: { znak: "smeshannoe" }, // 120 «Главный ход Ратши»
  schyot_dvorov_na_meste: { znak: "smeshannoe" }, // 121 «Счёт дворов на месте»
  novoe_tryokhletye_voevody: { znak: "smeshannoe" }, // 122 «Новое трёхлетье воеводы»
  pyataya_zima: { znak: "smeshannoe", pravo: "traty" }, // 123 «Пятая зима»
  rebyonka_ne_vidno: { znak: "durnoe", pravo: null }, // 124 «Ребёнка не видно»
  zhmuritsya_na_solntse: { znak: "durnoe", pravo: "sluzhba" }, // 125 «Жмурится на солнце»
  sosedka_kositsya: { znak: "durnoe", pravo: null }, // 126 «Соседка косится»
  zveri_idut_na_ego_slukh: { znak: "smeshannoe", pravo: null, neZhdyot: "beda" }, // 127 «Звери идут на его слух»
  vypiska_dlya_svatov: { znak: "durnoe", pravo: null }, // 128 «Выписка для сватов»
  chto_pisat_v_knige: { znak: "durnoe", pravo: "otpiski" }, // 129 «Что писать в книге»
  shkola_zovyot: { znak: "smeshannoe", pravo: null, neZhdyot: "ukhodit" }, // 130 «Школа зовёт»
  chuyku_valit_bilo: { znak: "durnoe", pravo: null }, // 131 «Чуйку валит било»
  kleymyonoy_nazvali: { znak: "durnoe", pravo: "sud" }, // 132 ««Клеймёной» назвали»
  mechenaya_v_storozha: { znak: "smeshannoe" }, // 133 «Меченая в сторожа»
  kniga_k_khramu: { znak: "durnoe", pravo: null }, // 134 «Книга к храму»
  polmonety_iz_mostovogo_sbora: { znak: "durnoe", pravo: "otpiski" }, // 135 «Полмонеты из мостового сбора»
  gat_soyuza: { znak: "smeshannoe", pravo: "naryad" }, // 136 «Гать союза»
  podmoga_po_ognyam: { znak: "durnoe", pravo: "sluzhba", neZhdyot: "beda" }, // 137 «Подмога по огням»
  svadba_cherez_mezhu: { znak: "dobroe", pravo: "priyom" }, // 138 «Свадьба через межу»
  smanili_poselentsev: { znak: "durnoe", pravo: "priyom", neZhdyot: "ukhodit" }, // 139 «Сманили поселенцев»
  draka_na_mezhe: { znak: "durnoe", pravo: "pokosy", neZhdyot: "beda" }, // 140 «Драка на меже»
  sezd_soyuza_u_khrama: { znak: "smeshannoe", pravo: null }, // 141 «Съезд союза у храма»
  sukhostoy_prosit_khleba: { znak: "durnoe", pravo: "vydacha", neZhdyot: "beda" }, // 142 «Сухостой просит хлеба»
  zhrets_soyuza_na_pyat_marok: { znak: "smeshannoe", pravo: null }, // 143 «Жрец союза на пять марок»
  prosit: { znak: "smeshannoe", pravo: null }, // 144 «Просит»
  po_sledu: { znak: "smeshannoe", pravo: null }, // 145 «По следу»
  svoi_ushi: { znak: "smeshannoe", pravo: null }, // 146 «Свои уши»
  vecherom_posle_soveta: { znak: "smeshannoe", pravo: null, zhdal: "советник" }, // 147 «Вечером после совета»
  posidet_s_lyudmi: { znak: "dobroe", pravo: null, sam: true }, // 148 «Посидеть с людьми»
  obozniki_v_korchme: { znak: "smeshannoe", pravo: null, neZhdyot: "srok", sam: true }, // 149 «Обозники в корчме»
  // 150 «Конь к смотру»: десятник в завязке при всех называет мерина старосты
  kon_k_smotru: { znak: "durnoe", pravo: null, neZhdyot: "srok", slovo: { govorit: "десятник", chyo: "староста", chto: "[десятник:хотел|хотела] забрать мерина к смотру" } },
  yamy_do_smotra: { znak: "durnoe", pravo: null, neZhdyot: "srok" }, // 151 «Ямы до смотра»
  payok_chelyadi: { znak: "durnoe", pravo: "vydacha" }, // 152 «Паёк челяди»
  chyornyy_den: { znak: "durnoe" }, // 153 «Чёрный день»
  ryad_na_podpis: { znak: "smeshannoe", pravo: "ryady", krupnoe: true }, // 154 «Ряд на подпись»
  kon_zakhromal: { znak: "durnoe", pravo: "sluzhba", neZhdyot: "srok" }, // 155 «Конь захромал»
  sluzhilyy_otstal: { znak: "durnoe", pravo: "sluzhba", neZhdyot: "srok" }, // 156 «Служилый отстал»
  sosedi_meryayutsya_lyudmi: { znak: "durnoe", pravo: null }, // 157 «Соседи меряются людьми»
  znamenie: { znak: "smeshannoe" }, // 158 «Знамение»
  posazhennyy_otets: { znak: "dobroe", pravo: null }, // 159 «Посаженный отец»
  chasha_za_soyuz: { znak: "dobroe", pravo: null, neZhdyot: "srok", sam: true, bezNego: { variant: 2, rol: "староста", text: "чашу [староста:поднял|подняла] {староста} — заслуга [староста:ему|ей]" } }, // 160 «Чаша за союз»
  // 161: пришлые не срочные — у них срок, «ждут до конца сева» (И37е): не взял в окне — дело ждёт стола до конца волны
  u_okolitsy: { znak: "dobroe", pravo: "priyom" }, // 161 «У околицы»
  noch_ottepeli: { znak: "durnoe", neZhdyot: "beda" }, // 162 «Ночь оттепели»
  pravka_chernilami: { znak: "durnoe", pravo: null }, // 163 «Правка чернилами»
  les_po_vode: { znak: "dobroe", pravo: "naryad", neZhdyot: "srok" }, // 164 «Лес по воде»
  vytashchil_iz_polyni: { znak: "dobroe", pravo: "traty" }, // 165 «Вытащил из полыньи»
  zhernov_iz_ila: { znak: "dobroe", pravo: "traty" }, // 166 «Жернов из ила»
  svaty_iz_nizhney: { znak: "dobroe", pravo: null }, // 167 «Сваты из нижней»
  vernulsya_s_remeslom: { znak: "dobroe", pravo: "priyom" }, // 168 «Вернулся с ремеслом»
  vsem_mirom: { znak: "dobroe", pravo: "naryad" }, // 169 «Всем миром»
  artel_v_korchme: { znak: "dobroe", pravo: "traty", neZhdyot: "ukhodit" }, // 170 «Артель в корчме»
  gosti_s_opushki: { znak: "dobroe", pravo: "prodazha", neZhdyot: "ukhodit" }, // 171 «Гости с опушки»
  dvoynya: { znak: "dobroe", pravo: "vydacha" }, // 172 «Двойня»
  obruch_na_kolokol: { znak: "dobroe", pravo: "traty" }, // 173 «Обруч на колокол»
  sluzhka_prosit_knigu: { znak: "dobroe", pravo: "traty" }, // 174 «Служка просит книгу»
  pismo_ot_prezhnego_vospitannika: { znak: "dobroe", pravo: null }, // 175 «Письмо от прежнего воспитанника»
  k_lovchemu_v_uchenie: { znak: "dobroe", pravo: "sud" }, // 176 «К ловчему в учение»
  trava_v_poyas: { znak: "dobroe", pravo: "vydacha", neZhdyot: "srok" }, // 177 «Трава в пояс»
  seno_do_travy: { znak: "durnoe", pravo: "vydacha", neZhdyot: "srok" }, // 178 «Сена до травы не хватит»: к концу месяца сено съедят
};
// Второе право (И37в2; ответ автора на вопрос И37в, 1): вариант трогает то, что по рамке за другим советником, — продажу запаса, выдачу из него, наряд мужиков,
// служилых, приём. Карточки — те, где решают советники по ролям; ключ — номер варианта с единицы. Советник, чей вариант задел чужое право, на собрании спрашивает
// позволения; хозяин этого права о своём не спрашивает. Трата серебра сюда не идёт: право трат и так действует у каждой карточки (крупная — вопрос).
export const PRAVO2: Record<string, Partial<Record<number, PravoId>>> = {
  ushyol_do_vesny: { 3: "vydacha" }, // 7, писарь: «Уговорить остаться: семена в долг до сева»
  izba_do_razbora: { 1: "priyom" }, // 47, староста: «Оставить на льготу и записать двором»
  tyn_v_pokos: { 1: "naryad" }, // 59, десятник: «Десятник берёт людей силой»
  seno_za_golovy: { 4: "prodazha" }, // 60, ловчий: «Продать сено острожку самим»
  sena_sluzhilym_ne_dam: { 2: "vydacha" }, // 63, староста и десятник: «Дать сено из замкового стога»
  kogo_na_smotr: { 3: "vydacha" }, // 71, десятник и староста: «Батрака, но с конём и оружием из замка»
  skupshchik_nochuet_u: { 1: "prodazha", 2: "prodazha" }, // 76, писарь и староста: «Согласиться», «Согласиться наполовину и показать ряд Сенешалю»
  smanit_dvor: { 1: "priyom" }, // 116, староста: «Перебить льготой»
  podmoga_po_ognyam: { 4: "naryad" }, // 137, десятник: «Поднять мужиков с рогатинами»
  kon_k_smotru: { 1: "naryad", 2: "naryad" }, // 150, десятник: «Взять мерина у старосты», «Занять коня у соседа» — подмога мужиками на покосе
  yamy_do_smotra: { 1: "sluzhba", 3: "naryad" }, // 151, ловчий: «Рыть сейчас служилыми»; ловчий и десятник: «Рыть мужиками деревни»
  noch_ottepeli: { 3: "sluzhba" }, // 162, ловчий: «Звать служилых»
};
// Второе право варианта: i — номер варианта с нуля.
export const vtoroePravo = (c: DeckCard, i: number): PravoId | null => PRAVO2[c.id]?.[i + 1] ?? null;
const mark = (c: DeckCard): CardMark => {
  const x = RAZMETKA[c.id];
  if (!x) throw new Error(`В разметке колоды нет карточки ${c.id}`);
  return x;
};
// Карточка стола: решает Сенешаль или дело поднимается на стол — у такой размечено право.
export const kartochkaStola = (c: DeckCard): boolean => c.variants.length > 0 && (cardDecider(c).kto === "seneschal" || c.rises === "stol" || c.level === "stol");
export const znakKartochki = (c: DeckCard): CardZnak => mark(c).znak;
export const pravoKartochki = (c: DeckCard): PravoId | null => mark(c).pravo ?? null;
export const neZhdyot = (c: DeckCard): NeZhdyot | undefined => mark(c).neZhdyot;
export const samNaMeste = (c: DeckCard): boolean => !!mark(c).sam;
export const bezNego = (c: DeckCard): CardMark["bezNego"] => mark(c).bezNego;
export const slovoPriVsekh = (c: DeckCard): CardMark["slovo"] => mark(c).slovo;
