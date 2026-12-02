import json

from pydantic import ValidationError

from vrf_equipment_selector import (
    load_demo_catalog,
)

from vrf_performance import (
    load_demo_performance,
    screen_corrected_demo_units,
)

from vrf_compatibility import (
    DemoCompatibilityTable,
    load_demo_compatibility,
    check_demo_compatibility,
)


def run_tests():

    # =================================================
    # LOAD EXISTING CATALOGUES
    # =================================================

    catalog = load_demo_catalog()

    performance = load_demo_performance()

    compatibility = load_demo_compatibility()

    # Previously verified Step 11 calculation results

    calculation_report = {
        "calculation_status": "calculated",
        "calculation_scope": "simplified_room_heat_gain",
        "equipment_selection_ready": False,

        "sensible_heat_gain_kw": 2.338512,
        "latent_heat_gain_kw": 1.6976,
        "total_heat_gain_kw": 4.036112,

        "missing_inputs": [],
        "errors": {},
    }

    # Use the exact verified demo performance conditions

    conditions = performance.design_conditions

    calculation_result = {
    "validated_room_data": {
        "indoor_target_c": 24.0,
        "outdoor_design_c": 40.0,
        "floor_location": "intermediate",
    },
    "calculation_report": calculation_report,
}

    corrected_screening = screen_corrected_demo_units(
        calculation_result,
        conditions,
        catalog,
        performance,
    )

    # Reusable test function

    def check(
        outdoor_id,
        indoor_ids,
        total_piping=30.0,
        table=compatibility,
        screening=corrected_screening,
    ):

        return check_demo_compatibility(
            screening,
            catalog,
            table,
            outdoor_id,
            indoor_ids,
            total_piping,
        )

    # =================================================
    # TEST 1: CATALOGUE LOADING
    # =================================================

    assert len(compatibility.outdoor_units) == 2

    assert (
        compatibility.data_basis
        == "fictional_demo"
    )

    print("TEST 1 PASSED: Compatibility catalogue")

    # =================================================
    # TEST 2: COMPATIBLE INDOOR AND OUTDOOR UNITS
    # =================================================

    result = check(
        "DEMO-ODU-1",
        ["DEMO-E"],
    )

    assert result["compatibility_passed"] is True

    assert (
        result["compatibility_status"]
        == "demo_compatible"
    )

    assert abs(
        result["connection_ratio_pct"] - 88.888889
    ) < 0.0001

    assert abs(
        result["outdoor_capacity_margin_kw"] - 0.404
    ) < 0.0001

    print("TEST 2 PASSED: Compatible combination")

    print("\n--- COMPATIBLE DEMO COMBINATION ---")

    print(json.dumps(
        result,
        indent=2,
        ensure_ascii=False,
    ))

    # =================================================
    # TEST 3: OUTDOOR CAPACITY PROTECTION
    # =================================================

    result = check(
        "DEMO-ODU-2",
        ["DEMO-E"],
    )

    assert result["checks"]["connection_ratio"] is True

    assert result["checks"]["outdoor_capacity"] is False

    assert result["compatibility_passed"] is False

    print("\nTEST 3 PASSED: Outdoor capacity protection")

    # =================================================
    # TEST 4: REFRIGERANT COMPATIBILITY
    # =================================================

    result = check(
        "DEMO-ODU-1",
        ["DEMO-C"],
    )

    assert result["checks"]["refrigerant_group"] is False

    assert result["checks"]["approved_combination"] is False

    assert result["compatibility_passed"] is False

    print("TEST 4 PASSED: Refrigerant compatibility")

    # =================================================
    # TEST 5: CONNECTION RATIO LIMIT
    # =================================================

    result = check(
        "DEMO-ODU-1",
        ["DEMO-E", "DEMO-E"],
        total_piping=60.0,
    )

    assert result["checks"]["connection_ratio"] is False

    assert result["compatibility_passed"] is False

    print("TEST 5 PASSED: Connection ratio protection")

    # =================================================
    # TEST 6: MAXIMUM INDOOR UNIT COUNT
    # =================================================

    result = check(
        "DEMO-ODU-1",
        ["DEMO-A", "DEMO-A", "DEMO-A"],
        total_piping=60.0,
    )

    assert result["checks"]["indoor_unit_count"] is False

    assert result["compatibility_passed"] is False

    print("TEST 6 PASSED: Indoor unit count protection")

    # =================================================
    # TEST 7: TOTAL PIPING LIMIT
    # =================================================

    result = check(
        "DEMO-ODU-1",
        ["DEMO-E"],
        total_piping=80.0,
    )

    assert result["checks"]["total_piping"] is False

    assert result["compatibility_passed"] is False

    print("TEST 7 PASSED: Total piping protection")

    # =================================================
    # TEST 8: BRANCH AND ELEVATION LIMITS
    # =================================================

    modified_data = compatibility.model_dump()

    modified_data["outdoor_units"]["DEMO-ODU-1"][
        "max_branch_equivalent_m"
    ] = 25.0

    modified_data["outdoor_units"]["DEMO-ODU-1"][
        "max_outdoor_above_m"
    ] = 4.0

    restricted_table = (
        DemoCompatibilityTable.model_validate(
            modified_data
        )
    )

    result = check(
        "DEMO-ODU-1",
        ["DEMO-E"],
        table=restricted_table,
    )

    assert result["checks"]["branch_piping"] is False

    assert result["checks"]["elevation"] is False

    assert result["compatibility_passed"] is False

    print("TEST 8 PASSED: Branch and elevation protection")

    # =================================================
    # TEST 9: UNKNOWN EQUIPMENT
    # =================================================

    result = check(
        "UNKNOWN-ODU",
        ["DEMO-E"],
    )

    assert result["compatibility_status"] == "not_run"

    result = check(
        "DEMO-ODU-1",
        ["UNKNOWN-IDU"],
    )

    assert result["compatibility_status"] == "not_run"

    print("TEST 9 PASSED: Unknown equipment protection")

    # =================================================
    # TEST 10: MISSING PERFORMANCE PROTECTION
    # =================================================

    result = check(
        "DEMO-ODU-1",
        ["DEMO-E"],
        screening={},
    )

    assert result["compatibility_status"] == "not_run"

    assert result["equipment_selection_ready"] is False

    print("TEST 10 PASSED: Missing performance protection")

    # =================================================
    # TEST 11: INVALID CATALOGUE DATA
    # =================================================

    invalid_data = compatibility.model_dump()

    invalid_data["outdoor_units"]["DEMO-ODU-1"][
        "min_connection_ratio_pct"
    ] = 150.0

    try:

        DemoCompatibilityTable.model_validate(
            invalid_data
        )

    except ValidationError:

        print("TEST 11 PASSED: Catalogue validation")

    else:

        raise AssertionError(
            "Invalid connection ratio was accepted."
        )

    # =================================================
    # TEST 12: FINAL EQUIPMENT APPROVAL PROTECTION
    # =================================================

    result = check(
        "DEMO-ODU-1",
        ["DEMO-E"],
    )

    assert result["compatibility_passed"] is True

    assert result["equipment_selection_ready"] is False

    print("TEST 12 PASSED: Equipment approval protection")

    print(
        "\nAll twelve VRF compatibility tests "
        "passed successfully."
    )


if __name__ == "__main__":
    run_tests()