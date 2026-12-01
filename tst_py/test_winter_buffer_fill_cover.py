"""Unit tests for winter_buffer FILL/COVER + RTE helpers."""

from dao.prog.winter_buffer_logic import (
    apply_rte_to_fill_mask,
    compute_fill_mask,
    compute_pv_surplus_mask,
    compute_valley_mask,
    fill_allowed_by_rte,
    resolve_rte,
    runway_quota_kwh,
    valley_end_indices,
)


def test_resolve_rte_sources():
    r, src = resolve_rte(83.61, None, 70.0)
    assert src == "entity" and abs(r - 0.8361) < 1e-6
    r, src = resolve_rte(0, 90.0, 70.0)
    assert src == "override" and abs(r - 0.9) < 1e-6
    r, src = resolve_rte(None, None, 70.0)
    assert src == "floor" and abs(r - 0.7) < 1e-6


def test_fill_allowed_by_rte():
    # charge 0.10, sell 0.10, rte 0.84 -> need ~0.119 — fail
    assert fill_allowed_by_rte(0.10, 0.10, 0.84, 1.05) is False
    # sell high enough
    assert fill_allowed_by_rte(0.10, 0.15, 0.84, 1.05) is True
    # negative prices always ok
    assert fill_allowed_by_rte(-0.05, 0.0, 0.84, 1.05) is True


def test_valley_and_fill_mask():
    prices = [0.3, 0.05, 0.05, 0.05, 0.05, 0.2, 0.2, 0.2]
    valley = compute_valley_mask(prices, max_valleys=1, valley_max_hours=1.0, interval="15min")
    assert sum(valley) == 4
    pv = [False] * 8
    pv[6] = True
    fill = compute_fill_mask(valley, pv)
    assert fill[6] is True
    assert valley_end_indices(fill)[-1] >= 3


def test_rte_drops_uneconomic_grid_fill_keeps_pv():
    fill = [True, True, False]
    pv = [False, True, False]
    buy = [0.20, 0.20, 0.20]
    sell = [0.05, 0.05, 0.05]  # too low for RTE
    out = apply_rte_to_fill_mask(fill, pv, buy, sell, rte=0.84, margin=1.05)
    assert out[0] is False  # grid fill blocked
    assert out[1] is True  # PV surplus kept


def test_runway_quota():
    load = [2.0, 2.0, 2.0, 2.0]
    fill = [True, True, False, False]
    q = runway_quota_kwh(load, fill, hour_fraction=0.25, free_kwh_cap=10.0)
    assert abs(q - 1.0) < 1e-6  # 2*2*0.25


def test_pv_surplus_mask():
    pv = [1.0, 0.5, 0.0]
    base = [0.3, 0.4, 0.2]
    m = compute_pv_surplus_mask(pv, base, threshold_kw=0.2)
    assert m == [True, False, False]


if __name__ == "__main__":
    test_resolve_rte_sources()
    test_fill_allowed_by_rte()
    test_valley_and_fill_mask()
    test_rte_drops_uneconomic_grid_fill_keeps_pv()
    test_runway_quota()
    test_pv_surplus_mask()
    print("PASS")
