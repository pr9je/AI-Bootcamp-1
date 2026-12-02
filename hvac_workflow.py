
from copy import deepcopy

from hvac_expert_agent import (
    extract_hvac_room_data,
)

from hvac_room_schema import (
    calculate_validated_room,
)

from hvac_review_agents import (
    run_review_agents,
)

from hvac_logging import log_operation

# -------------------------------------------------
# STAGE 1: EXTRACT ENGINEERING DATA
# -------------------------------------------------
@log_operation("hvac_workflow")
def extract_room(question):
    """Extract engineering information using Groq."""

    return extract_hvac_room_data(
        question
    )


# -------------------------------------------------
# STAGE 2: VALIDATE AND CALCULATE
# -------------------------------------------------
@log_operation("hvac_workflow")
def evaluate_room(raw_data):
    """Validate data and run Python calculations."""

    return calculate_validated_room(
        raw_data
    )


# -------------------------------------------------
# STAGE 3: DETERMINISTIC ENGINEERING NOTES
# -------------------------------------------------

def build_engineering_notes(result):

    report = result["calculation_report"]

    notes = [
        "Python calculations are authoritative.",

        "AI-generated interpretations must be "
        "independently verified.",

        "Calculation completeness does not imply "
        "equipment selection approval.",
    ]

    roof = report["components"].get(
        "roof_conduction",
        {}
    )

    if roof.get("status") == "not_applicable":

        notes.append(
            "External roof conduction is not applicable "
            "under the simplified floor-location model. "
            "Verify actual roof exposure for real projects."
        )

    notes.append(
        "Ventilation and infiltration rates are "
        "supplied engineering inputs and are not "
        "inferred from floor location."
    )

    return notes


# -------------------------------------------------
# STAGE 4: FINAL ENGINEERING REPORT
# -------------------------------------------------
@log_operation("hvac_workflow")
def finalize_report(
    calculation_result,
    include_ai_review=False,
    client=None,
):
    """Combine calculated results and optional AI review."""

    # Preserve the original calculation result

    final_result = deepcopy(
        calculation_result
    )

    report = final_result[
        "calculation_report"
    ]

    # Review only complete calculations

    if report["calculation_status"] != "calculated":

        agent_results = {

            "status": "not_run",

            "reason": (
                "Engineering calculation is incomplete "
                "or contains invalid data."
            ),

            "analysis": None,

            "review": None,
        }

    elif not include_ai_review:

        agent_results = {

            "status": "not_requested",

            "analysis": None,

            "review": None,
        }

    else:

        agent_results = run_review_agents(
            final_result,
            client=client,
        )

    # Store AI commentary separately

    final_result["ai_review"] = agent_results

    # Add deterministic engineering notes

    final_result["engineering_notes"] = (
        build_engineering_notes(
            final_result
        )
    )

    return final_result


# -------------------------------------------------
# COMPLETE WORKFLOW FROM VALIDATED USER INPUTS
# -------------------------------------------------

def run_hvac_workflow(
    raw_data,
    include_ai_review=False,
    client=None,
):

    result = evaluate_room(
        raw_data
    )

    return finalize_report(
        result,
        include_ai_review=include_ai_review,
        client=client,
    )
