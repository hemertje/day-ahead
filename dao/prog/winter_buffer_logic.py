"""Helpers for optional winter_buffer FILL/COVER (nul-op-meter) soft costs."""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple


def valley_max_steps(valley_max_hours: float, interval: str) -> int:
    step_h = 1.0 if interval == "1hour" else 0.25
    return max(1, int(round(float(valley_max_hours) / step_h)))


def compute_valley_mask(
    prices: Sequence[float],
    max_valleys: int = 2,
    valley_max_hours: float = 4.0,
    interval: str = "15min",
) -> List[bool]:
    """Mark up to max_valleys cheapest contiguous windows."""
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


def compute_pv_surplus_mask(
    pv_ac: Sequence[float],
    baseload: Sequence[float],
    threshold_kw: float = 0.2,
) -> List[bool]:
    """Hours where PV exceeds baseload by threshold (kW)."""
    u = min(len(pv_ac), len(baseload))
    return [
        (float(pv_ac[i]) - float(baseload[i])) >= float(threshold_kw) for i in range(u)
    ] + [False] * (len(pv_ac) - u)


def compute_fill_mask(
    valley_mask: Sequence[bool],
    pv_surplus_mask: Optional[Sequence[bool]] = None,
) -> List[bool]:
    """FILL = valley OR PV surplus."""
    u = len(valley_mask)
    pv = list(pv_surplus_mask) if pv_surplus_mask is not None else [False] * u
    if len(pv) < u:
        pv = pv + [False] * (u - len(pv))
    return [bool(valley_mask[i] or pv[i]) for i in range(u)]


def resolve_rte(
    entity_pct: Optional[float],
    override_pct: Optional[float],
    floor_pct: float = 70.0,
) -> Tuple[float, str]:
    """Return (rte fraction 0.5..1.0, source label)."""
    if override_pct is not None and float(override_pct) > 0:
        pct = float(override_pct)
        source = "override"
    elif entity_pct is not None and float(entity_pct) > 0:
        pct = float(entity_pct)
        source = "entity"
    else:
        pct = float(floor_pct)
        source = "floor"
    pct = max(50.0, min(100.0, pct))
    return pct / 100.0, source


def fill_allowed_by_rte(
    p_charge: float,
    p_discharge_equiv: float,
    rte: float,
    margin: float = 1.05,
) -> bool:
    """True if discharge value covers charge cost after RTE loss + margin.

    Negative charge prices always allowed. Requires rte in (0, 1].
    """
    if p_charge < 0:
        return True
    rte = max(0.5, min(1.0, float(rte)))
    margin = max(1.0, float(margin))
    # Need p_discharge_equiv >= p_charge / rte * margin
    return float(p_discharge_equiv) >= (float(p_charge) / rte) * margin


def apply_rte_to_fill_mask(
    fill_mask: Sequence[bool],
    pv_surplus_mask: Sequence[bool],
    prices_buy: Sequence[float],
    prices_sell: Sequence[float],
    rte: float,
    margin: float,
) -> List[bool]:
    """Drop grid-FILL hours that fail RTE; keep PV-surplus FILL."""
    out: List[bool] = []
    for i, is_fill in enumerate(fill_mask):
        if not is_fill:
            out.append(False)
            continue
        if i < len(pv_surplus_mask) and pv_surplus_mask[i]:
            out.append(True)
            continue
        p_in = float(prices_buy[i]) if i < len(prices_buy) else 0.0
        p_out = float(prices_sell[i]) if i < len(prices_sell) else p_in
        out.append(fill_allowed_by_rte(p_in, p_out, rte, margin))
    return out


