
import csv
import math

from pathlib import Path
from dataclasses import dataclass


# -------------------------------------------------
# DEMONSTRATION INDOOR-UNIT DATA MODEL
# -------------------------------------------------

@dataclass(frozen=True)
class VRFIndoorUnit:

    model_id: str

    unit_type: str

    total_capacity_kw: float

    sensible_capacity_kw: float

    data_basis: str = "fictional_demo"

    def __post_init__(self):

        if self.data_basis != "fictional_demo":

            raise ValueError(
                "Only fictional demo catalogue data "
                "is supported in this development step."
            )

        if not self.model_id.startswith("DEMO-"):

            raise ValueError(
                "Demo model ID must start with DEMO-."
            )

        if not math.isfinite(self.total_capacity_kw):

            raise ValueError(
                "Total capacity must be finite."
            )

        if not math.isfinite(self.sensible_capacity_kw):

            raise ValueError(
                "Sensible capacity must be finite."
            )

        if self.total_capacity_kw <= 0:

            raise ValueError(
                "Total capacity must be positive."
            )

        if self.sensible_capacity_kw < 0:

            raise ValueError(
                "Sensible capacity cannot be negative."
            )

        if (
            self.sensible_capacity_kw
            > self.total_capacity_kw
        ):

            raise ValueError(
                "Sensible capacity cannot exceed "
                "total capacity."
            )

    @property
    def latent_capacity_kw(self):

        return round(
            self.total_capacity_kw
            - self.sensible_capacity_kw,
            6,
        )

    @property
    def sensible_heat_ratio(self):

        return round(
            self.sensible_capacity_kw
            / self.total_capacity_kw,
            6,
        )


# -------------------------------------------------
# LOAD DEMO EQUIPMENT CATALOGUE
# -------------------------------------------------

