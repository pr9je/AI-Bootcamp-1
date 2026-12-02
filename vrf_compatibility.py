from pathlib import Path
from typing import Literal
from math import isfinite

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from vrf_performance import DesignConditions


# =====================================================
# OUTDOOR UNIT SCHEMA
# =====================================================

class OutdoorUnitSpec(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        allow_inf_nan=False,
    )

    refrigerant_group: str

    nominal_capacity_kw: float = Field(gt=0)
    available_capacity_kw: float = Field(gt=0)

    min_connection_ratio_pct: float = Field(ge=0)
    max_connection_ratio_pct: float = Field(gt=0)

    max_indoor_units: int = Field(gt=0)

    max_branch_equivalent_m: float = Field(gt=0)
    max_total_equivalent_m: float = Field(gt=0)

    max_outdoor_above_m: float = Field(ge=0)
    max_outdoor_below_m: float = Field(ge=0)

    allowed_indoor_models: list[str] = Field(
        min_length=1
    )

    @model_validator(mode="after")
    def validate_limits(self):

        if (
            self.min_connection_ratio_pct
            > self.max_connection_ratio_pct
        ):
            raise ValueError(
                "Minimum connection ratio cannot "
                "exceed maximum connection ratio."
            )

        if (
            self.max_branch_equivalent_m
            > self.max_total_equivalent_m
        ):
            raise ValueError(
                "Branch piping limit cannot exceed "
                "total piping limit."
            )

        return self


# =====================================================
# COMPATIBILITY CATALOGUE SCHEMA
# =====================================================

