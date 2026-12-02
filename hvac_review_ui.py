import json

from groq import APIError, RateLimitError

from pydantic import ValidationError

from hvac_workflow import (
    evaluate_room,
    finalize_report,
)


# =====================================================
# CLEAR AI REVIEW RESULTS
# =====================================================

def clear_ai_review():

    return (
        "",
        {},
        {},
        "",
        {},
    )


# =====================================================
# AI REVIEW ERROR HANDLER
# =====================================================

def review_error(message):

    return (
        message,
        {},
        {},
        "",
        {},
    )


# =====================================================
# MULTI-AGENT ENGINEERING REVIEW
# =====================================================

def run_ai_review_ui(
    room_json,
    confirmed_json,
    existing_report,
):

    # -------------------------------------------------
    # STEP 1: Verify engineering confirmation
    # -------------------------------------------------

    if (
        confirmed_json is None
        or room_json != confirmed_json
    ):

        return review_error(
            "AI review blocked. "
            "Review and confirm the current "
            "engineering data first."
        )

    # -------------------------------------------------
    # STEP 2: Verify existing calculation report
    # -------------------------------------------------

    if isinstance(existing_report, str):

        try:

            existing_report = json.loads(
                existing_report
            )

        except json.JSONDecodeError:

            return review_error(
                "Invalid engineering calculation report."
            )

    if (
        not isinstance(existing_report, dict)
        or existing_report.get("calculation_status")
        != "calculated"
    ):

        return review_error(
            "AI review blocked. "
            "Complete the HVAC heat-gain "
            "calculation first."
        )

    try:

        # ---------------------------------------------
        # STEP 3: Revalidate confirmed engineering data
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

            return review_error(
                "The current engineering data "
                "does not support a complete calculation."
            )

        # ---------------------------------------------
        # STEP 4: Execute existing AI review workflow
        # ---------------------------------------------

        final_result = finalize_report(
            calculation_result,
            include_ai_review=True,
        )

        # ---------------------------------------------
        # STEP 5: Extract agent responses
        # ---------------------------------------------

        ai_review = final_result.get(
            "ai_review",
            {},
        )

        review_status = ai_review.get(
            "status",
            "unknown",
        )

        analyst_result = (
            ai_review.get("analysis") or {}
        )

        reviewer_result = (
            ai_review.get("review") or {}
        )

        # ---------------------------------------------
        # STEP 6: Prepare engineering notes
        # ---------------------------------------------

        engineering_notes = final_result.get(
            "engineering_notes",
            [],
        )

        notes_text = "\n".join(
            f"- {note}"
            for note in engineering_notes
        )

        notes_text += (
            "\n\n"
            "- This AI review interprets the HVAC "
            "heat-gain calculation only.\n"
            "- AI responses cannot override Python "
            "engineering decisions.\n"
            "- Fictional VRF equipment screening "
            "does not constitute equipment approval.\n"
            "- Actual equipment selection requires "
            "manufacturer verification and qualified "
            "engineering review."
        )

        # ---------------------------------------------
        # STEP 7: Generate review status
        # ---------------------------------------------

        if review_status == "completed":

            status_message = (
                "AI Engineering Review Completed"
            )

        else:

            status_message = (
                f"AI review status: {review_status}. "
                "The deterministic HVAC calculation "
                "remains available."
            )

        # ---------------------------------------------
        # STEP 8: Return graphical results
        # ---------------------------------------------

        return (
            status_message,
            analyst_result,
            reviewer_result,
            notes_text,
            ai_review,
        )

    # -------------------------------------------------
    # ERROR HANDLING
    # -------------------------------------------------

    except RateLimitError:

        return review_error(
            "Groq API rate limit reached. "
            "Wait before retrying. "
            "Your HVAC calculations remain available."
        )

    except APIError as error:

        return review_error(
            f"Groq API error: {type(error).__name__}. "
            "Your HVAC calculations remain available."
        )

    except ValidationError as error:

        return review_error(
            f"Engineering validation failed:\n{error}"
        )

    except (ValueError, TypeError, OSError) as error:

        return review_error(
            f"AI engineering review error:\n{error}"
        )