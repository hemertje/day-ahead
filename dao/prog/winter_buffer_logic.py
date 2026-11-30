"""Helpers for optional winter_buffer (vul-in-dal) soft costs."""

from __future__ import annotations

from typing import List, Sequence, Tuple


def valley_max_steps(valley_max_hours: float, interval: str) -> int:
    step_h = 1.0 if interval == "1hour" else 0.25
    return max(1, int(round(float(valley_max_hours) / step_h)))


def compute_valley_mask(
    prices: Sequence[float],
    max_valleys: int = 2,
    valley_max_hours: float = 4.0,
    interval: str = "15min",
) -> List[bool]:
    """Mark up to max_valleys cheapest contiguous windows.

    Windows are chosen greedily by lowest mean price; selected intervals
    are removed from further consideration. Returns a bool mask length == len(prices).
    """
    u = len(prices)
    mask = [False] * u
    if u == 0 or max_valleys <= 0:
        return mask

    width = min(valley_max_steps(valley_max_hours, interval), u)
    available = [True] * u

    for _ in range(int(max_valleys)):
        best_i = -1
        best_mean = None
        for i in range(0, u - width + 1):
            if not all(available[i : i + width]):
                continue
            window = prices[i : i + width]
            mean = sum(window) / width
            if best_mean is None or mean < best_mean:
                best_mean = mean
                best_i = i
        if best_i < 0:
            break
        for j in range(best_i, best_i + width):
            mask[j] = True
            available[j] = False

    return mask


def valley_end_indices(mask: Sequence[bool]) -> List[int]:
    """Last index of each contiguous True run in the valley mask."""
    ends: List[int] = []
    in_run = False
    for i, flag in enumerate(mask):
        if flag:
            in_run = True
        elif in_run:
            ends.append(i - 1)
            in_run = False
    if in_run:
        ends.append(len(mask) - 1)
    return ends


def winter_buffer_active(wb, ha_getter, now_month: int) -> Tuple[bool, dict]:
    """Resolve whether winter_buffer applies; return (active, resolved params)."""
    if wb is None:
        return False, {}
    enabled = bool(wb.enabled.resolve(ha_getter))
    months = list(wb.months or [])
    in_season = (not months) or (int(now_month) in months)
    active = enabled and in_season
    params = {
        "max_valleys": int(wb.max_valleys.resolve(ha_getter)),
        "valley_max_hours": float(wb.valley_max_hours.resolve(ha_getter)),
        "soc_target": float(wb.soc_target.resolve(ha_getter)),
        "soc_reserve": float(wb.soc_reserve.resolve(ha_getter)),
        "fill_penalty": float(wb.fill_penalty_eur_per_kwh.resolve(ha_getter)),
        "idle_import_penalty": float(
            wb.idle_import_penalty_eur_per_kwh.resolve(ha_getter)
        ),
        "wp_runway_penalty": float(
            wb.wp_runway_penalty_eur_per_kwh.resolve(ha_getter)
        ),
        "pv_underbias": float(wb.pv_winter_underbias.resolve(ha_getter)),
        "pv_intraday_scale": bool(wb.pv_intraday_scale.resolve(ha_getter)),
    }
    return active, params
