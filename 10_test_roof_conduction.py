
import json
import math

from hvac_load_calculator import (
    calculate_roof_conduction,
)


def run_tests():

    room_data = {
        "floor_location": "top",
        "roof_area_m2": 20.0,
        "roof_u_value_w_m2k": 0.35,
        "indoor_target_c": 24.0,
        "outdoor_design_c": 40.0,
    }

    # TEST 1: Top-floor roof conduction

    result = calculate_roof_conduction(room_data)

    print("\n--- TOP FLOOR TEST ---")
    print(json.dumps(result, indent=2))

    assert result["status"] == "calculated"

    assert math.isclose(
        result["heat_gain_w"], 112.0
    )

    assert math.isclose(
        result["heat_gain_kw"], 0.112
    )

    # TEST 2: Intermediate-floor room

    intermediate_data = {
        "floor_location": "intermediate",
    }

    result = calculate_roof_conduction(
        intermediate_data
    )

    print("\n--- INTERMEDIATE FLOOR TEST ---")
    print(json.dumps(result, indent=2))

    assert result["status"] == "not_applicable"
    assert result["heat_gain_w"] == 0.0
    assert result["missing_inputs"] == []

    # TEST 3: Ground-floor room

    ground_data = {
        "floor_location": "ground",
    }

    result = calculate_roof_conduction(
        ground_data
    )

    print("\n--- GROUND FLOOR TEST ---")
    print(json.dumps(result, indent=2))

    assert result["status"] == "not_applicable"
    assert result["heat_gain_w"] == 0.0

    # TEST 4: Missing roof U-value

    missing_data = {
        **room_data,
        "roof_u_value_w_m2k": None,
    }

    result = calculate_roof_conduction(
        missing_data
    )

    print("\n--- MISSING ROOF DATA TEST ---")
    print(json.dumps(result, indent=2))

    assert result["status"] == "insufficient_data"
    assert result["heat_gain_w"] is None

    assert (
        "roof_u_value_w_m2k"
        in result["missing_inputs"]
    )

    # TEST 5: Missing floor location

    unknown_floor = {
        "floor_location": None,
    }

    result = calculate_roof_conduction(
        unknown_floor
    )

    assert result["status"] == "insufficient_data"
    assert result["missing_inputs"] == [
        "floor_location"
    ]

    # TEST 6: Invalid floor location

    try:
        calculate_roof_conduction({
            "floor_location": "invalid",
        })
    except ValueError:
        pass
    else:
        raise AssertionError(
            "Invalid floor location was accepted."
        )

    # TEST 7: Negative roof area

    invalid_area = {
        **room_data,
        "roof_area_m2": -20,
    }

    try:
        calculate_roof_conduction(invalid_area)
    except ValueError:
        pass
    else:
        raise AssertionError(
            "Negative roof area was accepted."
        )

    # TEST 8: Negative temperature difference

    cooler_outdoor = {
        **room_data,
        "outdoor_design_c": 20.0,
    }

    result = calculate_roof_conduction(
        cooler_outdoor
    )

    assert math.isclose(
        result["heat_gain_w"], -28.0
    )

    print("\nAll eight tests passed successfully.")


if __name__ == "__main__":
    run_tests()
