
import json
import math

from hvac_load_calculator import (
    calculate_window_conduction,
    calculate_solar_heat_gain,
)


def run_tests():

    room_data = {
        "window_area_m2": 2.0,
        "window_u_value_w_m2k": 2.8,
        "indoor_target_c": 24.0,
        "outdoor_design_c": 40.0,
        "window_shgc": 0.4,
        "solar_irradiance_w_m2": 500.0,
    }

    # TEST 1: Window conduction
    window_result = calculate_window_conduction(room_data)

    print("\n--- WINDOW CONDUCTION TEST ---")
    print(json.dumps(window_result, indent=2))

    assert window_result["status"] == "calculated"

    assert math.isclose(
        window_result["heat_gain_w"], 89.6
    )

    # TEST 2: Solar heat gain
    solar_result = calculate_solar_heat_gain(room_data)

    print("\n--- SOLAR HEAT GAIN TEST ---")
    print(json.dumps(solar_result, indent=2))

    assert solar_result["status"] == "calculated"

    assert math.isclose(
        solar_result["heat_gain_w"], 400.0
    )

    # TEST 3: Missing window U-value
    missing_window_data = {
        **room_data,
        "window_u_value_w_m2k": None,
    }

    result = calculate_window_conduction(
        missing_window_data
    )

    assert result["status"] == "insufficient_data"
    assert result["heat_gain_w"] is None

    # TEST 4: Missing solar irradiance
    missing_solar_data = {
        **room_data,
        "solar_irradiance_w_m2": None,
    }

    result = calculate_solar_heat_gain(
        missing_solar_data
    )

    assert result["status"] == "insufficient_data"
    assert result["heat_gain_w"] is None

    # TEST 5: No incident solar radiation
    zero_solar_data = {
        **room_data,
        "solar_irradiance_w_m2": 0.0,
    }

    result = calculate_solar_heat_gain(
        zero_solar_data
    )

    assert result["heat_gain_w"] == 0.0

    # TEST 6: Invalid SHGC
    invalid_data = {
        **room_data,
        "window_shgc": 1.5,
    }

    try:
        calculate_solar_heat_gain(invalid_data)
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid SHGC was accepted.")

    print("\nAll six tests passed successfully.")


if __name__ == "__main__":
    run_tests()
