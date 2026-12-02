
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


def print_json(data):

    print(json.dumps(
        data,
        indent=2,
        ensure_ascii=False,
    ))


def main():

    print("=" * 65)

    print("HVAC VRF/VRV MULTI-AGENT ENGINEERING ASSISTANT")

    print("Step 11.5 - Integrated Application")

    print("=" * 65)

    # STEP 1: Collect natural language question

    question = input(
        "\nEnter your HVAC / VRF question: "
    ).strip()

    if not question:

        print("Please enter a question.")

        return

    # STEP 2: HVAC Expert extraction

    extracted_data = extract_room(
        question
    )

    print("\n--- EXTRACTED ROOM DATA ---")

    print_json(extracted_data)

    # STEP 3: User confirmation

    confirmation = input(
        "\nAre the extracted values correct? "
        "(yes/no): "
    ).strip().lower()

    if confirmation not in {"yes", "y"}:

        print("\nWorkflow cancelled.")

        return

    # STEP 4: Collect missing engineering inputs
    # and execute deterministic calculations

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

    # STEP 5: Ask whether AI review is required

    include_ai_review = False

    if report["calculation_status"] == "calculated":

        answer = input(
            "\nRun Engineering Analyst and "
            "HVAC Reviewer? (yes/no): "
        ).strip().lower()

        include_ai_review = (
            answer in {"yes", "y"}
        )

    # STEP 6: Finalize engineering report

    final_result = finalize_report(
        result,
        include_ai_review=include_ai_review,
    )

    print("\n--- AI ENGINEERING REVIEW ---")

    print_json(
        final_result["ai_review"]
    )

    print("\n--- ENGINEERING NOTES ---")

    for note in final_result["engineering_notes"]:

        print(f"- {note}")

    # STEP 7: Final calculation status

    print("\n--- FINAL WORKFLOW STATUS ---")

    print(
        "Calculation status:",
        report["calculation_status"],
    )

    print(
        "AI review status:",
        final_result["ai_review"]["status"],
    )

    print(
        "Equipment selection ready:",
        report["equipment_selection_ready"],
    )

    print("\nWorkflow finished.")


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

    except (KeyboardInterrupt, EOFError):

        print("\nWorkflow cancelled.")
