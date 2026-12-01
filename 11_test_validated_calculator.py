
import json
import math

from pydantic import ValidationError

from hvac_room_schema import (
    HVACRoomData,
    prepare_room_data,
    calculate_validated_room,
)


def create_sample_room():

    return {
        "length_m": 5.0,
        "width_m": 4.0,
        "ceiling_height_m": 3.0,

        "external_wall_area_m2": 20.0,
        "window_area_m2": 2.0,

        "floor_location": "intermediate",

        "wall_u_value_w_m2k": 0.5,
        "window_u_value_w_m2k": 2.8,
        "window_shgc": 0.4,
        "solar_irradiance_w_m2": 500.0,

        "solar_gain_orientation": "west",

        "indoor_target_c": 24.0,
        "outdoor_design_c": 40.0,
        "ventilation_supply_air_temp_c": 40.0,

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

        "indoor_humidity_ratio": 0.009,
        "outdoor_humidity_ratio": 0.018,
        "ventilation_supply_humidity_ratio": 0.018,

        "other_latent_heat_w": 0.0,
    }


def run_tests():

    raw_data = create_sample_room()

    # TEST 1: Python-derived engineering values

    room = prepare_room_data(raw_data)

    assert room.floor_area_m2 == 20.0

    assert room.lighting_load_w == 80.0

    assert room.equipment_load_w == 300.0

    assert room.occupant_sensible_heat_w == 150.0

    assert room.occupant_latent_heat_w == 110.0

    print("\n--- DERIVED ENGINEERING VALUES ---")

    print(f"Floor area: {room.floor_area_m2} m²")

    print(f"Lighting load: {room.lighting_load_w} W")

    print(f"Equipment load: {room.equipment_load_w} W")

    print(
        f"Occupant sensible heat: "
        f"{room.occupant_sensible_heat_w} W"
    )

    print(
        f"Occupant latent heat: "
        f"{room.occupant_latent_heat_w} W"
    )

    # TEST 2: Validated calculation bridge

    result = calculate_validated_room(raw_data)

    report = result["calculation_report"]

    assert report["calculation_status"] == "calculated"

    assert math.isclose(
        report["total_heat_gain_kw"], 4.036112
    )

    print("\n--- VALIDATED CALCULATION REPORT ---")

    print(json.dumps({
        "calculation_status":
            report["calculation_status"],

        "sensible_heat_gain_kw":
            report["sensible_heat_gain_kw"],

        "latent_heat_gain_kw":
            report["latent_heat_gain_kw"],

        "total_heat_gain_kw":
            report["total_heat_gain_kw"],

        "sensible_heat_ratio":
            report["sensible_heat_ratio"],

        "missing_inputs":
            report["missing_inputs"],

    }, indent=2))

    # TEST 3: Insufficient data

    missing_data = {
        **raw_data,
        "solar_irradiance_w_m2": None,
    }

    result = calculate_validated_room(missing_data)

    report = result["calculation_report"]

    assert report["calculation_status"] == (
        "insufficient_data"
    )

    assert report["total_heat_gain_kw"] is None

    assert (
        "solar_irradiance_w_m2"
        in report["missing_inputs"]
    )

    print("\n--- MISSING INPUT TEST ---")
    print("Missing inputs:", report["missing_inputs"])

    # TEST 4: Reject invalid engineering value

    try:

        HVACRoomData.model_validate({
            "window_shgc": 1.5,
        })

    except ValidationError:

        print("\nInvalid SHGC correctly rejected.")

    else:

        raise AssertionError(
            "Invalid SHGC was accepted."
        )

    # TEST 5: Reject unexpected field name

    try:

        HVACRoomData.model_validate({
            "lenght_m": 5.0,
        })

    except ValidationError:

        print("Unexpected field correctly rejected.")

    else:

        raise AssertionError(
            "Unexpected field was accepted."
        )

    # TEST 6: Reject numeric string

    try:

        HVACRoomData.model_validate({
            "ventilation_rate_m3_s": "0.05",
        })

    except ValidationError:

        print("Numeric string correctly rejected.")

    else:

        raise AssertionError(
            "Numeric string was accepted."
        )

    # TEST 7: Conflicting total heat gain

    conflicting_data = {
        **raw_data,
        "lighting_load_w": 100.0,
    }

    try:

        prepare_room_data(conflicting_data)

    except ValueError:

        print("Conflicting lighting load rejected.")

    else:

        raise AssertionError(
            "Conflicting lighting load was accepted."
        )

    # TEST 8: Multiple equipment types

    multiple_equipment = {
        **raw_data,

        "equipment_items": [
            {
                "quantity": 2,
                "watts_per_unit": 150.0,
            },
            {
                "quantity": 1,
                "watts_per_unit": 75.0,
            },
        ],
    }

    room = prepare_room_data(multiple_equipment)

    assert room.equipment_load_w == 375.0

    print(
        "Multiple equipment calculation:",
        room.equipment_load_w,
        "W"
    )

    # TEST 9: Explicit zero occupancy

    empty_room = {
        "occupancy": 0,
    }

    room = prepare_room_data(empty_room)

    assert room.occupant_sensible_heat_w == 0.0

    assert room.occupant_latent_heat_w == 0.0

    # TEST 10: Reject non-finite numbers

    try:

        HVACRoomData.model_validate({
            "outdoor_design_c": float("nan"),
        })

    except ValidationError:

        print("Non-finite number correctly rejected.")

    else:

        raise AssertionError(
            "Non-finite value was accepted."
        )

    print(
        "\nAll ten schema integration tests "
        "passed successfully."
    )


if __name__ == "__main__":
    run_tests()
