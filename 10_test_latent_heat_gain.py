
import json
import math

from hvac_load_calculator import (
    calculate_rated_heat_gain,
    calculate_ventilation_latent_heat_gain,
    calculate_infiltration_latent_heat_gain,
    calculate_total_latent_heat_gain,
    calculate_sensible_heat_ratio,
)


def run_tests():

    room_data = {
        "ventilation_rate_m3_s": 0.05,
        "infiltration_rate_m3_s": 0.01,

        "indoor_humidity_ratio": 0.009,
        "outdoor_humidity_ratio": 0.018,

        "ventilation_supply_humidity_ratio": 0.018,

        "occupant_latent_heat_w": (
            calculate_rated_heat_gain(2, 55)
        ),

        "other_latent_heat_w": 0.0,
    }

    # TEST 1: Ventilation latent heat gain

    ventilation = calculate_ventilation_latent_heat_gain(
        room_data
    )

    print("\n--- VENTILATION LATENT HEAT TEST ---")
    print(json.dumps(ventilation, indent=2))

    assert ventilation["status"] == "calculated"

    assert math.isclose(
        ventilation["heat_gain_w"], 1323.0
    )

    # TEST 2: Infiltration latent heat gain

    infiltration = calculate_infiltration_latent_heat_gain(
        room_data
    )

    print("\n--- INFILTRATION LATENT HEAT TEST ---")
    print(json.dumps(infiltration, indent=2))

    assert math.isclose(
        infiltration["heat_gain_w"], 264.6
    )

    # TEST 3: Total latent heat gain

    total_latent = calculate_total_latent_heat_gain(
        room_data
    )

    print("\n--- TOTAL LATENT HEAT TEST ---")
    print(json.dumps(total_latent, indent=2))

    assert total_latent["status"] == "calculated"

    assert math.isclose(
        total_latent["heat_gain_w"], 1697.6
    )

    # TEST 4: Missing outdoor humidity ratio

    missing_data = {
        **room_data,
        "outdoor_humidity_ratio": None,
    }

    result = calculate_total_latent_heat_gain(
        missing_data
    )

    assert result["status"] == "insufficient_data"
    assert result["heat_gain_w"] is None

    assert (
        "outdoor_humidity_ratio"
        in result["missing_inputs"]
    )

    # TEST 5: Zero infiltration airflow

    zero_data = {
        "infiltration_rate_m3_s": 0.0,
    }

    result = calculate_infiltration_latent_heat_gain(
        zero_data
    )

    assert result["heat_gain_w"] == 0.0

    # TEST 6: Supply air drier than indoor air

    dry_supply_data = {
        **room_data,
        "ventilation_supply_humidity_ratio": 0.007,
    }

    result = calculate_ventilation_latent_heat_gain(
        dry_supply_data
    )

    assert math.isclose(
        result["heat_gain_w"], -294.0
    )

    # TEST 7: Invalid humidity ratio

    invalid_data = {
        **room_data,
        "outdoor_humidity_ratio": -0.018,
    }

    try:
        calculate_infiltration_latent_heat_gain(
            invalid_data
        )
    except ValueError:
        pass
    else:
        raise AssertionError(
            "Negative humidity ratio was accepted."
        )

    # TEST 8: Sensible heat ratio

    sensible_heat_w = 2338.512

    latent_heat_w = total_latent["heat_gain_w"]

    shr = calculate_sensible_heat_ratio(
        sensible_heat_w,
        latent_heat_w
    )

    expected_shr = (
        sensible_heat_w
        / (sensible_heat_w + latent_heat_w)
    )

    assert math.isclose(
        shr, expected_shr, abs_tol=0.000001
    )

    print("\n--- SENSIBLE HEAT RATIO TEST ---")

    print(f"Sensible heat: {sensible_heat_w:.3f} W")
    print(f"Latent heat: {latent_heat_w:.3f} W")

    print(
        f"Combined heat: "
        f"{sensible_heat_w + latent_heat_w:.3f} W"
    )

    print(f"Sensible heat ratio: {shr:.4f}")

    # TEST 9: Undefined SHR

    assert calculate_sensible_heat_ratio(0, 0) is None
    assert calculate_sensible_heat_ratio(100, -50) is None

    # TEST 10: Unknown internal latent load

    missing_internal = {
        **room_data,
        "occupant_latent_heat_w": None,
    }

    result = calculate_total_latent_heat_gain(
        missing_internal
    )

    assert result["status"] == "insufficient_data"
    assert result["heat_gain_w"] is None

    print("\nAll ten tests passed successfully.")


if __name__ == "__main__":
    run_tests()
