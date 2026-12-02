import json

from groq import APIError, RateLimitError

from pydantic import ValidationError

from hvac_workflow import (
    extract_room,
    finalize_report,
)

from hvac_missing_inputs import (
    collect_missing_inputs,
)

from vrf_selection_cli import (
    run_vrf_selection_cli,
)


# =====================================================
# JSON DISPLAY HELPER
# =====================================================

def print_json(data):

    print(json.dumps(
        data,
        indent=2,
        ensure_ascii=False,
    ))


# =====================================================
# MAIN APPLICATION
# =====================================================

def main():

    print("=" * 75)

    print("HVAC VRF/VRV MULTI-AGENT ENGINEERING ASSISTANT")

    print("Step 12.5 - Integrated HVAC and VRF Equipment Screening")

    print("=" * 75)

    # =================================================
    # STEP 1: COLLECT NATURAL-LANGUAGE QUESTION
    # =================================================

    question = input(
        "\nEnter your HVAC / VRF question: "
    ).strip()

    if not question:

        print("Please enter a question.")

        return

    # =================================================
    # STEP 2: HVAC EXPERT EXTRACTION
    # =================================================

    extracted_data = extract_room(
        question
    )

    print("\n--- EXTRACTED ROOM DATA ---")

    print_json(extracted_data)

    # =================================================
    # STEP 3: USER CONFIRMATION
    # =================================================

    confirmation = input(
        "\nAre the extracted values correct? "
        "(yes/no): "
    ).strip().lower()

    if confirmation not in {"yes", "y"}:

        print("\nWorkflow cancelled.")

        return

    # =================================================
    # STEP 4: MISSING INPUT COLLECTION
    # AND DETERMINISTIC HVAC CALCULATION
    # =================================================

    result = collect_missing_inputs(
        extracted_data
    )

    report = result[
        "calculation_report"
    ]

    print("\n--- ENGINEERING CALCULATION ---")

    summary = {

        key: value

        for key, value in report.items()

        if key != "components"
    }

    print_json(summary)

    # =================================================
    # STEP 5: INTEGRATED VRF EQUIPMENT SCREENING
    # =================================================

    selection_result = None

    if report["calculation_status"] == "calculated":

        selection_result = run_vrf_selection_cli(
            result
        )

    else:

        print(
            "\nVRF equipment screening blocked: "
            "Room calculation is incomplete or invalid."
        )

    # =================================================
    # STEP 6: ASK WHETHER AI REVIEW IS REQUIRED
    # =================================================

    include_ai_review = False

    if report["calculation_status"] == "calculated":

        answer = input(
            "\nRun Engineering Analyst and "
            "HVAC Reviewer? (yes/no): "
        ).strip().lower()

        include_ai_review = (
            answer in {"yes", "y"}
        )

    # =================================================
    # STEP 7: FINALIZE ENGINEERING REPORT
    # =================================================

    final_result = finalize_report(
        result,
        include_ai_review=include_ai_review,
    )

    # Attach the deterministic VRF screening result
    # without allowing the LLM to modify it.

    final_result["vrf_selection"] = (
        selection_result
    )

    final_result["equipment_selection_ready"] = False

    # =================================================
    # STEP 8: DISPLAY AI ENGINEERING REVIEW
    # =================================================

    print("\n--- AI ENGINEERING REVIEW ---")

    print_json(
        final_result["ai_review"]
    )

    # =================================================
    # STEP 9: ENGINEERING NOTES
    # =================================================

    print("\n--- ENGINEERING NOTES ---")

    for note in final_result["engineering_notes"]:

        print(f"- {note}")

    print(
        "- VRF equipment screening uses fictional "
        "training data."
    )

    print(
        "- AI engineering review does not override "
        "deterministic equipment screening."
    )

    print(
        "- Manufacturer verification and qualified "
        "engineering review are mandatory."
    )

    # =================================================
    # STEP 10: FINAL WORKFLOW STATUS
    # =================================================

    print("\n--- FINAL WORKFLOW STATUS ---")

    print(
        "Calculation status:",
        report["calculation_status"],
    )

    if selection_result is not None:

        print(
            "VRF selection status:",
            selection_result["selection_status"],
        )

        print(
            "Compatible demo systems:",
            len(
                selection_result["compatible_systems"]
            ),
        )

    else:

        print(
            "VRF selection status: not_run"
        )

    print(
        "AI review status:",
        final_result["ai_review"]["status"],
    )

    print(
        "Equipment selection ready:",
        final_result["equipment_selection_ready"],
    )

    print("\nWorkflow finished successfully.")

    return final_result


# =====================================================
# APPLICATION ENTRY POINT
# =====================================================

if __name__ == "__main__":

    try:

        main()

    except RateLimitError:

        print(
            "\nGroq rate limit reached. "
            "Wait before retrying."
        )

    except ValidationError as error:

        print("\nEngineering data validation failed:")

        print(error)

    except ValueError as error:

        print(f"\nWorkflow error: {error}")

    except APIError as error:

        print(
            "\nGroq API error:",
            type(error).__name__,
        )

    except OSError as error:

        print(f"\nFile or catalogue error: {error}")

    except (KeyboardInterrupt, EOFError):

        print("\nWorkflow cancelled.")