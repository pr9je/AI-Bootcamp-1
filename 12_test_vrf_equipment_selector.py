
import json
import runpy

from pathlib import Path

from hvac_workflow import (
    evaluate_room,
)

from vrf_equipment_selector import (
    VRFIndoorUnit,
    load_demo_catalog,
    screen_vrf_units,
)


# Reuse existing validated engineering test data

sample_module = runpy.run_path(

    str(
        Path(__file__).with_name(
            "11_test_validated_calculator.py"
        )
    )
)

create_sample_room = sample_module[
    "create_sample_room"
]


def run_tests():

    room_data = create_sample_room()

    result = evaluate_room(room_data)

    calculation_report = result[
        "calculation_report"
    ]

    catalog = load_demo_catalog()

    # TEST 1: Catalogue loading

    assert len(catalog) == 5

    print("\nTEST 1 PASSED: Catalogue loaded")

    # TEST 2: Equipment capacity screening

    screening = screen_vrf_units(
        calculation_report,
        catalog,
    )

    assert screening["screening_status"] == (
        "demo_candidates_found"
    )

    print("\n--- VRF DEMO SCREENING RESULTS ---")

    for unit in screening["assessments"]:

        print(
            unit["model_id"],
            ":",
            "PASS"
            if unit["screening_passed"]
            else "FAIL",
        )

        for reason in unit["rejection_reasons"]:

            print(f"  - {reason}")

    print("\nTEST 2 PASSED: Capacity screening")

    # TEST 3: Expected candidate ordering

    candidate_ids = [

        unit["model_id"]

        for unit in screening["candidates"]
    ]

    assert candidate_ids == [
        "DEMO-D",
        "DEMO-E",
    ]

    print("TEST 3 PASSED: Candidate ordering")

    # TEST 4: Insufficient latent capacity

    demo_b = next(

        unit

        for unit in screening["assessments"]

        if unit["model_id"] == "DEMO-B"
    )

    assert demo_b["total_capacity_ok"] is True

    assert demo_b["latent_capacity_ok"] is False

    assert demo_b["screening_passed"] is False

    print("TEST 4 PASSED: Latent capacity protection")

    # TEST 5: Insufficient sensible capacity

    demo_c = next(

        unit

        for unit in screening["assessments"]

        if unit["model_id"] == "DEMO-C"
    )

    assert demo_c["total_capacity_ok"] is True

    assert demo_c["sensible_capacity_ok"] is False

    assert demo_c["screening_passed"] is False

    print("TEST 5 PASSED: Sensible capacity protection")

    # TEST 6: Incomplete calculation protection

    incomplete_data = {

        **room_data,

        "solar_irradiance_w_m2": None,
    }

    incomplete_result = evaluate_room(
        incomplete_data
    )

    screening = screen_vrf_units(

        incomplete_result["calculation_report"],

        catalog,
    )

    assert screening["screening_status"] == "not_run"

    assert screening["candidates"] == []

    print("TEST 6 PASSED: Missing-input protection")

    # TEST 7: Invalid equipment capacity

    try:

        VRFIndoorUnit(

            model_id="DEMO-X",

            unit_type="Cassette",

            total_capacity_kw=4.5,

            sensible_capacity_kw=5.0,
        )

    except ValueError:

        print("TEST 7 PASSED: Catalogue validation")

    else:

        raise AssertionError(
            "Invalid equipment capacity was accepted."
        )

    # TEST 8: No suitable candidate

    high_load_report = {

        **calculation_report,

        "total_heat_gain_kw": 20.0,

        "sensible_heat_gain_kw": 12.0,

        "latent_heat_gain_kw": 8.0,
    }

    screening = screen_vrf_units(
        high_load_report,
        catalog,
    )

    assert screening["screening_status"] == (
        "no_demo_candidates"
    )

    assert screening["candidates"] == []

    print("TEST 8 PASSED: No-candidate handling")

    # TEST 9: Equipment approval must remain false

    screening = screen_vrf_units(
        calculation_report,
        catalog,
    )

    assert screening[
        "equipment_selection_ready"
    ] is False

    print("TEST 9 PASSED: Equipment approval protection")

    print("\n--- PRELIMINARY DEMO CANDIDATES ---")

    print(json.dumps(

        screening["candidates"],

        indent=2,
    ))

    print(
        "\nAll nine VRF equipment screening tests "
        "passed successfully."
    )


if __name__ == "__main__":

    run_tests()
