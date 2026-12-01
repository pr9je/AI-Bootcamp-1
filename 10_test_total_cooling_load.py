
import json
import math

from hvac_load_calculator import (
    calculate_total_cooling_load,
    calculate_rated_heat_gain,
)


def create_sample_room():
    """Return illustrative engineering test data."""

    return {
        # Room geometry

        "room_dimensions": "5 m x 4 m",
        "length_m": 5.0,
        "width_m": 4.0,
        "floor_area_m2": 20.0,
        "ceiling_height_m": 3.0,
        "window_area_m2": 2.0,
        "external_wall_area_m2": 20.0,
        "floor_location": "intermediate",

        # Thermal properties

        "wall_u_value_w_m2k": 0.5,
        "window_u_value_w_m2k": 2.8,
        "window_shgc": 0.4,
        "solar_irradiance_w_m2": 500.0,

        # Temperature conditions

        "indoor_target_c": 24.0,
        "outdoor_design_c": 40.0,
        "ventilation_supply_air_temp_c": 40.0,

        # Internal heat gains

        "occupancy": 2,

        "occupant_sensible_heat_w":
            calculate_rated_heat_gain(2, 75),

        "occupant_latent_heat_w":
            calculate_rated_heat_gain(2, 55),

        "lighting_load_w":
            calculate_rated_heat_gain(4, 20),

        "equipment_load_w":
            calculate_rated_heat_gain(2, 150),

        "other_latent_heat_w": 0.0,

        # Ventilation and infiltration

        "ventilation_rate_m3_s": 0.05,
        "infiltration_rate_m3_s": 0.01,

        # Humidity ratios

        "indoor_humidity_ratio": 0.009,
        "outdoor_humidity_ratio": 0.018,

        "ventilation_supply_humidity_ratio": 0.018,

        # Roof not applicable

        "roof_area_m2": None,
        "roof_u_value_w_m2k": None,
    }


def run_tests():

    room_data = create_sample_room()

    # TEST 1: Complete intermediate-floor calculation

    result = calculate_total_cooling_load(
        room_data
    )

    print("\n--- INTEGRATED COOLING LOAD REPORT ---")
    print(json.dumps(result, indent=2))

    assert result["calculation_status"] == "calculated"

    assert math.isclose(
        result["sensible_heat_gain_w"],
        2338.512
    )

    assert math.isclose(
        result["latent_heat_gain_w"],
        1697.6
    )

    assert math.isclose(
        result["total_heat_gain_w"],
        4036.112
    )

    assert result["equipment_selection_ready"] is False

    # TEST 2: Unit conversions

    assert math.isclose(
        result["total_heat_gain_kw"],
        4.036112
    )

    assert math.isclose(
        result["total_heat_gain_btu_hr"],
        13771.78,
        abs_tol=0.01,
    )

    assert math.isclose(
        result["total_heat_gain_tr"],
        1.147649,
        abs_tol=0.000001,
    )

    # TEST 3: Sensible heat ratio

    assert math.isclose(
        result["sensible_heat_ratio"],
        0.579397,
        abs_tol=0.000001,
    )

    # TEST 4: Top-floor room

    top_floor = {
        **room_data,
        "floor_location": "top",
        "roof_area_m2": 20.0,
        "roof_u_value_w_m2k": 0.35,
    }

    result = calculate_total_cooling_load(
        top_floor
    )

    assert result["calculation_status"] == "calculated"

    assert math.isclose(
        result["total_heat_gain_w"],
        4148.112
    )

    print("\n--- TOP FLOOR TEST ---")
    print(
        f"Combined heat gain: "
        f"{result['total_heat_gain_kw']} kW"
    )

    # TEST 5: Missing solar irradiance

    missing_solar = {
        **room_data,
        "solar_irradiance_w_m2": None,
    }

    result = calculate_total_cooling_load(
        missing_solar
    )

    assert (
        result["calculation_status"]
        == "insufficient_data"
    )

    assert result["total_heat_gain_w"] is None

    assert (
        "solar_irradiance_w_m2"
        in result["missing_inputs"]
    )

    print("\n--- MISSING INPUT TEST ---")
    print("Status:", result["calculation_status"])
    print("Missing inputs:", result["missing_inputs"])

    # TEST 6: Missing outdoor humidity ratio

    missing_humidity = {
        **room_data,
        "outdoor_humidity_ratio": None,
    }

    result = calculate_total_cooling_load(
        missing_humidity
    )

    assert (
        result["calculation_status"]
        == "insufficient_data"
    )

    assert result["total_heat_gain_w"] is None

    assert result["sensible_heat_gain_w"] is not None

    # TEST 7: Top-floor room with missing roof data

    missing_roof = {
        **room_data,
        "floor_location": "top",
    }

    result = calculate_total_cooling_load(
        missing_roof
    )

    assert (
        result["calculation_status"]
        == "insufficient_data"
    )

    assert "roof_area_m2" in result["missing_inputs"]

    assert (
        "roof_u_value_w_m2k"
        in result["missing_inputs"]
    )

    # TEST 8: Invalid ventilation airflow

    invalid_data = {
        **room_data,
        "ventilation_rate_m3_s": -0.05,
    }

    result = calculate_total_cooling_load(
        invalid_data
    )

    assert result["calculation_status"] == "invalid_data"
    assert result["total_heat_gain_w"] is None
    assert len(result["errors"]) > 0

    print("\n--- INVALID INPUT TEST ---")
    print("Status:", result["calculation_status"])
    print("Errors:", result["errors"])

    # TEST 9: Pre-treated ventilation air

    pretreated_air = {
        **room_data,
        "ventilation_supply_air_temp_c": 28.0,
        "ventilation_supply_humidity_ratio": 0.009,
    }

    result = calculate_total_cooling_load(
        pretreated_air
    )

    assert result["calculation_status"] == "calculated"

    assert math.isclose(
        result["total_heat_gain_w"],
        1988.792
    )

    print("\n--- PRE-TREATED AIR TEST ---")
    print(
        f"Combined heat gain: "
        f"{result['total_heat_gain_kw']} kW"
    )

    print("\nAll nine integrated tests passed successfully.")


if __name__ == "__main__":
    run_tests()