def runway_quota_kwh(
    load_kw: Sequence[float],
    fill_mask: Sequence[bool],
    hour_fraction: float,
    free_kwh_cap: Optional[float] = None,
) -> float:
    """Expected kWh to cover in COVER slots until next FILL (sum of load)."""
    u = min(len(load_kw), len(fill_mask))
    if u == 0:
        return 0.0
    # From start: accumulate COVER load until first FILL ends… simpler:
    # sum load on all COVER hours in horizon (conservative runway for soft deficit).
    total = 0.0
    for i in range(u):
        if not fill_mask[i]:
            total += max(0.0, float(load_kw[i])) * float(hour_fraction)
    if free_kwh_cap is not None:
        total = min(total, max(0.0, float(free_kwh_cap)))
    return total


def winter_buffer_active(wb, ha_getter, now_month: int) -> Tuple[bool, dict]:
    """Resolve whether winter_buffer applies; return (active, resolved params)."""
    if wb is None:
        return False, {}
    enabled = bool(wb.enabled.resolve(ha_getter))
    months = list(wb.months or [])
    in_season = (not months) or (int(now_month) in months)
    active = enabled and in_season

    def _opt_float(name: str, default: float) -> float:
        field = getattr(wb, name, None)
        if field is None:
            return float(default)
        return float(field.resolve(ha_getter))

    def _opt_bool(name: str, default: bool) -> bool:
        field = getattr(wb, name, None)
        if field is None:
            return bool(default)
        return bool(field.resolve(ha_getter))

    if hasattr(wb, "fill_deficit_penalty_eur_per_kwh"):
        fill_pen = float(wb.fill_deficit_penalty_eur_per_kwh.resolve(ha_getter))
    else:
        fill_pen = float(wb.fill_penalty_eur_per_kwh.resolve(ha_getter))
    if hasattr(wb, "cover_idle_import_penalty_eur_per_kwh"):
        idle_pen = float(wb.cover_idle_import_penalty_eur_per_kwh.resolve(ha_getter))
    else:
        idle_pen = float(wb.idle_import_penalty_eur_per_kwh.resolve(ha_getter))

    rte_entity = getattr(wb, "rte_entity", None)
    rte_entity_id = None
    if isinstance(rte_entity, str):
        rte_entity_id = rte_entity
    elif rte_entity is not None:
        rte_entity_id = getattr(rte_entity, "value", None)

    rte_override = None
    ov_field = getattr(wb, "rte_override_pct", None)
    if ov_field is not None:
        try:
            ov = ov_field.resolve(ha_getter)
            if ov is not None and float(ov) > 0:
                rte_override = float(ov)
        except Exception:
            rte_override = None

    entity_pct = None
    if isinstance(rte_entity_id, str) and "." in rte_entity_id:
        try:
            entity_pct = float(ha_getter(rte_entity_id))
        except Exception:
            entity_pct = None

    rte_floor = _opt_float("rte_floor_pct", 70.0)
    rte_margin = _opt_float("rte_margin", 1.05)
    rte_gate = _opt_bool("rte_gate_enabled", True)
    rte, rte_source = resolve_rte(entity_pct, rte_override, rte_floor)

    params = {
        "max_valleys": int(wb.max_valleys.resolve(ha_getter)),
        "valley_max_hours": float(wb.valley_max_hours.resolve(ha_getter)),
        "soc_target": float(wb.soc_target.resolve(ha_getter)),
        "soc_reserve": float(wb.soc_reserve.resolve(ha_getter)),
        "fill_penalty": fill_pen,
        "idle_import_penalty": idle_pen,
        "wp_runway_penalty": float(
            wb.wp_runway_penalty_eur_per_kwh.resolve(ha_getter)
        ),
        "pv_underbias": float(wb.pv_winter_underbias.resolve(ha_getter)),
        "pv_intraday_scale": bool(wb.pv_intraday_scale.resolve(ha_getter)),
        "rte": rte,
        "rte_source": rte_source,
        "rte_margin": rte_margin,
        "rte_gate_enabled": rte_gate,
        "pv_surplus_threshold_kw": _opt_float("pv_surplus_threshold_kw", 0.2),
    }
    return active, params
