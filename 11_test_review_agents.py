
import json
import runpy

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from hvac_room_schema import (
    calculate_validated_room,
)

from hvac_review_agents import (
    run_review_agents,
)


# Reuse existing sample room

test_file = Path(__file__).with_name(
    "11_test_validated_calculator.py"
)

test_module = runpy.run_path(
    str(test_file)
)

create_sample_room = test_module[
    "create_sample_room"
]


# Simulated Engineering Analyst response

sample_analysis = {

    "summary":
        "The simplified calculation includes "
        "sensible and latent heat gains.",

    "major_heat_gain_sources": [
        "Ventilation",
        "Solar heat gain",
        "Internal heat gains",
    ],

    "engineering_observations": [
        "Fresh-air treatment can reduce room-side load."
    ],

    "limitations": [
        "Simplified steady-state calculation only."
    ],
}


# Simulated HVAC Reviewer response

sample_review = {

    "review_summary":
        "Further engineering verification is required.",

    "engineering_concerns": [
        "Dynamic building loads are not modeled."
    ],

    "recommended_next_steps": [
        "Verify manufacturer performance data."
    ],

    "safety_note":
        "Do not select equipment solely from "
        "this simplified calculation.",
}


def make_response(
    payload,
    finish_reason="stop"
):

    return SimpleNamespace(

        choices=[

            SimpleNamespace(

                finish_reason=finish_reason,

                message=SimpleNamespace(

                    content=json.dumps(payload)
                ),
            )
        ]
    )


def run_tests():

    room_data = create_sample_room()

    result = calculate_validated_room(
        room_data
    )

    original_result = deepcopy(result)

    # TEST 1: Successful multi-agent review

    mock_client = Mock()

    mock_client.chat.completions.create.side_effect = [

        make_response(sample_analysis),

        make_response(sample_review),
    ]

    agent_results = run_review_agents(
        result,
        client=mock_client,
    )

    assert agent_results["status"] == "completed"

    assert agent_results["analysis"] is not None

    assert agent_results["review"] is not None

    assert (
        mock_client.chat.completions.create.call_count
        == 2
    )

    print("TEST 1 PASSED: Multi-agent review")


    # TEST 2: Original calculation remains unchanged

    assert result == original_result

    assert result["calculation_report"][
        "equipment_selection_ready"
    ] is False

    print("TEST 2 PASSED: Calculation integrity")


    # TEST 3: Skip review for incomplete calculation

    missing_data = {
        **room_data,
        "solar_irradiance_w_m2": None,
    }

    incomplete_result = calculate_validated_room(
        missing_data
    )

    mock_client = Mock()

    agent_results = run_review_agents(
        incomplete_result,
        client=mock_client,
    )

    assert agent_results["status"] == "not_run"

    assert (
        mock_client.chat.completions.create.call_count
        == 0
    )

    print("TEST 3 PASSED: Incomplete-data protection")


    # TEST 4: Reject unexpected LLM output fields

    invalid_analysis = {

        **sample_analysis,

        "cooling_capacity_kw": 10.0,
    }

    mock_client = Mock()

    mock_client.chat.completions.create.return_value = (
        make_response(invalid_analysis)
    )

    agent_results = run_review_agents(
        result,
        client=mock_client,
    )

    assert agent_results["status"] == "unavailable"

    assert agent_results["analysis"] is None

    print("TEST 4 PASSED: Unexpected field rejection")


    # TEST 5: Handle incomplete Reviewer response

    mock_client = Mock()

    mock_client.chat.completions.create.side_effect = [

        make_response(sample_analysis),

        make_response(
            sample_review,
            finish_reason="length",
        ),
    ]

    agent_results = run_review_agents(
        result,
        client=mock_client,
    )

    assert agent_results["status"] == "partial"

    assert agent_results["analysis"] is not None

    assert agent_results["review"] is None

    assert result == original_result

    print("TEST 5 PASSED: Partial AI failure handling")

    print(
        "\nAll five multi-agent review tests "
        "passed successfully."
    )


if __name__ == "__main__":

    run_tests()