def load_demo_catalog(file_path=None):

    if file_path is None:

        file_path = (
            Path(__file__).parent
            / "data"
            / "vrf_demo_catalog.csv"
        )

    units = []

    seen_models = set()

    with open(
        file_path,
        mode="r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file)

        required_columns = {
            "model_id",
            "unit_type",
            "total_capacity_kw",
            "sensible_capacity_kw",
            "data_basis",
        }

        if not required_columns.issubset(
            reader.fieldnames or []
        ):

            raise ValueError(
                "Catalogue is missing required columns."
            )

        for row in reader:

            unit = VRFIndoorUnit(

                model_id=row["model_id"].strip(),

                unit_type=row["unit_type"].strip(),

                total_capacity_kw=float(
                    row["total_capacity_kw"]
                ),

                sensible_capacity_kw=float(
                    row["sensible_capacity_kw"]
                ),

                data_basis=row["data_basis"].strip(),
            )

            if unit.model_id in seen_models:

                raise ValueError(
                    f"Duplicate model ID: {unit.model_id}"
                )

            seen_models.add(unit.model_id)

            units.append(unit)

    if not units:

        raise ValueError("Equipment catalogue is empty.")

    return units


# -------------------------------------------------
# CAPACITY CHECK FOR ONE INDOOR UNIT
# -------------------------------------------------

def assess_indoor_unit(unit, requirements):

    required_total = requirements["total_kw"]

    required_sensible = requirements["sensible_kw"]

    required_latent = requirements["latent_kw"]

    tolerance = 0.000000001

    # Capacity checks

    total_ok = (
        unit.total_capacity_kw + tolerance
        >= required_total
    )

    sensible_ok = (
        unit.sensible_capacity_kw + tolerance
        >= required_sensible
    )

    latent_ok = (
        unit.latent_capacity_kw + tolerance
        >= required_latent
    )

    # Identify reasons for rejection

    rejection_reasons = []

    if not total_ok:

        rejection_reasons.append(
            "Insufficient total cooling capacity"
        )

    if not sensible_ok:

        rejection_reasons.append(
            "Insufficient sensible cooling capacity"
        )

    if not latent_ok:

        rejection_reasons.append(
            "Insufficient latent cooling capacity"
        )

    # Calculate available capacity margins

    total_margin = (
        unit.total_capacity_kw
        - required_total
    )

    sensible_margin = (
        unit.sensible_capacity_kw
        - required_sensible
    )

    latent_margin = (
        unit.latent_capacity_kw
        - required_latent
    )

    return {

        "model_id": unit.model_id,

        "unit_type": unit.unit_type,

        "data_basis": unit.data_basis,

        "total_capacity_kw":
            unit.total_capacity_kw,

        "sensible_capacity_kw":
            unit.sensible_capacity_kw,

        "latent_capacity_kw":
            unit.latent_capacity_kw,

        "equipment_shr":
            unit.sensible_heat_ratio,

        "total_capacity_ok": total_ok,

        "sensible_capacity_ok": sensible_ok,

        "latent_capacity_ok": latent_ok,

        "capacity_margin_kw": {

            "total": round(total_margin, 6),

            "sensible": round(sensible_margin, 6),

            "latent": round(latent_margin, 6),
        },

        "screening_passed": (
            total_ok
            and sensible_ok
            and latent_ok
        ),

        "rejection_reasons": rejection_reasons,
    }


# -------------------------------------------------
# MAIN VRF DEMO SCREENING ENGINE
# -------------------------------------------------

def screen_vrf_units(calculation_report, catalog):

    result = {

        "screening_status": None,

        "screening_scope":
            "fictional_demo_capacity_comparison",

        "equipment_selection_ready": False,

        "required_capacity_kw": None,

        "assessments": [],

        "candidates": [],

        "warnings": [
            "Fictional demonstration equipment data.",
            "Capacity screening only.",
            "Manufacturer performance corrections "
            "and system compatibility are not verified.",
            "Not suitable for actual equipment selection.",
        ],
    }

    # Reject incomplete engineering calculations

    if (
        calculation_report["calculation_status"]
        != "calculated"
    ):

        result["screening_status"] = "not_run"

        result["reason"] = (
            "A complete engineering calculation "
            "is required before capacity screening."
        )

        return result

    # Extract Python-calculated loads

    requirements = {

        "total_kw":
            calculation_report["total_heat_gain_kw"],

        "sensible_kw":
            calculation_report["sensible_heat_gain_kw"],

        "latent_kw":
            calculation_report["latent_heat_gain_kw"],
    }

    # Validate calculation values

    if any(
        value is None
        or isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < 0

        for value in requirements.values()
    ):

        result["screening_status"] = "not_run"

        result["reason"] = (
            "Cooling loads must be finite "
            "and non-negative."
        )

        return result

    if requirements["total_kw"] <= 0:

        result["screening_status"] = "not_run"

        result["reason"] = (
            "No positive combined cooling load "
            "is available for screening."
        )

        return result

    if not math.isclose(

        requirements["total_kw"],

        (
            requirements["sensible_kw"]
            + requirements["latent_kw"]
        ),

        rel_tol=0,

        abs_tol=0.000002,
    ):

        result["screening_status"] = "not_run"

        result["reason"] = (
            "Total heat gain is inconsistent "
            "with sensible and latent heat gains."
        )

        return result

    result["required_capacity_kw"] = requirements

    # Assess every indoor unit

    assessments = [

        assess_indoor_unit(unit, requirements)

        for unit in catalog
    ]

    # Keep only units that meet all three checks

    candidates = [

        unit

        for unit in assessments

        if unit["screening_passed"]
    ]

    # Sort by increasing total capacity
    # for demonstration purposes only

    candidates.sort(

        key=lambda unit: (
            unit["total_capacity_kw"],
            unit["model_id"],
        )
    )

    result["assessments"] = assessments

    result["candidates"] = candidates

    result["screening_status"] = (

        "demo_candidates_found"

        if candidates

        else "no_demo_candidates"
    )

    return result