class DemoCompatibilityTable(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    data_basis: Literal["fictional_demo"]

    source: str

    design_conditions: DesignConditions

    indoor_refrigerant_groups: dict[str, str]

    outdoor_units: dict[str, OutdoorUnitSpec]

    @model_validator(mode="after")
    def validate_catalogue(self):

        if not self.outdoor_units:
            raise ValueError(
                "No outdoor units are available."
            )

        for model_id, unit in self.outdoor_units.items():

            for indoor_id in unit.allowed_indoor_models:

                if (
                    indoor_id
                    not in self.indoor_refrigerant_groups
                ):
                    raise ValueError(
                        f"Unknown indoor model "
                        f"{indoor_id} in {model_id}."
                    )

                indoor_group = (
                    self.indoor_refrigerant_groups[indoor_id]
                )

                if indoor_group != unit.refrigerant_group:

                    raise ValueError(
                        f"Incorrect refrigerant group "
                        f"for {indoor_id} in {model_id}."
                    )

        return self


# =====================================================
# LOAD COMPATIBILITY DATA
# =====================================================

def load_demo_compatibility(path=None):

    if path is None:

        path = (
            Path(__file__).resolve().parent
            / "data"
            / "vrf_demo_compatibility.json"
        )

    path = Path(path)

    return DemoCompatibilityTable.model_validate_json(
        path.read_text(encoding="utf-8")
    )


# =====================================================
# BLOCKED COMPATIBILITY REPORT
# =====================================================

def not_run_report(reason):

    return {
        "compatibility_status": "not_run",
        "data_basis": "fictional_demo",
        "equipment_selection_ready": False,
        "compatibility_passed": False,
        "checks": {},
        "rejection_reasons": [reason],
    }


# =====================================================
# MAIN COMPATIBILITY ENGINE
# =====================================================

def check_demo_compatibility(
    corrected_screening,
    catalog,
    compatibility_table,
    outdoor_model_id,
    indoor_model_ids,
    total_equivalent_piping_m,
):

    # -------------------------------------------------
    # 1. Validate performance screening
    # -------------------------------------------------

    if corrected_screening.get("screening_scope") != (
        "fictional_demo_corrected_capacity"
    ):
        return not_run_report(
            "Corrected performance screening is required."
        )

    if corrected_screening.get("screening_status") not in {
        "demo_candidates_found",
        "no_demo_candidates",
    }:
        return not_run_report(
            "Corrected performance data is unavailable."
        )

    expected_conditions = (
        compatibility_table.design_conditions.model_dump()
    )

    if (
        corrected_screening.get("design_conditions")
        != expected_conditions
    ):
        return not_run_report(
            "Compatibility data does not support "
            "the supplied design conditions."
        )

    # -------------------------------------------------
    # 2. Validate equipment identifiers
    # -------------------------------------------------

    if outdoor_model_id not in (
        compatibility_table.outdoor_units
    ):
        return not_run_report(
            f"Unknown outdoor unit: {outdoor_model_id}"
        )

    if (
        not isinstance(indoor_model_ids, list)
        or not indoor_model_ids
        or any(
            not isinstance(model_id, str)
            for model_id in indoor_model_ids
        )
    ):
        return not_run_report(
            "Provide a non-empty list of indoor model IDs."
        )

    outdoor = (
        compatibility_table.outdoor_units[outdoor_model_id]
    )

    nominal_units = {
        unit.model_id: unit
        for unit in catalog
    }

    corrected_units = {
        unit["model_id"]: unit
        for unit in corrected_screening.get(
            "assessments", []
        )
    }

    for model_id in indoor_model_ids:

        if model_id not in nominal_units:
            return not_run_report(
                f"Unknown indoor unit: {model_id}"
            )

        if model_id not in corrected_units:
            return not_run_report(
                f"Corrected capacity missing: {model_id}"
            )

        if model_id not in (
            compatibility_table.indoor_refrigerant_groups
        ):
            return not_run_report(
                f"Refrigerant group missing: {model_id}"
            )

    # -------------------------------------------------
    # 3. Validate piping input
    # -------------------------------------------------

    if (
        isinstance(total_equivalent_piping_m, bool)
        or not isinstance(
            total_equivalent_piping_m,
            (int, float),
        )
        or not isfinite(total_equivalent_piping_m)
        or total_equivalent_piping_m < 0
    ):
        return not_run_report(
            "Total equivalent piping must be a "
            "finite, non-negative number."
        )

    conditions = compatibility_table.design_conditions

    branch_length = (
        conditions.equivalent_pipe_length_m
    )

    elevation = (
        conditions.outdoor_above_indoor_m
    )

    if total_equivalent_piping_m < branch_length:

        return not_run_report(
            "Total equivalent piping cannot be shorter "
            "than the branch equivalent piping length."
        )

    # -------------------------------------------------
    # 4. Calculate connected capacities
    # -------------------------------------------------

    nominal_connected_kw = sum(
        nominal_units[model_id].total_capacity_kw
        for model_id in indoor_model_ids
    )

    corrected_capacities = [
        corrected_units[model_id]["total_capacity_kw"]
        for model_id in indoor_model_ids
    ]

    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not isfinite(value)
        or value <= 0
        for value in corrected_capacities
    ):
        return not_run_report(
            "Invalid corrected indoor capacity."
        )

    corrected_connected_kw = sum(
        corrected_capacities
    )

    connection_ratio_pct = (
        nominal_connected_kw
        / outdoor.nominal_capacity_kw
        * 100
    )

    # -------------------------------------------------
    # 5. Connection ratio check
    # -------------------------------------------------

    ratio_ok = (
        outdoor.min_connection_ratio_pct
        <= connection_ratio_pct
        <= outdoor.max_connection_ratio_pct
    )

    # -------------------------------------------------
    # 6. Refrigerant group check
    # -------------------------------------------------

    refrigerant_ok = all(
        compatibility_table
        .indoor_refrigerant_groups[model_id]
        == outdoor.refrigerant_group
        for model_id in indoor_model_ids
    )

    # -------------------------------------------------
    # 7. Approved model combination check
    # -------------------------------------------------

    combination_ok = all(
        model_id in outdoor.allowed_indoor_models
        for model_id in indoor_model_ids
    )

    # -------------------------------------------------
    # 8. Connected indoor-unit count
    # -------------------------------------------------

    indoor_count_ok = (
        len(indoor_model_ids)
        <= outdoor.max_indoor_units
    )

    # -------------------------------------------------
    # 9. Piping length checks
    # -------------------------------------------------

    branch_piping_ok = (
        branch_length
        <= outdoor.max_branch_equivalent_m
    )

    total_piping_ok = (
        total_equivalent_piping_m
        <= outdoor.max_total_equivalent_m
    )

    # -------------------------------------------------
    # 10. Elevation check
    # -------------------------------------------------

    if elevation >= 0:

        elevation_ok = (
            elevation
            <= outdoor.max_outdoor_above_m
        )

    else:

        elevation_ok = (
            abs(elevation)
            <= outdoor.max_outdoor_below_m
        )

    # -------------------------------------------------
    # 11. Conservative outdoor capacity budget
    # -------------------------------------------------

    outdoor_capacity_ok = (
        outdoor.available_capacity_kw + 1e-9
        >= corrected_connected_kw
    )

    capacity_margin_kw = (
        outdoor.available_capacity_kw
        - corrected_connected_kw
    )

    # -------------------------------------------------
    # 12. Consolidate compatibility checks
    # -------------------------------------------------

    checks = {
        "connection_ratio": ratio_ok,
        "refrigerant_group": refrigerant_ok,
        "approved_combination": combination_ok,
        "indoor_unit_count": indoor_count_ok,
        "branch_piping": branch_piping_ok,
        "total_piping": total_piping_ok,
        "elevation": elevation_ok,
        "outdoor_capacity": outdoor_capacity_ok,
    }

    rejection_messages = {
        "connection_ratio":
            "Connection ratio outside permitted limits.",

        "refrigerant_group":
            "Indoor and outdoor refrigerant groups differ.",

        "approved_combination":
            "Indoor and outdoor model combination not permitted.",

        "indoor_unit_count":
            "Maximum connected indoor-unit count exceeded.",

        "branch_piping":
            "Branch equivalent piping limit exceeded.",

        "total_piping":
            "Total equivalent piping limit exceeded.",

        "elevation":
            "Permitted elevation difference exceeded.",

        "outdoor_capacity":
            "Insufficient outdoor capacity for simultaneous "
            "full corrected indoor output.",
    }

    rejection_reasons = [
        rejection_messages[name]
        for name, passed in checks.items()
        if not passed
    ]

    compatibility_passed = all(checks.values())

    # -------------------------------------------------
    # 13. Return compatibility report
    # -------------------------------------------------

    return {
        "compatibility_status": (
            "demo_compatible"
            if compatibility_passed
            else "demo_incompatible"
        ),

        "data_basis": "fictional_demo",

        "outdoor_model_id": outdoor_model_id,

        "indoor_model_ids": indoor_model_ids.copy(),

        "connected_indoor_units": len(indoor_model_ids),

        "nominal_connected_capacity_kw": round(
            nominal_connected_kw, 6
        ),

        "outdoor_nominal_capacity_kw":
            outdoor.nominal_capacity_kw,

        "connection_ratio_pct": round(
            connection_ratio_pct, 6
        ),

        "corrected_connected_capacity_kw": round(
            corrected_connected_kw, 6
        ),

        "outdoor_available_capacity_kw":
            outdoor.available_capacity_kw,

        "outdoor_capacity_margin_kw": round(
            capacity_margin_kw, 6
        ),

        "branch_equivalent_piping_m": branch_length,

        "total_equivalent_piping_m":
            total_equivalent_piping_m,

        "outdoor_above_indoor_m": elevation,

        "checks": checks,

        "compatibility_passed": compatibility_passed,

        "rejection_reasons": rejection_reasons,

        "equipment_selection_ready": False,

        "warnings": [
            "Fictional training catalogue only.",

            "Nominal kW values are used as simplified "
            "capacity index substitutes.",

            "The outdoor capacity check assumes simultaneous "
            "full corrected indoor output.",

            "Compatibility does not replace individual "
            "room-load capacity screening.",

            "Actual system capacity depends on manufacturer "
            "combination data and simultaneous design loads.",

            "Manufacturer verification and qualified "
            "engineering review are mandatory."
        ],
    }