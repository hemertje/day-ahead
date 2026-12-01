"""Optional winter buffer FILL/COVER profile for minimize-cost MILP."""

from typing import List, Optional
from pydantic import Field

from .base import DAOConfigBaseModel, FlexBool, FlexFloat, FlexInt


class WinterBufferConfig(DAOConfigBaseModel):
    """Winter FILL/COVER on minimize cost — soft only, no extra MIP binaries.

    FILL: charge in cheap valleys / PV surplus (RTE-gated for grid).
    COVER: discourage idle grid import outside FILL (nul-op-meter intent).
    """

    enabled: FlexBool = Field(
        default_factory=lambda: FlexBool(value=False),
        description="Enable winter buffer (literal bool or HA entity)",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 1,
        },
    )
    months: List[int] = Field(
        default_factory=lambda: [11, 12, 1, 2, 3],
        description="Calendar months when winter buffer may activate",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 2,
        },
    )
    max_valleys: FlexInt = Field(
        default_factory=lambda: FlexInt(value=2),
        description="Max number of cheap charge valleys per horizon",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 3,
        },
    )
    valley_max_hours: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=4.0),
        description="Max length of one valley in hours",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 4,
            "x-unit": "hour",
        },
    )
    soc_target: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=95.0),
        description="Soft SoC target (%) at end of FILL windows (sanity cap)",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 5,
            "x-unit": "%",
        },
    )
    soc_reserve: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=25.0),
        description="Raise effective optimal_lower_level floor while active (%)",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 6,
            "x-unit": "%",
        },
    )
    fill_penalty_eur_per_kwh: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=0.15),
        description="Legacy alias: soft cost per kWh short of FILL target",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 7,
            "x-unit": "euro/kWh",
        },
    )
    fill_deficit_penalty_eur_per_kwh: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=0.15),
        description="Soft cost per kWh short of FILL SoC/runway target",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 8,
            "x-unit": "euro/kWh",
        },
    )
    idle_import_penalty_eur_per_kwh: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=0.25),
        description="Legacy alias: extra cost on grid import outside FILL",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 9,
            "x-unit": "euro/kWh",
        },
    )
    cover_idle_import_penalty_eur_per_kwh: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=0.25),
        description="COVER: extra cost on grid import (c_l) outside FILL windows",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 10,
            "x-unit": "euro/kWh",
        },
    )
    wp_runway_penalty_eur_per_kwh: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=0.03),
        description="Reserved WP runway soft cost",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 11,
            "x-unit": "euro/kWh",
        },
    )
    pv_intraday_scale: FlexBool = Field(
        default_factory=lambda: FlexBool(value=False),
        description="Scale remaining PV by actual/forecast ratio",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 12,
        },
    )
    pv_winter_underbias: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=0.85),
        description="Multiply PV forecast when winter buffer is active",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 13,
        },
    )
    pv_surplus_threshold_kw: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=0.2),
        description="PV minus baseload (kW) to count as PV-surplus FILL",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 14,
            "x-unit": "kW",
        },
    )
    rte_entity: Optional[str] = Field(
        default="sensor.zendure_rte_total",
        description="HA entity for live RTE % (Zendure)",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 15,
        },
    )
    rte_override_pct: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=0.0),
        description="If >0, override RTE entity (%); 0 = use entity/floor",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 16,
            "x-unit": "%",
        },
    )
    rte_floor_pct: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=70.0),
        description="RTE floor (%) if entity missing/0",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 17,
            "x-unit": "%",
        },
    )
    rte_margin: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=1.05),
        description="Safety factor on RTE break-even (>=1)",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 18,
        },
    )
    rte_gate_enabled: FlexBool = Field(
        default_factory=lambda: FlexBool(value=True),
        description="Gate grid-FILL hours by Zendure RTE vs price spread",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 19,
        },
    )
