import json

from math import isfinite

from pydantic import ValidationError

from hvac_workflow import evaluate_room

from vrf_performance import DesignConditions

from vrf_selection_workflow import run_vrf_selection


# =====================================================
# TABLE HEADERS
# =====================================================

CAPACITY_HEADERS = [
    "Model",
    "Total (kW)",
    "Sensible (kW)",
    "Latent (kW)",
    "Result",
    "Rejection Reasons",
]

COMPATIBILITY_HEADERS = [
    "Indoor Model",
    "Outdoor Model",
    "Connection Ratio (%)",
    "Outdoor Capacity (kW)",
    "Result",
    "Rejection Reasons",
]


# =====================================================
# CLEAR VRF SCREENING RESULTS
# =====================================================

def clear_vrf_results():

    return (
        "",
        [],
        [],
        [],
        {},
    )


# =====================================================
# SCREENING ERROR REPORT
# =====================================================

def screening_error(message):

    return (
        f"### VRF Screening Blocked\n\n{message}",
        [],
        [],
        [],
        {},
    )


# =====================================================
# FORMAT INDOOR EQUIPMENT SCREENING TABLE
# =====================================================

def format_capacity_table(screening):

    if not screening:

        return []

    rows = []

    for unit in screening.get(
        "assessments",
        [],
    ):

        status = (
            "PASS"
            if unit["screening_passed"]
            else "FAIL"
        )

        reasons = "; ".join(
            unit.get("rejection_reasons", [])
        )

        rows.append([
            unit["model_id"],
            unit["total_capacity_kw"],
            unit["sensible_capacity_kw"],
            unit["latent_capacity_kw"],
            status,
            reasons,
        ])

    return rows


# =====================================================
# FORMAT COMPATIBILITY TABLE
# =====================================================

def format_compatibility_table(selection):

    rows = []

    for item in selection.get(
        "compatibility_assessments",
        [],
    ):

        assessment = item["assessment"]

        if assessment["compatibility_passed"]:

            status = "PASS"

        elif (
            assessment["compatibility_status"]
            == "not_run"
        ):

            status = "NOT RUN"

        else:

            status = "FAIL"

        reasons = "; ".join(
            assessment.get(
                "rejection_reasons",
                [],
            )
        )

        rows.append([
            item["indoor_model_id"],

            item["outdoor_model_id"],

            assessment.get(
                "connection_ratio_pct"
            ),

            assessment.get(
                "outdoor_available_capacity_kw"
            ),

            status,

            reasons,
        ])

    return rows


# =====================================================
# VALIDATE NUMERIC CONDITIONS
# =====================================================

def valid_number(value):

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and isfinite(value)
    )


# =====================================================
# MAIN VRF GUI SCREENING FUNCTION
# =====================================================

