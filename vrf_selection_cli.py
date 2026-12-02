import json

from pydantic import ValidationError

from vrf_performance import (
    DesignConditions,
    load_demo_performance,
)

from vrf_selection_workflow import run_vrf_selection


def run_vrf_selection_cli(calculation_result):

    report = calculation_result["calculation_report"]

    if report["calculation_status"] != "calculated":
        print("\nVRF screening blocked: Incomplete calculation.")
        return None

    answer = input(
        "\nRun fictional VRF equipment screening? (yes/no): "
    ).strip().lower()

    if answer not in {"yes", "y"}:
        print("VRF screening skipped.")
        return None

    room = calculation_result["validated_room_data"]

    print("\n--- VRF DESIGN CONDITIONS ---")

    print("Indoor dry-bulb:", room["indoor_target_c"], "°C")
    print("Outdoor dry-bulb:", room["outdoor_design_c"], "°C")

    performance = load_demo_performance()

    print("\nSupported fictional performance conditions:")
    print(
        performance.design_conditions.model_dump_json(indent=2)
    )

    print("\nEnter supplied engineering values only.")

    try:

        indoor_wb = float(
            input("Enter indoor wet-bulb temperature (°C): ")
        )

        branch_length = float(
            input("Enter equivalent branch piping length (m): ")
        )

        elevation = float(
            input("Enter outdoor unit elevation relative to indoor unit (m): ")
        )

        total_piping = float(
            input("Enter total equivalent piping length (m): ")
        )

        conditions = DesignConditions.model_validate({
            "indoor_db_c": room["indoor_target_c"],
            "indoor_wb_c": indoor_wb,
            "outdoor_db_c": room["outdoor_design_c"],
            "equivalent_pipe_length_m": branch_length,
            "outdoor_above_indoor_m": elevation,
        })

        result = run_vrf_selection(
            calculation_result,
            conditions,
            total_piping,
        )

    except (ValueError, ValidationError, OSError) as error:

        print(f"\nVRF screening error: {error}")
        return None

    print("\n--- VRF EQUIPMENT SCREENING REPORT ---")

    print("Selection status:", result["selection_status"])

    nominal = result.get("nominal_screening") or {}

    print("\n--- NOMINAL INDOOR UNIT SCREENING ---")

    for unit in nominal.get("assessments", []):

        status = "PASS" if unit["screening_passed"] else "FAIL"

        print(f"{unit['model_id']} - {status}")

    corrected = result.get("corrected_screening") or {}

    print("\n--- CORRECTED INDOOR UNIT SCREENING ---")

    for unit in corrected.get("assessments", []):

        status = "PASS" if unit["screening_passed"] else "FAIL"

        print(
            f"{unit['model_id']} | "
            f"Total: {unit['total_capacity_kw']} kW | "
            f"Sensible: {unit['sensible_capacity_kw']} kW | "
            f"Latent: {unit['latent_capacity_kw']} kW | "
            f"{status}"
        )

        for reason in unit.get("rejection_reasons", []):
            print(f"  - {reason}")

    print("\n--- INDOOR/OUTDOOR COMPATIBILITY ---")

    for item in result.get("compatibility_assessments", []):

        assessment = item["assessment"]

        status = (
            "PASS"
            if assessment["compatibility_passed"]
            else assessment.get("compatibility_status", "FAIL")
        )

        print(
            f"{item['indoor_model_id']} + "
            f"{item['outdoor_model_id']} : {status}"
        )

        for reason in assessment.get("rejection_reasons", []):
            print(f"  - {reason}")

    print("\n--- COMPATIBLE DEMO SYSTEMS ---")

    print(json.dumps(
        result["compatible_systems"],
        indent=2,
        ensure_ascii=False,
    ))

    print("\n--- ENGINEERING WARNINGS ---")

    for warning in result["warnings"]:
        print(f"- {warning}")

    print("\n--- FINAL EQUIPMENT STATUS ---")

    print(
        "Equipment selection ready:",
        result["equipment_selection_ready"]
    )

    return result