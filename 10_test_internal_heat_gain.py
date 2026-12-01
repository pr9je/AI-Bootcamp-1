
import json
import math

from hvac_load_calculator import (
    calculate_rated_heat_gain,
    calculate_internal_heat_gain,
)


def run_tests():

    # TEST 1: Individual heat gains

    occupant_heat = calculate_rated_heat_gain(2, 75)
    lighting_heat = calculate_rated_heat_gain(4, 20)
    equipment_heat = calculate_rated_heat_gain(2, 150)

    assert occupant_heat == 150.0
    assert lighting_heat == 80.0
    assert equipment_heat == 300.0

    print("\n--- INDIVIDUAL HEAT GAINS ---")
    print(f"Occupants: {occupant_heat} W")
    print(f"Lighting: {lighting_heat} W")
    print(f"Equipment: {equipment_heat} W")

    room_data = {
        "occupant_sensible_heat_w": occupant_heat,
        "lighting_load_w": lighting_heat,
        "equipment_load_w": equipment_heat,
    }

    # TEST 2: Total internal heat gain

    result = calculate_internal_heat_gain(room_data)

    print("\n--- INTERNAL HEAT GAIN TEST ---")
    print(json.dumps(result, indent=2))

    assert result["status"] == "calculated"

    assert math.isclose(
        result["heat_gain_w"], 530.0
    )

    assert math.isclose(
        result["heat_gain_kw"], 0.53
    )

    # TEST 3: Missing occupant heat gain

    missing_data = {
        **room_data,
        "occupant_sensible_heat_w": None,
    }

    result = calculate_internal_heat_gain(
        missing_data
    )

    assert result["status"] == "insufficient_data"
    assert result["heat_gain_w"] is None

    assert (
        "occupant_sensible_heat_w"
        in result["missing_inputs"]
    )

    # TEST 4: Empty room with no internal heat sources

    zero_data = {
        "occupant_sensible_heat_w": 0,
        "lighting_load_w": 0,
        "equipment_load_w": 0,
    }

    result = calculate_internal_heat_gain(zero_data)

    assert result["status"] == "calculated"
    assert result["heat_gain_w"] == 0.0

    # TEST 5: Invalid negative equipment heat gain

    negative_data = {
        **room_data,
        "equipment_load_w": -100,
    }

    try:
        calculate_internal_heat_gain(negative_data)
    except ValueError:
        pass
    else:
        raise AssertionError(
            "Negative equipment load was accepted."
        )

    # TEST 6: Invalid quantity

    try:
        calculate_rated_heat_gain(-2, 75)
    except ValueError:
        pass
    else:
        raise AssertionError(
            "Negative quantity was accepted."
        )

    print("\nAll six tests passed successfully.")


if __name__ == "__main__":
    run_tests()
