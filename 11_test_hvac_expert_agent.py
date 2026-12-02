
import json

from groq import APIError, RateLimitError
from pydantic import ValidationError

from hvac_expert_agent import (
    extract_hvac_room_data,
)

from hvac_missing_inputs import (
    collect_missing_inputs,
)

from hvac_review_agents import (
    run_review_agents,
)

def run_workflow(question):

    # STEP 1: Extract engineering data using Groq

    extracted_data = extract_hvac_room_data(
        question
    )

    print("\n--- EXTRACTED HVAC ROOM DATA ---")

    print(json.dumps(
        extracted_data,
        indent=2,
        ensure_ascii=False,
    ))

    # STEP 2: Confirm extracted values

    confirmation = input(
        "\nAre the extracted values correct? (yes/no): "
    ).strip().lower()

    if confirmation not in {"yes", "y"}:

        print("\nCalculation cancelled.")
        return

    # STEP 3: Collect missing engineering inputs and calculate using python

    result = collect_missing_inputs(
        extracted_data
    )

    validated_data = result["validated_room_data"]

    report = result["calculation_report"]

    # STEP 4: Display Python-derived values

    derived_fields = [
        "floor_area_m2",
        "lighting_load_w",
        "equipment_load_w",
        "occupant_sensible_heat_w",
        "occupant_latent_heat_w",
    ]

    derived_values = {
        field: validated_data[field]
        for field in derived_fields
    }

    print("\n--- PYTHON-DERIVED VALUES ---")

    print(json.dumps(
        derived_values,
        indent=2,
        ensure_ascii=False,
    ))

    # STEP 5: Display structured engineering report

    summary_fields = [
        "calculation_status",
        "calculation_scope",
        "equipment_selection_ready",
        "sensible_heat_gain_kw",
        "latent_heat_gain_kw",
        "total_heat_gain_kw",
        "total_heat_gain_btu_hr",
        "total_heat_gain_tr",
        "sensible_heat_ratio",
        "missing_inputs",
        "errors",
        "warnings",
    ]

    summary = {
        field: report[field]
        for field in summary_fields
    }

    print("\n--- HVAC ENGINEERING REPORT ---")

    print(json.dumps(
        summary,
        indent=2,
        ensure_ascii=False,
    ))

    # STEP 6: Check calculation status

    if report["calculation_status"] == "calculated":

        print(
            "\nSimplified HVAC calculation "
            "completed successfully."
        )

    elif report["calculation_status"] == "insufficient_data":

        print("\nAdditional engineering data required:")

        for field in report["missing_inputs"]:
            print(f"- {field}")

    else:

        print("\nInvalid engineering data detected.")

    
    # STEP 7: Execute AI engineering review

    print("\n--- MULTI-AGENT ENGINEERING REVIEW ---")

    agent_results = run_review_agents(
        result
    )

    print(json.dumps(
        agent_results,
        indent=2,
        ensure_ascii=False,
    ))




if __name__ == "__main__":

    print("=" * 55)
    print("HVAC VRF/VRV ENGINEERING AI AGENT")
    print("Step 11.4 - Multi-Agent Engineering Workflow")
    print("=" * 55)

    question = input(
        "\nEnter your HVAC / VRF question: "
    ).strip()

    if not question:

        print("Please enter a question.")

    else:

        try:

            run_workflow(question)

        except RateLimitError:

            print(
                "\nGroq rate limit reached. "
                "Wait before retrying."
            )

        except ValidationError as error:

            print("\nPydantic validation failed:")
            print(error)

        except ValueError as error:

            print(f"\nWorkflow error: {error}")

        except APIError as error:

            print(
                "\nGroq API error:",
                type(error).__name__
            )

        except Exception as error:

            print(f"\nUnexpected error: {error}")
