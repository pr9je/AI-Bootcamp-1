
import math
import runpy

from pathlib import Path

from hvac_missing_inputs import (
    collect_missing_inputs,
)


# Reuse the existing sample engineering data

test_file = Path(__file__).with_name(
    "11_test_validated_calculator.py"
)

test_module = runpy.run_path(str(test_file))

create_sample_room = test_module[
    "create_sample_room"
]


def simulate_user_inputs(room_data, answers):

    responses = iter(answers)

    prompts = []

    def simulated_input(prompt):

        prompts.append(prompt)

        return next(responses)

    result = collect_missing_inputs(
        room_data,
        input_fn=simulated_input,
        output_fn=lambda *args: None,
    )

    return result, prompts


def run_tests():

    room_data = create_sample_room()

    # TEST 1: Complete data needs no further questions

    result, prompts = simulate_user_inputs(
        room_data,
        [],
    )

    report = result["calculation_report"]

    assert report["calculation_status"] == "calculated"

    assert len(prompts) == 0

    print("TEST 1 PASSED: Complete data")


    # TEST 2: Collect missing solar irradiance

    missing_solar = {
        **room_data,
        "solar_irradiance_w_m2": None,
    }

    result, prompts = simulate_user_inputs(
        missing_solar,
        ["500"],
    )

    report = result["calculation_report"]

    assert report["calculation_status"] == "calculated"

    assert math.isclose(
        report["total_heat_gain_kw"],
        4.036112,
    )

    assert len(prompts) == 1

    print("TEST 2 PASSED: Missing input collected")


    # TEST 3: Skip unknown engineering input

    result, prompts = simulate_user_inputs(
        missing_solar,
        ["skip"],
    )

    report = result["calculation_report"]

    assert report["calculation_status"] == (
        "insufficient_data"
    )

    assert report["total_heat_gain_kw"] is None

    assert "solar_irradiance_w_m2" in (
        report["missing_inputs"]
    )

    assert len(prompts) == 1

    print("TEST 3 PASSED: Skip handling")


    # TEST 4: Invalid input followed by valid input

    result, prompts = simulate_user_inputs(
        missing_solar,
        ["abc", "-500", "500"],
    )

    report = result["calculation_report"]

    assert report["calculation_status"] == "calculated"

    assert len(prompts) == 3

    print("TEST 4 PASSED: Invalid input validation")


    # TEST 5: Intermediate floor condition

    missing_floor = {
        **room_data,
        "floor_location": None,
        "roof_area_m2": None,
        "roof_u_value_w_m2k": None,
    }

    result, prompts = simulate_user_inputs(
        missing_floor,
        ["intermediate"],
    )

    report = result["calculation_report"]

    assert report["calculation_status"] == "calculated"

    # Only floor location should be requested

    assert len(prompts) == 1

    assert report["components"][
        "roof_conduction"
    ]["status"] == "not_applicable"

    print("TEST 5 PASSED: Conditional roof validation")


    # TEST 6: Zero ventilation airflow

    zero_ventilation = {
        **room_data,
        "ventilation_rate_m3_s": None,
        "ventilation_supply_air_temp_c": None,
        "ventilation_supply_humidity_ratio": None,
    }

    result, prompts = simulate_user_inputs(
        zero_ventilation,
        ["0"],
    )

    report = result["calculation_report"]

    assert report["calculation_status"] == "calculated"

    assert len(prompts) == 1

    assert math.isclose(
        report["total_heat_gain_kw"],
        1.747352,
    )

    print("TEST 6 PASSED: Conditional airflow validation")

    print(
        "\nAll six missing-input tests "
        "passed successfully."
    )


if __name__ == "__main__":

    run_tests()
