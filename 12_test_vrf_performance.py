
import json
import math
import runpy

from pathlib import Path

from pydantic import ValidationError

from hvac_workflow import (
    evaluate_room,
)

from vrf_equipment_selector import (
    load_demo_catalog,
    screen_vrf_units,
)

from vrf_performance import (
    DesignConditions,
    CapacityFactors,
    DemoPerformanceTable,
    load_demo_performance,
    apply_capacity_correction,
    screen_corrected_demo_units,
)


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

    result = evaluate_room(
        room_data
    )

    catalog = load_demo_catalog()

    performance = load_demo_performance()

    conditions = DesignConditions(

        indoor_db_c=24.0,

        indoor_wb_c=17.0,

        outdoor_db_c=40.0,

        equivalent_pipe_length_m=30.0,

        outdoor_above_indoor_m=5.0,
    )

    # TEST 1: Load performance data

    assert len(performance.corrections) == 5

    print("TEST 1 PASSED: Performance data loaded")


    # TEST 2: DEMO-D capacity correction

    demo_d = next(

        unit

        for unit in catalog

        if unit.model_id == "DEMO-D"
    )

    corrected_d = apply_capacity_correction(

        demo_d,

        performance.corrections["DEMO-D"],
    )

    assert math.isclose(
        corrected_d.total_capacity_kw,
        4.05,
    )

    assert math.isclose(
        corrected_d.sensible_capacity_kw,
        2.565,
    )

    assert math.isclose(
        corrected_d.latent_capacity_kw,
        1.485,
    )

    print("TEST 2 PASSED: Capacity correction")


    # TEST 3: Original catalogue remains unchanged

    assert demo_d.total_capacity_kw == 4.5

    assert demo_d.sensible_capacity_kw == 2.7

    print("TEST 3 PASSED: Catalogue integrity")


    # TEST 4: Corrected equipment screening

    screening = screen_corrected_demo_units(

        result,

        conditions,

        catalog,

        performance,
    )

    candidate_ids = [

        unit["model_id"]

        for unit in screening["candidates"]
    ]

    assert candidate_ids == ["DEMO-E"]

    print("TEST 4 PASSED: Corrected screening")


    # TEST 5: Nominal versus corrected results

    nominal_screening = screen_vrf_units(

        result["calculation_report"],

        catalog,
    )

    assert [

        unit["model_id"]

        for unit in nominal_screening["candidates"]

    ] == ["DEMO-D", "DEMO-E"]

    corrected_d_result = next(

        unit

        for unit in screening["assessments"]

        if unit["model_id"] == "DEMO-D"
    )

    assert corrected_d_result["total_capacity_ok"]

    assert not corrected_d_result["latent_capacity_ok"]

    print("TEST 5 PASSED: Nominal vs corrected capacity")


    # TEST 6: Unsupported operating conditions

    unsupported_conditions = (

        DesignConditions.model_validate({

            **conditions.model_dump(),

            "equivalent_pipe_length_m": 45.0,
        })
    )

    unsupported_result = screen_corrected_demo_units(

        result,

        unsupported_conditions,

        catalog,

        performance,
    )

    assert unsupported_result["screening_status"] == (
        "not_run"
    )

    assert unsupported_result["candidates"] == []

    print("TEST 6 PASSED: Unsupported conditions blocked")


    # TEST 7: Invalid wet-bulb temperature

    try:

        DesignConditions.model_validate({

            **conditions.model_dump(),

            "indoor_wb_c": 30.0,
        })

    except ValidationError:

        print("TEST 7 PASSED: Wet-bulb validation")

    else:

        raise AssertionError(
            "Invalid wet-bulb temperature accepted."
        )


    # TEST 8: Invalid correction factor

    try:

        CapacityFactors(

            total_capacity_factor=-0.90,

            sensible_capacity_factor=0.95,
        )

    except ValidationError:

        print("TEST 8 PASSED: Correction factor validation")

    else:

        raise AssertionError(
            "Negative correction factor accepted."
        )


    # TEST 9: Missing model correction data

    incomplete_performance = performance.model_dump()

    incomplete_performance["corrections"].pop(
        "DEMO-E"
    )

    incomplete_table = (
        DemoPerformanceTable.model_validate(
            incomplete_performance
        )
    )

    missing_result = screen_corrected_demo_units(

        result,

        conditions,

        catalog,

        incomplete_table,
    )

    assert missing_result["screening_status"] == "not_run"

    assert missing_result["candidates"] == []

    print("TEST 9 PASSED: Missing performance protection")


    # TEST 10: Equipment approval protection

    assert screening["equipment_selection_ready"] is False

    print("TEST 10 PASSED: Equipment approval protection")


    # Display corrected equipment report

    print("\n--- CORRECTED EQUIPMENT SCREENING ---")

    for unit in screening["assessments"]:

        print(

            unit["model_id"],

            "- Total:", unit["total_capacity_kw"],

            "kW - Sensible:", unit["sensible_capacity_kw"],

            "kW - Latent:", unit["latent_capacity_kw"],

            "kW -",

            "PASS"
            if unit["screening_passed"]
            else "FAIL",
        )


    print("\n--- CORRECTED DEMO CANDIDATES ---")

    print(json.dumps(

        screening["candidates"],

        indent=2,
    ))

    print(
        "\nAll ten performance correction "
        "tests passed successfully."
    )


if __name__ == "__main__":

    run_tests()