def screen_vrf_ui(
    room_json,
    confirmed_json,
    existing_report,
    indoor_wb_c,
    branch_length_m,
    elevation_m,
    total_piping_m,
):

    # -------------------------------------------------
    # STEP 1: Confirm engineering data
    # -------------------------------------------------

    if (
        confirmed_json is None
        or room_json != confirmed_json
    ):

        return screening_error(
            "Review and confirm the current "
            "HVAC engineering data first."
        )

    # -------------------------------------------------
    # STEP 2: Verify calculation status
    # -------------------------------------------------

    if isinstance(existing_report, str):

        try:

            existing_report = json.loads(
                existing_report
            )

        except json.JSONDecodeError:

            return screening_error(
                "Invalid engineering report."
            )

    if (
        not isinstance(existing_report, dict)
        or existing_report.get("calculation_status")
        != "calculated"
    ):

        return screening_error(
            "Complete the HVAC heat-gain "
            "calculation before equipment screening."
        )

    # -------------------------------------------------
    # STEP 3: Validate VRF operating conditions
    # -------------------------------------------------

    supplied_conditions = {

        "Indoor wet-bulb temperature":
            indoor_wb_c,

        "Equivalent branch piping length":
            branch_length_m,

        "Outdoor unit elevation":
            elevation_m,

        "Total equivalent piping length":
            total_piping_m,
    }

    missing_conditions = [

        name
        for name, value
        in supplied_conditions.items()
        if not valid_number(value)
    ]

    if missing_conditions:

        return screening_error(
            "Supply valid numeric values for:\n\n"
            + "\n".join(
                f"- {name}"
                for name in missing_conditions
            )
        )

    if total_piping_m < 0:

        return screening_error(
            "Total equivalent piping length "
            "cannot be negative."
        )

    try:

        # ---------------------------------------------
        # STEP 4: Recalculate confirmed engineering data
        # ---------------------------------------------

        room_data = json.loads(
            room_json
        )

        calculation_result = evaluate_room(
            room_data
        )

        calculation_report = calculation_result[
            "calculation_report"
        ]

        if (
            calculation_report["calculation_status"]
            != "calculated"
        ):

            return screening_error(
                "The current engineering inputs "
                "do not support a complete calculation."
            )

        validated_room = calculation_result[
            "validated_room_data"
        ]

        # ---------------------------------------------
        # STEP 5: Validate performance conditions
        # ---------------------------------------------

        conditions = DesignConditions.model_validate({

            "indoor_db_c":
                validated_room["indoor_target_c"],

            "indoor_wb_c":
                indoor_wb_c,

            "outdoor_db_c":
                validated_room["outdoor_design_c"],

            "equivalent_pipe_length_m":
                branch_length_m,

            "outdoor_above_indoor_m":
                elevation_m,
        })

        # ---------------------------------------------
        # STEP 6: Execute deterministic VRF screening
        # ---------------------------------------------

        selection = run_vrf_selection(
            calculation_result,
            conditions,
            total_piping_m,
        )

        # ---------------------------------------------
        # STEP 7: Prepare graphical tables
        # ---------------------------------------------

        nominal_table = format_capacity_table(
            selection.get("nominal_screening")
        )

        corrected_table = format_capacity_table(
            selection.get("corrected_screening")
        )

        compatibility_table = (
            format_compatibility_table(
                selection
            )
        )

        systems = selection.get(
            "compatible_systems",
            [],
        )

        # ---------------------------------------------
        # STEP 8: Generate selection summary
        # ---------------------------------------------

        status = selection["selection_status"]

        summary = f"""
### VRF Equipment Screening Results

**Selection status:** `{status}`

**Required total heat gain:**
{calculation_report['total_heat_gain_kw']:.3f} kW

**Compatible fictional systems:** {len(systems)}

"""

        if systems:

            summary += (
                "#### Compatible Demo Combinations\n\n"
            )

            for system in systems:

                summary += f"""
**Indoor unit:** {system['indoor_model_id']}

**Outdoor unit:** {system['outdoor_model_id']}

| Parameter | Value |
|---|---:|
| Corrected indoor total capacity | {system['corrected_indoor_total_kw']:.3f} kW |
| Corrected sensible capacity | {system['corrected_indoor_sensible_kw']:.3f} kW |
| Corrected latent capacity | {system['corrected_indoor_latent_kw']:.3f} kW |
| Available outdoor capacity | {system['outdoor_available_capacity_kw']:.3f} kW |
| Connection ratio | {system['connection_ratio_pct']:.2f}% |
| Outdoor capacity margin | {system['outdoor_capacity_margin_kw']:.3f} kW |

"""

        else:

            summary += (
                "No compatible fictional systems "
                "are available under the supplied "
                "conditions.\n\n"
            )

        summary += (
            "#### Engineering Warnings\n\n"
        )

        for warning in selection.get(
            "warnings",
            [],
        ):

            summary += f"- {warning}\n"

        summary += (
            "\n**Equipment selection ready: No**"
        )

        # ---------------------------------------------
        # STEP 9: Return graphical results
        # ---------------------------------------------

        return (
            summary,
            nominal_table,
            corrected_table,
            compatibility_table,
            selection,
        )

    except ValidationError as error:

        return screening_error(
            f"Engineering validation failed:\n\n{error}"
        )

    except (ValueError, TypeError, OSError) as error:

        return screening_error(
            f"VRF equipment screening error:\n\n{error}"
        )