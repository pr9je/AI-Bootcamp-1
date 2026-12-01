
import json
import math

from hvac_load_calculator import (
    calculate_ventilation_heat_gain,
    calculate_infiltration_heat_gain,
)


def run_tests():

    room_data = {
        "ventilation_rate_m3_s": 0.05,
        "infiltration_rate_m3_s": 0.01,
        "ventilation_supply_air_temp_c": 40.0,
        "outdoor_design_c": 40.0,
        "indoor_target_c": 24.0,
    }

    # TEST 1: Ventilation sensible heat gain

    ventilation = calculate_ventilation_heat_gain(
        room_data
    )

    print("\n--- VENTILATION HEAT GAIN TEST ---")
    print(json.dumps(ventilation, indent=2))

    assert ventilation["status"] == "calculated"

    assert math.isclose(
        ventilation["heat_gain_w"], 965.76
    )

    # TEST 2: Infiltration sensible heat gain

    infiltration = calculate_infiltration_heat_gain(
        room_data
    )

    print("\n--- INFILTRATION HEAT GAIN TEST ---")
    print(json.dumps(infiltration, indent=2))

    assert infiltration["status"] == "calculated"

    assert math.isclose(
        infiltration["heat_gain_w"], 193.152
    )

    # TEST 3: Combined airflow heat gain

    total_heat_gain = (
        ventilation["heat_gain_w"]
        + infiltration["heat_gain_w"]
    )

    print("\n--- COMBINED AIR HEAT GAIN ---")
    print(f"Total: {total_heat_gain:.3f} W")
    print(f"Total: {total_heat_gain / 1000:.6f} kW")

    assert math.isclose(
        total_heat_gain, 1158.912
    )

    # TEST 4: Pre-treated ventilation air at 28°C

    pretreated_data = {
        **room_data,
        "ventilation_supply_air_temp_c": 28.0,
    }

    result = calculate_ventilation_heat_gain(
        pretreated_data
    )

    print("\n--- PRE-TREATED AIR TEST ---")
    print(json.dumps(result, indent=2))

    assert math.isclose(
        result["heat_gain_w"], 241.44
    )

    # TEST 5: Unknown ventilation airflow

    missing_data = {
        **room_data,
        "ventilation_rate_m3_s": None,
    }

    result = calculate_ventilation_heat_gain(
        missing_data
    )

    assert result["status"] == "insufficient_data"
    assert result["heat_gain_w"] is None

    assert (
        "ventilation_rate_m3_s"
        in result["missing_inputs"]
    )

    # TEST 6: Unknown ventilation supply temperature

    missing_temperature = {
        **room_data,
        "ventilation_supply_air_temp_c": None,
    }

    result = calculate_ventilation_heat_gain(
        missing_temperature
    )

    assert result["status"] == "insufficient_data"

    assert (
        "ventilation_supply_air_temp_c"
        in result["missing_inputs"]
    )

    # TEST 7: Zero infiltration airflow

    zero_data = {
        "infiltration_rate_m3_s": 0.0,
    }

    result = calculate_infiltration_heat_gain(
        zero_data
    )

    assert result["status"] == "calculated"
    assert result["heat_gain_w"] == 0.0

    # TEST 8: Negative airflow validation

    invalid_data = {
        **room_data,
        "ventilation_rate_m3_s": -0.05,
    }

    try:
        calculate_ventilation_heat_gain(invalid_data)
    except ValueError:
        pass
    else:
        raise AssertionError(
            "Negative airflow was accepted."
        )

    # TEST 9: Supply air cooler than room

    cool_supply_data = {
        **room_data,
        "ventilation_supply_air_temp_c": 20.0,
    }

    result = calculate_ventilation_heat_gain(
        cool_supply_data
    )

    assert math.isclose(
        result["heat_gain_w"], -241.44
    )

    print("\nAll nine tests passed successfully.")


if __name__ == "__main__":
    run_tests()
