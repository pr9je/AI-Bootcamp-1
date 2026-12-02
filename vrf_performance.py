
import json

from pathlib import Path
from dataclasses import replace
from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    model_validator,
)

from vrf_equipment_selector import (
    screen_vrf_units,
)


# -------------------------------------------------
# SCHEMA 1: DESIGN OPERATING CONDITIONS
# -------------------------------------------------

class DesignConditions(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid",
        allow_inf_nan=False,
        frozen=True,
    )

    indoor_db_c: float

    indoor_wb_c: float

    outdoor_db_c: float

    equivalent_pipe_length_m: float = Field(
        ge=0
    )

    outdoor_above_indoor_m: float

    @model_validator(mode="after")
    def validate_conditions(self):

        if self.indoor_wb_c > self.indoor_db_c:

            raise ValueError(
                "Indoor wet-bulb temperature "
                "cannot exceed dry-bulb temperature."
            )

        if (
            abs(self.outdoor_above_indoor_m)
            > self.equivalent_pipe_length_m
        ):

            raise ValueError(
                "Elevation difference cannot exceed "
                "equivalent piping length."
            )

        return self


# -------------------------------------------------
# SCHEMA 2: CAPACITY CORRECTION FACTORS
# -------------------------------------------------

class CapacityFactors(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid",
        allow_inf_nan=False,
        frozen=True,
    )

    total_capacity_factor: float = Field(
        gt=0
    )

    sensible_capacity_factor: float = Field(
        gt=0
    )


# -------------------------------------------------
# SCHEMA 3: DEMO PERFORMANCE DATASET
# -------------------------------------------------

class DemoPerformanceTable(BaseModel):

    model_config = ConfigDict(
        strict=True,
        extra="forbid",
        allow_inf_nan=False,
    )

    data_basis: Literal["fictional_demo"]

    source: str

    design_conditions: DesignConditions

    corrections: dict[str, CapacityFactors]


# -------------------------------------------------
# LOAD PERFORMANCE DATA
# -------------------------------------------------

def load_demo_performance(file_path=None):

    if file_path is None:

        file_path = (
            Path(__file__).parent
            / "data"
            / "vrf_demo_performance.json"
        )

    with open(
        file_path,
        mode="r",
        encoding="utf-8-sig",
    ) as file:

        raw_data = json.load(file)

    return DemoPerformanceTable.model_validate(
        raw_data
    )


# -------------------------------------------------
# APPLY CAPACITY CORRECTIONS
# -------------------------------------------------

def apply_capacity_correction(unit, factors):

    corrected_total = round(

        unit.total_capacity_kw
        * factors.total_capacity_factor,

        6,
    )

    corrected_sensible = round(

        unit.sensible_capacity_kw
        * factors.sensible_capacity_factor,

        6,
    )

    # Create a new corrected unit without
    # modifying the original catalogue

    corrected_unit = replace(

        unit,

        total_capacity_kw=corrected_total,

        sensible_capacity_kw=corrected_sensible,
    )

    return corrected_unit


# -------------------------------------------------
# INCOMPLETE PERFORMANCE DATA RESPONSE
# -------------------------------------------------

def unavailable_screening(reason):

    return {

        "screening_status": "not_run",

        "screening_scope":
            "fictional_demo_corrected_capacity",

        "equipment_selection_ready": False,

        "reason": reason,

        "candidates": [],

        "assessments": [],

        "warnings": [
            "Fictional demonstration data only.",
            "Actual equipment selection is not approved.",
        ],
    }


# -------------------------------------------------
# CORRECTED EQUIPMENT SCREENING
# -------------------------------------------------

def screen_corrected_demo_units(
    calculation_result,
    conditions,
    catalog,
    performance_table,
):

    report = calculation_result[
        "calculation_report"
    ]

    room = calculation_result[
        "validated_room_data"
    ]

    # STEP 1: Check engineering calculation status

    if report["calculation_status"] != "calculated":

        return unavailable_screening(
            "Complete engineering calculation required."
        )

    # STEP 2: Ensure room and equipment dry-bulb
    # operating conditions agree

    if (
        conditions.indoor_db_c
        != room["indoor_target_c"]

        or conditions.outdoor_db_c
        != room["outdoor_design_c"]
    ):

        return unavailable_screening(
            "Equipment operating temperatures "
            "do not match room calculation conditions."
        )

    # STEP 3: Require exact performance-data match

    if conditions != performance_table.design_conditions:

        return unavailable_screening(
            "No performance data for these exact "
            "operating conditions. "
            "Interpolation or extrapolation "
            "is not supported."
        )

    # STEP 4: Confirm all models have correction data

    missing_models = [

        unit.model_id

        for unit in catalog

        if unit.model_id
        not in performance_table.corrections
    ]

    if missing_models:

        return unavailable_screening(

            "Missing correction data for: "
            + ", ".join(missing_models)
        )

    # STEP 5: Apply model-specific corrections

    corrected_catalog = []

    correction_details = []

    for unit in catalog:

        factors = performance_table.corrections[
            unit.model_id
        ]

        corrected = apply_capacity_correction(
            unit,
            factors,
        )

        corrected_catalog.append(
            corrected
        )

        correction_details.append({

            "model_id": unit.model_id,

            "nominal_total_capacity_kw":
                unit.total_capacity_kw,

            "nominal_sensible_capacity_kw":
                unit.sensible_capacity_kw,

            "total_capacity_factor":
                factors.total_capacity_factor,

            "sensible_capacity_factor":
                factors.sensible_capacity_factor,

            "corrected_total_capacity_kw":
                corrected.total_capacity_kw,

            "corrected_sensible_capacity_kw":
                corrected.sensible_capacity_kw,

            "corrected_latent_capacity_kw":
                corrected.latent_capacity_kw,

            "corrected_shr":
                corrected.sensible_heat_ratio,
        })

    # STEP 6: Reuse the existing screening engine

    screening = screen_vrf_units(
        report,
        corrected_catalog,
    )

    # STEP 7: Preserve performance-data context

    screening["screening_scope"] = (
        "fictional_demo_corrected_capacity"
    )

    screening["design_conditions"] = (
        conditions.model_dump()
    )

    screening["performance_data_source"] = (
        performance_table.source
    )

    screening["correction_details"] = (
        correction_details
    )

    screening["equipment_selection_ready"] = False

    screening["warnings"].append(
        "Correction factors are fictional and valid "
        "only for the demonstrated operating conditions."
    )

    screening["warnings"].append(
        "Outdoor-unit combination, fan conditions "
        "and complete system compatibility "
        "have not been verified."
    )

    return screening
