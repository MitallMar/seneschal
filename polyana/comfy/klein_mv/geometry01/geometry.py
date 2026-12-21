#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Локальная проверка согласованности четырёх ортографических силуэтов.

Требования: Python 3.10+, Pillow, NumPy.  Скрипт не изменяет вход и пишет
только файл, явно указанный в --output.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, UnidentifiedImageError


VERSION = "1.1.0"
EXPECTED_SIZE = 2048
PANEL_SIZE = 1024
SEGMENT_THRESHOLD = 8          # max(R,G,B) >= 8; одна константа для всех листов
MIN_COMPONENT_AREA = 32        # пикселей панели 1024x1024
MIN_HOLE_AREA = 32             # пикселей панели 1024x1024
MAJOR_COMPONENT_AREA = 512     # порог геометрически значимой ветви, не фильтр сегментации
MAJOR_HOLE_AREA = 512          # порог геометрически значимого просвета
CANONICAL_HEIGHT = 256
TOLERANT_MARGIN = 1            # пикселей в канонической высоте 256
VIEW_LAYOUT = {
    "F": (0, 0, "анфас; левый верхний квадрат"),
    "L": (0, 1, "профиль; правый верхний квадрат"),
    "B": (1, 0, "оборот; левый нижний квадрат"),
    "R": (1, 1, "противоположный профиль; правый нижний квадрат"),
}

# Глобальные, не зависящие от предмета допуски. Они только выбирают, когда
# выдавать предупреждение; ни один из них не является решением о приёмке.
LIMITS = {
    "height_relative_tolerance": 0.01,
    "width_after_height_relative_tolerance": 0.02,
    "horizontal_center_tolerance_relative_to_width": 0.01,
    "vertical_center_tolerance_relative_to_height": 0.005,
    "absolute_position_floor_px": 2.0,
    "canonical_height_px": CANONICAL_HEIGHT,
    "tolerant_margin_canonical_px": TOLERANT_MARGIN,
    "silhouette_iou_loss_tolerance": 0.01,
    "tolerant_miss_tolerance": 0.01,
    "hole_iou_loss_tolerance": 0.05,
    "hole_coverage_tolerance": 0.05,
}

RULE_DEFAULTS: dict[str, Any] = {
    "max_height_rel_diff": 0.01,
    "max_width_rel_diff": 0.02,
    "max_center_dx_px": 3.0,
    "max_center_dy_px": 3.0,
    "max_shape_iou_loss": 0.01,
    "max_tolerant_miss": 0.01,
    "max_hole_xor_fraction": 0.1,
    "require_equal_hole_count": True,
    "require_equal_component_count": True,
    "min_depth_width_ratio": None,
    "max_depth_width_ratio": None,
    "min_front_width_over_height": None,
    "max_front_width_over_height": None,
    "min_profile_depth_over_height": None,
    "max_profile_depth_over_height": None,
    "min_profile_hole_count": None,
    "max_profile_hole_count": None,
    "min_profile_component_count": None,
    "max_profile_component_count": None,
    "min_profile_column_span_count": None,
    "max_profile_column_span_count": None,
}


def _r(value: Any, digits: int = 6) -> float | None:
    """Округлить конечное число; неопределённость представлять null."""
    if value is None:
        return None
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(value):
        return None
    return round(value, digits)


def _box_bounds(x0: int, y0: int, x1: int, y1: int) -> dict[str, Any]:
    return {
        "x0": int(x0), "y0": int(y0), "x1": int(x1), "y1": int(y1),
        "width": int(x1 - x0 + 1), "height": int(y1 - y0 + 1),
        "cx": _r((x0 + x1) / 2.0), "cy": _r((y0 + y1) / 2.0),
    }


