import json
from copy import deepcopy

from vrf_performance import (
    DesignConditions,
    load_demo_performance,
)

from vrf_selection_workflow import (
    calculate_and_select,
)


# =====================================================
# SAMPLE HVAC ROOM
# =====================================================

def create_sample_room():

    return {
        "floor_location": "intermediate",

        "length_m": 5.0,
        "width_m": 4.0,
        "ceiling_height_m": 3.0,

        "external_wall_area_m2": 20.0,
        "window_area_m2": 2.0,

        "wall_u_value_w_m2k": 0.5,
        "window_u_value_w_m2k": 2.8,
        "window_shgc": 0.4,

        "solar_irradiance_w_m2": 500.0,
        "solar_gain_orientation": "west",

        "indoor_target_c": 24.0,
        "outdoor_design_c": 40.0,

        "occupancy": 2,

        "occupant_sensible_heat_per_person_w": 75.0,
        "occupant_latent_heat_per_person_w": 55.0,

        "lighting_items": [
            {
                "quantity": 4,
                "watts_per_unit": 20.0,
            }
        ],

        "equipment_items": [
            {
                "quantity": 2,
                "watts_per_unit": 150.0,
            }
        ],

        "ventilation_rate_m3_s": 0.05,
        "infiltration_rate_m3_s": 0.01,

        "ventilation_supply_air_temp_c": 40.0,

        "indoor_humidity_ratio": 0.009,
        "outdoor_humidity_ratio": 0.018,
        "ventilation_supply_humidity_ratio": 0.018,

        "other_latent_heat_w": 0.0,
    }


# =====================================================
# INTEGRATION TESTS
# =====================================================

