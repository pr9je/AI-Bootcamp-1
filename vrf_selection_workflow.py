from hvac_workflow import evaluate_room

from vrf_equipment_selector import (
    load_demo_catalog,
    screen_vrf_units,
)

from vrf_performance import (
    load_demo_performance,
    screen_corrected_demo_units,
)

from vrf_compatibility import (
    load_demo_compatibility,
    check_demo_compatibility,
)


# =====================================================
# VRF EQUIPMENT SELECTION WORKFLOW
# =====================================================

def run_vrf_selection(
    calculation_result,
    conditions,
    total_equivalent_piping_m,
):

    calculation_report = calculation_result[
        "calculation_report"
    ]

    result = {
        "selection_status": "not_run",

        "selection_scope":
            "fictional_demo_single_room_system",

        "data_basis": "fictional_demo",

        "equipment_selection_ready": False,

        "calculation_report": calculation_report,

        "nominal_screening": None,

        "corrected_screening": None,

        "compatibility_assessments": [],

        "compatible_systems": [],

        "missing_inputs": [],

        "warnings": [
            "Simplified HVAC heat-gain model only.",
            "Fictional equipment catalogue only.",
            "No actual equipment selection approval.",
            "Manufacturer verification is required.",
            "Qualified engineering review is required.",
        ],
    }

    # -------------------------------------------------
    # STEP 1: Check calculation completeness
    # -------------------------------------------------

    if (
        calculation_report.get("calculation_status")
        != "calculated"
    ):

        result["missing_inputs"] = (
            calculation_report.get(
                "missing_inputs", []
            )
        )

        result["warnings"].append(
            "Equipment screening blocked because "
            "the room calculation is incomplete or invalid."
        )

        return result

    # -------------------------------------------------
    # STEP 2: Load engineering catalogues
    # -------------------------------------------------

    catalog = load_demo_catalog()

    performance_table = load_demo_performance()

    compatibility_table = load_demo_compatibility()

    # -------------------------------------------------
    # STEP 3: Nominal capacity screening
    # -------------------------------------------------

    nominal_screening = screen_vrf_units(
        calculation_report,
        catalog,
    )

    result["nominal_screening"] = (
        nominal_screening
    )

    # -------------------------------------------------
    # STEP 4: Corrected capacity screening
    # -------------------------------------------------

    corrected_screening = (
        screen_corrected_demo_units(
            calculation_result,
            conditions,
            catalog,
            performance_table,
        )
    )

    result["corrected_screening"] = (
        corrected_screening
    )

    if corrected_screening.get(
        "screening_status"
    ) not in {
        "demo_candidates_found",
        "no_demo_candidates",
    }:

        result["warnings"].append(
            "Corrected capacity screening could not "
            "be completed at the supplied conditions."
        )

        return result

    # -------------------------------------------------
    # STEP 5: Obtain corrected indoor candidates
    # -------------------------------------------------

    indoor_candidates = corrected_screening.get(
        "candidates", []
    )

    if not indoor_candidates:

        result["selection_status"] = (
            "no_corrected_indoor_candidates"
        )

        return result

    # -------------------------------------------------
    # STEP 6: Check indoor/outdoor combinations
    # -------------------------------------------------

    for indoor in indoor_candidates:

        indoor_model_id = indoor["model_id"]

        for outdoor_model_id in (
            compatibility_table.outdoor_units
        ):

            compatibility = (
                check_demo_compatibility(
                    corrected_screening,
                    catalog,
                    compatibility_table,
                    outdoor_model_id,
                    [indoor_model_id],
                    total_equivalent_piping_m,
                )
            )

            result[
                "compatibility_assessments"
            ].append({
                "indoor_model_id": indoor_model_id,

                "outdoor_model_id":
                    outdoor_model_id,

                "assessment": compatibility,
            })

            # Reject incompatible combinations

            if not compatibility.get(
                "compatibility_passed", False
            ):
                continue

            # Record compatible combinations

            system = {
                "indoor_model_id":
                    indoor_model_id,

                "outdoor_model_id":
                    outdoor_model_id,

                "unit_type":
                    indoor["unit_type"],

                "corrected_indoor_total_kw":
                    indoor["total_capacity_kw"],

                "corrected_indoor_sensible_kw":
                    indoor["sensible_capacity_kw"],

                "corrected_indoor_latent_kw":
                    indoor["latent_capacity_kw"],

                "outdoor_available_capacity_kw":
                    compatibility[
                        "outdoor_available_capacity_kw"
                    ],

                "connection_ratio_pct":
                    compatibility[
                        "connection_ratio_pct"
                    ],

                "outdoor_capacity_margin_kw":
                    compatibility[
                        "outdoor_capacity_margin_kw"
                    ],

                "indoor_capacity_margin_kw":
                    indoor["capacity_margin_kw"],

                "compatibility_passed": True,

                "equipment_selection_ready": False,

                "data_basis": "fictional_demo",
            }

            result["compatible_systems"].append(
                system
            )

    # -------------------------------------------------
    # STEP 7: Determine final screening status
    # -------------------------------------------------

    assessments = result[
        "compatibility_assessments"
    ]

    blocked_checks = [
        item
        for item in assessments
        if item["assessment"][
            "compatibility_status"
        ] == "not_run"
    ]

    if blocked_checks:

        result["warnings"].append(
            "One or more compatibility assessments "
            "could not be completed."
        )

    if result["compatible_systems"]:

        result["selection_status"] = (
            "demo_compatible_systems_found"
        )

    elif blocked_checks:

        result["selection_status"] = "not_run"

    else:

        result["selection_status"] = (
            "no_compatible_demo_systems"
        )

    # Equipment approval remains permanently blocked
    # for this fictional training workflow.

    result["equipment_selection_ready"] = False

    return result


# =====================================================
# COMPLETE ROOM CALCULATION + VRF SCREENING
# =====================================================

def calculate_and_select(
    raw_room_data,
    conditions,
    total_equivalent_piping_m,
):

    # Existing Step 11 backend

    calculation_result = evaluate_room(
        raw_room_data
    )

    # New Step 12 integrated backend

    selection_result = run_vrf_selection(
        calculation_result,
        conditions,
        total_equivalent_piping_m,
    )

    return {
        "calculation_result": calculation_result,

        "selection_result": selection_result,

        "equipment_selection_ready": False,
    }