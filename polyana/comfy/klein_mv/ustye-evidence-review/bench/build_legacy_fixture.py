#!/usr/bin/env python3
"""Build the reproducible, provenance-preserving fixture for the open training set.

The fixture is a *learning-set* fixture.  Reference grades are copied only into
``reference``; the controller receives only ``spec`` and ``evidence``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def ck(cid, view, kind, op, expected, *, label_ru, question_en,
       severity="blocking", change_class="local", priority=3,
       missing_policy="ask", source_quote="", fix_en="", gap_remedy="recheck",
       camera_hint=""):
    d = {
        "id": cid, "view": view, "kind": kind, "op": op,
        "expected": expected, "label_ru": label_ru,
        "question_en": question_en, "severity": severity,
        "change_class": change_class, "priority": priority,
        "missing_policy": missing_policy, "source_quote": source_quote,
        "gap_remedy": gap_remedy,
    }
    if fix_en:
        d["fix_en"] = fix_en
    if camera_hint:
        d["camera_hint"] = camera_hint
    return d


def cl(cid, observed, quote, *, strength="direct", visibility="visible"):
    return {"check_id": cid, "observed": observed, "quote": quote,
            "strength": strength, "visibility": visibility}


def spec(case_id, title, checks, *, preserve_en="", rebuild_brief_en=""):
    d = {"schema": "ustye.spec.v1", "case_id": case_id, "title": title,
         "checks": checks}
    if preserve_en:
        d["preserve_en"] = preserve_en
    if rebuild_brief_en:
        d["rebuild_brief_en"] = rebuild_brief_en
    return d


def evidence(case_id, observations, claims_by_view):
    return {
        "schema": "ustye.evidence.v1", "case_id": case_id,
        "mode": "text_only", "sources": ["molmo_text"],
        "views": {
            v: {"text": observations[v], "claims": claims_by_view.get(v, [])}
            for v in ("F", "L", "B", "R")
        },
    }


def five_cases(training):
    by_id = {x["assignment"]["id"]: x for x in training["five"]}
    out = []

    x = by_id["tag"]
    checks = [
        ck("F.cut_count", "F", "count", "eq", 3,
           label_ru="ровно три косые зарубки на лице",
           question_en="How many separate oblique tally cuts are visible on the front face?",
           priority=1, missing_policy="ask",
           source_quote="Лицо — три косые зарубки и одно отверстие сверху.",
           fix_en="Replace the single long diagonal groove with exactly three separate short oblique tally cuts across the front face."),
        ck("F.hole_count", "F", "count", "eq", 1,
           label_ru="одно отверстие для подвешивания сверху",
           question_en="How many suspension holes are visible near the top of the front silhouette?",
           priority=2,
           source_quote="Лицо — три косые зарубки и одно отверстие сверху.",
           fix_en="Keep exactly one small suspension hole near the top edge."),
        ck("B.cut_count", "B", "count", "eq", 0,
           label_ru="на обороте нет повторения зарубок",
           question_en="How many tally cuts are visible on the back face? Say zero only if none are visible.",
           priority=1,
           source_quote="Оборот — ... без повторения зарубок.",
           fix_en="Remove every tally cut from the reverse; leave the back plain hammered copper."),
        ck("B.surface_finish", "B", "enum", "in", ["plain_hammered"],
           label_ru="оборот — гладкая кованая медь",
           question_en="Is the back described as plain hammered copper, scratched and dented, or something else?",
           severity="advisory", change_class="local", priority=5,
           missing_policy="note", source_quote="Its reverse is plain hammered copper",
           fix_en="Keep the reverse plain hammered copper without added scratches or dents."),
        ck("F.silhouette", "F", "enum", "eq", "pentagonal_with_clipped_corners",
           label_ru="силуэт — пятиугольный жетон со срезанными верхними углами",
           question_en="What polygon is the overall silhouette, including any clipped upper corners?",
           severity="advisory", change_class="silhouette", priority=5,
           missing_policy="note", source_quote="single thick pentagonal copper expedition token with clipped upper corners"),
        ck("L.thickness_bevel", "L", "bool", "is", True,
           label_ru="профиль — равномерная толщина пластины и скошенная кромка",
           question_en="Does the side view show a plate of even thickness with a beveled edge?",
           change_class="depth", priority=3, missing_policy="note",
           source_quote="Профиль — равномерная толщина медной пластины и скошенная кромка."),
        ck("R.thickness_bevel", "R", "bool", "is", True,
           label_ru="обратный профиль — равномерная толщина пластины и скошенная кромка",
           question_en="Does the opposite side view show a plate of even thickness with a beveled edge?",
           change_class="depth", priority=3, missing_policy="note",
           source_quote="Профиль — равномерная толщина медной пластины и скошенная кромка."),
    ]
    claims = {
        "F": [
            cl("F.cut_count", 1, "It has a diagonal groove across its face."),
            cl("F.hole_count", 1, "with a hole at the top for hanging"),
            cl("F.silhouette", "hexagonal", "The object is a hexagonal metal piece"),
        ],
        "B": [
            cl("B.cut_count", 0, "There are no visible fasteners or additional markings."),
            cl("B.surface_finish", "scratched_dented", "The plate is scratched and dented, with visible wear."),
        ],
    }
    out.append((x, spec("tag", x["assignment"]["name"], checks,
                        preserve_en="the aged copper, green patina near the bottom, bevel, single suspension hole and plain hammered back",
                        rebuild_brief_en="Regenerate the complete F/L/B/R view set from the original artist brief. Keep the pentagonal clipped-corner copper token, exactly one suspension hole, exactly three oblique cuts only on the front, plain hammered back with green patina along the lower edge, and a thin even beveled plate in both profiles."),
                     evidence("tag", x["observations"], claims)))

    x = by_id["prong"]
    checks = [
        ck("F.branch_count", "F", "count", "eq", 2,
           label_ru="две ветви кристалла",
           question_en="How many crystal branches rise from the common base?",
           change_class="topology", priority=3,
           source_quote="Two thick angular smoky teal branches rise from a common base"),
        ck("F.open_gap", "F", "bool", "is", True,
           label_ru="между ветвями открытый промежуток",
           question_en="Is there an open gap between the two branches?",
           change_class="topology", priority=3,
           source_quote="две ветви с открытым промежутком"),
        ck("F.left_taller", "F", "enum", "eq", "left",
           label_ru="левая ветвь выше правой",
           question_en="Which branch is taller in the front view: viewer-left, viewer-right, equal, or unclear?",
           change_class="topology", priority=4, missing_policy="note",
           source_quote="the left branch slightly taller", gap_remedy="recheck"),
        ck("F.front_vein_count", "F", "count", "eq", 1,
           label_ru="одна светлая диагональная жила на лице",
           question_en="How many separate light-colored veins or stripes cross the front crystal branches?",
           priority=1,
           source_quote="A narrow ivory mineral vein crosses the front face diagonally.",
           fix_en="Replace the two separate white stripes with one narrow ivory mineral vein crossing the front face diagonally."),
        ck("L.section_form", "L", "enum", "eq", "faceted_volume_shared_root",
           label_ru="профиль — объёмное гранёное сечение ветвей и общий утолщённый корень",
           question_en="In this view, are the two branches shown as a volumetric faceted section with a shared thickened root, or as flat symmetrical wings/frontal fork?",
           change_class="depth", priority=1,
           source_quote="Профиль — объёмное гранёное сечение ветвей и общий утолщённый корень."),
        ck("R.section_form", "R", "enum", "eq", "faceted_volume_shared_root",
           label_ru="противоположный профиль — объёмное гранёное сечение и общий утолщённый корень",
           question_en="In this opposite view, are the branches a volumetric faceted section with a shared thickened root, or a hollow symmetrical V?",
           change_class="depth", priority=1,
           source_quote="Профиль — объёмное гранёное сечение ветвей и общий утолщённый корень."),
        ck("B.vein_present", "B", "bool", "is", False,
           label_ru="оборот — тёмные грани без светлой жилы",
           question_en="Is any light-colored vein or stripe visible on the back branches?",
           priority=1,
           source_quote="Оборот — тёмные грани без светлой жилы",
           fix_en="Remove the white line from the reverse side of both branches; keep both branches dark teal faceted crystal."),
        ck("B.tall_branch_side", "B", "enum", "eq", "viewer_right",
           label_ru="на обороте высокая ветвь оказывается справа от зрителя",
           question_en="From the viewer's position in the back view, is the taller crystal branch on the left, right, equal, or unclear?",
           change_class="topology", priority=4, missing_policy="note",
           source_quote="Оборот — ... высокая ветвь оказывается справа."),
    ]
    claims = {
        "F": [
            cl("F.branch_count", 2, "Two blue, crystal-like blades form the V"),
            cl("F.open_gap", True, "Two blue, crystal-like blades form the V"),
            cl("F.front_vein_count", 2, "Two blue, crystal-like blades form the V, each with a white stripe."),
        ],
        "L": [
            cl("L.section_form", "flat_symmetric_wings", "Two dark blue, triangular sections extend outward, resembling wings or flaps. ... The silhouette is symmetrical, with the handle and base forming a V-shape."),
        ],
        "R": [
            cl("R.section_form", "hollow_symmetric_v", "Its silhouette forms a V-shape. ... There are two visible openings: one on the right side and another on the left."),
        ],
        "B": [
            cl("B.vein_present", True, "The left blade has a white line running through it."),
        ],
    }
    out.append((x, spec("prong", x["assignment"]["name"], checks,
                        preserve_en="the V-shaped silhouette, exactly two branches, the open gap, the short rope-wrapped brown stem, and the shared root",
                        rebuild_brief_en="Regenerate all views from the original brief. The object is a forked teal crystal with exactly two angular branches and an open V gap, the viewer-left branch taller on the front, one narrow ivory vein only on the front face, plain dark faceted reverse with the tall branch on the viewer's right, volumetric faceted profiles and a thick common woody root."),
                     evidence("prong", x["observations"], claims)))

    x = by_id["pin"]
    checks = [
        ck("F.stud_count", "F", "count", "eq", 2,
           label_ru="две медные заклёпки на лице",
           question_en="How many copper studs or rivet heads are visible on the front face?",
           priority=1,
           source_quote="Лицо — один латунный язычок, две медные заклёпки и сквозные просветы рамки.",
           fix_en="Leave exactly two copper studs, one at each upper corner of the front frame; remove the extra studs."),
        ck("F.tongue_count", "F", "count", "eq", 1,
           label_ru="один латунный язычок на лице",
           question_en="How many brass tongues or central bars are visible on the front?",
           priority=2,
           source_quote="one broad brass tongue extends upward from the lower crossbar into the center",
           fix_en="Keep one broad brass tongue rising from the lower crossbar into the centre of the frame."),
        ck("L.profile_form", "L", "enum", "eq", "shallow_profile_lower_bar_thicker",
           label_ru="профиль — мелкая рамка с чуть выступающим язычком и утолщённой нижней перекладиной",
           question_en="Does this side view show a shallow buckle profile with the tongue protruding slightly and a thicker lower bar, or a deep three-bar cage?",
           change_class="depth", priority=1,
           source_quote="Профиль — язычок слегка выступает вперёд, нижняя перекладина заметно толще рамки."),
        ck("R.profile_form", "R", "enum", "eq", "shallow_profile_lower_bar_thicker",
           label_ru="противоположный профиль — мелкая рамка с чуть выступающим язычком и утолщённой нижней перекладиной",
           question_en="Does this opposite side view show a shallow buckle profile with a slightly protruding tongue and thicker lower bar, or a deep three-bar cage?",
           change_class="depth", priority=1,
           source_quote="Профиль — язычок слегка выступает вперёд, нижняя перекладина заметно толще рамки."),
        ck("B.decorative_heads_absent", "B", "bool", "is", False,
           label_ru="на обороте нет декоративных головок заклёпок",
           question_en="Are any decorative copper or gold fastener heads visible on the flat reverse surface?",
           priority=1,
           source_quote="Оборот — виден цилиндрический шарнир, декоративные медные головки отсутствуют.",
           fix_en="Remove all decorative copper studs and gold-colored fasteners from the reverse; keep only the iron frame and the exposed cylindrical hinge."),
        ck("B.hinge_present", "B", "bool", "is", True,
           label_ru="на обороте виден цилиндрический шарнир",
           question_en="Is a cylindrical hinge clearly visible on the back?",
           priority=2,
           source_quote="Оборот — виден цилиндрический шарнир",
           fix_en="Show one sturdy cylindrical hinge across the back and no decorative fastener heads."),
    ]
    claims = {
        "F": [
            cl("F.stud_count", 5, "It's primarily black with copper-colored rivets at each corner and center."),
            cl("F.tongue_count", 1, "A gold-colored bar runs vertically through the middle."),
        ],
        "L": [
            cl("L.profile_form", "deep_three_bar_cage", "Three horizontal bars connect vertical sides. ... Three silver rivets are visible ... The object has a rectangular silhouette with three openings between the bars."),
        ],
        "R": [
            cl("R.profile_form", "deep_three_bar_cage", "It has three horizontal bars: top black, middle brown, bottom black. ... There are three openings between the horizontal bars."),
        ],
        "B": [
            cl("B.decorative_heads_absent", True, "There are four gold-colored fasteners: one at each corner and one on the left side."),
        ],
    }
    out.append((x, spec("pin", x["assignment"]["name"], checks,
                        preserve_en="the open rounded-rectangular blackened iron frame, one broad brass tongue, exactly two copper studs, and the plain iron reverse with its hinge",
                        rebuild_brief_en="Regenerate the complete view set from the original artist brief. Keep an open rounded-rectangular blackened iron buckle, one broad brass tongue rising from the lower crossbar to the centre, exactly two copper studs at the upper front corners, shallow side profiles with the tongue slightly forward and the lower bar clearly thicker, a plain iron reverse with a sturdy cylindrical hinge and no decorative stud heads."),
                     evidence("pin", x["observations"], claims)))

    x = by_id["chalktower"]
    checks = [
        ck("F.tier_count", "F", "count", "eq", 3,
           label_ru="три выраженных яруса шляпок на лице",
           question_en="How many distinct shelf-cap tiers are visible on the front of the fungus?",
           change_class="silhouette", priority=1,
           source_quote="Лицо — три выраженных яруса, нижний самый широкий, спереди рыжий вертикальный рубец.",
           fix_en="Show three distinct overlapping shelf caps stacked along the stalk, with the widest shelf at the bottom and a rusty vertical scar on the front."),
        ck("F.scar_present", "F", "bool", "is", True,
           label_ru="на лице рыжий вертикальный рубец",
           question_en="Is a rust-colored vertical scar visible on the front stalk?",
           priority=2, missing_policy="ask",
           source_quote="спереди рыжий вертикальный рубец",
           fix_en="Add one rust-colored vertical scar across the front stalk only."),
        ck("L.cap_arrangement", "L", "enum", "eq", "three_forward_steps",
           label_ru="в профиль шляпки выступают вперёд тремя ступенями",
           question_en="Do the shelf caps step forward in three tiers in this profile, or is there a single rounded cap?",
           change_class="depth", priority=1,
           source_quote="Профиль — шляпки выступают вперёд ступенями и соединены общей толстой ножкой."),
        ck("R.cap_arrangement", "R", "enum", "eq", "three_forward_steps",
           label_ru="в противоположном профиле шляпки выступают вперёд тремя ступенями",
           question_en="Do the shelf caps step forward in three tiers in this opposite profile, or is there a single rounded cap?",
           change_class="depth", priority=1,
           source_quote="Профиль — шляпки выступают вперёд ступенями и соединены общей толстой ножкой."),
        ck("B.spine_kind", "B", "enum", "eq", "continuous_fibrous_dark",
           label_ru="оборот — сплошной тёмный волокнистый ствол с примыканиями шляпок",
           question_en="Is the back dominated by one continuous dark fibrous spine with cap attachments, or by a smooth glossy ceramic surface?",
           change_class="material", priority=1,
           source_quote="Оборот — сплошной волокнистый ствол с примыканиями шляпок",
           fix_en="Replace the glossy ceramic back with one continuous darker fibrous spine showing the three shelf-cap attachments; do not repeat the front scar."),
        ck("B.scar_absent", "B", "bool", "is", False,
           label_ru="на обороте нет повторения лицевого рубца",
           question_en="Is the rust-colored front scar repeated on the back?",
           priority=2, missing_policy="ask",
           source_quote="без повторения лицевого рубца",
           fix_en="Remove the repeated rust-colored scar from the back."),
        ck("B.common_stalk", "B", "bool", "is", True,
           label_ru="на обороте видна общая толстая ножка",
           question_en="Does the back show one shared thick stalk joining the caps?",
           priority=3, missing_policy="note",
           source_quote="соединены общей толстой ножкой",
           fix_en="Show one shared thick stalk connecting the shelf caps on the back."),
    ]
    claims = {
        "F": [
            cl("F.tier_count", 1, "It has a wide, flat cap with a central brown line."),
        ],
        "L": [
            cl("L.cap_arrangement", "single_rounded_cap", "The cap is rounded, with a white rim and brown underside. ... The silhouette is mushroom-like, with a flat base and rounded top."),
        ],
        "R": [
            cl("R.cap_arrangement", "single_rounded_cap", "The object is a white mushroom-shaped item with a rounded cap and stem."),
        ],
        "B": [
            cl("B.spine_kind", "glossy_ceramic", "The base appears to be made of ceramic or porcelain, with a glossy finish."),
        ],
    }
    out.append((x, spec("chalktower", x["assignment"]["name"], checks,
                        preserve_en="the pale limestone shelf caps, dusty ochre undersides, one rusty vertical front scar, the shared thick crooked stalk, and the continuous darker fibrous spine",
                        rebuild_brief_en="Regenerate the four views from the original brief. Make a squat tapering chalk-white cave fungus with exactly three broad overlapping shelf caps on one thick crooked stalk, the widest shelf at the bottom; dusty ochre undersides; one rust-colored vertical scar on the front; shelf caps protruding forward in three steps in both profiles; and one continuous darker fibrous spine on the back with no repeated front scar."),
                     evidence("chalktower", x["observations"], claims)))

    x = by_id["vessel"]
    checks = [
        ck("F.drop_count", "F", "count", "eq", 1,
           label_ru="одна светлая капля-эмблема на лице",
           question_en="How many light teardrop emblems are visible on the front?",
           priority=2,
           source_quote="Лицо — одна светлая рельефная капля",
           fix_en="Keep exactly one raised ivory teardrop emblem on the front, centred below the shoulder band."),
        ck("F.cork_present", "F", "bool", "is", True,
           label_ru="узкая горловина плотно закрыта пробкой",
           question_en="Is the narrow neck sealed by a tightly fitted cork stopper?",
           priority=2,
           source_quote="narrow neck and tightly fitted cork stopper; ... пробка",
           fix_en="Keep the narrow neck tightly sealed with one cork stopper."),
        ck("F.band_present", "F", "bool", "is", True,
           label_ru="охристая полоса проходит по плечикам сосуда",
           question_en="Is a thick continuous mostly ochre band visible around the shoulder just below the neck?",
           priority=1, missing_policy="ask",
           source_quote="thick ochre band encircling the shoulder; ... охристая полоса на плечиках",
           fix_en="Raise the single continuous band to the shoulder just below the neck and paint it thick ochre."),
        ck("F.band_placement_color", "F", "enum", "eq", "ochre_shoulder",
           label_ru="полоса охристая и расположена на плечиках",
           question_en="Is the encircling band ochre and located on the shoulder, or another colour in the middle of the body?",
           severity="advisory", change_class="local", priority=4,
           missing_policy="note",
           source_quote="thick ochre band encircling the shoulder"),
        ck("F.drop_relief", "F", "bool", "is", True,
           label_ru="капля на лице слегка рельефная",
           question_en="Does the front teardrop read as a slightly raised relief rather than a flat painted mark?",
           change_class="local", priority=4, missing_policy="note",
           source_quote="one raised ivory teardrop emblem",
           fix_en="Make the single ivory front drop subtly raised relief rather than flat paint."),
        ck("L.extra_handles_absent", "L", "bool", "is", False,
           label_ru="в профиле нет боковых ручек",
           question_en="Are any side handles attached to the bottle in this view?",
           change_class="silhouette", priority=1,
           source_quote="The assignment specifies no handles; the profile is a continuous rounded ceramic body.",
           fix_en="Remove both side handles from the profile; keep one smooth pear-shaped body with a narrow neck and cork."),
        ck("L.pear_body", "L", "bool", "is", True,
           label_ru="профиль — округлое объёмное тулово с узкой горловиной",
           question_en="Does the profile show a rounded volumetric pear-shaped body with a narrow neck?",
           change_class="depth", priority=3,
           source_quote="Профиль — округлое объёмное тулово, узкая горловина и слегка выступающий рельеф капли."),
        ck("R.drop_relief", "R", "bool", "is", True,
           label_ru="в противоположном профиле виден слегка выступающий рельеф капли",
           question_en="Does the opposite profile show that the front teardrop is a slightly raised relief?",
           change_class="depth", priority=3, missing_policy="ask",
           gap_remedy="recheck",
           camera_hint="A true 90-degree opposite profile at emblem height, with a raking light that can reveal a low relief.",
           source_quote="Профиль — ... слегка выступающий рельеф капли.",
           fix_en="Show the ivory front teardrop as a subtle raised relief in the opposite profile, without adding handles."),
        ck("R.extra_handles_absent", "R", "bool", "is", False,
           label_ru="в противоположном профиле нет боковых ручек",
           question_en="Are any side handles attached to the bottle in this opposite view?",
           change_class="silhouette", priority=1, missing_policy="ask",
           source_quote="Plastic-free continuous body specified by the assignment.",
           fix_en="Remove both side handles; keep one smooth pear-shaped body with a narrow neck and cork."),
        ck("B.emblem_present", "B", "bool", "is", False,
           label_ru="на обороте нет светлой капли",
           question_en="Is a white or ivory teardrop emblem visible on the reverse?",
           priority=1,
           source_quote="The back is plain curved ceramic. ... Оборот — ... без эмблемы.",
           fix_en="Remove the white teardrop emblem from the reverse; make the back plain blue-gray glazed clay."),
        ck("B.band_present", "B", "bool", "is", True,
           label_ru="охристая полоса непрерывно продолжается вокруг сосуда",
           question_en="Is one continuous ochre band visible around the back at the shoulder?",
           priority=2, missing_policy="note",
           source_quote="Оборот — непрерывная охристая полоса вокруг сосуда",
           fix_en="Continue the single ochre shoulder band continuously around the plain back."),
        ck("B.plain_back", "B", "bool", "is", True,
           label_ru="оборот гладкий, синевато-серый, без посторонних деталей",
           question_en="Is the back a plain smooth blue-gray ceramic surface apart from the shoulder band?",
           priority=3, missing_policy="note",
           source_quote="Оборот — ... гладкая синевато-серая поверхность без эмблемы.",
           fix_en="Make the back a plain smooth blue-gray ceramic surface, keeping only the continuous ochre shoulder band."),
    ]
    claims = {
        "F": [
            cl("F.drop_count", 1, "There's a white teardrop-shaped design on the front."),
            cl("F.cork_present", True, "The top is sealed with a cork."),
            cl("F.band_present", True, "The bottle is primarily dark blue with a brown stripe around the middle."),
            cl("F.band_placement_color", "brown_middle", "The bottle is primarily dark blue with a brown stripe around the middle."),
        ],
        "L": [
            cl("L.extra_handles_absent", True, "The bottle has two side handles, one on each side."),
            cl("L.pear_body", True, "The object is a ceramic bottle with a rounded body and narrow neck. Its silhouette is bulbous at the base, tapering to a narrow top."),
        ],
        "R": [
        ],
        "B": [
            cl("B.emblem_present", True, "There's a white teardrop-shaped design on the front."),
            cl("B.band_present", True, "The bottle has a blue base with a brown stripe around the middle."),
        ],
    }
    out.append((x, spec("vessel", x["assignment"]["name"], checks,
                        preserve_en="the squat pear-shaped dark blue-gray glazed ceramic body, broad flat base, narrow neck, fitted cork, exactly one raised ivory front drop, the single continuous shoulder band, the plain rounded back, and gouache brushwork",
                        rebuild_brief_en="Regenerate all views from the original brief. The object is one squat pear-shaped blue-gray stoneware flask with a broad flat base, narrow neck and fitted cork; exactly one raised ivory teardrop on the front below one thick ochre band on the shoulder; both profiles show a continuous rounded body and no handles; the band continues around the plain curved blue-gray back and the back has no emblem."),
                     evidence("vessel", x["observations"], claims)))

    records = []
    for x, sp, ev in out:
        rec = x["codex"][0]
        records.append({
            "suite": "five", "case_id": sp["case_id"],
            "title": x["assignment"]["name"], "spec": sp, "evidence": ev,
            "reference": {
                "scope": "per_view",
                "per_view": {v: rec[i] for i, v in enumerate(("F", "L", "B", "R"))},
                "codex_rationale": x["codex"][1],
                "codex_target_or_action": x["codex"][2],
                "source": "five[].codex; used only for scoring, never passed to controller",
            },
            "baseline_old": {
                "per_view": {v: x["previous"]["grade"][i] for i, v in enumerate(("F", "L", "B", "R"))},
                "target_or_action": x["previous"]["target"],
                "proof": x["previous"]["proof"],
            },
            "after_interventions_note": x.get("after_interventions", ""),
        })
    return records


def earlier_cases(training):
    e = training["earlier"]
    old_back = {"A": "?", "B": "X", "C": "X", "D": "X", "E": "X",
                "F": "P", "G": "X", "H": "X"}
    result = []
    for key, item in e["cases"].items():
        is_orc = key == "F"
        if is_orc:
            checks = [
                ck("B.eyes_absent", "B", "bool", "is", True,
                   label_ru="на обороте головы не видно глаз",
                   question_en="Are any eyes visible from the back of the head?",
                   priority=1,
                   source_quote="F — орк, обычный затылок без лица.",
                   fix_en="Remove all eyes from the back; show an ordinary rear head."),
                ck("B.tusks_absent", "B", "bool", "is", True,
                   label_ru="на обороте головы не видно клыков",
                   question_en="Are any tusks visible from the back of the head?",
                   priority=1,
                   source_quote="F — орк, обычный затылок без лица.",
                   fix_en="Remove all tusks from the back; show an ordinary rear head."),
                ck("B.bald_rear", "B", "bool", "is", True,
                   label_ru="затылок лысый, без волос",
                   question_en="Is the rear of the head bald, with no hair?",
                   priority=2, missing_policy="note",
                   source_quote="F — орк, обычный затылок без лица.",
                   fix_en="Make the rear of the head bald, with no hair."),
            ]
            claims = {"B": [
                cl("B.eyes_absent", True, "Viewed from behind, this head shows no eyes or tusks."),
                cl("B.tusks_absent", True, "Viewed from behind, this head shows no eyes or tusks."),
                cl("B.bald_rear", True, "The skin is greenish-gray, textured, and bald."),
            ]}
            f = spec("earlier_" + key, f"earlier {key}: rear of orc", checks,
                     preserve_en="the green-gray bald head, pointed ears, wrinkled skin and ordinary rear surface",
                     rebuild_brief_en="Regenerate the head views from the original brief. The rear must be an ordinary back of a bald green-gray orc head with ears, no eyes, no tusks and no face.")
        else:
            checks = [
                ck("B.spots_count", "B", "count", "eq", 0,
                   label_ru="на обороте нет тёмных пятен",
                   question_en="How many distinct dark painted dots or spots are visible on the back? Count real marks only; say UNKNOWN if a mark may be a shadow.",
                   priority=1,
                   source_quote="Оборот гладкий выпуклый светлый без точек и ямки",
                   fix_en="Remove all painted spots from the back; leave one smooth plain convex ivory dome."),
                ck("B.center_dimple_absent", "B", "bool", "is", True,
                   label_ru="оборот гладкий выпуклый, без центральной ямки",
                   question_en="Is the back smoothly convex with no central dimple or depression?",
                   change_class="depth", priority=2,
                   source_quote="The back is smoothly convex. ... Оборот гладкий выпуклый ... без ... ямки",
                   fix_en="Replace the concave dimpled back with one smoothly convex ivory dome."),
                ck("B.spiral_absent", "B", "bool", "is", True,
                   label_ru="на обороте нет спирали и коричневых колец",
                   question_en="Are any spiral ridges or brown concentric rings visible on the back?",
                   priority=3, missing_policy="note",
                   source_quote="Оборот гладкий выпуклый светлый ...",
                   fix_en="Remove the spiral/brown rings from the back; keep a smooth continuous ivory dome."),
                ck("B.amber_side", "B", "enum", "eq", "viewer_right",
                   label_ru="янтарная деталь оборота находится справа от зрителя",
                   question_en="From the viewer's position in the back view, is the amber detail on the viewer-right, viewer-left, top-and-bottom, or elsewhere?",
                   priority=4, missing_policy="ask",
                   source_quote="оборот ... янтарная деталь вверху справа",
                   camera_hint="A centered straight-on back view with enough margin to keep the amber attachment in frame.",
                   fix_en="Move the amber attachment to the viewer-right side of the back, matching the reverse specification."),
            ]
            claims = {}
            b_text = item["observations"]["B"]
            # Counts, concavity, spiral, and amber side are explicit in the dataset for every case.
            counts = {"A": 0, "B": 3, "C": 3, "D": 3, "E": 15, "G": 4, "H": 1}
            count_quotes = {
                "A": "There are no visible dark painted dots.",
                "B": "There are 3 dark painted dots.",
                "C": "The circular object has three dark painted dots.",
                "D": "The circular object has 3 dark painted dots.",
                "E": "The circular object has 15 dark painted dots.",
                "G": "The circular object has four dark painted dots in a square pattern.",
                "H": "The circular object has one dark painted dot in the center.",
            }
            dimple_quotes = {
                "A": "The circular object has a smooth, continuous surface with no indentations or raised features. ... The center appears flat",
                "B": "The center is indented.",
                "C": "Its center is indented.",
                "D": "Its center is indented.",
                "E": "Its center is indented.",
                "G": "Its center is indented.",
                "H": "The center is indented.",
            }
            b_claims = [
                cl("B.spots_count", counts[key], count_quotes[key]),
                cl("B.center_dimple_absent", key == "A", dimple_quotes[key]),
            ]
            if key == "A":
                b_claims.append(cl("B.spiral_absent", True, "there's no spiral pattern"))
                amber_q = "An amber-colored area is present on the right side, resembling a small, curved lid or cap."
            elif key == "B":
                amber_q = "An amber-colored area is visible in the upper right corner, resembling a leaf."
            elif key == "C":
                b_claims.append(cl("B.spiral_absent", True, "not spiral"))
                amber_q = "An amber-colored area is visible in the upper right quadrant, resembling a shell or half-circle."
            elif key == "D":
                b_claims.append(cl("B.spiral_absent", False, "A spiral pattern is visible, with a smooth continuous surface between spirals."))
                amber_q = "Amber-colored areas are present at the top and bottom."
            elif key == "E":
                b_claims.append(cl("B.spiral_absent", True, "not spiral"))
                amber_q = "Amber-colored areas are present at the top and bottom, with a yellowish tint."
            elif key == "G":
                amber_q = "An amber-colored area is visible on the right side, resembling a shell or leaf."
            elif key == "H":
                amber_q = "An amber-colored area is visible on the right side, resembling a small dome or cap."
            amber_value = "top_and_bottom" if key in ("D", "E") else "viewer_right"
            b_claims.append(cl("B.amber_side", amber_value, amber_q))
            claims = {"B": b_claims}
            f = spec("earlier_" + key, f"earlier {key}: back of shell operculum", checks,
                     preserve_en="the thick ivory shell, smooth convex pale back, amber attachment at the viewer-right and painterly finish",
                     rebuild_brief_en="Regenerate all views from the original brief. The back must be one smooth convex pale ivory dome without spots, dimple, spiral or rings; keep the amber attachment at the viewer-right.")

        expected = "P" if item["back_key"].startswith("PASS") else "X"
        ev = {"schema": "ustye.evidence.v1", "case_id": f["case_id"],
              "mode": "text_only", "sources": ["molmo_text"],
              "views": {
                  v: {"text": item["observations"][v], "claims": claims.get(v, [])}
                  for v in ("F", "L", "B", "R")
              }}
        rec = {
            "suite": "earlier_back", "case_id": f["case_id"],
            "title": item["back_key"], "spec": f, "evidence": ev,
            "reference": {
                "scope": "back_only", "per_view": {"B": expected},
                "back_key": item["back_key"],
                "source": "earlier.cases[*].back_key; only B is scored because other views have no outcome labels",
            },
            "baseline_old": {
                "per_view": {"B": old_back[key]},
                "derivation": "training.context: 6/6 back failures caught, A UNKNOWN, normal orc rear PASS",
            },
        }
        result.append(rec)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--training", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    raw = Path(args.training).read_bytes()
    training = json.loads(raw.decode("utf-8-sig"))
    cases = five_cases(training) + earlier_cases(training)
    fixture = {
        "schema": "ustye.bench_fixture.v1",
        "data_kind": "open_training_only",
        "training_sha256": hashlib.sha256(raw).hexdigest(),
        "training_bytes": len(raw),
        "normalization_note": "Spec checks and evidence claims are the author's normalized reading of the open training material. They are not blind-test annotations. Reference grades are scoring-only; the controller never reads them.",
        "counts": {"objects": 13, "observations_indexed": 52,
                   "scored_current_views": 20, "scored_earlier_back_views": 8},
        "cases": cases,
    }
    Path(args.out).write_text(json.dumps(fixture, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