def run_tests():

    room = create_sample_room()

    performance = load_demo_performance()

    conditions = performance.design_conditions

    # =================================================
    # TEST 1: COMPLETE ENGINEERING WORKFLOW
    # =================================================

    result = calculate_and_select(
        room,
        conditions,
        total_equivalent_piping_m=30.0,
    )

    calculation = result[
        "calculation_result"
    ]["calculation_report"]

    selection = result["selection_result"]

    assert (
        calculation["calculation_status"]
        == "calculated"
    )

    assert abs(
        calculation["total_heat_gain_kw"]
        - 4.036112
    ) < 0.000001

    print(
        "TEST 1 PASSED: Integrated HVAC calculation"
    )

    # =================================================
    # TEST 2: NOMINAL CAPACITY SCREENING
    # =================================================

    nominal_candidates = selection[
        "nominal_screening"
    ]["candidates"]

    nominal_ids = {
        item["model_id"]
        for item in nominal_candidates
    }

    assert nominal_ids == {
        "DEMO-D",
        "DEMO-E",
    }

    print(
        "TEST 2 PASSED: Nominal capacity screening"
    )

    # =================================================
    # TEST 3: CORRECTED CAPACITY SCREENING
    # =================================================

    corrected_candidates = selection[
        "corrected_screening"
    ]["candidates"]

    corrected_ids = {
        item["model_id"]
        for item in corrected_candidates
    }

    assert corrected_ids == {"DEMO-E"}

    print(
        "TEST 3 PASSED: Performance correction"
    )

    # =================================================
    # TEST 4: COMPATIBLE SYSTEM IDENTIFICATION
    # =================================================

    systems = selection["compatible_systems"]

    assert len(systems) == 1

    assert (
        systems[0]["indoor_model_id"]
        == "DEMO-E"
    )

    assert (
        systems[0]["outdoor_model_id"]
        == "DEMO-ODU-1"
    )

    assert (
        selection["selection_status"]
        == "demo_compatible_systems_found"
    )

    print(
        "TEST 4 PASSED: Compatible system identification"
    )

    # =================================================
    # DISPLAY INTEGRATED REPORT
    # =================================================

    summary = {
        "calculation_status":
            calculation["calculation_status"],

        "sensible_heat_gain_kw":
            calculation["sensible_heat_gain_kw"],

        "latent_heat_gain_kw":
            calculation["latent_heat_gain_kw"],

        "total_heat_gain_kw":
            calculation["total_heat_gain_kw"],

        "nominal_indoor_candidates":
            sorted(nominal_ids),

        "corrected_indoor_candidates":
            sorted(corrected_ids),

        "selection_status":
            selection["selection_status"],

        "compatible_systems":
            systems,

        "equipment_selection_ready":
            result["equipment_selection_ready"],
    }

    print("\n--- INTEGRATED HVAC AND VRF REPORT ---")

    print(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        )
    )

    # =================================================
    # TEST 5: MISSING INPUT PROTECTION
    # =================================================

    incomplete_room = deepcopy(room)

    incomplete_room[
        "solar_irradiance_w_m2"
    ] = None

    incomplete_result = calculate_and_select(
        incomplete_room,
        conditions,
        total_equivalent_piping_m=30.0,
    )

    incomplete_selection = incomplete_result[
        "selection_result"
    ]

    assert (
        incomplete_selection["selection_status"]
        == "not_run"
    )

    assert (
        incomplete_selection["compatible_systems"]
        == []
    )

    assert (
        "solar_irradiance_w_m2"
        in incomplete_selection["missing_inputs"]
    )

    print(
        "\nTEST 5 PASSED: Missing-input protection"
    )

    # =================================================
    # TEST 6: UNSUPPORTED OPERATING CONDITIONS
    # =================================================

    unsupported_room = deepcopy(room)

    unsupported_room["outdoor_design_c"] = 42.0

    unsupported_data = conditions.model_dump()

    unsupported_data["outdoor_db_c"] = 42.0

    unsupported_conditions = (
        DesignConditions.model_validate(
            unsupported_data
        )
    )

    unsupported_result = calculate_and_select(
        unsupported_room,
        unsupported_conditions,
        total_equivalent_piping_m=30.0,
    )

    unsupported_selection = unsupported_result[
        "selection_result"
    ]

    assert (
        unsupported_selection["selection_status"]
        == "not_run"
    )

    assert (
        unsupported_selection["compatible_systems"]
        == []
    )

    print(
        "TEST 6 PASSED: Unsupported conditions blocked"
    )

    # =================================================
    # TEST 7: NO COMPATIBLE OUTDOOR SYSTEM
    # =================================================

    piping_result = calculate_and_select(
        room,
        conditions,
        total_equivalent_piping_m=80.0,
    )

    piping_selection = piping_result[
        "selection_result"
    ]

    assert (
        piping_selection["selection_status"]
        == "no_compatible_demo_systems"
    )

    assert (
        piping_selection["compatible_systems"]
        == []
    )

    print(
        "TEST 7 PASSED: No compatible outdoor system"
    )

    # =================================================
    # TEST 8: NO SUITABLE INDOOR UNIT
    # =================================================

    high_load_room = deepcopy(room)

    high_load_room["equipment_items"] = [
        {
            "quantity": 10,
            "watts_per_unit": 1000.0,
        }
    ]

    high_load_result = calculate_and_select(
        high_load_room,
        conditions,
        total_equivalent_piping_m=30.0,
    )

    high_load_selection = high_load_result[
        "selection_result"
    ]

    assert (
        high_load_selection["selection_status"]
        == "no_corrected_indoor_candidates"
    )

    assert (
        high_load_selection["compatible_systems"]
        == []
    )

    print(
        "TEST 8 PASSED: No suitable indoor unit"
    )

    # =================================================
    # TEST 9: INVALID PIPING INPUT
    # =================================================

    invalid_piping_result = calculate_and_select(
        room,
        conditions,
        total_equivalent_piping_m=20.0,
    )

    assert (
        invalid_piping_result["selection_result"][
            "selection_status"
        ]
        == "not_run"
    )

    assert (
        invalid_piping_result["selection_result"][
            "compatible_systems"
        ]
        == []
    )

    print(
        "TEST 9 PASSED: Invalid piping protection"
    )

    # =================================================
    # TEST 10: EQUIPMENT APPROVAL PROTECTION
    # =================================================

    assert (
        result["equipment_selection_ready"]
        is False
    )

    assert (
        selection["equipment_selection_ready"]
        is False
    )

    assert all(
        system["equipment_selection_ready"] is False
        for system in systems
    )

    print(
        "TEST 10 PASSED: Equipment approval protection"
    )

    print(
        "\nAll ten integrated VRF workflow tests "
        "passed successfully."
    )


if __name__ == "__main__":
    run_tests()