def _bbox_from_mask(mask: np.ndarray) -> dict[str, Any] | None:
    ys, xs = np.nonzero(mask)
    if xs.size == 0:
        return None
    return _box_bounds(int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


def _mirror_x_box(box: dict[str, Any], q: int) -> dict[str, Any]:
    return _box_bounds(q - 1 - box["x1"], box["y0"], q - 1 - box["x0"], box["y1"])


def _row_runs(row: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    padded = np.empty(row.size + 2, dtype=np.int8)
    padded[0] = 0
    padded[-1] = 0
    padded[1:-1] = row.astype(np.int8, copy=False)
    delta = np.diff(padded)
    return np.flatnonzero(delta == 1), np.flatnonzero(delta == -1) - 1


def label_components(mask: np.ndarray, connectivity: int = 8) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Связные компоненты без scipy/cv2. Возвращает метки 1..N и статистику N."""
    h, w = mask.shape
    parent: list[int] = []
    rank: list[int] = []
    stats: list[dict[str, Any]] = []
    runs: list[tuple[int, int, int, int]] = []

    def make_set() -> int:
        i = len(parent)
        parent.append(i)
        rank.append(0)
        return i

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra == rb:
            return
        if rank[ra] < rank[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        if rank[ra] == rank[rb]:
            rank[ra] += 1

    previous: list[tuple[int, int, int]] = []
    margin = 1 if connectivity == 8 else 0
    for y in range(h):
        starts, ends = _row_runs(mask[y])
        current: list[tuple[int, int, int]] = []
        for s0, e0 in zip(starts.tolist(), ends.tolist()):
            s, e = int(s0), int(e0)
            rid = make_set()
            stats.append({
                "label": rid + 1, "area": 0, "x0": s, "y0": y, "x1": e, "y1": y,
                "sum_x": 0.0, "sum_y": 0.0, "width": e - s + 1,
            })
            current.append((s, e, rid))
        if previous:
            pi = 0
            for s, e, rid in current:
                while pi < len(previous) and previous[pi][1] < s - margin:
                    pi += 1
                pj = pi
                while pj < len(previous) and previous[pj][0] <= e + margin:
                    union(rid, previous[pj][2])
                    pj += 1
        runs.extend((y, s, e, rid) for s, e, rid in current)
        previous = current

    root_to_label: dict[int, int] = {}
    out = np.zeros((h, w), dtype=np.int32)
    out_stats: list[dict[str, Any]] = []
    for y, s, e, rid in runs:
        root = find(rid)
        lab = root_to_label.get(root)
        if lab is None:
            lab = len(out_stats) + 1
            root_to_label[root] = lab
            out_stats.append({
                "label": lab, "area": 0, "x0": s, "y0": y, "x1": e, "y1": y,
                "sum_x": 0.0, "sum_y": 0.0,
            })
        st = out_stats[lab - 1]
        length = e - s + 1
        st["area"] += length
        st["x0"] = min(st["x0"], s)
        st["x1"] = max(st["x1"], e)
        st["y1"] = max(st["y1"], y)
        st["sum_x"] += (s + e) * length / 2.0
        st["sum_y"] += y * length
        out[y, s:e + 1] = lab
    for st in out_stats:
        area = st["area"]
        st["width"] = st["x1"] - st["x0"] + 1
        st["height"] = st["y1"] - st["y0"] + 1
        st["cx"] = st["sum_x"] / area
        st["cy"] = st["sum_y"] / area
    return out, out_stats


def _public_component(st: dict[str, Any], include_fill: bool = False) -> dict[str, Any]:
    box = _box_bounds(st["x0"], st["y0"], st["x1"], st["y1"])
    item: dict[str, Any] = {
        "area": int(st["area"]),
        "bbox": box,
        "centroid": [_r(st["cx"]), _r(st["cy"])],
    }
    if include_fill:
        item["fill_ratio"] = _r(st["area"] / float(box["width"] * box["height"]))
    return item


def _runs_1d(vector: np.ndarray, offset: int = 0) -> list[list[int]]:
    starts, ends = _row_runs(vector)
    return [[int(s) + offset, int(e) + offset] for s, e in zip(starts.tolist(), ends.tolist())]


def _gaps_between(spans: list[list[int]]) -> list[list[int]]:
    return [[spans[i][1] + 1, spans[i + 1][0] - 1] for i in range(len(spans) - 1)]


@dataclass
class PanelData:
    role: str
    mask: np.ndarray
    hole_mask: np.ndarray
    major_hole_mask: np.ndarray
    measured: bool
    valid: bool
    public: dict[str, Any]


def _empty_panel_public(raw_pixels: int = 0, removed: int = 0) -> dict[str, Any]:
    return {
        "measured": False, "valid": False, "empty": True, "clipped": False,
        "foreground_pixels": 0, "foreground_fraction": 0.0,
        "raw_foreground_pixels": int(raw_pixels), "removed_small_components": int(removed),
        "border_touch_pixels": 0, "bbox": None,
        "component_count": 0, "major_component_count": 0, "minor_component_count": 0,
        "components": [], "hole_count": 0, "major_hole_count": 0, "minor_hole_count": 0,
        "holes": [],
        "column_spans": [], "column_gaps": [], "max_column_gap_px": 0,
        "row_spans": [], "row_gaps": [], "max_row_gap_px": 0,
        "topology": {
            "component_count": 0, "hole_count": 0,
            "major_component_count": 0, "major_hole_count": 0,
            "column_span_count": 0, "row_span_count": 0,
            "has_column_gap": False, "has_row_gap": False,
        },
    }


def analyze_panel(gray: np.ndarray, role: str) -> PanelData:
    """Бинаризация, удаление мелкого шума, сохранение всех значимых ветвей и дыр."""
    q = gray.shape[0]
    raw = gray >= SEGMENT_THRESHOLD
    raw_count = int(raw.sum())
    labels, stats = label_components(raw, 8)
    keep = np.zeros(len(stats) + 1, dtype=bool)
    significant: list[dict[str, Any]] = []
    removed = 0
    for st in stats:
        if st["area"] >= MIN_COMPONENT_AREA:
            keep[st["label"]] = True
            significant.append(st)
        else:
            removed += 1
    mask = keep[labels] if stats else np.zeros_like(raw, dtype=bool)
    if not significant:
        public = _empty_panel_public(raw_count, removed)
        empty_mask = np.zeros_like(mask)
        return PanelData(role, mask, empty_mask, empty_mask.copy(), False, False, public)

    bbox = _bbox_from_mask(mask)
    assert bbox is not None
    # Фон, не касающийся рамки, — внутренние отверстия/просветы.
    bg_labels, bg_stats = label_components(~mask, 4)
    hole_flag = np.zeros(len(bg_stats) + 1, dtype=bool)
    major_hole_flag = np.zeros(len(bg_stats) + 1, dtype=bool)
    hole_stats: list[dict[str, Any]] = []
    for st in bg_stats:
        touches = st["x0"] == 0 or st["y0"] == 0 or st["x1"] == q - 1 or st["y1"] == q - 1
        if not touches and st["area"] >= MIN_HOLE_AREA:
            hole_flag[st["label"]] = True
            if st["area"] >= MAJOR_HOLE_AREA:
                major_hole_flag[st["label"]] = True
            hole_stats.append(st)
    hole_mask = hole_flag[bg_labels] if bg_stats else np.zeros_like(mask)
    major_hole_mask = major_hole_flag[bg_labels] if bg_stats else np.zeros_like(mask)
    hole_stats.sort(key=lambda s: (-s["area"], s["label"]))
    significant.sort(key=lambda s: (-s["area"], s["label"]))

    crop = mask[bbox["y0"]:bbox["y1"] + 1, bbox["x0"]:bbox["x1"] + 1]
    col_spans = _runs_1d(crop.any(axis=0), bbox["x0"])
    row_spans = _runs_1d(crop.any(axis=1), bbox["y0"])
    col_gaps = _gaps_between(col_spans)
    row_gaps = _gaps_between(row_spans)
    clipped = bool(
        bbox["x0"] == 0 or bbox["y0"] == 0
        or bbox["x1"] == q - 1 or bbox["y1"] == q - 1
    )
    border_px = int(
        mask[0, :].sum() + mask[-1, :].sum() + mask[:, 0].sum() + mask[:, -1].sum()
    )
    area = int(mask.sum())
    public = {
        "measured": True, "valid": not clipped, "empty": False, "clipped": clipped,
        "foreground_pixels": area, "foreground_fraction": _r(area / float(q * q)),
        "raw_foreground_pixels": raw_count, "removed_small_components": removed,
        "border_touch_pixels": border_px, "bbox": bbox,
        "component_count": len(significant),
        "major_component_count": sum(st["area"] >= MAJOR_COMPONENT_AREA for st in significant),
        "minor_component_count": sum(st["area"] < MAJOR_COMPONENT_AREA for st in significant),
        "components": [
            {**_public_component(st), "major": bool(st["area"] >= MAJOR_COMPONENT_AREA)}
            for st in significant
        ],
        "hole_count": len(hole_stats),
        "major_hole_count": sum(st["area"] >= MAJOR_HOLE_AREA for st in hole_stats),
        "minor_hole_count": sum(st["area"] < MAJOR_HOLE_AREA for st in hole_stats),
        "holes": [
            {**_public_component(st, True), "major": bool(st["area"] >= MAJOR_HOLE_AREA)}
            for st in hole_stats
        ],
        "column_spans": col_spans, "column_gaps": col_gaps,
        "max_column_gap_px": max((g[1] - g[0] + 1 for g in col_gaps), default=0),
        "row_spans": row_spans, "row_gaps": row_gaps,
        "max_row_gap_px": max((g[1] - g[0] + 1 for g in row_gaps), default=0),
        "topology": {
            "component_count": len(significant), "hole_count": len(hole_stats),
            "major_component_count": sum(st["area"] >= MAJOR_COMPONENT_AREA for st in significant),
            "major_hole_count": sum(st["area"] >= MAJOR_HOLE_AREA for st in hole_stats),
            "column_span_count": len(col_spans), "row_span_count": len(row_spans),
            "has_column_gap": bool(col_gaps), "has_row_gap": bool(row_gaps),
        },
    }
    return PanelData(role, mask, hole_mask, major_hole_mask, True, not clipped, public)


def _panel_centroid(panel: PanelData) -> tuple[float, float] | None:
    comps = panel.public.get("components") or []
    area = sum(c["area"] for c in comps)
    if not area:
        return None
    x = sum(c["area"] * c["centroid"][0] for c in comps) / area
    y = sum(c["area"] * c["centroid"][1] for c in comps) / area
    return x, y


def _dilate_square(mask: np.ndarray, radius: int) -> np.ndarray:
    if radius <= 0:
        return mask.copy()
    h, w = mask.shape
    padded = np.pad(mask, radius, mode="constant", constant_values=False)
    out = np.zeros_like(mask, dtype=bool)
    side = 2 * radius + 1
    for dy in range(side):
        for dx in range(side):
            out |= padded[dy:dy + h, dx:dx + w]
    return out


def _nearest_resize(mask: np.ndarray, width: int, height: int) -> np.ndarray:
    if width == mask.shape[1] and height == mask.shape[0]:
        return mask.copy()
    image = Image.fromarray(mask.astype(np.uint8) * 255)
    arr = np.asarray(image.resize((width, height), Image.Resampling.NEAREST))
    return arr >= 128


def _canonicalize(
    mask: np.ndarray, hole_mask: np.ndarray, bbox: dict[str, Any],
    target_height: int = CANONICAL_HEIGHT,
) -> tuple[np.ndarray, np.ndarray, int]:
    crop = mask[bbox["y0"]:bbox["y1"] + 1, bbox["x0"]:bbox["x1"] + 1]
    hole_crop = hole_mask[bbox["y0"]:bbox["y1"] + 1, bbox["x0"]:bbox["x1"] + 1]
    width = max(1, int(round(crop.shape[1] * target_height / float(crop.shape[0]))))
    return (
        _nearest_resize(crop, width, target_height),
        _nearest_resize(hole_crop, width, target_height),
        width,
    )


def _paste_center(arr: np.ndarray, width: int, height: int) -> tuple[np.ndarray, int, int]:
    canvas = np.zeros((height, width), dtype=bool)
    y = (height - arr.shape[0]) // 2
    x = (width - arr.shape[1]) // 2
    canvas[y:y + arr.shape[0], x:x + arr.shape[1]] = arr
    return canvas, x, y


def _match_hole_count(hole_mask: np.ndarray, counterpart: np.ndarray) -> int:
    if not hole_mask.any():
        return 0
    labels, stats = label_components(hole_mask, 8)
    near = _dilate_square(counterpart, TOLERANT_MARGIN)
    coverage = np.bincount(labels.ravel(), weights=near.ravel(), minlength=len(stats) + 1)
    return sum(
        1 for st in stats
        if coverage[st["label"]] >= 0.5 * st["area"] and st["area"] >= 3
    )


def _shape_comparison(a: PanelData, b_mask: np.ndarray, b_holes: np.ndarray, b_bbox: dict[str, Any]) -> dict[str, Any]:
    a_bbox = a.public["bbox"]
    a_can, a_hole, aw = _canonicalize(a.mask, a.major_hole_mask, a_bbox)
    b_can, b_hole, bw = _canonicalize(b_mask, b_holes, b_bbox)
    extra = 16
    width = max(aw, bw) + extra
    height = CANONICAL_HEIGHT + extra
    ac, _, _ = _paste_center(a_can, width, height)
    bc, _, _ = _paste_center(b_can, width, height)
    ah, _, _ = _paste_center(a_hole, width, height)
    bh, _, _ = _paste_center(b_hole, width, height)

    inter = int(np.logical_and(ac, bc).sum())
    union = int(np.logical_or(ac, bc).sum())
    iou = inter / union if union else None
    dice = 2.0 * inter / (int(ac.sum()) + int(bc.sum())) if union else None
    near_a = _dilate_square(bc, TOLERANT_MARGIN)
    near_b = _dilate_square(ac, TOLERANT_MARGIN)
    miss_a = int(np.logical_and(ac, ~near_a).sum())
    miss_b = int(np.logical_and(bc, ~near_b).sum())
    a_area, b_area = int(ac.sum()), int(bc.sum())
    tol_miss_a = miss_a / a_area if a_area else None
    tol_miss_b = miss_b / b_area if b_area else None

    hole_inter = int(np.logical_and(ah, bh).sum())
    hole_union = int(np.logical_or(ah, bh).sum())
    hole_iou = hole_inter / hole_union if hole_union else None
    hole_xor = hole_union - hole_inter
    hole_xor_fraction = hole_xor / hole_union if hole_union else None
    ah_area, bh_area = int(ah.sum()), int(bh.sum())
    hole_near_b = _dilate_square(bh, TOLERANT_MARGIN)
    hole_near_a = _dilate_square(ah, TOLERANT_MARGIN)
    hole_cov_a = (int(np.logical_and(ah, hole_near_b).sum()) / ah_area) if ah_area else None
    hole_cov_b = (int(np.logical_and(bh, hole_near_a).sum()) / bh_area) if bh_area else None

    def centroid(mask: np.ndarray) -> tuple[float, float] | None:
        ys, xs = np.nonzero(mask)
        if xs.size == 0:
            return None
        return float(xs.mean()), float(ys.mean())

    ca, cb = centroid(ac), centroid(bc)
    cdx = (cb[0] - ca[0]) if ca and cb else None
    cdy = (cb[1] - ca[1]) if ca and cb else None
    return {
        "method": (
            "bbox crop; separate isotropic nearest-neighbour resize to height 256; "
            f"bbox centers aligned; symmetric difference; tolerant margin {TOLERANT_MARGIN} canonical px"
        ),
        "canonical_height_px": CANONICAL_HEIGHT,
        "canonical_canvas": [width, height],
        "area_a_px": a_area, "area_b_px": b_area,
        "area_ratio_b_over_a": _r(b_area / a_area) if a_area else None,
        "silhouette_iou": _r(iou),
        "silhouette_iou_loss": _r(1.0 - iou) if iou is not None else None,
        "dice": _r(dice),
        "tolerant_miss_a": _r(tol_miss_a),
        "tolerant_miss_b": _r(tol_miss_b),
        "tolerant_miss_max": _r(max(tol_miss_a, tol_miss_b)) if tol_miss_a is not None and tol_miss_b is not None else None,
        "canonical_centroid_dx_px": _r(cdx),
        "canonical_centroid_dy_px": _r(cdy),
        "hole_area_a_px": ah_area, "hole_area_b_px": bh_area,
        "hole_iou": _r(hole_iou),
        "hole_iou_loss": _r(1.0 - hole_iou) if hole_iou is not None else None,
        "hole_xor_fraction_of_union": _r(hole_xor_fraction),
        "hole_coverage_a_by_b": _r(hole_cov_a),
        "hole_coverage_b_by_a": _r(hole_cov_b),
        "hole_count_a": None,
        "hole_count_b": None,
        "hole_count_all_a": a.public["hole_count"],
        "hole_count_all_b": None,
        "holes_matched_a": _match_hole_count(ah, bh),
        "holes_matched_b": _match_hole_count(bh, ah),
        "component_count_a": None,
        "component_count_b": None,
        "component_count_all_a": a.public["component_count"],
        "component_count_all_b": None,
        "column_span_count_a": a.public["topology"]["column_span_count"],
        "column_span_count_b": None,
        "row_span_count_a": a.public["topology"]["row_span_count"],
        "row_span_count_b": None,
    }


def _pair_analysis(a: PanelData, b: PanelData, label: str) -> dict[str, Any]:
    if not (a.measured and b.measured):
        return {"available": False, "reliable": False, "reason": "one_or_both_views_empty"}
    if any(p.public["bbox"]["height"] < 16 for p in (a, b)):
        return _unavailable_pair("insufficient_height")
    q = PANEL_SIZE
    b_mask = b.mask[:, ::-1]
    b_holes = b.major_hole_mask[:, ::-1]
    abox, bbox_orig = a.public["bbox"], b.public["bbox"]
    bbox = _mirror_x_box(bbox_orig, q)
    ca, cb = _panel_centroid(a), _panel_centroid(b)
    b_centroid = (q - 1 - cb[0], cb[1]) if cb else None

    h_ratio = bbox["height"] / float(abox["height"])
    w_ratio = bbox["width"] / float(abox["width"])
    height_rel = h_ratio - 1.0
    width_rel = w_ratio - 1.0
    isotropic_b_to_a = abox["height"] / float(bbox["height"])
    width_after_scale = bbox["width"] * isotropic_b_to_a
    width_after_rel = width_after_scale / float(abox["width"]) - 1.0
    shape = _shape_comparison(a, b_mask, b_holes, bbox)
    shape["hole_count_a"] = a.public["major_hole_count"]
    shape["hole_count_b"] = b.public["major_hole_count"]
    shape["hole_count_all_b"] = b.public["hole_count"]
    shape["component_count_a"] = a.public["major_component_count"]
    shape["component_count_b"] = b.public["major_component_count"]
    shape["component_count_all_b"] = b.public["component_count"]
    shape["column_span_count_b"] = b.public["topology"]["column_span_count"]
    shape["row_span_count_b"] = b.public["topology"]["row_span_count"]
    mean_width = (abox["width"] + bbox["width"]) / 2.0
    mean_height = (abox["height"] + bbox["height"]) / 2.0
    result: dict[str, Any] = {
        "available": True,
        "reliable": bool(a.valid and b.valid),
        "reflection": f"{label}: горизонтальное зеркало правого вида, x'={q - 1}-x",
        "placement": {
            "comparison": "bbox centers; B/R уже отражён; top/bottom — в координатах панели",
            "top_delta_px": int(bbox["y0"] - abox["y0"]),
            "bottom_delta_px": int(bbox["y1"] - abox["y1"]),
            "center_dx_px": _r(bbox["cx"] - abox["cx"]),
            "center_dy_px": _r(bbox["cy"] - abox["cy"]),
            "centroid_dx_px": _r(b_centroid[0] - ca[0]) if b_centroid and ca else None,
            "centroid_dy_px": _r(b_centroid[1] - ca[1]) if b_centroid and ca else None,
        },
        "scale": {
            "height_a_px": abox["height"], "height_b_px": bbox["height"],
            "height_ratio_b_over_a": _r(h_ratio),
            "height_rel_difference": _r(height_rel),
            "width_a_px": abox["width"], "width_b_px": bbox["width"],
            "width_ratio_b_over_a": _r(w_ratio),
            "width_rel_difference": _r(width_rel),
            "isotropic_scale_b_to_a_for_equal_height": _r(isotropic_b_to_a),
            "width_b_after_equal_height_px": _r(width_after_scale),
            "width_after_height_scale_rel_difference": _r(width_after_rel),
            "mean_width_px": _r(mean_width), "mean_height_px": _r(mean_height),
        },
        "shape": shape,
        "structure_equal": {
            "component_count": a.public["major_component_count"] == b.public["major_component_count"],
            "hole_count": a.public["major_hole_count"] == b.public["major_hole_count"],
            "column_span_count": a.public["topology"]["column_span_count"] == b.public["topology"]["column_span_count"],
            "row_span_count": a.public["topology"]["row_span_count"] == b.public["topology"]["row_span_count"],
        },
    }
    return result


def _pair_warnings(pair: dict[str, Any], label: str) -> list[dict[str, Any]]:
    if not pair.get("available"):
        return []
    out: list[dict[str, Any]] = []
    sc, pl, sh = pair["scale"], pair["placement"], pair["shape"]
    mean_w, mean_h = sc["mean_width_px"], sc["mean_height_px"]
    abs_floor = LIMITS["absolute_position_floor_px"]

    def add(code: str, message: str, measured: Any, limit: Any) -> None:
        out.append({
            "code": code, "pair": label, "severity": "check",
            "message": message, "measured": measured, "limit": limit,
        })

    if abs(sc["height_rel_difference"]) > LIMITS["height_relative_tolerance"]:
        add("HEIGHT_SCALE_MISMATCH",
            "Высоты противоположных видов различаются: проверьте общий масштаб/высоту.",
            sc["height_rel_difference"], LIMITS["height_relative_tolerance"])
    if abs(sc["width_after_height_scale_rel_difference"]) > LIMITS["width_after_height_relative_tolerance"]:
        add("WIDTH_EXTENT_MISMATCH",
            "После выравнивания высоты ширина силуэта не совпала: возможна анизотропия или различие формы.",
            sc["width_after_height_scale_rel_difference"], LIMITS["width_after_height_relative_tolerance"])
    if abs(pl["center_dx_px"]) > max(abs_floor, LIMITS["horizontal_center_tolerance_relative_to_width"] * mean_w):
        add("HORIZONTAL_PLACEMENT_MISMATCH",
            "После зеркала центры bbox смещены по горизонтали: возможен сдвиг вида.",
            pl["center_dx_px"],
            max(abs_floor, LIMITS["horizontal_center_tolerance_relative_to_width"] * mean_w))
    if abs(pl["center_dy_px"]) > max(abs_floor, LIMITS["vertical_center_tolerance_relative_to_height"] * mean_h):
        add("VERTICAL_PLACEMENT_MISMATCH",
            "Центры bbox смещены по вертикали: проверьте общую вертикаль и сдвиг.",
            pl["center_dy_px"],
            max(abs_floor, LIMITS["vertical_center_tolerance_relative_to_height"] * mean_h))
    shape_bad = (
        (sh["silhouette_iou_loss"] is not None and sh["silhouette_iou_loss"] > LIMITS["silhouette_iou_loss_tolerance"])
        or (sh["tolerant_miss_max"] is not None and sh["tolerant_miss_max"] > LIMITS["tolerant_miss_tolerance"])
    )
    if shape_bad:
        add("SILHOUETTE_MISMATCH",
            "После снятия сдвига и изотропного масштаба контуры расходятся.",
            {"iou_loss": sh["silhouette_iou_loss"], "tolerant_miss_max": sh["tolerant_miss_max"]},
            {"iou_loss": LIMITS["silhouette_iou_loss_tolerance"], "tolerant_miss": LIMITS["tolerant_miss_tolerance"]})
    if sh["hole_count_a"] != sh["hole_count_b"]:
        add("HOLE_TOPOLOGY_MISMATCH",
            "Число внутренних просветов не совпало: возможен потерянный/лишний просвет.",
            {"a": sh["hole_count_a"], "b": sh["hole_count_b"]}, "equal")
    elif sh["hole_count_a"]:
        cov_ok = (
            sh["hole_coverage_a_by_b"] is not None and sh["hole_coverage_b_by_a"] is not None
            and min(sh["hole_coverage_a_by_b"], sh["hole_coverage_b_by_a"])
            >= 1.0 - LIMITS["hole_coverage_tolerance"]
        )
        iou_ok = sh["hole_iou_loss"] is not None and sh["hole_iou_loss"] <= LIMITS["hole_iou_loss_tolerance"]
        if not cov_ok or not iou_ok:
            add("HOLE_SHAPE_MISMATCH",
                "Число просветов совпало, но их форма/положение расходятся.",
                {"hole_iou_loss": sh["hole_iou_loss"],
                 "coverage_a_by_b": sh["hole_coverage_a_by_b"],
                 "coverage_b_by_a": sh["hole_coverage_b_by_a"]},
                {"iou_loss": LIMITS["hole_iou_loss_tolerance"],
                 "min_coverage": 1.0 - LIMITS["hole_coverage_tolerance"]})
    if sh["component_count_a"] != sh["component_count_b"]:
        add("COMPONENT_TOPOLOGY_MISMATCH",
            "Число значимых связных ветвей силуэта не совпало.",
            {"a": sh["component_count_a"], "b": sh["component_count_b"]}, "equal")
    if (sh["column_span_count_a"] != sh["column_span_count_b"]
            or sh["row_span_count_a"] != sh["row_span_count_b"]):
        add("OCCUPANCY_STRUCTURE_MISMATCH",
            "Число горизонтальных/вертикальных занятых сечений не совпало: проверьте разрывы/ветви.",
            {"column_a": sh["column_span_count_a"], "column_b": sh["column_span_count_b"],
             "row_a": sh["row_span_count_a"], "row_b": sh["row_span_count_b"]}, "equal")
    return out


def _dimensions(panels: dict[str, PanelData]) -> dict[str, Any]:
    measured = {k: p for k, p in panels.items() if p.measured}
    front = [measured[k] for k in ("F", "B") if k in measured]
    profile = [measured[k] for k in ("L", "R") if k in measured]
    keys = {
        "front_width_px": None, "profile_depth_px": None, "common_height_px": None,
        "height_min_px": None, "height_max_px": None, "height_spread_px": None,
        "height_spread_over_mean": None, "front_width_over_height": None,
        "profile_depth_over_height": None, "depth_to_width_height_normalized": None,
        "depth_to_width_extent_ratio": None,
        "front_width_over_height_using_common_height": None,
        "profile_depth_over_height_using_common_height": None,
        "views_used": sorted(measured), "reliable": len(measured) == 4 and all(p.valid for p in measured.values()),
    }
    if not measured:
        return keys
    heights = [p.public["bbox"]["height"] for p in measured.values()]
    mean_h = sum(heights) / len(heights)
    keys.update({
        "common_height_px": _r(mean_h), "height_min_px": min(heights),
        "height_max_px": max(heights), "height_spread_px": max(heights) - min(heights),
        "height_spread_over_mean": _r((max(heights) - min(heights)) / mean_h),
    })
    if front:
        widths = [p.public["bbox"]["width"] for p in front]
        keys["front_width_px"] = _r(sum(widths) / len(widths))
        keys["front_width_over_height"] = _r(
            sum(p.public["bbox"]["width"] / p.public["bbox"]["height"] for p in front) / len(front)
        )
        keys["front_width_over_height_using_common_height"] = _r((sum(widths) / len(widths)) / mean_h) if heights else None
    if profile:
        depths = [p.public["bbox"]["width"] for p in profile]
        keys["profile_depth_px"] = _r(sum(depths) / len(depths))
        keys["profile_depth_over_height"] = _r(
            sum(p.public["bbox"]["width"] / p.public["bbox"]["height"] for p in profile) / len(profile)
        )
        keys["profile_depth_over_height_using_common_height"] = _r((sum(depths) / len(depths)) / mean_h) if heights else None
    if front and profile and keys["front_width_over_height"] and keys["profile_depth_over_height"] is not None:
        keys["depth_to_width_height_normalized"] = _r(
            keys["profile_depth_over_height"] / keys["front_width_over_height"]
        )
        keys["depth_to_width_extent_ratio"] = _r(keys["profile_depth_px"] / keys["front_width_px"])
    return keys


def _invalid_panel_public(error: str) -> dict[str, Any]:
    item = _empty_panel_public()
    item.update({"measured": False, "valid": False, "empty": None, "clipped": None, "error": error})
    return item


def _unavailable_pair(reason: str) -> dict[str, Any]:
    return {"available": False, "reliable": False, "reason": reason}


def analyze_sheet(path: Path) -> dict[str, Any]:
    base: dict[str, Any] = {
        "id": path.stem, "file": path.name, "format_valid": False,
        "analysis_status": "uncertain", "status_reasons": [], "warnings": [],
        "warning_codes": [], "image": {}, "panels": {}, "pairs": {}, "dimensions": {},
        "profile_structure": {}, "summary": {},
    }
    warnings: list[dict[str, Any]] = []
    reasons: list[str] = []
    try:
        with Image.open(path) as im:
            image_format, image_mode, image_size = im.format, im.mode, im.size
            if image_format != "PNG":
                error = "IMAGE_FORMAT_INVALID"
            elif image_size != (EXPECTED_SIZE, EXPECTED_SIZE):
                error = "IMAGE_SIZE_INVALID"
            elif image_mode != "RGB":
                error = "IMAGE_MODE_INVALID"
            else:
                array = np.asarray(im)
                error = None
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        image_format, image_mode, image_size = None, None, None
        error = "IMAGE_READ_ERROR"
        array = None
        base["image"] = {"format": None, "mode": None, "size": None, "read_error": str(exc)}
    if "image" not in base or not base["image"]:
        base["image"] = {
            "format": image_format, "mode": image_mode,
            "size": list(image_size) if image_size else None,
            "expected_size": [EXPECTED_SIZE, EXPECTED_SIZE],
        }
    if error is not None or array is None or array.shape != (EXPECTED_SIZE, EXPECTED_SIZE, 3):
        reasons.append(error or "IMAGE_ARRAY_INVALID")
        warnings.append({
            "code": error or "IMAGE_ARRAY_INVALID", "pair": None, "severity": "uncertain",
            "message": "Лист не соответствует формату 2048x2048 RGB PNG; числовые выводы не определены.",
            "measured": None, "limit": None,
        })
        base["panels"] = {k: _invalid_panel_public(error or "IMAGE_ARRAY_INVALID") for k in VIEW_LAYOUT}
        base["pairs"] = {k: _unavailable_pair("image_invalid") for k in ("FB", "LR")}
        base["dimensions"] = _dimensions({})
        base["dimensions"].update({"reliable": False, "views_used": []})
        base["profile_structure"] = _profile_structure(None, None)
        base["warnings"] = warnings
        base["warning_codes"] = _warning_codes(warnings)
        base["status_reasons"] = sorted(set(reasons))
        base["summary"] = _object_summary(base)
        return base

    base["format_valid"] = True
    gray = array.max(axis=2)
    panels: dict[str, PanelData] = {}
    for role, (row, col, _) in VIEW_LAYOUT.items():
        quadrant = gray[row * PANEL_SIZE:(row + 1) * PANEL_SIZE,
                          col * PANEL_SIZE:(col + 1) * PANEL_SIZE]
        panels[role] = analyze_panel(quadrant, role)
        base["panels"][role] = panels[role].public

    for role, panel in panels.items():
        code = None
        if not panel.measured:
            code = "EMPTY_VIEW"
            reasons.append(f"{role}:EMPTY_VIEW")
            message = "Вид пуст или содержит только шум меньше минимального размера компоненты."
        elif panel.public["bbox"]["height"] < 16:
            panel.valid = panel.public["valid"] = False
            code = "INSUFFICIENT_HEIGHT"
            reasons.append(f"{role}:{code}")
            message = "Высота меньше 16 пикселей. Нормировка формы ненадёжна."
        elif panel.public["clipped"]:
            code = "CLIPPED_SILHOUETTE"
            reasons.append(f"{role}:CLIPPED_SILHOUETTE")
            message = "Силуэт касается границы квадрата: форма может быть обрезана."
        if code:
            warnings.append({
                "code": code, "pair": None, "view": role, "severity": "uncertain",
                "message": message, "measured": panel.public.get("bbox"),
                "limit": "bbox not on panel border",
            })

    pairs: dict[str, dict[str, Any]] = {}
    for label, ra, rb in (("FB", "F", "B"), ("LR", "L", "R")):
        pair = _pair_analysis(panels[ra], panels[rb], label)
        pairs[label] = pair
        for warning in _pair_warnings(pair, label):
            warnings.append(warning)
    base["pairs"] = pairs
    dims = _dimensions(panels)
    if dims["reliable"]:
        # A common offset or scale error in both profiles cancels within LR.
        def group(pair, field):
            return sum(panels[k].public["bbox"][field] for k in pair) / 2
        vertical = group("LR","cy") - group("FB","cy")
        scale = (group("LR","height") - group("FB","height")) / dims["common_height_px"]
        dims.update(profile_center_dy_px=_r(vertical), profile_height_delta_relative=_r(scale))
        for value,limit,code,msg in (
            (vertical, max(2, 0.005*dims["common_height_px"]), "CROSS_VERTICAL_OFFSET", "У профилей и анфаса разный уровень по вертикали."),
            (scale, 0.01, "CROSS_HEIGHT_MISMATCH", "Средняя высота профилей расходится с видами спереди и сзади."),
        ):
            if abs(value)>limit:
                warnings.append(dict(code=code,pair="FB/LR",severity="check",message=msg,measured=_r(value),limit=_r(limit)))
    base["dimensions"] = dims
    base["profile_structure"] = _profile_structure(panels.get("L"), panels.get("R"))
    base["format_valid"] = True
    base["analysis_status"] = "measured" if dims["reliable"] else "uncertain"
    base["status_reasons"] = sorted(set(reasons))
    base["warnings"] = warnings
    base["warning_codes"] = _warning_codes(warnings)
    base["summary"] = _object_summary(base)
    return base


def _open_split(panel: PanelData) -> dict[str, Any]:
    """Horizontal sections through exterior background, excluding enclosed holes."""
    box=panel.public["bbox"]
    x,y,w,h=(box[k] for k in ("x0","y0","width","height"))
    filled=(panel.mask | panel.hole_mask)[y:y+h,x:x+w]
    min_span=max(3,math.ceil(w*.03))
    min_gap=max(4,math.ceil(w*.08))
    widths=np.zeros(h,dtype=int)
    for i,row in enumerate(filled):
        spans=[(a,b) for a,b in _runs_1d(row) if b-a+1>=min_span]
        for (_,b),(a,_) in zip(spans,spans[1:]):
            widths[i]=max(widths[i],a-b-1)
    spans=_runs_1d(widths>=min_gap)
    length=max((b-a+1 for a,b in spans),default=0)
    return dict(longest_open_split_rows=length,open_split_height_fraction=_r(length/h),
                max_open_split_px=int(widths.max()),persistent_open_split=length>=math.ceil(.1*h))


def _profile_structure(left: PanelData | None, right: PanelData | None) -> dict[str, Any]:
    def counts(panel: PanelData | None) -> dict[str, Any] | None:
        if panel is None or not panel.measured:
            return None
        topo = panel.public["topology"]
        return {
            **_open_split(panel),
            "component_count": topo["component_count"],
            "major_component_count": topo["major_component_count"],
            "hole_count": topo["hole_count"],
            "major_hole_count": topo["major_hole_count"],
            "column_span_count": topo["column_span_count"],
            "row_span_count": topo["row_span_count"],
            "max_column_gap_px": panel.public["max_column_gap_px"],
            "max_row_gap_px": panel.public["max_row_gap_px"],
        }
    lc, rc = counts(left), counts(right)
    eq = None
    all_eq = None
    if lc is not None and rc is not None:
        keys = ("major_component_count", "major_hole_count", "column_span_count", "row_span_count")
        eq = all(lc[k] == rc[k] for k in keys)
        keys_all = ("component_count", "hole_count", "column_span_count", "row_span_count")
        all_eq = all(lc[k] == rc[k] for k in keys_all)
    gap_signal = None
    if lc is not None and rc is not None:
        gap_signal = any(
            c["persistent_open_split"] or c["component_count"] > 1 or c["hole_count"] > 0
            or c["column_span_count"] > 1 or c["row_span_count"] > 1
            or c["max_column_gap_px"] > 0 or c["max_row_gap_px"] > 0
            for c in (lc, rc)
        )
    return {
        "meaning": "геометрический сигнал разнесённых ветвей/разрывов/внутренних проёмов в L и R",
        "L": lc, "R": rc,
        "mirror_major_counts_equal": eq,
        "mirror_all_counts_equal": all_eq,
        "gap_branch_or_opening_present": gap_signal,
    }


def _warning_codes(warnings: list[dict[str, Any]]) -> list[str]:
    seen: list[str] = []
    for w in warnings:
        code = w.get("code")
        if code and code not in seen:
            seen.append(code)
    return seen


def _object_summary(obj: dict[str, Any]) -> dict[str, Any]:
    pairs = obj.get("pairs", {})
    return {
        "pair_fb_available": bool(pairs.get("FB", {}).get("available")),
        "pair_lr_available": bool(pairs.get("LR", {}).get("available")),
        "pair_fb_reliable": bool(pairs.get("FB", {}).get("reliable")),
        "pair_lr_reliable": bool(pairs.get("LR", {}).get("reliable")),
        "warning_count": len(obj.get("warnings", [])),
        "warning_codes": obj.get("warning_codes", []),
        "depth_to_width_height_normalized": obj.get("dimensions", {}).get("depth_to_width_height_normalized"),
        "dimensions_reliable": bool(obj.get("dimensions", {}).get("reliable")),
    }


def analyze_directory(input_dir: Path) -> dict[str, Any]:
    files = sorted(
        (p for p in input_dir.iterdir() if p.is_file() and p.suffix.lower() == ".png"),
        key=lambda p: (p.name.casefold(), p.name),
    )
    objects: dict[str, Any] = {}
    for path in files:
        key = path.stem
        if key in objects:
            raise ValueError(f"duplicate object id: {key}")
        objects[key] = analyze_sheet(path)
    measured = sum(1 for o in objects.values() if o["analysis_status"] == "measured")
    return {
        "tool": {"name": "projection_geometry", "version": VERSION},
        "input": {
            "image_count": len(files), "expected_size": [EXPECTED_SIZE, EXPECTED_SIZE],
            "panel_size": PANEL_SIZE,
            "views": {k: {"row": v[0], "column": v[1], "description": v[2]} for k, v in VIEW_LAYOUT.items()},
        },
        "method": {
            "signal": "max(R,G,B) для каждого пикселя",
            "segmentation": f"signal >= {SEGMENT_THRESHOLD}; 8-связность; компоненты < {MIN_COMPONENT_AREA} px отброшены",
            "holes": f"фон 4-связности, не касающийся рамки, площадь >= {MIN_HOLE_AREA} px",
            "major_structures": (
                f"геометрически значимые ветви/просветы: площадь >= {MAJOR_COMPONENT_AREA}/"
                f"{MAJOR_HOLE_AREA} px; меньшие сохраняются в измерениях, но не сравниваются как топология"
            ),
            "reflection": "B и R отражаются горизонтально относительно оси панели x=(1024-1)/2",
            "pose_separation": (
                "сдвиг: разности bbox center/top/bottom; масштаб по высоте: hB/hA; "
                "форма: независимая нормировка высоты до 256 px, центрирование bbox, IoU и tolerant miss"
            ),
            "dimension_ratio": (
                "front_width_over_height = mean(w/h для F,B); "
                "profile_depth_over_height = mean(w/h для L,R); "
                "depth_to_width_height_normalized = profile_depth_over_height / front_width_over_height"
            ),
            "limits": LIMITS,
            "acceptance": "Нет автоматической приёмки/отклонения: только измерения и предупреждения для ручной проверки.",
        },
        "summary": {
            "image_count": len(files), "measured": measured, "uncertain": len(files) - measured,
            "objects_with_any_warning": sum(1 for o in objects.values() if o["warnings"]),
            "warning_count": sum(len(o["warnings"]) for o in objects.values()),
        },
        "rules": {"provided": False},
        "objects": objects,
    }


# ----------------------------- явные правила -----------------------------

_RULE_KEYS = set(RULE_DEFAULTS)
_OPTIONAL_RULE_KEYS = {key for key, value in RULE_DEFAULTS.items() if value is None}
_BOOL_RULES = {"require_equal_hole_count", "require_equal_component_count"}
_PAIR_LIMITS = {
    "max_height_rel_diff": ("scale", "height_rel_difference"),
    "max_width_rel_diff": ("scale", "width_after_height_scale_rel_difference"),
    "max_center_dx_px": ("placement", "center_dx_px"),
    "max_center_dy_px": ("placement", "center_dy_px"),
    "max_shape_iou_loss": ("shape", "silhouette_iou_loss"),
    "max_tolerant_miss": ("shape", "tolerant_miss_max"),
    "max_hole_xor_fraction": ("shape", "hole_xor_fraction_of_union"),
}
_DIM_LIMITS = {
    "min_depth_width_ratio": ("depth_to_width_height_normalized", "min"),
    "max_depth_width_ratio": ("depth_to_width_height_normalized", "max"),
    "min_front_width_over_height": ("front_width_over_height", "min"),
    "max_front_width_over_height": ("front_width_over_height", "max"),
    "min_profile_depth_over_height": ("profile_depth_over_height", "min"),
    "max_profile_depth_over_height": ("profile_depth_over_height", "max"),
}
_PROFILE_COUNT_LIMITS = {
    "min_profile_hole_count": ("hole_count", "min"),
    "max_profile_hole_count": ("hole_count", "max"),
    "min_profile_component_count": ("component_count", "min"),
    "max_profile_component_count": ("component_count", "max"),
    "min_profile_column_span_count": ("column_span_count", "min"),
    "max_profile_column_span_count": ("column_span_count", "max"),
}


def _validate_rule_map(raw: Any, where: str) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError(f"{where}: ожидается объект")
    unknown = set(raw) - _RULE_KEYS
    if unknown:
        raise ValueError(f"{where}: неизвестные правила: {sorted(unknown)}")
    clean: dict[str, Any] = {}
    for key, value in raw.items():
        if key in _BOOL_RULES:
            if not isinstance(value, bool):
                raise ValueError(f"{where}.{key}: ожидается boolean")
        elif key in ("min_profile_hole_count", "max_profile_hole_count",
                     "min_profile_component_count", "max_profile_component_count",
                     "min_profile_column_span_count", "max_profile_column_span_count"):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{where}.{key}: ожидается целое >= 0")
        else:
            if value is None and key in _OPTIONAL_RULE_KEYS:
                clean[key] = None
                continue
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) or float(value) < 0:
                raise ValueError(f"{where}.{key}: ожидается конечное число >= 0")
            value = float(value)
        clean[key] = value
    for lo, hi in (("min_depth_width_ratio", "max_depth_width_ratio"),
                   ("min_front_width_over_height", "max_front_width_over_height"),
                   ("min_profile_depth_over_height", "max_profile_depth_over_height"),
                   ("min_profile_hole_count", "max_profile_hole_count"),
                   ("min_profile_component_count", "max_profile_component_count"),
                   ("min_profile_column_span_count", "max_profile_column_span_count")):
        if clean.get(lo) is not None and clean.get(hi) is not None and clean[lo] > clean[hi]:
            raise ValueError(f"{where}: {lo} > {hi}")
    return clean


def validate_rules(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise ValueError("rules: ожидается JSON-объект")
    unknown = set(raw) - {"version", "defaults", "objects"}
    if unknown:
        raise ValueError(f"rules: неизвестные ключи: {sorted(unknown)}")
    if type(raw.get("version")) is not int or raw["version"] != 1:
        raise ValueError("rules.version: поддерживается только 1")
    defaults = raw.get("defaults", {})
    objects_raw = raw.get("objects", {})
    if not isinstance(defaults, dict) or not isinstance(objects_raw, dict):
        raise ValueError("rules.defaults и rules.objects должны быть объектами")
    defaults_clean = _validate_rule_map(defaults, "rules.defaults")
    objects: dict[str, dict[str, Any]] = {}
    for object_id, rule_map in objects_raw.items():
        if not isinstance(object_id, str) or not object_id:
            raise ValueError("rules.objects: идентификатор должен быть непустой строкой")
        objects[object_id] = _validate_rule_map(rule_map, f"rules.objects.{object_id}")
        _validate_rule_map({**defaults_clean, **objects[object_id]}, f"effective rules for {object_id}")
    return {"version": 1, "defaults": defaults_clean, "objects": objects}


def _rule_check(rule: str, scope: str, limit: Any, measured: Any, ok: bool | None,
                detail: str) -> dict[str, Any]:
    if ok is None:
        status = "not_evaluated"
    else:
        status = "pass" if ok else "fail"
    return {"rule": rule, "scope": scope, "limit": limit, "measured": measured,
            "status": status, "detail": detail}


def apply_rules(results: dict[str, Any], rules_raw: Any) -> dict[str, Any]:
    rules = validate_rules(rules_raw)
    objects = results["objects"]
    unknown_ids = sorted(set(rules["objects"]) - set(objects))
    if unknown_ids:
        raise ValueError(f"rules.objects: нет таких листов: {unknown_ids}")
    all_checks: list[dict[str, Any]] = []
    for object_id, obj in objects.items():
        limits = dict(rules["defaults"])
        limits.update(rules["objects"].get(object_id, {}))
        checks: list[dict[str, Any]] = []
        pairs = obj.get("pairs", {})
        for pair_name in ("FB", "LR"):
            pair = pairs.get(pair_name, {})
            for rule in _PAIR_LIMITS:
                if rule not in limits:
                    continue
                limit = limits[rule]
                if not pair.get("reliable"):
                    checks.append(_rule_check(rule, pair_name, limit, None, None,
                                              "Пара недоступна или недостоверна (пустой/обрезанный вид)."))
                    continue
                section, key = _PAIR_LIMITS[rule]
                measured = pair.get(section, {}).get(key)
                if measured is None and rule == "max_hole_xor_fraction":
                    measured = 0.0  # оба вида без просветов: несовпадение площади дыр равно нулю
                if measured is None:
                    checks.append(_rule_check(rule, pair_name, limit, None, None, "Показатель не определён."))
                    continue
                ok = abs(measured) <= limit
                checks.append(_rule_check(rule, pair_name, limit, measured, ok,
                                          f"|{key}| <= {limit}"))
            for rule in ("require_equal_hole_count", "require_equal_component_count"):
                if rule not in limits:
                    continue
                limit = limits[rule]
                if not pair.get("reliable"):
                    checks.append(_rule_check(rule, pair_name, limit, None, None,
                                              "Пара недоступна или недостоверна."))
                    continue
                key = "hole_count" if "hole" in rule else "component_count"
                equal = bool(pair.get("structure_equal", {}).get(key))
                measured = {
                    "a": pair.get("shape", {}).get(f"{key}_a"),
                    "b": pair.get("shape", {}).get(f"{key}_b"),
                }
                checks.append(_rule_check(rule, pair_name, limit, measured, (equal if limit else True),
                                          "равенство числа элементов" if limit else "правило отключено"))
        dims = obj.get("dimensions", {})
        for rule, (key, direction) in _DIM_LIMITS.items():
            if rule not in limits or limits[rule] is None:
                continue
            limit = limits[rule]
            measured = dims.get(key)
            if not dims.get("reliable") or measured is None:
                checks.append(_rule_check(rule, "object", limit, measured, None,
                                          "Размеры недостоверны или не определены."))
                continue
            ok = measured >= limit if direction == "min" else measured <= limit
            checks.append(_rule_check(rule, "object", limit, measured, ok,
                                      f"{key} {direction} limit"))
        for rule, (key, direction) in _PROFILE_COUNT_LIMITS.items():
            if rule not in limits or limits[rule] is None:
                continue
            limit = limits[rule]
            for view in ("L", "R"):
                panel = obj.get("panels", {}).get(view, {})
                measured = panel.get("topology", {}).get(key)
                if not panel.get("valid") or measured is None:
                    checks.append(_rule_check(rule, view, limit, measured, None,
                                              "Профиль недостоверен или не измерен."))
                    continue
                ok = measured >= limit if direction == "min" else measured <= limit
                checks.append(_rule_check(rule, view, limit, measured, ok,
                                          f"profile {key} {direction} limit"))
        summary = {
            "pass": sum(1 for c in checks if c["status"] == "pass"),
            "fail": sum(1 for c in checks if c["status"] == "fail"),
            "not_evaluated": sum(1 for c in checks if c["status"] == "not_evaluated"),
        }
        obj["rules"] = {"provided": True, "checks": checks, "summary": summary}
        all_checks.extend(checks)
    results["rules"] = {
        "provided": True, "version": 1, "objects_with_rule_maps": len(rules["objects"]),
        "summary": {
            "pass": sum(1 for c in all_checks if c["status"] == "pass"),
            "fail": sum(1 for c in all_checks if c["status"] == "fail"),
            "not_evaluated": sum(1 for c in all_checks if c["status"] == "not_evaluated"),
        },
        "note": "Правила только добавляют проверки; они не меняют analysis_status и не подавляют предупреждения.",
    }
    return results


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Измерения согласованности F/L/B/R без автоприёмки.",
    )
    parser.add_argument("--input", required=True, help="каталог с PNG-листами 2048x2048 RGB")
    parser.add_argument("--output", required=True, help="явный путь JSON-результата")
    parser.add_argument("--rules", help="необязательный JSON с явными ограничениями формы")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    input_dir = Path(args.input)
    output = Path(args.output)
    if not input_dir.is_dir():
        print(f"geometry: входной каталог не найден: {input_dir}", file=sys.stderr)
        return 2
    try:
        results = analyze_directory(input_dir)
        if args.rules:
            with Path(args.rules).open("r", encoding="utf-8") as handle:
                rules_raw = json.load(handle)
            results = apply_rules(results, rules_raw)
        text = json.dumps(results, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n"
        with output.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"geometry: {exc}", file=sys.stderr)
        return 2
    summary = results["summary"]
    print(
        f"geometry {VERSION}: images={summary['image_count']} "
        f"measured={summary['measured']} uncertain={summary['uncertain']} "
        f"warnings={summary['warning_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
