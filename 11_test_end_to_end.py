
import math
import runpy

from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock, patch

from hvac_workflow import (
    extract_room,
    evaluate_room,
    finalize_report,
    run_hvac_workflow,
)


# Reuse previously tested sample data

sample_module = runpy.run_path(
    str(
        Path(__file__).with_name(
            "11_test_validated_calculator.py"
        )
    )
)

create_sample_room = sample_module[
    "create_sample_room"
]


# Reuse simulated AI responses

review_module = runpy.run_path(
    str(
        Path(__file__).with_name(
            "11_test_review_agents.py"
        )
    )
)

make_response = review_module[
    "make_response"
]

sample_analysis = review_module[
    "sample_analysis"
]

sample_review = review_module[
    "sample_review"
]


def run_tests():

    room_data = create_sample_room()

    # TEST 1: Natural-language extraction bridge

    with patch(
        "hvac_workflow.extract_hvac_room_data",
        return_value=room_data,
    ) as mock_extract:

        extracted_data = extract_room(
            "Estimate office cooling requirements."
        )

        assert extracted_data == room_data

        mock_extract.assert_called_once()

    print("TEST 1 PASSED: Extraction bridge")


    # TEST 2: Complete workflow without AI review

    result = run_hvac_workflow(
        room_data
    )

    report = result[
        "calculation_report"
    ]

    assert report["calculation_status"] == "calculated"

    assert math.isclose(
        report["total_heat_gain_kw"],
        4.036112,
    )

    assert result["ai_review"]["status"] == (
        "not_requested"
    )

    print("TEST 2 PASSED: Calculation-only workflow")


    # TEST 3: Complete multi-agent workflow

    mock_client = Mock()

    mock_client.chat.completions.create.side_effect = [

        make_response(sample_analysis),

        make_response(sample_review),
    ]

    result = run_hvac_workflow(
        room_data,
        include_ai_review=True,
        client=mock_client,
    )

    assert result["ai_review"]["status"] == "completed"

    assert (
        mock_client.chat.completions.create.call_count
        == 2
    )

    assert result["calculation_report"][
        "equipment_selection_ready"
    ] is False

    print("TEST 3 PASSED: Complete multi-agent workflow")


    # TEST 4: Missing input protection

    incomplete_data = {
        **room_data,
        "solar_irradiance_w_m2": None,
    }

    mock_client = Mock()

    result = run_hvac_workflow(
        incomplete_data,
        include_ai_review=True,
        client=mock_client,
    )

    report = result[
        "calculation_report"
    ]

    assert report["calculation_status"] == (
        "insufficient_data"
    )

    assert report["total_heat_gain_kw"] is None

    assert result["ai_review"]["status"] == "not_run"

    assert (
        mock_client.chat.completions.create.call_count
        == 0
    )

    print("TEST 4 PASSED: Missing-input protection")


    # TEST 5: Preserve original calculated results

    result = evaluate_room(
        room_data
    )

    original_result = deepcopy(result)

    final_result = finalize_report(
        result
    )

    assert result == original_result

    assert (
        final_result["calculation_report"]
        == original_result["calculation_report"]
    )

    print("TEST 5 PASSED: Calculation integrity")


    # TEST 6: Deterministic roof notes

    notes = final_result[
        "engineering_notes"
    ]

    assert any(
        "External roof conduction is not applicable"
        in note
        for note in notes
    )

    print("TEST 6 PASSED: Engineering safeguards")


    # TEST 7: AI response failure

    mock_client = Mock()

    mock_client.chat.completions.create.side_effect = [

        make_response(sample_analysis),

        make_response(
            sample_review,
            finish_reason="length",
        ),
    ]

    result = run_hvac_workflow(
        room_data,
        include_ai_review=True,
        client=mock_client,
    )

    assert result["ai_review"]["status"] == "partial"

    assert math.isclose(
        result["calculation_report"][
            "total_heat_gain_kw"
        ],
        4.036112,
    )

    assert result["calculation_report"][
        "equipment_selection_ready"
    ] is False

    print("TEST 7 PASSED: AI failure isolation")

    print(
        "\nAll seven end-to-end workflow tests "
        "passed successfully."
    )


if __name__ == "__main__":

    run_tests()
