"""Optional winter buffer (vul-in-dal) profile for minimize-cost MILP."""

from typing import List
from pydantic import Field

from .base import DAOConfigBaseModel, FlexBool, FlexFloat, FlexInt


class WinterBufferConfig(DAOConfigBaseModel):
    """Soft winter buffer on top of minimize cost — no extra MIP binaries.

    When active: prefer charging in the cheapest valleys toward soc_target,
    discourage grid import outside valleys, optionally under-bias PV.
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
        description="Target SoC (%) at end of each valley",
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
        default_factory=lambda: FlexFloat(value=0.02),
        description="Soft cost per kWh short of soc_target after a valley",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 7,
            "x-unit": "euro/kWh",
        },
    )
    idle_import_penalty_eur_per_kwh: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=0.05),
        description="Extra cost on grid import (c_l) outside valleys",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 8,
            "x-unit": "euro/kWh",
        },
    )
    wp_runway_penalty_eur_per_kwh: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=0.03),
        description="Reserved for WP runway soft cost (phase 1: logged only)",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 9,
            "x-unit": "euro/kWh",
        },
    )
    pv_intraday_scale: FlexBool = Field(
        default_factory=lambda: FlexBool(value=False),
        description="Scale remaining PV by actual/forecast ratio (needs production entity; phase 1 off)",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 10,
        },
    )
    pv_winter_underbias: FlexFloat = Field(
        default_factory=lambda: FlexFloat(value=0.85),
        description="Multiply PV forecast by this factor when winter buffer is active",
        json_schema_extra={
            "x-ui-group": "DAO",
            "x-ui-section": "Winter buffer",
            "x-order": 11,
        },
    )
