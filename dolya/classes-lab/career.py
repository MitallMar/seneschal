"""Проверка переходов персонажа и запросов на действие. Не разрешает исход боя."""
from dataclasses import dataclass, replace
import json
from pathlib import Path
from model import key, ROOTS, MAGIC, MUNDANE, PAIR

KIT = json.loads(Path(__file__).with_name("kit.json").read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Person:
    folk: str = "человек"
    talent: bool = False
    mark: str = ""
    history: str = ""
    proofs: tuple = ()
    captain: bool = False

    @property
    def profile(self):
        return key(self.history)

    @property
    def may_study_magic(self):
        # Для пробной школы подтверждён только человеческий путь.
        return self.folk == "человек" and self.talent and self.mark != "рассеяние"


def learn(person, aim, case, *, mentor="", debrief=False, practised=False):
    """Один завершённый разбор. case — уникальная освоенная ситуация, не клик."""
    path = person.history
    if len(aim) != 1 or aim not in MUNDANE + MAGIC or not case or case in person.proofs:
        raise ValueError("Нужна новая задача по выбранному умению")
    if path.count(aim) >= 2:
        raise ValueError("Уже пройдены обе ступени")
    if aim in MAGIC and not person.may_study_magic:
        raise ValueError("Нет доступа к пробной школе")
    if not path and aim not in ROOTS:
        raise ValueError("Сначала исходная служба")
    if len(path) == 1 and aim not in path + PAIR[path] + "D":
        raise ValueError("Нужен другой практикум")
    supervised = mentor.count(aim) > path.count(aim)
    if not practised or not (supervised or (debrief and aim not in MAGIC and aim not in path)):
        raise ValueError("Нужны проба и разбор, для чар или перка нужен наставник")
    return replace(person, history=path + aim, proofs=person.proofs+(case,))


def prepare(person, perk=""):
    """Личные знания сохраняются, для работы в темпе берём одну специальную оснастку."""
    learned = person.profile
    mastered = {s for s in learned if learned.count(s) == 2}
    if not perk and len(mastered) == 1:
        perk = next(iter(mastered))
    if (perk and perk not in mastered) or (not perk and mastered):
        raise ValueError("Выберите одну освоенную специальную подготовку")
    return key("".join(set(learned)) + perk)


def take_command(person, *, led, introduction):
    if person.captain or len(person.history)<2 or not (led and introduction):
        raise ValueError("Нужны опыт поручения и знакомство, переход однократный")
    return replace(person, captain=True)


def reputation(*, returned, paid, kept, rescue, witness, client_knows):
    """Факт воли, расчёт и молва не заменяют друг друга."""
    return dict(word=("рекомендуют" if returned and paid else "расспрашивают") if witness else "не знают",
                partner=("помнит помощь" if rescue else "нет записи") if witness else "нет записи",
                client=("исполнено" if kept else "претензия") if client_knows else "не знает")


def offer(*, available, word, referred=False):
    return available and (referred or word == "рекомендуют")


def dispatch(action, skills, facts, *, free=0, automatic=False, allowed=False, received=False):
    """Условия определяет принимающая игра. Возвращает намерение, сумму и причину отказа."""
    card = KIT["actions"][action]
    if "active" not in facts:
        return None, 0, "inactive"
    if "busy" in facts:
        return None, 0, "busy"
    if automatic and not (allowed and received):
        return None, 0, "order"
    if card.get("skill", "") not in skills:
        return None, 0, "skill"
    for requirement in card["requires"]:
        if requirement not in facts:
            return None, 0, requirement
    cost = card.get("spend", 0)
    if free < cost:
        return None, 0, "reserve"
    return card["intent"], cost, "ready"


def physiology(folk, *, dry_near=False, native=False, dry_self=False):
    if folk not in ("человек","полукровка","Сайвэ","гном","орк","Иссар","тулл"):
        raise ValueError("За пределами местного набора")
    if dry_self and folk != "гном":
        raise ValueError("Сухость здесь относится к гному")
    dry = dry_self or dry_near
    return dict(
        descent=folk!="тулл",
        hand_silent=folk in ("орк","тулл"),
        healing="нет" if dry or folk=="тулл" else "слабо" if folk=="орк" else "проверить запас",
        velis="ослаблен" if dry else "штатно",
        step="своя" if folk=="Иссар" and native else "чужая" if folk=="Иссар" else "общая",
        pull="сильнее" if folk=="Иссар" else "отдельная проверка",
        drained_immune=folk=="орк" or dry_self,
        needs_feed=folk=="Сайвэ",
        discomfort=folk=="Сайвэ" and dry_near,
    )
